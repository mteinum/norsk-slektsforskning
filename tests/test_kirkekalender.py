"""Tester for scripts/kirkekalender.py.

Kontrolldatoene og kildene for dem står i references/kirkekalender.md (avsnittet «Testdatoer»).
Alle eksempler er rent kalendermessige.
"""
import datetime
import json
import os
import subprocess
import sys
import unittest

RØTTER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = os.path.join(RØTTER, "scripts", "kirkekalender.py")
sys.path.insert(0, os.path.join(RØTTER, "scripts"))
import kirkekalender as kk  # noqa: E402


def dato(aar, tekst, **kw):
    return kk.oppslag(aar, tekst, **kw)["dato"]


def kjør(*args):
    return subprocess.run([sys.executable, SKRIPT, *args], capture_output=True, text=True)


class TestOppdragetsEksempler(unittest.TestCase):
    def test_1791(self):
        self.assertEqual(dato(1791, "Paaskedag"), "1791-04-24")
        self.assertEqual(dato(1791, "3. Sønd: efter Paaske"), "1791-05-15")
        self.assertEqual(dato(1791, "Bededag"), "1791-05-20")
        self.assertEqual(kk.oppslag(1791, "Bededag")["ukedag"], "fredag")
        self.assertEqual(dato(1791, "4. Søndag efter Paaske"), "1791-05-22")

    def test_1790(self):
        self.assertEqual(dato(1790, "24. Dom: efter Trin:"), "1790-11-14")
        self.assertEqual(dato(1790, "2. Juledag"), "1790-12-26")

    def test_bededag_er_ikke_en_onsdag(self):
        r = kk.for_dato("1791-05-18")
        self.assertEqual(r["ukedag"], "onsdag")
        self.assertEqual(r["betegnelser"], [])


class TestPaaske(unittest.TestCase):
    def p(self, aar):
        rs = kk.hent_regelsett()
        d = rs.sivil_dato(rs.paaske(aar)["jdn"])
        return f"{d['aar']:04d}-{d['mnd']:02d}-{d['dag']:02d}", d["kalender"]

    def test_juliansk_1600_tallet(self):  # Casebooks Project (gammel stil)
        for aar, forventet in [(1600, "1600-03-23"), (1603, "1603-04-24"), (1611, "1611-03-24"),
                               (1614, "1614-04-24")]:
            self.assertEqual(self.p(aar), (forventet, "juliansk"), aar)

    def test_forbedret_kalender_1700_1775(self):  # van Gent; Census for gregoriansk
        self.assertEqual(self.p(1700)[0], "1700-04-11")
        self.assertEqual(self.p(1744)[0], "1744-03-29")   # avviksår, Danmark fulgte avviket
        self.assertEqual(self.p(1776)[0], "1776-04-07")

    def test_1724_kongeriket_fulgte_katolikkene(self):
        # Søltoft (KU 05/02, 2005): «1724 fulgte kongeriget katolikkerne, mens hertugdømmerne fejrede påsken
        # 1 uge tidligere»; 1744 hele monarkiet 1 uge før katolikkene.
        r = kk.oppslag(1724, "Paaskedag")
        self.assertEqual(r["dato"], "1724-04-16")
        self.assertNotEqual(r["status"], "usikker")
        self.assertEqual(kk.oppslag(1724, "Pindsedag")["dato"], "1724-06-04")
        self.assertEqual(kk.oppslag(1744, "Paaskedag")["dato"], "1744-03-29")
        self.assertEqual(kk.oppslag(1744, "Bededag")["dato"], "1744-04-24")

    def test_gregoriansk(self):  # Census Bureau
        for aar, forventet in [(1790, "1790-04-04"), (1791, "1791-04-24"), (1818, "1818-03-22"),
                               (1886, "1886-04-25"), (1900, "1900-04-15"), (1943, "1943-04-25"),
                               (2000, "2000-04-23"), (2024, "2024-03-31")]:
            self.assertEqual(self.p(aar), (forventet, "gregoriansk"), aar)


class TestKalenderskifte1700(unittest.TestCase):
    def test_18_februar_fulgt_av_1_mars(self):
        a = kk.for_dato("1700-02-18")
        b = kk.for_dato("1700-03-01")
        self.assertEqual((a["ukedag"], a["kalender"]), ("søndag", "juliansk"))
        self.assertEqual((b["ukedag"], b["kalender"]), ("mandag", "gregoriansk"))
        rs = kk.hent_regelsett()
        self.assertEqual(rs.jdn_sivil(1700, 3, 1) - rs.jdn_sivil(1700, 2, 18), 1)

    def test_bortfalte_dager_finnes_ikke(self):
        for d in ("1700-02-19", "1700-02-28", "1700-02-29"):
            with self.assertRaises(kk.KirkekalenderFeil):
                kk.for_dato(d)
        self.assertEqual(kjør("--dato", "1700-02-20").returncode, 1)

    def test_bevegelige_dager_foer_skiftet_er_julianske(self):
        r = kk.oppslag(1700, "Dom. Septuag.")
        self.assertEqual((r["dato"], r["kalender"]), ("1700-01-28", "juliansk"))
        self.assertEqual(r["gregoriansk_ekvivalent"], "1700-02-07")

    def test_ukedag_mot_datetime(self):
        rs = kk.hent_regelsett()
        for d in [datetime.date(1791, 5, 20), datetime.date(1800, 1, 1), datetime.date(1950, 6, 30)]:
            r = kk.for_dato(d.isoformat())
            self.assertEqual(r["ukedag"], kk.UKEDAGER[d.weekday()])
            self.assertEqual(rs.jdn_sivil(d.year, d.month, d.day), d.toordinal() + 1721425)


class TestBededag(unittest.TestCase):
    def test_1686_fjerde_fredag_etter_trinitatis(self):  # Norsk historisk leksikon: 25. juni
        r = kk.oppslag(1686, "Store Bededag")
        self.assertEqual((r["dato"], r["ukedag"], r["kalender"]), ("1686-06-25", "fredag", "juliansk"))

    def test_foer_1686_finnes_ikke(self):
        with self.assertRaises(kk.FinnesIkke):
            kk.oppslag(1685, "Bededag")

    def test_1916_1950_er_usikker(self):
        r = kk.oppslag(1920, "Bots- og bededag")
        self.assertEqual(r["status"], "usikker")
        self.assertEqual(r["ukedag"], "fredag")

    def test_fra_1951_siste_sondag_i_oktober(self):
        self.assertEqual(dato(1951, "Bededag"), "1951-10-28")


class TestFinnesIkke(unittest.TestCase):
    def test_27_s_e_trinitatis(self):
        self.assertEqual(dato(1818, "27. Søndag efter Trinitatis"), "1818-11-22")
        with self.assertRaises(kk.FinnesIkke):
            kk.oppslag(1791, "27. Søndag efter Trinitatis")
        with self.assertRaises(kk.FinnesIkke):
            kk.oppslag(1790, "26. s. e. trin.")
        with self.assertRaises(kk.FinnesIkke):
            kk.oppslag(1791, "24. Dom: efter Trin:")   # 1791 har bare 22
        self.assertEqual(kjør("1791", "24. Dom: efter Trin:").returncode, 3)

    def test_aldri_over_27(self):
        with self.assertRaises(kk.FinnesIkke):
            kk.oppslag(1818, "28. s. e. Trin.")

    def test_sondag_etter_nyttaar(self):
        self.assertEqual(dato(1791, "Søndag efter Nytaar"), "1791-01-02")
        with self.assertRaises(kk.FinnesIkke):  # 1.1.1792 er en søndag
            kk.oppslag(1792, "Søndag efter Nytaar")


class TestFlereDager(unittest.TestCase):
    def test_tvetydige_datoer(self):
        for tekst in ("Bededag eller 4. søndag etter påske", "4. søndag etter påske / Bededag",
                      "3. søndag etter påske eller 4. søndag etter påske"):
            with self.assertRaises(kk.Tvetydig) as cm:
                kk.oppslag(1791, tekst)
            self.assertEqual(len(cm.exception.alternativer), 2)
            self.assertIn("1791-05-22", " ".join(cm.exception.alternativer))

    def test_synonymer_er_en_dag(self):
        self.assertEqual(dato(1791, "3. søndag etter påske (Jubilate)"), "1791-05-15")


class TestTvetydigOgUkjent(unittest.TestCase):
    def test_sondag_uten_referanse(self):
        with self.assertRaises(kk.Tvetydig) as cm:
            kk.oppslag(1791, "2. Søndag")
        self.assertIn("2. søndag etter trinitatis", cm.exception.alternativer)
        self.assertEqual(kjør("1791", "2. Søndag").returncode, 2)

    def test_ukjent_gir_feil(self):
        with self.assertRaises(kk.KirkekalenderFeil):
            kk.oppslag(1791, "Sankt Olavs dag")
        with self.assertRaises(kk.KirkekalenderFeil):
            kk.oppslag(1791, "3. Søndag efter Pintse")   # ikke en dansk-norsk betegnelse
        r = kjør("1791", "Sankt Olavs dag", "--json")
        self.assertEqual(r.returncode, 1)
        ut = json.loads(r.stdout)
        self.assertIn("Ukjent", ut["feil"])
        self.assertNotIn("dato", ut)

    def test_avskaffet_1770_krever_kontekst(self):
        r = kk.oppslag(1791, "Hellig 3 Kongers Dag")
        self.assertIsNone(r["dato"])
        self.assertEqual(r["status"], "avskaffet")
        self.assertEqual(r["alternativer"][0]["dato"], "1791-01-06")
        self.assertEqual(dato(1769, "Helligtrekongersdag"), "1769-01-06")
        self.assertEqual(dato(1760, "3. Pindsedag"), "1760-05-27")
        self.assertIsNone(kk.oppslag(1791, "3die Paaskedag")["dato"])
        self.assertEqual(kjør("1800", "Mikkelsdag").returncode, 2)

    def test_3_juledag_1770_er_usikker(self):
        r = kk.oppslag(1770, "3. Juledag")
        self.assertIsNone(r["dato"])
        self.assertTrue(any("1.1.1771" in u for u in r["usikkerhet"]))

    def test_kirkeaar(self):
        self.assertEqual(dato(1791, "Juledag", aarstype="kirkeaar"), "1790-12-25")
        self.assertEqual(dato(1791, "1. Søndag i Advent", aarstype="kirkeaar"), "1790-11-28")
        self.assertEqual(dato(1791, "Paaskedag", aarstype="kirkeaar"), "1791-04-24")
        r = kk.oppslag(1791, "Juledag", aarstype="ukjent")
        self.assertEqual(r["status"], "usikker")
        self.assertIn("1790-12-25", [a["dato"] for a in r["alternativer"]])


class TestFlyttedeDager(unittest.TestCase):
    def test_maria_budskapsdag(self):
        self.assertEqual(dato(1760, "Mariæ Bebudelses Dag"), "1760-03-25")
        self.assertEqual(dato(1791, "Maria Budskapsdag"), "1791-04-10")   # 5. s. i fasten
        self.assertEqual(dato(1791, "Maria Budskapsdag"), dato(1791, "Judica"))

    def test_allehelgensdag(self):
        self.assertEqual(dato(1760, "Allehelgensdag"), "1760-11-01")
        self.assertEqual(dato(1791, "Allehelgensdag"), "1791-11-06")
        r = kk.oppslag(1801, "Allehelgensdag")   # 1.11.1801 er søndag
        self.assertEqual(r["status"], "usikker")
        self.assertEqual(r["dato"], "1801-11-08")
        self.assertIn("1801-11-01", [a["dato"] for a in r["alternativer"]])


class TestParsing(unittest.TestCase):
    EKSEMPLER = {
        "3. Sønd: efter Paaske": "s_e_paaske_3",
        "Dom. III post Pascha": "s_e_paaske_3",
        "Dom. Misericordias Domini": "s_e_paaske_2",
        "Bededag": "store_bededag",
        "24. Dom: efter Trin:": "s_e_trinitatis_24",
        "Dom. 24 p. Trin.": "s_e_trinitatis_24",
        "Copuleret 2. Juledag": "juledag_2",
        "2den Juledag": "juledag_2",
        "Paaskedag": "paaskedag",
        "Pindsedag": "pinsedag",
        "Fastelavns Søndag": "fastelavn",
        "Dom. Septuag.": "septuagesima",
        "Dom. Sexages.": "sexagesima",
        "Dom. Invocavit": "fasten_1",
        "Reminiscere": "fasten_2",
        "Oculi": "fasten_3",
        "Lætare": "fasten_4",
        "Judica": "fasten_5",
        "Palmesøndag": "palmesondag",
        "Skiærtorsdag": "skjaertorsdag",
        "Langfredag": "langfredag",
        "2den Paaskedag": "paaskedag_2",
        "Quasimodogeniti": "s_e_paaske_1",
        "Jubilate": "s_e_paaske_3",
        "Cantate": "s_e_paaske_4",
        "Rogate": "s_e_paaske_5",
        "Christi Himmelfarts Dag": "kristi_himmelfart",
        "Søndag efter Christi Himmelfart": "s_e_himmelfart",
        "Exaudi": "s_e_himmelfart",
        "2. Pintsedag": "pinsedag_2",
        "Trinitatis Søndag": "trinitatis",
        "1ste Søndag i Advent": "advent_1",
        "Dom. IV Adventus": "advent_4",
        "Juledag": "juledag",
        "Nytaarsdag": "nyttaarsdag",
        "Søndag efter Nytaar": "sondag_etter_nyttaar",
        "Helligtrekongersdag": "helligtrekongersdag",
        "2. Søndag efter Hellig 3 Konger": "s_e_helligtrekonger_2",
        "Dom. 3 p. Epiph.": "s_e_helligtrekonger_3",
        "Kyndelsmisse": "kyndelsmesse",
        "Mariæ Bebudelses Dag": "maria_budskapsdag",
        "Sanct Hans Dag": "sankthansdag",
        "Mikkelsdag": "mikkelsdag",
        "Allehelgensdag": "allehelgensdag",
        "døbt 3. s. e. Trin.": "s_e_trinitatis_3",
        "Dom. 2 in Quadrages.": "fasten_2",
    }

    def test_alle_eksempler(self):
        for tekst, nokkel in self.EKSEMPLER.items():
            with self.subTest(tekst=tekst):
                self.assertEqual(kk.tolk(tekst)[0], nokkel)


class TestUtdata(unittest.TestCase):
    def test_json_felter(self):
        r = kjør("1791", "3. Sønd: efter Paaske", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        ut = json.loads(r.stdout)
        for felt in ("original", "normalisert", "dato", "ukedag", "kalendergrunnlag", "paaskeregel",
                     "historisk_regel", "kilder", "usikkerhet", "alternativer", "grunnlag", "merknad"):
            self.assertIn(felt, ut)
        self.assertEqual(ut["original"], "3. Sønd: efter Paaske")
        self.assertEqual(ut["dato"], "1791-05-15")
        self.assertEqual(ut["ukedag"], "søndag")
        self.assertEqual(ut["grunnlag"], "utledet fra kirkelig betegnelse")
        self.assertIn("UTLEDET", ut["merknad"])
        self.assertTrue(all(k["url"].startswith("https://") for k in ut["kilder"]))

    def test_dato_omvendt(self):
        r = kjør("--dato", "1791-05-20", "--json")
        ut = json.loads(r.stdout)
        self.assertEqual(ut["grunnlag"], "eksplisitt dato i kilden")
        self.assertEqual([b["nokkel"] for b in ut["betegnelser"]], ["store_bededag"])
        ut = kk.for_dato("1791-05-15")
        self.assertEqual([b["nokkel"] for b in ut["betegnelser"]], ["s_e_paaske_3"])

    def test_hele_aaret(self):
        r = kjør("--aar", "1791", "--hele-aaret", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        ut = json.loads(r.stdout)
        datoer = [d["dato"] for d in ut["dager"]]
        self.assertEqual(datoer, sorted(datoer))
        self.assertEqual(ut["paaskedag"], "1791-04-24")
        self.assertEqual(sum(1 for d in ut["dager"] if d["nokkel"].startswith("s_e_trinitatis_")), 22)
        tekst = kjør("--aar", "1700", "--hele-aaret").stdout
        self.assertIn("1700-02-18", tekst)
        self.assertIn("1700-03-07", tekst)

    def test_se_er_reservert(self):
        with self.assertRaises(kk.KirkekalenderFeil):
            kk.oppslag(1791, "Paaskedag", regelsett="SE")

    def test_regler_har_kilder(self):
        rs = kk.hent_regelsett()
        for rid, regel in rs.REGLER.items():
            self.assertTrue(regel["kilder"], rid)
            for k in regel["kilder"]:
                self.assertIn(k, kk.KILDER, rid)


if __name__ == "__main__":
    unittest.main()
