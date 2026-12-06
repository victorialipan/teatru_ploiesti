"""
Parsarea paginilor de repertoriu si a paginii unui spectacol.

Site-ul nou (din decembrie 2026): pagina de repertoriu a unei sectii
(https://www.teatruploiesti.ro/drama) contine cate un card
<a class="card" href=".../spectacole/845-philadelphia-vezi-ca-vin"> pentru fiecare
spectacol. De acolo luam doar numerele (id-urile) spectacolelor.

Functiile scrise pentru site-ul vechi (pana in decembrie 2026) sunt pastrate mai jos,
comentate cu marcajul VECHI. Nu mai sunt folosite.
"""

import re
# VECHI (site-ul vechi, pana in decembrie 2026): parse_qs/urlparse citeau adresa afisului.
# from urllib.parse import parse_qs, urlparse

import config
# VECHI (site-ul vechi, pana in decembrie 2026): text_cu_paragrafe nu mai e folosita.
# from crawler.text import curata, pregateste_pagina, text_cu_paragrafe
from crawler.text import curata, pregateste_pagina


# VECHI (site-ul vechi, pana in decembrie 2026): distributia era text liber, cu etichete precum „cu:”.
# ETICHETE_DISTRIBUTIE = {"cu", "distributia", "distributie", "distributia", "distributie"}


# VECHI (site-ul vechi, pana in decembrie 2026): adresele erau index.php?page=spectacol&id=...
# def adresa_spectacol(id_site):
#     """Adresa paginii unui spectacol, construita mereu in aceeasi forma.
#
#     O folosim si ca source_url in baza de date, deci trebuie sa fie identica
#     la fiecare rulare (altfel am crea duplicate).
#     """
#     return f"{config.BAZA_URL}?page=spectacol&id={id_site}"


# Site-ul nou: /spectacole/<id>
def adresa_spectacol(id_site):
    """Adresa paginii unui spectacol, construita mereu in aceeasi forma.

    O folosim si ca source_url in baza de date, deci trebuie sa fie identica
    la fiecare rulare (altfel am crea duplicate). Site-ul redirectioneaza
    /spectacole/845 catre adresa completa (/spectacole/845-philadelphia-vezi-ca-vin);
    nu folosim adresa completa, pentru ca partea cu titlul se poate schimba.
    """
    return f"{config.SITE}/spectacole/{id_site}"


def adresa_spectacol_veche(id_site):
    """Adresa aceluiasi spectacol pe site-ul vechi (folosita pana in noiembrie 2026).

    Spectacolele salvate inainte de schimbarea site-ului au aceasta adresa in
    source_url. O folosim doar ca sa le gasim in baza de date (vezi salvare.py).
    """
    return f"http://www.teatruploiesti.ro/nou/index.php?page=spectacol&id={id_site}"


# VECHI (site-ul vechi, pana in decembrie 2026): linkurile aveau forma page=spectacol&id=841.
# def id_din_link(href):
#     """Extrage id-ul spectacolului dintr-un link, sau None.
#
#     Exemplu: "/nou/index.php?page=spectacol&id=841" -> 841
#     """
#     potrivire = re.search(r"page=spectacol&id=(\d+)", href or "")
#     return int(potrivire.group(1)) if potrivire else None


def id_din_link(href):
    """Extrage id-ul spectacolului dintr-un link, sau None.

    Exemplu: "https://www.teatruploiesti.ro/spectacole/845-philadelphia-vezi-ca-vin" -> 845
    """
    potrivire = re.search(r"/spectacole/(\d+)", href or "")
    return int(potrivire.group(1)) if potrivire else None


# VECHI (site-ul vechi, pana in decembrie 2026): linkurile spectacolelor erau <a class="spectacol">.
# def parseaza_repertoriu(html):
#     """Intoarce lista id-urilor de spectacole dintr-o pagina de repertoriu."""
#     pagina = pregateste_pagina(html)
#     id_uri = []
#     for link in pagina.select("a.spectacol"):
#         id_site = id_din_link(link.get("href"))
#         if id_site is not None and id_site not in id_uri:
#             id_uri.append(id_site)
#     return id_uri


def parseaza_repertoriu(html):
    """Intoarce lista id-urilor de spectacole dintr-o pagina de repertoriu."""
    pagina = pregateste_pagina(html)
    id_uri = []
    for link in pagina.select("a.card"):
        id_site = id_din_link(link.get("href"))
        if id_site is not None and id_site not in id_uri:
            id_uri.append(id_site)
    return id_uri


# VECHI (site-ul vechi, pana in decembrie 2026): datele erau in div.topInfoRight, ca paragrafe de text.
# def parseaza_spectacol(html, adresa):
#     """Extrage informatiile unui spectacol intr-un dictionar.
#
#     Cheile dictionarului au aceleasi nume ca si coloanele din tabela shows,
#     ca sa le putem salva direct. Informatiile care lipsesc raman None.
#     """
#     pagina = pregateste_pagina(html)
#     zona_info = pagina.select_one("div.topInfoRight")
#     if zona_info is None:
#         # Nu e o pagina de spectacol (sau site-ul si-a schimbat structura).
#         return None
#
#     titlu = curata(zona_info.h1.get_text()) if zona_info.h1 else None
#     if not titlu:
#         return None
#
#     autor, echipa, distributie, varsta = _parseaza_paragrafe(zona_info.find_all("p", recursive=False))
#
#     durata_text = _text_sau_none(zona_info.select_one("div.playInfo div.time"))
#
#     element_descriere = pagina.select_one("div.description")
#     descriere = text_cu_paragrafe(element_descriere) if element_descriere else None
#
#     return {
#         "title": titlu,
#         "author": autor,
#         "director": _regizor(echipa),
#         "description": descriere,
#         # Site-ul nu publica genul si limba spectacolelor, deci raman necompletate.
#         "genre": None,
#         "language": None,
#         "duration_minutes": durata_in_minute(durata_text),
#         "duration_text": durata_text,
#         # Varsta apare fie sub echipa, fie in descriere.
#         "age_recommendation": varsta or recomandare_varsta(descriere),
#         "cast_json": distributie or None,
#         "team_json": echipa or None,
#         "source_url": adresa,
#         "poster_url": _adresa_afis(pagina),
#     }


def parseaza_spectacol(html, adresa):
    """Extrage informatiile unui spectacol intr-un dictionar.

    Cheile dictionarului au aceleasi nume ca si coloanele din tabela shows,
    ca sa le putem salva direct. Informatiile care lipsesc raman None.
    """
    pagina = pregateste_pagina(html)
    titlu = _text_sau_none(pagina.select_one("h1#show-title"))
    if not titlu:
        # Nu e o pagina de spectacol (sau site-ul si-a schimbat structura).
        return None

    echipa = _echipa(pagina)
    fapte = _fapte(pagina)

    descriere = None
    zona_descriere = pagina.select_one("div.about__text")
    if zona_descriere:
        # Fiecare paragraf <p> devine un paragraf separat (despartite de un rand gol).
        paragrafe = [curata(p.get_text()) for p in zona_descriere.find_all("p")]
        descriere = "\n\n".join(p for p in paragrafe if p) or None

    # Varsta apare in lista de informatii („Recomandare varsta: Peste 15 ani”)
    # sau, la unele spectacole, doar in descriere.
    varsta_text = fapte.get("recomandare vârstă")
    varsta = recomandare_varsta(varsta_text) or varsta_text or recomandare_varsta(descriere)

    return {
        "title": titlu,
        "author": _autor(pagina),
        "director": _regizor(echipa) or _text_sau_none(pagina.select_one("p.show-hero__credit strong")),
        "description": descriere,
        # Site-ul nu publica genul si limba spectacolelor, deci raman necompletate.
        "genre": None,
        "language": None,
        "duration_minutes": durata_in_minute(fapte.get("durata")),
        "duration_text": fapte.get("durata"),
        "age_recommendation": varsta,
        "cast_json": _distributie(pagina) or None,
        "team_json": echipa or None,
        "source_url": adresa,
        "poster_url": _adresa_afis(pagina),
    }


def _autor(pagina):
    """Autorul, de sub titlu: „de Ken Ludwig” -> „Ken Ludwig”.

    Alte forme („dramatizare de ...”, „text si libret: ...”) le pastram exact cum sunt publicate.
    """
    text = _text_sau_none(pagina.select_one("p.show-hero__by"))
    if text is None:
        return None
    return re.sub(r"^de\s+", "", text)


def _fapte(pagina):
    """Lista de informatii de sub titlu, ca dictionar: {"durata": "1 h 40 min", ...}.

    In pagina: <dl class="facts"><div><dt>Durata</dt><dd>1 h 40 min</dd></div>...</dl>
    """
    fapte = {}
    for rand in pagina.select("dl.facts > div"):
        eticheta, valoare = rand.find("dt"), rand.find("dd")
        if eticheta and valoare:
            fapte[curata(eticheta.get_text()).lower()] = curata(valoare.get_text())
    return fapte


def _distributie(pagina):
    """Distributia, ca lista pentru cast_json.

    Fiecare actor este un <li> cu numele in <strong> si personajul in <span>-ul de dupa:
        <span><strong>George Liviu Frincu</strong><span>Max</span></span>
    Doi actori care joaca acelasi rol au fiecare randul lui, cu personajul
    „Elena · in alternanta”. Pastram textul exact cum il publica teatrul.
    """
    distributie = []
    for rand in pagina.select("ul.cast > li"):
        nume = rand.find("strong")
        if nume is None:
            continue
        actor = {"name": curata(nume.get_text())}
        personaj = nume.find_next_sibling("span")
        # Daca site-ul publica doar numele actorului, cheia "character" lipseste.
        if personaj is not None and curata(personaj.get_text()):
            actor["character"] = curata(personaj.get_text())
        distributie.append(actor)
    return distributie


def _echipa(pagina):
    """Echipa de creatie, ca lista pentru team_json.

    In pagina: <dl class="team"><div><dt>Regia</dt><dd>Dan Tudor</dd></div>...</dl>
    """
    echipa = []
    for rand in pagina.select("dl.team > div"):
        rol, nume = rand.find("dt"), rand.find("dd")
        if rol and nume:
            echipa.append({"role": curata(rol.get_text()), "name": curata(nume.get_text())})
    return echipa


# VECHI (site-ul vechi, pana in decembrie 2026): autorul, echipa si distributia erau amestecate in paragrafe.
# def _parseaza_paragrafe(paragrafe):
#     """Parcurge paragrafele de sub titlu, rand cu rand.
#
#     - un rand ca „Recomandat copiilor peste 5 ani” este recomandarea de varsta;
#     - primul paragraf, daca nu are forma „rol: nume”, este autorul;
#     - randurile „rol: nume” formeaza echipa artistica;
#     - dupa eticheta „cu:” sau „distributia:”, toate randurile sunt distributie;
#     - un rand fara eticheta, aflat dupa echipa, este tot distributie
#     """
#     autor = None
#     echipa = []
#     distributie = []
#     varsta = None
#     suntem_in_distributie = False
#
#     for pozitie, paragraf in enumerate(paragrafe):
#         for rand in paragraf.get_text().split("\n"):
#             rand = curata(rand)
#             if not rand:
#                 continue
#
#             if "recomandat" in rand.lower():
#                 varsta = recomandare_varsta(rand) or rand
#                 continue
#
#             eticheta, valoare = imparte_eticheta(rand)
#
#             if eticheta is not None and eticheta.lower() in ETICHETE_DISTRIBUTIE:
#                 suntem_in_distributie = True
#                 if valoare:
#                     distributie.extend(parseaza_rand_distributie(valoare))
#             elif suntem_in_distributie:
#                 distributie.extend(parseaza_rand_distributie(rand))
#             elif eticheta is not None:
#                 echipa.append({"role": eticheta, "name": valoare})
#             elif pozitie == 0:
#                 # "de Ken Ludwig" -> "Ken Ludwig"; alte forme ("dupa ...",
#                 # "dramatizare de ...") le pastram exact cum sunt publicate.
#                 autor = re.sub(r"^de\s+", "", rand)
#             else:
#                 distributie.extend(parseaza_rand_distributie(rand))
#
#     return autor, echipa, distributie, varsta


# VECHI (site-ul vechi, pana in decembrie 2026): randurile aveau forma „rol: nume”.
# def imparte_eticheta(rand):
#     """Imparte un rand de forma „eticheta: valoare”.
#
#     Exemplu: "regia: Dan Tudor" -> ("regia", "Dan Tudor")
#     Daca randul nu are aceasta forma, intoarce (None, rand).
#     """
#     if ":" not in rand:
#         return None, rand
#     eticheta, valoare = rand.split(":", 1)
#     eticheta = eticheta.strip()
#     # O eticheta e scurta. Daca textul dinaintea
#     # celor doua puncte e lung, probabil e o propozitie, nu o eticheta.
#     if not eticheta or len(eticheta) > 40:
#         return None, rand
#     return eticheta, valoare.strip()


# VECHI (site-ul vechi, pana in decembrie 2026): distributia era scrisa in patru forme diferite.
# def parseaza_rand_distributie(rand):
#     """Transforma un rand de distributie in lista de dictionare pentru cast_json.
#
#     Forme intalnite pe site:
#       "George Liviu Frincu (Max), Ada Simionica (Marti, Uta), Mihaela Rus"
#           - actori despartiti prin virgula, cu personajul intre paranteze
#       "Elena: Denisse Moise / Irina Sibef"
#           - personajul inainte de „:”; doi actori care joaca alternativ rolul
#       "Nelu Neagoe / Costel Dobrescu (Povestitor)"
#           - la fel, actori alternativi, despartiti prin „/”
#       "Baletul Majestic: Razvan Hanganu, Svetlana Pavel"
#           - un grup, cu membrii despartiti prin virgula
#     """
#     personaj_comun, lista = imparte_eticheta(rand)
#
#     rezultat = []
#     # Impartim dupa virgula, dar NU dupa virgulele din paranteze:
#     # „Ada Simionica (Marti, Uta, Drumeata)” trebuie sa ramana o singura bucata.
#     for bucata in re.split(r",\s*(?![^()]*\))", lista):
#         bucata = curata(bucata).rstrip(";.")
#         if not bucata:
#             continue
#
#         personaj = personaj_comun
#         potrivire = re.match(r"^([^()]*?)\s*\(([^()]*)\)$", bucata)
#         if potrivire:
#             bucata = potrivire.group(1)
#             paranteza = potrivire.group(2)
#             # "Orchestra Majestic: Cristian Florea (clape)" -> "Orchestra Majestic (clape)"
#             personaj = f"{personaj_comun} ({paranteza})" if personaj_comun else paranteza
#
#         for nume in bucata.split("/"):
#             nume = curata(nume)
#             if not nume:
#                 continue
#             if personaj:
#                 rezultat.append({"name": nume, "character": personaj})
#             else:
#                 # Doar numele actorului; cheia "character" lipseste.
#                 rezultat.append({"name": nume})
#     return rezultat


def _regizor(echipa):
    """Numele regizorului, cautat in echipa artistica („Regia”, „Regie”...)."""
    for membru in echipa:
        if membru["role"].lower().startswith("regi"):
            return membru["name"]
    return None


def durata_in_minute(durata_text):
    """Transforma durata publicata in numar de minute.

    Exemple: "1 h 40 min" -> 100, "75 min" -> 75, "2 h" -> 120, "1h20m" -> 80
    Daca nu gasim nici ore, nici minute, intoarcem None.
    """
    if not durata_text:
        return None
    ore = re.search(r"(\d+)\s*h", durata_text)
    # „m” acopera si „min”, „min.” sau „m” simplu.
    minute = re.search(r"(\d+)\s*m", durata_text)
    if not ore and not minute:
        return None
    total = 0
    if ore:
        total += int(ore.group(1)) * 60
    if minute:
        total += int(minute.group(1))
    return total


# VECHI (site-ul vechi, pana in decembrie 2026): accepta doar textul fara diacritice („intre 2 si 5 ani”).
# def recomandare_varsta(text):
#     """Cauta intr-un text recomandarea de varsta.
#
#     Site-ul nu are un camp separat pentru varsta; o scrie in text, de exemplu:
#       „Spectacol recomandat persoanelor cu varsta peste 14 ani.” -> "14+"
#       „nu este recomandat persoanelor sub 14 ani”                -> "14+"
#       „Recomandat copiilor cu varsta intre 2 si 5 ani”           -> "2-5 ani"
#     """
#     if not text:
#         return None
#     potrivire = re.search(r"intre\s+(\d+)\s+si\s+(\d+)\s+ani", text, re.IGNORECASE)
#     if potrivire:
#         return f"{potrivire.group(1)}-{potrivire.group(2)} ani"
#     potrivire = re.search(r"(?:peste|sub)\s+(\d+)\s+(?:de\s+)?ani", text, re.IGNORECASE)
#     if potrivire:
#         return potrivire.group(1) + "+"
#     potrivire = re.search(r"\b(\d{1,2})\s*\+", text)
#     if potrivire:
#         return potrivire.group(1) + "+"
#     return None


# Site-ul nou: accepta si textul cu diacritice („intre 2 si 5 ani”).
def recomandare_varsta(text):
    """Cauta intr-un text recomandarea de varsta.

    Exemple:
      „Peste 15 ani”                                     -> "15+"
      „nu este recomandat persoanelor sub 14 ani”        -> "14+"
      „Recomandat copiilor cu varsta intre 2 si 5 ani”   -> "2-5 ani"
    """
    if not text:
        return None
    potrivire = re.search(r"[iî]ntre\s+(\d+)\s+[sșş]i\s+(\d+)\s+ani", text, re.IGNORECASE)
    if potrivire:
        return f"{potrivire.group(1)}-{potrivire.group(2)} ani"
    potrivire = re.search(r"(?:peste|sub)\s+(\d+)\s+(?:de\s+)?ani", text, re.IGNORECASE)
    if potrivire:
        return potrivire.group(1) + "+"
    potrivire = re.search(r"\b(\d{1,2})\s*\+", text)
    if potrivire:
        return potrivire.group(1) + "+"
    return None


# VECHI (site-ul vechi, pana in decembrie 2026): afisul era micsorat de server prin parametrul w=220.
# def _adresa_afis(pagina):
#     """Adresa afisului la dimensiunea originala.
#
#     In pagina, imaginea este micsorata de server prin parametrul w=220:
#         /nou/index.php?page=image&v=2&file=Afis.jpeg&w=220&r=yes
#     Pastram doar parametrul file, ca sa primim imaginea intreaga.
#     """
#     imagine = pagina.select_one("div.topInfoFoto img")
#     if imagine is None or not imagine.get("src"):
#         return None
#     parametri = parse_qs(urlparse(imagine["src"]).query)
#     if "file" not in parametri:
#         return None
#     return f"{config.BAZA_URL}?page=image&v=2&file={parametri['file'][0]}"


def _adresa_afis(pagina):
    """Adresa afisului, la cea mai mare marime oferita de pagina.

    Afisul are mai multe marimi, enumerate in atributul srcset:
        srcset=".../320.webp 320w, .../800.webp 800w"
    Alegem adresa cu latimea cea mai mare. Daca srcset lipseste, folosim src.
    """
    imagine = pagina.select_one("figure.show-hero__poster img")
    if imagine is None:
        return None
    variante = []
    for bucata in (imagine.get("srcset") or "").split(","):
        potrivire = re.match(r"\s*(\S+)\s+(\d+)w", bucata)
        if potrivire:
            variante.append((int(potrivire.group(2)), potrivire.group(1)))
    if variante:
        return max(variante)[1]
    return imagine.get("src") or None


def _text_sau_none(element):
    if element is None:
        return None
    return curata(element.get_text()) or None
