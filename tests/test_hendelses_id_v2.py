"""Regresjonstester for hendelses-ID-er (versjon 2): ingen stille kobling til en annen påstand.

Alle data er syntetiske.
"""
import os, copy, json, tempfile, subprocess, sys, unittest, importlib.util

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = os.path.join(ROT, "scripts", "hendelses_id.py")
spec = importlib.util.spec_from_file_location("hid", SKRIPT)
hid = importlib.util.module_from_spec(spec); spec.loader.exec_module(hid)
Tvetydig = getattr(hid, "TvetydigKobling", Exception)

X = "Kilde X"


def p7(*hendelser):
    return [{"nr": 7, "hendelser": list(hendelser)}]


def ider(par):
    return {(nr, h[0], h[1]): eid for eid, sid, nr, h in par}


class Reprodusert(unittest.TestCase):
    """Feilen fra den eksterne gjennomgangen: slettet hendelse + ny hendelse med samme person,
    dato og kilde fikk samme ID i versjon 1."""

    def test_ny_pastand_far_ikke_gammel_id(self):
        reg = hid.tom()
        før = hid.koble(reg, p7(("01.01.1900", "Oppført som fisker", X, None, "S")))
        gammel = før[0][0]
        try:
            etter = hid.koble(reg, p7(("01.01.1900", "Oppført som eier av bolig", X, None, "S")))
        except Tvetydig:
            return  # versjon 2: krever eksplisitt avgjørelse; ingen stille kobling
        self.assertNotEqual(etter[0][0], gammel, "ID ble flyttet til en annen påstand")

    def test_vurdering_flyttes_ikke_stille(self):
        reg = hid.tom()
        gammel = hid.koble(reg, p7(("1900", "Oppført som fisker", X, None, "S")))[0][0]
        r = hid.analyser(reg, p7(("1900", "Oppført som eier av bolig", X, None, "S")))
        self.assertIn(gammel, r["uavklart"])
        self.assertNotIn(gammel, r["sterk"])


class Scenarier(unittest.TestCase):
    def setUp(self):
        self.reg = hid.tom()
        self.d = p7(("01.01.1900", "Døpt «Ola»", X, "https://e.x/1", "S"),
                    ("1910", "Fisker", "FT 1910", "https://e.x/2", "S"),
                    ("1910", "Ugift", "FT 1910", "https://e.x/2", "S"))
        self.a = hid.koble(self.reg, self.d)

    def test_to_hendelser_samme_dato_og_kilde_beholder_hver_sin_id(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"].reverse()
        b = hid.koble(self.reg, d)
        self.assertEqual(ider(self.a), ider(b))

    def test_omsortering(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"] = d[0]["hendelser"][1:] + d[0]["hendelser"][:1]
        self.assertEqual(ider(self.a), ider(hid.koble(self.reg, d)))

    def test_datorettelse_beholder_id(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"][0] = ("02.01.1900",) + d[0]["hendelser"][0][1:]
        b = hid.koble(self.reg, d)
        self.assertEqual(b[0][0], self.a[0][0])

    def test_liten_tekstretting_beholder_id(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"][0] = ("01.01.1900", "Døpt «Ola.»", X, "https://e.x/1", "S")
        self.assertEqual(hid.koble(self.reg, d)[0][0], self.a[0][0])

    def test_samtidig_dato_og_tekstretting_krever_bekreftelse(self):
        ny = ("02.01.1900", "Døpt «Ole»", X, "https://e.x/1", "S")
        d = copy.deepcopy(self.d); d[0]["hendelser"][0] = ny
        with self.assertRaises(hid.TvetydigKobling):
            hid.koble(copy.deepcopy(self.reg), d)
        b = hid.koble(self.reg, d, koblinger={self.a[0][0]: hid.hash_for(7, ny)})
        self.assertEqual(b[0][0], self.a[0][0])
        self.assertEqual(self.reg["logg"][-1]["type"], "bekreftet")

    def test_endret_kildehenvisning_krever_bekreftelse(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"][0] = ("01.01.1900", "Døpt «Ola»", X + ", s. 4", "https://e.x/1", "S")
        r = hid.analyser(self.reg, d)
        self.assertIn(self.a[0][0], r["uavklart"])
        self.assertEqual(r["uavklart"][self.a[0][0]][0][0], "kildeendring")

    def test_endret_url_krever_bekreftelse(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"][0] = ("01.01.1900", "Døpt «Ola»", X, "https://e.x/9", "S")
        self.assertIn(self.a[0][0], hid.analyser(self.reg, d)["uavklart"])

    def test_identiske_hendelser_far_ulike_id_og_rapporteres(self):
        d = copy.deepcopy(self.d); d[0]["hendelser"].append(self.d[0]["hendelser"][1])
        r = hid.analyser(self.reg, d)
        self.assertEqual(len(r["dubletter"]), 1)
        b = hid.koble(self.reg, d)
        self.assertEqual(len({x[0] for x in b}), 4)

    def test_slettet_og_senere_gjenopprettet_far_ny_id(self):
        d = copy.deepcopy(self.d); borte = self.a[2][0]; del d[0]["hendelser"][2]
        r = hid.analyser(self.reg, d)
        self.assertIn(borte, r["pensjoneres"])
        hid.koble(self.reg, d)
        b = hid.koble(self.reg, self.d)
        self.assertNotIn(borte, [x[0] for x in b])
        self.assertIn(borte, self.reg["pensjonert"])

    def test_splitting(self):
        d = copy.deepcopy(self.d)
        d[0]["hendelser"][0] = ("01.01.1900", "Døpt", X, "https://e.x/1", "S")
        d[0]["hendelser"].append(("01.01.1900", "Navn «Ola»", X, "https://e.x/1", "S"))
        r = hid.analyser(self.reg, d)
        self.assertIn(self.a[0][0], r["uavklart"])
        self.assertGreaterEqual(len(r["uavklart"][self.a[0][0]]), 2)

    def test_sammenslaing(self):
        d = copy.deepcopy(self.d)
        d[0]["hendelser"] = [d[0]["hendelser"][0], ("1910", "Fisker, ugift", "FT 1910", "https://e.x/2", "S")]
        r = hid.analyser(self.reg, d)
        self.assertEqual({self.a[1][0], self.a[2][0]} & set(r["sterk"]), set())

    def test_flytting_til_annen_person_krever_bekreftelse(self):
        d = copy.deepcopy(self.d); h = d[0]["hendelser"].pop(0)
        d.append({"nr": 8, "hendelser": [h]})
        r = hid.analyser(self.reg, d)
        self.assertEqual(r["uavklart"][self.a[0][0]][0][0], "flyttet")
        b = hid.koble(self.reg, d, koblinger={self.a[0][0]: hid.hash_for(8, h)})
        self.assertEqual([x for x in b if x[2] == 8][0][0], self.a[0][0])

    def test_endret_personnummer_for_hele_personen(self):
        d = copy.deepcopy(self.d); d[0]["nr"] = 9
        r = hid.analyser(self.reg, d)
        self.assertEqual(len(r["uavklart"]), 3)
        self.assertEqual(r["sterk"], {})

    def test_eksplisitt_id_i_dataene_er_autoritativ(self):
        d = copy.deepcopy(self.d)
        d[0]["hendelser"][0] = ("1899", "Helt ny tekst", "Annen kilde", None, "T", self.a[0][0])
        self.assertEqual(hid.koble(self.reg, d)[0][0], self.a[0][0])

    def test_pensjonert_eksplisitt_id_avvises(self):
        d = copy.deepcopy(self.d); borte = self.a[2][0]; del d[0]["hendelser"][2]
        hid.koble(self.reg, d)
        d[0]["hendelser"].append(("1911", "Ny", "Ny", None, "T", borte))
        with self.assertRaises(hid.TvetydigKobling):
            hid.koble(self.reg, d)

    def test_eksplisitt_pensjonering_av_uavklart(self):
        d = p7(("01.01.1900", "Noe helt annet", X, "https://e.x/1", "S"), *self.d[0]["hendelser"][1:])
        hid.koble(self.reg, d, pensjoner=[self.a[0][0]])
        self.assertIn(self.a[0][0], self.reg["pensjonert"])

    def test_helt_omskrevet_innforsel_kan_kobles_eksplisitt(self):
        ny = ("01.01.1900", "Nylest: dåp nr. 4, «Ola», foreldre oppgitt", X + ", s. 4", "https://e.x/1", "S")
        d = copy.deepcopy(self.d); d[0]["hendelser"][0] = ny
        r = hid.analyser(self.reg, d)
        self.assertIn(self.a[0][0], r["pensjoneres"])
        b = hid.koble(self.reg, d, koblinger={self.a[0][0]: hid.hash_for(7, ny)})
        self.assertEqual(b[0][0], self.a[0][0])
        with self.assertRaises(hid.TvetydigKobling):
            hid.koble(self.reg, d, koblinger={"EVT-999999": hid.hash_for(7, ny)})

    def test_versjon1_register_leses(self):
        v1 = {"neste_hendelse": 4, "neste_kilde": 3, "hendelser": copy.deepcopy(self.reg["hendelser"]),
              "kilder": copy.deepcopy(self.reg["kilder"]), "pensjonert": []}
        f = os.path.join(tempfile.mkdtemp(), "v1.json"); json.dump(v1, open(f, "w"))
        reg = hid.last(f)
        self.assertEqual(ider(hid.koble(reg, self.d)), ider(self.a))



class EndretPastand(unittest.TestCase):
    """Ekstern gjennomgang (runde 7D): høy tekstlikhet er ikke det samme som samme påstand."""

    def sjekk(self, gammel, ny):
        reg = hid.tom()
        eid = hid.koble(reg, p7(("01.01.1900", gammel, X, None, "S")))[0][0]
        r = hid.analyser(reg, p7(("01.01.1900", ny, X, None, "S")))
        return eid, r

    def test_negasjon_kobles_ikke(self):
        eid, r = self.sjekk("Oppført som eier av bolig", "Ikke oppført som eier av bolig")
        self.assertNotIn(eid, r["sterk"])
        self.assertIn(eid, r["uavklart"])

    def test_ordbytte_kobles_ikke(self):
        eid, r = self.sjekk("Oppført som eier av bolig", "Oppført som eier av båt")
        self.assertNotIn(eid, r["sterk"])
        self.assertIn(eid, r["uavklart"])

    def test_fjernet_ord_kobles_ikke(self):
        eid, r = self.sjekk("Oppført som eier av bolig og båt", "Oppført som eier av bolig")
        self.assertNotIn(eid, r["sterk"])

    def test_stavekorreksjon_kobles(self):
        eid, r = self.sjekk("Oppført som eier av bollig", "Oppført som eier av bolig")
        self.assertIn(eid, r["sterk"])

    def test_usikkerhetsmerke_kobles(self):
        eid, r = self.sjekk("«Henrik Andersen Bang», Havøsund", "«Henrik Andersen Bang», Havøsund [?]")
        self.assertIn(eid, r["sterk"])

    def test_endret_arstall_kobles_ikke(self):
        eid, r = self.sjekk("Døpt, født 1878", "Døpt, født 1877")
        self.assertNotIn(eid, r["sterk"])
        self.assertIn(eid, r["uavklart"])

    def test_endret_navn_kobles_ikke(self):
        eid, r = self.sjekk("Fadder: Karen Olsdatter, Eksempelvik", "Fadder: Karin Olsdatter, Eksempelvik")
        self.assertNotIn(eid, r["sterk"])

    def test_christian_christiana_kobles_ikke(self):
        """Ekstern test runde 8: «Christian» → «Christiana» ga automatisk samme ID fordi
        navnevernet brukte _likhet < 0.9 (ordlikheten er 0.947) og hele teksten er > 85 % lik."""
        gammel, ny = "Far til barnet er Christian Hansen", "Far til barnet er Christiana Hansen"
        self.assertGreater(hid._likhet("christian", "christiana"), 0.9)    # derfor slapp det gjennom
        self.assertGreater(hid._likhet(gammel, ny), hid.STERK)
        eid, r = self.sjekk(gammel, ny)
        self.assertNotIn(eid, r["sterk"])
        self.assertIn(eid, r["uavklart"])
        with self.assertRaises(hid.TvetydigKobling):
            hid.koble(self._reg(gammel), p7(("01.01.1900", ny, X, None, "S")))

    def _reg(self, tekst):
        reg = hid.tom()
        hid.koble(reg, p7(("01.01.1900", tekst, X, None, "S")))
        return reg

    def test_andre_nesten_like_navn_kobles_ikke(self):
        for a, b in (("Anna", "Annas"), ("Johan", "Johanne"), ("Ola", "Ole"), ("Marie", "Maria"), ("Kristen", "Kristin")):
            self.assertFalse(hid.tekstretting(f"Fadder: {a} Hansen, Eksempelvik", f"Fadder: {b} Hansen, Eksempelvik"), (a, b))

    def test_dobbeltskrivning_og_store_bokstaver_er_omstaving(self):
        self.assertTrue(hid.tekstretting("Fadder: Hans Hansen", "Fadder: Hans Hanssen"))
        self.assertTrue(hid.tekstretting("Fadder: Hans Hansen", "Fadder: HANS Hansen"))

    def test_streng_modus_kobler_aldri_automatisk(self):
        reg = hid.tom()
        eid = hid.koble(reg, p7(("01.01.1900", "Døpt «Ola»", X, None, "S")))[0][0]
        ny = p7(("01.01.1900", "Døpt «Ola.»", X, None, "S"))
        self.assertIn(eid, hid.analyser(reg, ny)["sterk"])                  # standard: sterk
        r = hid.analyser(reg, ny, streng=True)
        self.assertEqual(r["sterk"], {}); self.assertIn(eid, r["uavklart"])
        with self.assertRaises(hid.TvetydigKobling):
            hid.koble(reg, ny, streng=True)
        eks = hid.analyser(reg, p7(("01.01.1900", "Døpt «Ola»", X, None, "S")), streng=True)
        self.assertEqual(len(eks["tildelt"]), 1)                            # eksakt treff virker

    def test_omstavet_navn_kobles(self):
        eid, r = self.sjekk("Fadder: Hans Hansen, Eksempelvik", "Fadder: Hans Hanssen, Eksempelvik")
        self.assertIn(eid, r["sterk"])

    def test_tekstretting_funksjon(self):
        self.assertTrue(hid.tekstretting("Døpt «Ola»", "Døpt «Ola.»"))
        self.assertFalse(hid.tekstretting("gift", "ikke gift"))
        self.assertFalse(hid.tekstretting("ikke gift", "gift"))

class Kommandolinje(unittest.TestCase):
    def test_torrkjoring_endrer_ikke_og_skriv_bevarer_alle(self):
        t = tempfile.mkdtemp()
        data = os.path.join(t, "data.py"); reg = os.path.join(t, "ider.json")
        open(data, "w").write('P = [{"nr": 1, "hendelser": [("1900", "A", "K", None, "S")]}]\n')
        subprocess.run([sys.executable, SKRIPT, data, reg, "--skriv"], check=True, capture_output=True)
        før = open(reg).read()
        open(data, "w").write('P = [{"nr": 1, "hendelser": [("1900", "B helt annet", "K", None, "S")]}]\n')
        r = subprocess.run([sys.executable, SKRIPT, data, reg], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("Uavklarte", r.stdout)
        self.assertEqual(open(reg).read(), før)
        r = subprocess.run([sys.executable, SKRIPT, data, reg, "--skriv"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(open(reg).read(), før)


if __name__ == "__main__":
    unittest.main()
