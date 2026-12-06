"""
Aplicația web (frontend) care afișează datele din baza de date locală.

Pornire, din folderul proiectului:
    python -m web.app
apoi deschidem http://127.0.0.1:5000 în browser.

Rutele:
    /             reprezentațiile următoare
    /shows        lista spectacolelor, cu căutare după titlu și filtru pe secție
    /shows/<id>   pagina unui spectacol
    /schedule     programul complet, în ordine cronologică

Important: site-ul afișează DOAR ce există în baza de date. Nu face nicio cerere
către site-ul teatrului; datele ajung în bază numai prin crawler.
"""

import json
from datetime import datetime

from flask import Flask, abort, render_template, request

import config
from baza_de_date import conectare

app = Flask(__name__)

ZILE = ["luni", "marți", "miercuri", "joi", "vineri", "sâmbătă", "duminică"]
LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie",
        "august", "septembrie", "octombrie", "noiembrie", "decembrie"]


# Funcții ajutătoare 

def interogare(sql, parametri=()):
    """Rulează o interogare SELECT și întoarce toate rândurile (ca dicționare)."""
    conexiune = conectare()
    try:
        with conexiune.cursor() as cursor:
            cursor.execute(sql, parametri)
            return cursor.fetchall()
    finally:
        conexiune.close()


@app.template_filter("data_ro")
def data_ro(moment):
    """Filtru Jinja: datetime => „duminică, 8 noiembrie 2026”."""
    return f"{ZILE[moment.weekday()]}, {moment.day} {LUNI[moment.month - 1]} {moment.year}"


@app.template_filter("ora")
def ora(moment):
    return moment.strftime("%H:%M")


@app.context_processor
def variabile_comune():
    return {"sectii": list(config.SECTII.values()) + ["Evenimente"]}


# Rute 

@app.route("/")
def acasa():
    """Pagina principală:"""
    reprezentatii = interogare(
        """SELECT p.start_at, p.venue, p.status, s.id AS show_id, s.title, s.poster_path
           FROM performances p JOIN shows s ON s.id = p.show_id
           WHERE p.start_at >= %s
           ORDER BY p.start_at
           LIMIT 12""",
        (datetime.now(),),
    )
    return render_template("acasa.html", reprezentatii=reprezentatii)


@app.route("/shows")
def spectacole():
    """Lista spectacolelor."""
    cautare = request.args.get("q", "").strip()
    sectie = request.args.get("sectie", "").strip()

    # Construim clauza WHERE din bucăți, în funcție de filtrele primite.
    # Valorile trec prin %s (parametri), nu lipite în text: așa evităm SQL injection.
    conditii = []
    parametri = [datetime.now()]
    if cautare:
        conditii.append("s.title LIKE %s")
        parametri.append(f"%{cautare}%")
    if sectie:
        conditii.append("s.section = %s")
        parametri.append(sectie)
    where = ("WHERE " + " AND ".join(conditii)) if conditii else ""

    lista = interogare(
        f"""SELECT s.id, s.title, s.author, s.director, s.section, s.poster_path,
                   (SELECT MIN(p.start_at) FROM performances p
                    WHERE p.show_id = s.id AND p.start_at >= %s) AS urmatoarea
            FROM shows s
            {where}
            ORDER BY s.title""",
        parametri,
    )
    return render_template("spectacole.html", spectacole=lista, cautare=cautare, sectie=sectie)


@app.route("/shows/<int:id_spectacol>")
def spectacol(id_spectacol):
    """Pagina unui spectacol, cu distribuția, echipa și reprezentațiile viitoare."""
    rezultat = interogare("SELECT * FROM shows WHERE id = %s", (id_spectacol,))
    if not rezultat:
        abort(404)
    date_spectacol = rezultat[0]

    # Câmpurile JSON vin din MySQL ca text; le transformăm în liste Python.
    distributie = json.loads(date_spectacol["cast_json"]) if date_spectacol["cast_json"] else []
    echipa = json.loads(date_spectacol["team_json"]) if date_spectacol["team_json"] else []

    reprezentatii = interogare(
        """SELECT start_at, venue, status FROM performances
           WHERE show_id = %s AND start_at >= %s
           ORDER BY start_at""",
        (id_spectacol, datetime.now()),
    )
    return render_template("spectacol.html", s=date_spectacol, distributie=distributie,
                           echipa=echipa, reprezentatii=reprezentatii)


@app.route("/schedule")
def program():
    """Programul: toate reprezentațiile viitoare, grupate pe zile."""
    reprezentatii = interogare(
        """SELECT p.start_at, p.venue, p.status, p.performance_type,
                  s.id AS show_id, s.title
           FROM performances p JOIN shows s ON s.id = p.show_id
           WHERE p.start_at >= %s
           ORDER BY p.start_at""",
        (datetime.now(),),
    )

    # Grupăm pe zile: [(data, [reprezentații din ziua aceea]), ...]
    zile = []
    for reprezentatie in reprezentatii:
        ziua = reprezentatie["start_at"].date()
        if not zile or zile[-1][0] != ziua:
            zile.append((ziua, []))
        zile[-1][1].append(reprezentatie)

    return render_template("program.html", zile=zile)


@app.errorhandler(404)
def pagina_negasita(eroare):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
