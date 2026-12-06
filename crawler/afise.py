"""
Descărcarea și salvarea locală a afișelor.

Afișul se salvează ca fișier în web/static/afise/, iar în baza de date păstrăm
calea către fișier, plus:
  - poster_source_url: adresa originală, ca să știm dacă afișul s-a schimbat;
  - poster_hash.

Fișierul primește ca nume chiar hash-ul (ex. 3f2a...9c.jpg). Astfel, aceeași
imagine nu se salvează niciodată de două ori, iar o imagine nouă primește
automat un nume nou.
"""

import hashlib
import os

import config

EXTENSII = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
}

CAMPURI_AFIS = ["poster_storage", "poster_path", "poster_mime_type",
                "poster_source_url", "poster_hash"]

FARA_AFIS = {camp: None for camp in CAMPURI_AFIS}


def pregateste_afis(descarcator, adresa_afis, spectacol_vechi):
    """Reda câmpurile poster_* pentru tabela shows.

    Descărcăm imaginea doar când e nevoie: dacă adresa afișului este aceeași
    ca la rularea anterioară și fișierul există încă, refolosim
    informațiile vechi și nu mai trimitem o cerere către site.
    """
    if not adresa_afis:
        return dict(FARA_AFIS)

    if spectacol_vechi and _afisul_vechi_e_valabil(spectacol_vechi, adresa_afis):
        return {camp: spectacol_vechi[camp] for camp in CAMPURI_AFIS}

    raspuns = descarcator.descarca(adresa_afis)
    if raspuns is None:
        # Descărcarea a eșuat: păstrăm afișul vechi, dacă exista unul.
        if spectacol_vechi and spectacol_vechi["poster_path"]:
            return {camp: spectacol_vechi[camp] for camp in CAMPURI_AFIS}
        return dict(FARA_AFIS)

    tip = raspuns.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if tip not in EXTENSII:
        print(f"  [atenție] afișul nu este o imagine ({tip}): {adresa_afis}")
        return dict(FARA_AFIS)

    continut = raspuns.content
    amprenta = hashlib.sha256(continut).hexdigest()
    nume_fisier = amprenta + EXTENSII[tip]
    cale_completa = os.path.join(config.FOLDER_AFISE, nume_fisier)

    os.makedirs(config.FOLDER_AFISE, exist_ok=True)
    if not os.path.exists(cale_completa):
        with open(cale_completa, "wb") as fisier:
            fisier.write(continut)

    return {
        "poster_storage": "file",
        # Calea e relativă la folderul web/static, ca Flask să o poată servi.
        "poster_path": "afise/" + nume_fisier,
        "poster_mime_type": tip,
        "poster_source_url": adresa_afis,
        "poster_hash": amprenta,
    }


def _afisul_vechi_e_valabil(spectacol_vechi, adresa_afis):
    if spectacol_vechi["poster_source_url"] != adresa_afis:
        return False
    if not spectacol_vechi["poster_path"]:
        return False
    cale = os.path.join(config.FOLDER_PROIECT, "web", "static", spectacol_vechi["poster_path"])
    return os.path.exists(cale)
