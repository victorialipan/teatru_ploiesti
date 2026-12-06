"""
folosite de ambele parsere, pentru pregatirea HTML-ului si curatarea textului.
"""

import re

from bs4 import BeautifulSoup, Comment


def pregateste_pagina(html):
    """Transforma HTML-ul intr-un obiect BeautifulSoup gata de parsat.

    Pe langa parsarea propriu-zisa, face doua lucruri importante:

    1. Sterge comentariile HTML (<!-- ... -->). Site-ul vechi al teatrului pastra
       in comentarii date vechi (distributii, scenografi, butoane de rezervare).
       Site-ul nou nu mai face asta, dar stergerea nu strica si ne protejeaza
       daca apar din nou astfel de comentarii.
    2. Inlocuieste <br> cu un caracter de linie noua, ca sa putem imparti
       textul pe randuri exact cum apare in pagina.
    """
    pagina = BeautifulSoup(html, "html.parser")

    for comentariu in pagina.find_all(string=lambda text: isinstance(text, Comment)):
        comentariu.extract()

    for eticheta in pagina.find_all(["script", "style"]):
        eticheta.decompose()

    for br in pagina.find_all("br"):
        br.replace_with("\n")

    return pagina


def curata(text):
    """Elimina spatiile in plus dintr-un rand de text.

    Exemplu: "  Dana   Vulc\xa0 " -> "Dana Vulc"
    (\xa0 este spatiul „non-breaking”, &nbsp; in HTML)
    """
    if text is None:
        return None
    return re.sub(r"\s+", " ", text).strip()


# VECHI (site-ul vechi, pana in decembrie 2026): descrierea era un singur bloc de text, cu <br>.
# def text_cu_paragrafe(element):
#     """Textul unui element, pastrand randurile noi, dar fara randuri goale in plus.
#     """
#     randuri = [curata(rand) for rand in element.get_text().split("\n")]
#     text = "\n".join(randuri)
#     # Cel mult un rand gol intre doua paragrafe.
#     text = re.sub(r"\n{3,}", "\n\n", text)
#     return text.strip() or None
