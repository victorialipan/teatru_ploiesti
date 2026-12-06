"""
Punctul de pornire al crawlerului. Se ruleaza din folderul proiectului cu:

    python -m crawler              

Pasii unei rulari:
  1. CRAWLING: vizitam paginile de repertoriu ale celor trei sectii si pagina de
     program, de unde aflam id-urile tuturor spectacolelor.
  2. SCRAPING: vizitam pagina fiecarui spectacol, extragem informatiile,
     descarcam afisul si salvam totul in tabela shows.
  3. Salvam reprezentatiile din program in tabela performances, legate de
     spectacolul lor.
  4. Stergem reprezentatiile viitoare care nu mai apar pe site.
"""

import argparse
# VECHI (site-ul vechi, pana in decembrie 2026): date.today() era folosit ca sa deducem anul.
# from datetime import date, datetime
from datetime import datetime

import config
from baza_de_date import conectare
from crawler.afise import pregateste_afis
from crawler.descarcare import Descarcator
from crawler.parsare_program import ADRESA_PROGRAM, parseaza_program
from crawler.parsare_spectacol import adresa_spectacol, parseaza_repertoriu, parseaza_spectacol
from crawler.salvare import (gaseste_spectacol, ora_bazei_de_date, salveaza_reprezentatie,
                             salveaza_spectacol, sterge_reprezentatii_disparute)


def main():
    argumente = argparse.ArgumentParser(description="Crawler pentru Teatrul „Toma Caragiu” Ploiești")
    argumente.add_argument("--limita", type=int, default=None,
                           help="câte spectacole să vizităm (implicit: toate)")
    optiuni = argumente.parse_args()

    descarcator = Descarcator()
    conexiune = conectare()
    try:
        ruleaza(descarcator, conexiune, optiuni.limita)
    finally:
        descarcator.inchide()
        conexiune.close()


def ruleaza(descarcator, conexiune, limita):
    inceputul_rularii = ora_bazei_de_date(conexiune)
    statistici = {"nou": 0, "modificat": 0, "neschimbat": 0, "eroare": 0}

    # Pasul 1: descoperim spectacolele 
    # sectii[id_site] = sectia din care face parte spectacolul
    sectii = {}
    for cod_sectie, nume_sectie in config.SECTII.items():
        # VECHI (site-ul vechi, pana in decembrie 2026): adresa index.php?page=sectie_spectacole.
        # adresa = f"{config.BAZA_URL}?page=sectie_spectacole&sectie={cod_sectie}"
        adresa = f"{config.SITE}/{cod_sectie}"
        print(f"Repertoriu {nume_sectie}: {adresa}")
        html = descarcator.descarca_html(adresa)
        if html is None:
            continue
        id_uri = parseaza_repertoriu(html)
        print(f"  {len(id_uri)} spectacole")
        for id_site in id_uri:
            sectii.setdefault(id_site, nume_sectie)

    print(f"Program: {ADRESA_PROGRAM}")
    html_program = descarcator.descarca_html(ADRESA_PROGRAM)
    reprezentatii = None
    if html_program is not None:
        # VECHI (site-ul vechi, pana in decembrie 2026): parserul primea ziua de azi, pentru an.
        # reprezentatii = parseaza_program(html_program, date.today())
        reprezentatii = parseaza_program(html_program)
        print(f"  {len(reprezentatii)} reprezentații")
        # Unele spectacole (ex. cele de la Evenimente) apar doar in program, nu si in repertoriu
        for reprezentatie in reprezentatii:
            sectii.setdefault(reprezentatie["id_spectacol_site"], reprezentatie["sectie"])

    #Pasul 2: vizitam fiecare spectacol
    de_vizitat = sorted(sectii)
    if limita is not None:
        de_vizitat = de_vizitat[:limita]

    # id_in_baza[id de pe site] = id-ul din tabela shows
    id_in_baza = {}
    for numar, id_site in enumerate(de_vizitat, start=1):
        adresa = adresa_spectacol(id_site)
        html = descarcator.descarca_html(adresa)
        spectacol = parseaza_spectacol(html, adresa) if html else None
        if spectacol is None:
            print(f"[{numar}/{len(de_vizitat)}] EROARE: nu am putut citi {adresa}")
            statistici["eroare"] += 1
            continue

        spectacol["section"] = sectii[id_site]
        # VECHI (site-ul vechi, pana in decembrie 2026): cautarea se facea dupa adresa.
        # spectacol_vechi = gaseste_spectacol(conexiune, adresa)
        # Cautam dupa id, cu adresa noua si cu cea veche (vezi salvare.py).
        spectacol_vechi = gaseste_spectacol(conexiune, id_site)
        spectacol.update(pregateste_afis(descarcator, spectacol.pop("poster_url"), spectacol_vechi))

        id_spectacol, rezultat = salveaza_spectacol(conexiune, spectacol, spectacol_vechi)
        id_in_baza[id_site] = id_spectacol
        statistici[rezultat] += 1
        print(f"[{numar}/{len(de_vizitat)}] {rezultat}: {spectacol['title']}")

    #Pasul 3: salvam reprezentatiile
    stat_reprezentatii = {"nou": 0, "modificat": 0, "neschimbat": 0}
    sarite = 0
    for reprezentatie in reprezentatii or []:
        id_site = reprezentatie["id_spectacol_site"]
        id_spectacol = id_in_baza.get(id_site)
        if id_spectacol is None:
            # Spectacolul nu a fost vizitat acum (eroare sau --limita);
            # poate exista totusi din rulari anterioare.
            # VECHI (site-ul vechi, pana in decembrie 2026): cautarea se facea dupa adresa.
            # vechi = gaseste_spectacol(conexiune, adresa_spectacol(id_site))
            vechi = gaseste_spectacol(conexiune, id_site)
            id_spectacol = vechi["id"] if vechi else None
        if id_spectacol is None:
            sarite += 1
            continue

        rezultat = salveaza_reprezentatie(conexiune, {
            "show_id": id_spectacol,
            "start_at": reprezentatie["start_at"],
            "venue": reprezentatie["venue"],
            "status": reprezentatie["status"],
            "performance_type": reprezentatie["sectie"],
            # Site-ul nu are o pagina separata pentru fiecare reprezentatie,
            # asa ca sursa ei este pagina de program.
            "source_url": ADRESA_PROGRAM,
        })
        stat_reprezentatii[rezultat] += 1

    # Pasul 4: curatenie !!!
    # Stergem doar daca am citit programul complet si am salvat toate
    # reprezentatiile; altfel am putea sterge din greseala date inca valabile.
    sterse = 0
    if reprezentatii and sarite == 0:
        sterse = sterge_reprezentatii_disparute(conexiune, inceputul_rularii, datetime.now())

    print()
    print("Rezumat")
    print(f"  Spectacole:     {statistici['nou']} noi, {statistici['modificat']} modificate, "
          f"{statistici['neschimbat']} neschimbate, {statistici['eroare']} erori")
    print(f"  Reprezentații:  {stat_reprezentatii['nou']} noi, {stat_reprezentatii['modificat']} "
          f"modificate, {stat_reprezentatii['neschimbat']} neschimbate, "
          f"{sarite} sărite, {sterse} șterse (nu mai apar pe site)")


if __name__ == "__main__":
    main()
