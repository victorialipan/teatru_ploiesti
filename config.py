"""
Setarile proiectului.
Fiecare valoare poate fi suprascrisa.
(de exemplu: DB_PAROLA=altaparola python -m crawler).
"""

import os

# Baza de date (MySQL)
DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_UTILIZATOR = os.environ.get("DB_UTILIZATOR", "teatru")
DB_PAROLA = os.environ.get("DB_PAROLA", "teatru")
DB_NUME = os.environ.get("DB_NUME", "theater_crawler")

# Site-ul sursa
# VECHI (site-ul vechi, pana in decembrie 2026): toate paginile treceau prin
# scriptul PHP index.php?page=...; adresele astea redirectioneaza acum spre site-ul nou.
# SITE = "http://www.teatruploiesti.ro"
# BAZA_URL = SITE + "/nou/index.php"

# Site-ul nou (din decembrie 2026): fiecare tip de pagina are adresa lui,
# de exemplu /drama, /program, /spectacole/841.
SITE = "https://www.teatruploiesti.ro"

# Sectiile teatrului, asa cum apar in adresele paginilor de repertoriu,
# si numele afisat pentru fiecare.
# VECHI (site-ul vechi, pana in decembrie 2026): adresele erau
# index.php?page=sectie_spectacole&sectie=..., iar Animatia avea codul "papusi".
# SECTII = {
#     "drama": "Drama",
#     "revista": "Revista",
#     "papusi": "Animatie",
# }

# Site-ul nou: /drama, /revista, /animatie
SECTII = {
    "drama": "Drama",
    "revista": "Revista",
    "animatie": "Animatie",
}

# Comportamentul crawlerului
# Pauza (in secunde) dintre doua cereri catre site. Site-ul nou are robots.txt,
# care permite totul, dar pastram un ritm de bun simt.
PAUZA_INTRE_CERERI = float(os.environ.get("PAUZA_INTRE_CERERI", "1.5"))
# Cate incercari facem pentru o pagina inainte sa renuntam la ea.
NUMAR_INCERCARI = 3
# Cate secunde asteptam raspunsul serverului.
TIMP_MAXIM_ASTEPTARE = 20

# Robotul se prezinta cu un nume.
CONTACT = os.environ.get("CONTACT", "")
USER_AGENT = "TeatruPloiestiCrawler/1.0 (proiect universitar Tehnologii Web"
USER_AGENT += f"; contact: {CONTACT})" if CONTACT else ")"

# Afise
# Afisele se salveaza ca fisiere in folderul static al aplicatiei web,
# ca Flask sa le poata servi direct.
FOLDER_PROIECT = os.path.dirname(os.path.abspath(__file__))
FOLDER_AFISE = os.path.join(FOLDER_PROIECT, "web", "static", "afise")
