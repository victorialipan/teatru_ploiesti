"""
Descărcarea paginilor de pe site, cu trei reguli:

1. citim robots.txt și nu vizităm adresele interzise;
2. păstrăm o pauză între două cereri;
3. la erori temporare (429, 5xx, probleme de rețea) mai încercăm de câteva ori,
   cu pauze din ce în ce mai mari, apoi renunțăm la pagina respectivă.
"""

import time
import urllib.robotparser

import httpx

import config


class Descarcator:
    """Un obiect care descarcă pagini respectând regulile de mai sus."""

    def __init__(self):
        # Un singur client HTTP pentru toate cererile: refolosește conexiunea
        # și trimite mereu același User-Agent.
        self.client = httpx.Client(
            headers={"User-Agent": config.USER_AGENT},
            timeout=config.TIMP_MAXIM_ASTEPTARE,
            follow_redirects=True,
        )
        self.momentul_ultimei_cereri = 0.0
        self.reguli_robots = self._citeste_robots_txt()

    def _citeste_robots_txt(self):
        """Descarcă robots.txt și pregătește un obiect care verifică adresele."""
        reguli = urllib.robotparser.RobotFileParser()
        adresa = config.SITE + "/robots.txt"
        try:
            raspuns = self.client.get(adresa)
        except httpx.HTTPError:
            raspuns = None

        if raspuns is not None and raspuns.status_code == 200:
            reguli.parse(raspuns.text.splitlines())
            print("robots.txt găsit; respectăm regulile din el.")
        elif raspuns is not None and raspuns.status_code in (401, 403):
            # Acces refuzat la robots.txt: considerăm că tot site-ul e interzis.
            reguli.disallow_all = True
            print("robots.txt interzice accesul; nu vom descărca nimic.")
        else:
            # Fișierul nu există (404) sau nu poate fi citit:
            # nu avem reguli publicate, deci adresele sunt permise.
            reguli.allow_all = True
            print("Site-ul nu publică robots.txt; folosim doar pauzele dintre cereri.")
        return reguli

    def _asteapta_randul(self):
        """Stă cât e nevoie ca între două cereri să treacă PAUZA_INTRE_CERERI."""
        trecut = time.monotonic() - self.momentul_ultimei_cereri
        if trecut < config.PAUZA_INTRE_CERERI:
            time.sleep(config.PAUZA_INTRE_CERERI - trecut)
        self.momentul_ultimei_cereri = time.monotonic()

    def descarca(self, adresa):
        """Descarcă o adresă și întoarce răspunsul HTTP, sau None dacă nu reușim."""
        if not self.reguli_robots.can_fetch(config.USER_AGENT, adresa):
            print(f"  [sărit] robots.txt nu permite: {adresa}")
            return None

        for incercare in range(1, config.NUMAR_INCERCARI + 1):
            self._asteapta_randul()
            try:
                raspuns = self.client.get(adresa)
            except httpx.HTTPError as eroare:
                # Eroare de rețea (timeout, conexiune întreruptă etc.)
                print(f"  [eroare rețea] {adresa}: {eroare} (încercarea {incercare})")
                time.sleep(5 * incercare)
                continue

            if raspuns.status_code == 200:
                return raspuns

            if raspuns.status_code == 429:
                # „Too Many Requests”: serverul ne cere să încetinim un pic.
                # Dacă trimite Retry-After, așteptăm.
                pauza = _secunde_din_retry_after(raspuns) or 30
                print(f"  [429] prea multe cereri; așteptăm {pauza} secunde")
                time.sleep(pauza)
                continue

            if raspuns.status_code >= 500:
                # Eroare pe server: poate fi temporară, mai încercăm.
                print(f"  [{raspuns.status_code}] {adresa} (încercarea {incercare})")
                time.sleep(5 * incercare)
                continue

            # Alte coduri (de ex. 404 - pagina nu există): nu are rost să reîncercăm.
            print(f"  [{raspuns.status_code}] {adresa}")
            return None

        print(f"  [renunțăm] {adresa} după {config.NUMAR_INCERCARI} încercări")
        return None

    def descarca_html(self, adresa):
        """Ca descarca(), dar întoarce direct textul HTML (sau None)."""
        raspuns = self.descarca(adresa)
        return raspuns.text if raspuns is not None else None

    def inchide(self):
        self.client.close()


def _secunde_din_retry_after(raspuns):
    """Citește antetul Retry-After, dacă e un număr de secunde."""
    valoare = raspuns.headers.get("Retry-After", "")
    return int(valoare) if valoare.isdigit() else None
