"""
Salvarea datelor in baza de date, fara duplicate.

Pentru fiecare inregistrare gasita pe site:
  1. cautam daca exista deja in baza de date;
  2. daca nu exista, INSERT (o inregistrare noua);
  3. daca exista si s-a schimbat ceva, UPDATE doar cu valorile noi;
  4. daca exista si nu s-a schimbat nimic, nu modificam datele.
In toate cazurile notam in last_seen_at ca am vazut-o la aceasta rulare.

"""

import json

from crawler.parsare_spectacol import adresa_spectacol, adresa_spectacol_veche

# Coloanele din tabela shows pe care le completeaza crawlerul.
CAMPURI_SPECTACOL = [
    "title", "author", "director", "description", "genre", "language", "section",
    "duration_minutes", "duration_text", "age_recommendation",
    "cast_json", "team_json",
    "poster_storage", "poster_path", "poster_mime_type", "poster_source_url", "poster_hash",
    "source_url",
]

# Coloanele din performances care pot sa se schimbe pentru aceeasi reprezentatie.
# VECHI (site-ul vechi, pana in decembrie 2026): sala nu se actualiza
# CAMPURI_REPREZENTATIE = ["performance_type", "status", "notes", "source_url"]
# „venue” face parte si din cheia de cautare, dar MySQL compara textul fara sa tina cont
# de literele mari/mici. Asa ca „sala Teatrului...” (site-ul vechi) gaseste aceeasi
# reprezentatie ca „Sala Teatrului...” (site-ul nou), iar UPDATE scrie forma noua.
CAMPURI_REPREZENTATIE = ["venue", "performance_type", "status", "notes", "source_url"]

CAMPURI_JSON = {"cast_json", "team_json"}


def ora_bazei_de_date(conexiune):
    """Ora curenta, citita din MySQL (o folosim pentru last_seen_at)."""
    with conexiune.cursor() as cursor:
        cursor.execute("SELECT NOW() AS acum")
        return cursor.fetchone()["acum"]


# VECHI (site-ul vechi, pana in decembrie 2026): cautarea se facea doar dupa adresa, care s-a schimbat.
# def gaseste_spectacol(conexiune, adresa):
#     with conexiune.cursor() as cursor:
#         cursor.execute("SELECT * FROM shows WHERE source_url = %s", (adresa,))
#         return cursor.fetchone()


def gaseste_spectacol(conexiune, id_site):
    """Cauta in baza de date spectacolul cu id-ul dat de pe site.

    Cautam dupa adresa noua (https://www.teatruploiesti.ro/spectacole/841) si dupa
    adresa de pe site-ul vechi (http://www.teatruploiesti.ro/nou/index.php?page=spectacol&id=841).
    Spectacolele salvate inainte de decembrie 2026 au adresa veche; cand le gasim asa,
    salveaza_spectacol vede ca source_url s-a schimbat si o inlocuieste cu cea noua.
    Astfel nu apar duplicate si nu e nevoie de o migrare separata a bazei de date.
    """
    with conexiune.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM shows WHERE source_url IN (%s, %s)",
            (adresa_spectacol(id_site), adresa_spectacol_veche(id_site)),
        )
        return cursor.fetchone()


def salveaza_spectacol(conexiune, spectacol, spectacol_vechi):
    """Insereaza sau actualizeaza un spectacol.

    Return (id-ul din baza de date, ce s-a intamplat: "nou" / "modificat" / "neschimbat").
    """
    valori = {camp: _pentru_baza_de_date(camp, spectacol.get(camp)) for camp in CAMPURI_SPECTACOL}

    with conexiune.cursor() as cursor:
        if spectacol_vechi is None:
            coloane = ", ".join(CAMPURI_SPECTACOL)
            semne = ", ".join(["%s"] * len(CAMPURI_SPECTACOL))
            cursor.execute(
                f"INSERT INTO shows ({coloane}, last_seen_at) VALUES ({semne}, NOW())",
                [valori[camp] for camp in CAMPURI_SPECTACOL],
            )
            conexiune.commit()
            return cursor.lastrowid, "nou"

        id_spectacol = spectacol_vechi["id"]
        schimbate = [camp for camp in CAMPURI_SPECTACOL
                     if not _sunt_egale(camp, spectacol_vechi[camp], spectacol.get(camp))]
        if schimbate:
            atribuiri = ", ".join(f"{camp} = %s" for camp in schimbate)
            cursor.execute(
                f"UPDATE shows SET {atribuiri} WHERE id = %s",
                [valori[camp] for camp in schimbate] + [id_spectacol],
            )

        _marcheaza_vazut(cursor, "shows", id_spectacol)
        conexiune.commit()
        return id_spectacol, ("modificat" if schimbate else "neschimbat")


def salveaza_reprezentatie(conexiune, reprezentatie):
    """Insereaza sau actualizeaza o reprezentatie. Returns "nou" / "modificat" / "neschimbat"."""
    with conexiune.cursor() as cursor:
        cursor.execute(
            "SELECT * FROM performances WHERE show_id = %s AND start_at = %s AND venue <=> %s",
            (reprezentatie["show_id"], reprezentatie["start_at"], reprezentatie["venue"]),
        )
        veche = cursor.fetchone()

        if veche is None:
            cursor.execute(
                """INSERT INTO performances
                       (show_id, start_at, venue, performance_type, status, notes,
                        source_url, last_seen_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())""",
                (reprezentatie["show_id"], reprezentatie["start_at"], reprezentatie["venue"],
                 reprezentatie.get("performance_type"), reprezentatie.get("status"),
                 reprezentatie.get("notes"), reprezentatie.get("source_url")),
            )
            conexiune.commit()
            return "nou"

        schimbate = [camp for camp in CAMPURI_REPREZENTATIE
                     if veche[camp] != reprezentatie.get(camp)]
        if schimbate:
            atribuiri = ", ".join(f"{camp} = %s" for camp in schimbate)
            cursor.execute(
                f"UPDATE performances SET {atribuiri} WHERE id = %s",
                [reprezentatie.get(camp) for camp in schimbate] + [veche["id"]],
            )

        _marcheaza_vazut(cursor, "performances", veche["id"])
        conexiune.commit()
        return "modificat" if schimbate else "neschimbat"


def sterge_reprezentatii_disparute(conexiune, inceputul_rularii, acum):
    """Sterge reprezentatiile viitoare care nu mai apar in programul de pe site.

    Daca o reprezentatie a fost anulata sau mutata la alta ora, ea dispare din
    program. Reprezentatiile trecute raman, ca istoric.
    """
    with conexiune.cursor() as cursor:
        cursor.execute(
            "DELETE FROM performances WHERE start_at >= %s AND last_seen_at < %s",
            (acum, inceputul_rularii),
        )
        conexiune.commit()
        return cursor.rowcount


def _marcheaza_vazut(cursor, tabela, id_inregistrare):
    """Actualizeaza last_seen_at fara sa atinga updated_at.

    updated_at se schimba automat la orice UPDATE (ON UPDATE CURRENT_TIMESTAMP).
    Vrem insa ca updated_at sa arate cand s-au schimbat datele, nu cand am trecut
    ultima oara pe pagina. Scriind explicit „updated_at = updated_at”, MySQL
    pastreaza valoarea veche.
    """
    cursor.execute(
        f"UPDATE {tabela} SET last_seen_at = NOW(), updated_at = updated_at WHERE id = %s",
        (id_inregistrare,),
    )


def _pentru_baza_de_date(camp, valoare):
    """Listele (distributia, echipa) se salveaza ca text JSON."""
    if camp in CAMPURI_JSON and valoare is not None:
        return json.dumps(valoare, ensure_ascii=False)
    return valoare


def _sunt_egale(camp, valoare_veche, valoare_noua):
    """Compara valoarea din baza de date cu cea noua de pe site."""
    if camp in CAMPURI_JSON:
        # MySQL intoarce campurile JSON ca text; le transformam inapoi in liste.
        if valoare_veche is not None:
            valoare_veche = json.loads(valoare_veche)
    return valoare_veche == valoare_noua
