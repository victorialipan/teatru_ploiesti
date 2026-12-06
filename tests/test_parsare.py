"""
Teste pentru parsere, pe pagini reale salvate in tests/pagini_salvate/.

Paginile sunt de pe site-ul nou al teatrului, salvate pe 3 decembrie 2026.
Paginile site-ului vechi sunt pastrate in tests/pagini_salvate/site_vechi/, iar testele
pentru ele sunt comentate mai jos, cu marcajul VECHI.

Testele nu au nevoie de internet sau de baza de date. Se ruleaza cu:
    python -m unittest discover tests
"""

import os
import unittest
# VECHI (site-ul vechi, pana in decembrie 2026): date era folosit la deducerea anului.
# from datetime import date, datetime
from datetime import datetime

# VECHI (site-ul vechi, pana in decembrie 2026): functiile vechi nu mai sunt folosite.
# from crawler.parsare_program import data_si_ora, deduce_anul, parseaza_program, sala_si_stare
# from crawler.parsare_spectacol import (durata_in_minute, parseaza_rand_distributie,
#                                        parseaza_repertoriu, parseaza_spectacol,
#                                        recomandare_varsta)
from crawler.parsare_program import parseaza_program
from crawler.parsare_spectacol import (durata_in_minute, id_din_link, parseaza_repertoriu,
                                       parseaza_spectacol, recomandare_varsta)


FOLDER = os.path.join(os.path.dirname(__file__), "pagini_salvate")


def citeste(nume_fisier):
    with open(os.path.join(FOLDER, nume_fisier), encoding="utf-8") as fisier:
        return fisier.read()


# VECHI (site-ul vechi, pana in decembrie 2026): teste pe paginile vechi, din tests/pagini_salvate/site_vechi/.
# class TestPaginaSpectacol(unittest.TestCase):
#
#     def test_spectacol_cu_distributie_cu(self):
#         s = parseaza_spectacol(citeste("spectacol_841.html"), "adresa")
#         self.assertEqual(s["title"], "Tenor de imprumut")
#         self.assertEqual(s["author"], "Ken Ludwig")
#         self.assertEqual(s["director"], "Dan Tudor")
#         self.assertEqual(s["duration_minutes"], 100)
#         self.assertEqual(s["cast_json"][0], {"name": "George Liviu Frincu", "character": "Max"})
#         # Ultimul actor nu are link pe site, dar trebuie gasit si el.
#         self.assertEqual(s["cast_json"][-1], {"name": "Mihaela Rus", "character": "Julia"})
#         self.assertIn({"role": "scenografia", "name": "Cristian Marin"}, s["team_json"])
#         self.assertTrue(s["poster_url"].endswith("file=1791978172_Afis_Tenor_de_imprumut.jpeg"))
#
#     def test_spectacol_cu_distributie_pe_randuri(self):
#         s = parseaza_spectacol(citeste("spectacol_844.html"), "adresa")
#         self.assertEqual(s["age_recommendation"], "14+")
#         # „Elena: Denisse Moise / Irina Sibef” -> doi actori pentru acelasi personaj
#         self.assertIn({"name": "Denisse Moise", "character": "Elena"}, s["cast_json"])
#         self.assertIn({"name": "Irina Sibef", "character": "Elena"}, s["cast_json"])
#
#     def test_distributie_fara_personaje(self):
#         s = parseaza_spectacol(citeste("spectacol_843.html"), "adresa")
#         self.assertIsNone(s["author"])
#         self.assertEqual(s["cast_json"][0], {"name": "Andreea Vasile"})
#
#     def test_repertoriu(self):
#         id_uri = parseaza_repertoriu(citeste("repertoriu_drama.html"))
#         self.assertEqual(len(id_uri), 22)
#         self.assertIn(834, id_uri)  


class TestPaginaSpectacol(unittest.TestCase):

    def test_spectacol_complet(self):
        s = parseaza_spectacol(citeste("spectacol_841.html"), "adresa")
        self.assertEqual(s["title"], "Tenor de împrumut")
        self.assertEqual(s["author"], "Ken Ludwig")
        self.assertEqual(s["director"], "Dan Tudor")
        self.assertEqual(s["duration_minutes"], 100)
        self.assertEqual(s["cast_json"][0], {"name": "George Liviu Frîncu", "character": "Max"})
        # Ultima actrita nu are pagina de artist pe site, dar trebuie gasita si ea.
        self.assertEqual(s["cast_json"][-1], {"name": "Mihaela Rus", "character": "Julia"})
        self.assertIn({"role": "Scenografia", "name": "Cristian Marin"}, s["team_json"])
        self.assertTrue(s["poster_url"].startswith("https://www.teatruploiesti.ro/storage/media/"))

    def test_descriere_pe_paragrafe(self):
        s = parseaza_spectacol(citeste("spectacol_841.html"), "adresa")
        self.assertTrue(s["description"].startswith("În Clevelandul anului 1934"))
        # Patru paragrafe <p>, despartite de randuri goale.
        self.assertEqual(len(s["description"].split("\n\n")), 4)

    def test_varsta_si_actori_in_alternanta(self):
        s = parseaza_spectacol(citeste("spectacol_844.html"), "adresa")
        self.assertEqual(s["age_recommendation"], "14+")
        # Doi actori care joaca alternativ acelasi rol au fiecare randul lui.
        self.assertIn({"name": "Denisse Moise", "character": "Elena · în alternanță"}, s["cast_json"])
        self.assertIn({"name": "Irina Sibef", "character": "Elena · în alternanță"}, s["cast_json"])

    def test_eveniment_fara_autor(self):
        s = parseaza_spectacol(citeste("spectacol_843.html"), "adresa")
        self.assertIsNone(s["author"])
        self.assertEqual(s["director"], "Tudor Giurgiu")
        self.assertEqual(s["age_recommendation"], "15+")
        self.assertEqual(s["cast_json"][0], {"name": "Andreea Vasile"})

    def test_afis_cea_mai_mare_marime(self):
        # Philadelphia: afisul care lipsea din baza de date pe site-ul vechi.
        s = parseaza_spectacol(citeste("spectacol_845.html"), "adresa")
        self.assertIn("01m8p9j8cs6hep5sey5nfz6xnv", s["poster_url"])
        self.assertFalse(s["poster_url"].endswith("/320.webp"))
        self.assertIsNone(s["duration_minutes"])  # site-ul nu publica inca durata

    def test_pagina_care_nu_e_spectacol(self):
        self.assertIsNone(parseaza_spectacol("<html><body><h1>Altceva</h1></body></html>", "adresa"))

    def test_repertoriu(self):
        id_uri = parseaza_repertoriu(citeste("repertoriu_drama.html"))
        self.assertEqual(len(id_uri), 23)
        self.assertIn(834, id_uri)  # „Reuniune”
        self.assertIn(845, id_uri)  # „Philadelphia, vezi ca vin!”


# VECHI (site-ul vechi, pana in decembrie 2026): teste pe paginile vechi, din tests/pagini_salvate/site_vechi/.
# class TestFunctiiMici(unittest.TestCase):
#
#     def test_durata(self):
#         self.assertEqual(durata_in_minute("1h 40 min."), 100)
#         self.assertEqual(durata_in_minute("Durata:1h20m"), 80)
#         self.assertEqual(durata_in_minute("45m"), 45)
#         self.assertEqual(durata_in_minute("3h. (cu pauza)"), 180)
#         self.assertIsNone(durata_in_minute("fara pauza"))
#
#     def test_varsta(self):
#         self.assertEqual(recomandare_varsta("Recomandat copiilor peste  5 ani"), "5+")
#         self.assertEqual(recomandare_varsta("nu este recomandat persoanelor sub 14 ani."), "14+")
#         self.assertEqual(recomandare_varsta("cu varsta intre 2 si 5 ani"), "2-5 ani")
#         self.assertIsNone(recomandare_varsta("pentru toate varstele"))
#
#     def test_distributie_cu_virgule_in_paranteze(self):
#         self.assertEqual(
#             parseaza_rand_distributie("Ada Simionica (Marti, Uta, Drumeata), Ion Pop"),
#             [{"name": "Ada Simionica", "character": "Marti, Uta, Drumeata"}, {"name": "Ion Pop"}],
#         )
#
#     def test_distributie_actori_alternativi(self):
#         self.assertEqual(
#             parseaza_rand_distributie("Lacramioara Bradoschi / Diana Uta (Baba)"),
#             [{"name": "Lacramioara Bradoschi", "character": "Baba"},
#              {"name": "Diana Uta", "character": "Baba"}],
#         )


class TestFunctiiMici(unittest.TestCase):

    def test_durata(self):
        self.assertEqual(durata_in_minute("1 h 40 min"), 100)
        self.assertEqual(durata_in_minute("75 min"), 75)
        self.assertEqual(durata_in_minute("2 h"), 120)
        self.assertEqual(durata_in_minute("1h20m"), 80)
        self.assertIsNone(durata_in_minute("fara pauza"))

    def test_varsta(self):
        self.assertEqual(recomandare_varsta("Peste 15 ani"), "15+")
        self.assertEqual(recomandare_varsta("nu este recomandat persoanelor sub 14 ani."), "14+")
        self.assertEqual(recomandare_varsta("cu vârsta între 2 și 5 ani"), "2-5 ani")
        self.assertIsNone(recomandare_varsta("pentru toate vârstele"))

    def test_id_din_link(self):
        self.assertEqual(id_din_link("https://www.teatruploiesti.ro/spectacole/845-philadelphia-vezi-ca-vin"), 845)
        self.assertIsNone(id_din_link("https://www.teatruploiesti.ro/artisti/54-george-liviu-frincu"))


# VECHI (site-ul vechi, pana in decembrie 2026): teste pe paginile vechi, din tests/pagini_salvate/site_vechi/.
# class TestProgram(unittest.TestCase):
#
#     def test_program_complet(self):
#         reprezentatii = parseaza_program(citeste("program.html"), date(2026, 11, 8))
#         self.assertEqual(len(reprezentatii), 31)
#         prima = reprezentatii[0]
#         self.assertEqual(prima["id_spectacol_site"], 834)
#         self.assertEqual(prima["start_at"], datetime(2026, 11, 8, 18, 30))
#         self.assertEqual(prima["venue"], "sala Teatrului „Toma Caragiu”")
#         self.assertEqual(prima["sectie"], "Drama")
#         sectii = {r["sectie"] for r in reprezentatii}
#         self.assertEqual(sectii, {"Drama", "Revista", "Animatie", "Evenimente"})
#
#     def test_sala_si_stare(self):
#         text = "Vineri, 6 Noiembrie, ora 18:30 - sala Teatrului „Toma Caragiu” - Sold Out"
#         self.assertEqual(sala_si_stare(text), ("sala Teatrului „Toma Caragiu”", "Sold Out"))
#
#     def test_data_si_ora(self):
#         self.assertEqual(data_si_ora("Joi, 12 Noiembrie, ora 11:00 - sala", date(2026, 11, 8)),
#                          datetime(2026, 11, 12, 11, 0))
#
#     def test_anul_trece_in_anul_urmator(self):
#         # La sfarsitul lui decembrie, „3 ianuarie” e in anul urmator.
#         self.assertEqual(deduce_anul(3, 1, date(2026, 12, 28)), 2027)
#         # La inceputul lui ianuarie, „30 decembrie” e in anul trecut.
#         self.assertEqual(deduce_anul(30, 12, date(2027, 1, 2)), 2026)
#         self.assertEqual(deduce_anul(20, 11, date(2026, 11, 8)), 2026)


class TestProgram(unittest.TestCase):

    def test_program_complet(self):
        reprezentatii = parseaza_program(citeste("program.html"))
        self.assertEqual(len(reprezentatii), 11)
        prima = reprezentatii[0]
        self.assertEqual(prima["id_spectacol_site"], 758)  # „Gaitele”
        # Data vine cu an din pagina (data-date="2026-12-04"); nu mai trebuie dedus.
        self.assertEqual(prima["start_at"], datetime(2026, 12, 4, 18, 30))
        self.assertEqual(prima["venue"], "Sala Teatrului „Toma Caragiu”")
        self.assertEqual(prima["status"], "Suspendat")
        self.assertEqual(prima["sectie"], "Drama")
        sectii = {r["sectie"] for r in reprezentatii}
        self.assertEqual(sectii, {"Drama", "Revista", "Animatie"})

    def test_stare_si_sala(self):
        reprezentatii = parseaza_program(citeste("program.html"))
        a_doua = reprezentatii[1]  # „Floare de cactus”, 5 decembrie
        self.assertEqual(a_doua["status"], "Sold out")
        a_treia = reprezentatii[2]  # „Domnul Nostoc...”, cu bilete disponibile
        self.assertIsNone(a_treia["status"])
        self.assertEqual(a_treia["venue"], "Sala Teatrului de Animație „Imaginario”")


if __name__ == "__main__":
    unittest.main()
