"""
Parsarea paginii de program.

Site-ul nou (https://www.teatruploiesti.ro/program) este impartit pe zile. Fiecare zi
are data completa, cu an:
    <div class="day" data-date="2026-12-04"> ... </div>
iar in ea, cate un <div class="ev" data-sec="drama"> pentru fiecare reprezentatie.

Pe site-ul vechi (index.php?page=program_spectacole_full) data NU continea anul si il
deduceam noi (functia deduce_anul). Functiile vechi sunt pastrate mai jos, comentate
cu marcajul VECHI. Nu mai sunt folosite.
"""

# VECHI (site-ul vechi, pana in decembrie 2026): re si date erau folosite la citirea datei fara an.
# import re
# from datetime import date, datetime
from datetime import datetime

import config
from crawler.parsare_spectacol import id_din_link
from crawler.text import curata, pregateste_pagina


# VECHI (site-ul vechi, pana in decembrie 2026): programul era la index.php?page=program_spectacole_full.
# ADRESA_PROGRAM = f"{config.BAZA_URL}?page=program_spectacole_full"


ADRESA_PROGRAM = f"{config.SITE}/program"


# VECHI (site-ul vechi, pana in decembrie 2026): numele lunii trebuia transformat in numar.
# LUNI = {
#     "ianuarie": 1, "februarie": 2, "martie": 3, "aprilie": 4,
#     "mai": 5, "iunie": 6, "iulie": 7, "august": 8,
#     "septembrie": 9, "octombrie": 10, "noiembrie": 11, "decembrie": 12,
# }


# Sectia din atributul data-sec -> numele pe care il salvam in baza de date.
SECTII_PROGRAM = dict(config.SECTII, eveniment="Evenimente")


# VECHI (site-ul vechi, pana in decembrie 2026): programul era impartit pe sectiuni, fara an in date.
# def parseaza_program(html, azi):
#     """Intoarce lista reprezentatiilor din pagina de program.
#
#     Fiecare reprezentatie este un dictionar cu id-ul spectacolului de pe site,
#     data si ora, sala, starea (ex. „Sold Out”) si sectia.
#     `azi` este data curenta, folosita pentru a deduce anul.
#     """
#     pagina = pregateste_pagina(html)
#     reprezentatii = []
#     sectia_curenta = None
#
#     # select() intoarce elementele in ordinea din pagina, deci fiecare
#     # reprezentatie vine dupa titlul sectiei din care face parte.
#     for element in pagina.select("div.lineContainerTitle, div.programItem"):
#         if "lineContainerTitle" in element.get("class", []):
#             sectia_curenta = re.sub(r"^Sec[ttt]ia\s+", "", curata(element.get_text()))
#             continue
#
#         reprezentatie = _parseaza_reprezentatie(element, azi)
#         if reprezentatie is None:
#             print(f"  [atentie] reprezentatie pe care nu am putut-o citi: "
#                   f"{curata(element.get_text())[:80]}")
#             continue
#         reprezentatie["sectie"] = sectia_curenta
#         reprezentatii.append(reprezentatie)
#
#     return reprezentatii


def parseaza_program(html):
    """Intoarce lista reprezentatiilor din pagina de program.

    Fiecare reprezentatie este un dictionar cu id-ul spectacolului de pe site,
    data si ora, sala, starea (ex. „Sold out”) si sectia.
    """
    pagina = pregateste_pagina(html)
    reprezentatii = []

    for zi in pagina.select("div.day[data-date]"):
        for element in zi.select("div.ev"):
            reprezentatie = _parseaza_reprezentatie(element, zi["data-date"])
            if reprezentatie is None:
                print(f"  [atenție] reprezentație pe care nu am putut-o citi: "
                      f"{curata(element.get_text())[:80]}")
                continue
            reprezentatii.append(reprezentatie)

    return reprezentatii


# VECHI (site-ul vechi, pana in decembrie 2026): data, ora, sala si starea erau in acelasi titlu h2.
# def _parseaza_reprezentatie(element, azi):
#     titlu_data = element.h2
#     if titlu_data is None:
#         return None
#
#     # Spectacolul asociat: linkul „Detalii Spectacol”.
#     id_spectacol = None
#     for link in element.find_all("a"):
#         id_spectacol = id_din_link(link.get("href"))
#         if id_spectacol is not None:
#             break
#
#     text_complet = curata(titlu_data.get_text())
#     sala, stare = sala_si_stare(text_complet)
#
#     inceput = data_si_ora(text_complet, azi)
#     if inceput is None or id_spectacol is None:
#         return None
#
#     return {
#         "id_spectacol_site": id_spectacol,
#         "titlu": curata(element.h1.get_text()) if element.h1 else None,
#         "start_at": inceput,
#         "venue": sala,
#         "status": stare,
#     }


def _parseaza_reprezentatie(element, data_zilei):
    link = element.select_one("div.ev__info h3 a")
    id_spectacol = id_din_link(link.get("href")) if link else None
    ora = element.select_one("p.ev__time")
    if id_spectacol is None or ora is None:
        return None

    try:
        # data_zilei = "2026-12-04", ora = "18:30"
        inceput = datetime.strptime(f"{data_zilei} {curata(ora.get_text())}", "%Y-%m-%d %H:%M")
    except ValueError:
        return None

    # Sala este ultimul paragraf din div.ev__info (inainte de el poate fi autorul si regia).
    sala = None
    paragrafe = [p for p in element.select("div.ev__info > p") if "ev__flag" not in p.get("class", [])]
    if paragrafe:
        sala = curata(paragrafe[-1].get_text()) or None

    # Starea apare ca eticheta („Sold out”, „Suspendat”); altfel e un buton „Bilete”.
    eticheta = element.select_one("div.ev__action span.chip")
    stare = curata(eticheta.get_text()) if eticheta else None
    if stare is None and "is-suspended" in element.get("class", []):
        stare = "Suspendat"

    return {
        "id_spectacol_site": id_spectacol,
        "titlu": curata(link.get_text()),
        "start_at": inceput,
        "venue": sala,
        "status": stare,
        "sectie": SECTII_PROGRAM.get(element.get("data-sec")),
    }


# VECHI (site-ul vechi, pana in decembrie 2026): starea era lipita de sala („... - Sold Out”).
# def sala_si_stare(text):
#     """Extrage sala si starea din textul complet al unei reprezentatii.
#
#     Bucatile sunt despartite prin " - ":
#       "Vineri, 6 Noiembrie, ora 18:30 - sala Teatrului „Toma Caragiu” - Sold Out"
#        ^ data si ora                      ^ sala                        ^ starea
#     Starea (Sold Out, Suspendat) apare doar uneori.
#     """
#     bucati = [bucata.strip() for bucata in text.split(" - ")]
#     sala = bucati[1] if len(bucati) > 1 and bucati[1] else None
#     stare = " - ".join(bucati[2:]) or None
#     return sala, stare


# VECHI (site-ul vechi, pana in decembrie 2026): data era scrisa in cuvinte, fara an.
# def data_si_ora(text, azi):
#     """Extrage data si ora dintr-un text ca „Duminica, 8 Noiembrie, ora 18:30 - ...”.
#
#     Reda un datetime sau None daca textul nu are forma asteptata.
#     """
#     potrivire = re.search(r"(\d{1,2})\s+([A-Za-zaaisstt]+),?\s+ora\s+(\d{1,2})[:.](\d{2})",
#                           text, re.IGNORECASE)
#     if not potrivire:
#         return None
#     zi = int(potrivire.group(1))
#     luna = LUNI.get(potrivire.group(2).lower())
#     ora = int(potrivire.group(3))
#     minut = int(potrivire.group(4))
#     if luna is None:
#         return None
#
#     an = deduce_anul(zi, luna, azi)
#     if an is None:
#         return None
#     return datetime(an, luna, zi, ora, minut)


# VECHI (site-ul vechi, pana in decembrie 2026): anul lipsea din program.
# def deduce_anul(zi, luna, azi):
#     """Alege anul pentru o data publicata fara an.
#
#     Programul de pe site acopera doar cateva saptamani in jurul zilei de azi,
#     asa ca alegem anul (anul trecut, anul acesta sau anul viitor) pentru care
#     data este cea mai apropiata de azi.
#     Exemplu: daca azi e 28 decembrie 2026, „3 Ianuarie” inseamna 3 ianuarie 2027.
#     """
#     variante = []
#     for an in (azi.year - 1, azi.year, azi.year + 1):
#         try:
#             variante.append(date(an, luna, zi))
#         except ValueError:
#             # De ex. 29 februarie intr-un an care nu e bisect.
#             continue
#     if not variante:
#         return None
#     cea_mai_apropiata = min(variante, key=lambda d: abs((d - azi).days))
#     return cea_mai_apropiata.year
