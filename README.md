# Crawler pentru Teatrul „Toma Caragiu” Ploiești - VASILE Victoria, FIRICAN Alexia 433B

Proiect Tehnologii Web — **Tema 35**. Aplicația colectează automat repertoriul și
programul de pe [teatruploiesti.ro](http://www.teatruploiesti.ro/), le salvează
într-o bază de date MySQL locală și le afișează în site.

- **Crawler** (Python): `httpx` descarcă paginile, `BeautifulSoup` extrage datele.
- **Baza de date**: MySQL 8, tabelele `shows` și `performances`.
- **Frontend**: Flask + șabloane Jinja + CSS propriu.

---

## Instalare

Este nevoie de **Python 3.10+** și de un server **MySQL 8**.

### 1. Mediul Python

```bash
cd teatru-ploiesti_nou
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Baza de date

**Varianta A — cu Docker (cea mai simplă):**

```bash
docker compose up -d
```

Pornește MySQL 8 și creează automat tabelele din `schema.sql`
(utilizator `teatru`, parola `teatru`, baza `theater_crawler`).

**Varianta B — cu un MySQL instalat local** (MySQL Installer, XAMPP etc.):

```bash
mysql -u root -p < schema.sql
mysql -u root -p -e "CREATE USER 'teatru'@'localhost' IDENTIFIED BY 'teatru';
                     GRANT ALL ON theater_crawler.* TO 'teatru'@'localhost';"
```

Dacă folosiți alt utilizator sau altă parolă, modificați `config.py`
sau setați variabilele de mediu `DB_UTILIZATOR`, `DB_PAROLA`, `DB_HOST`, `DB_PORT`.

---

## Rulare

comenzile:

```bash
# 1. Colectarea datelor 
python -m crawler

# 2. Pornirea site-ului
python -m web.app
#    apoi deschidem http://127.0.0.1:5000

# 3. Testele parserelor (nu au nevoie de internet sau de baza de date)
python -m unittest discover tests
```

Crawlerul poate fi rulat de mai multe ori, nu creează duplicate și actualizează
doar ce s-a schimbat. La final afișează un rezumat.


---

## Structura proiectului

```
teatru-ploiesti/
├── config.py                 setări: baza de date, adresa site-ului, pauza dintre cereri
├── baza_de_date.py           conexiunea la MySQL (folosită de crawler și de site)
├── schema.sql                crearea tabelelor
├── docker-compose.yml        serverul MySQL pentru dezvoltare
├── crawler/
│   ├── __main__.py           pașii unei rulări (pornește cu: python -m crawler)
│   ├── descarcare.py         cereri HTTP: robots.txt, pauze, reîncercări
│   ├── text.py               curățarea HTML-ului și a textului
│   ├── parsare_spectacol.py  pagina de repertoriu și pagina unui spectacol
│   ├── parsare_program.py    pagina de program (reprezentațiile)
│   ├── afise.py              descărcarea și salvarea afișelor
│   └── salvare.py            INSERT / UPDATE fără duplicate
├── web/
│   ├── app.py                rutele site-ului (Flask)
│   ├── templates/            paginile HTML (Jinja)
│   └── static/               CSS și afișele descărcate (static/afise/)
├── tests/
│   ├── test_parsare.py       teste pentru parsere
│   └── pagini_salvate/       pagini reale de pe site, folosite de teste
└── docs/
    ├── documentatie.docx       documentația proiectului (Word, de predat)
    ├── documentatie.pdf        aceeași documentație, în PDF
    ├── prezentare.ppt          powerpoint documentație
    ├── imagini/                capturi de ecran din aplicație
```
