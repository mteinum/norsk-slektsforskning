"""Kodebaserte evalueringstilfeller (tests/evaluering/tilfeller.json). Modellbaserte tilfeller kjøres
manuelt etter references/agent-evaluering.md; her kontrolleres bare at de er fullstendige."""
import os, json, unittest, importlib.util

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = json.load(open(os.path.join(ROT, "tests", "evaluering", "tilfeller.json"), encoding="utf-8"))


def last(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(ROT, "scripts", n + ".py"))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


class Tilfeller(unittest.TestCase):
    def test_fullstendige(self):
        self.assertEqual(len(T), len({t["id"] for t in T}))
        agenter = {f[:-3] for f in os.listdir(os.path.join(ROT, "agents")) if f.endswith(".md")}
        for t in T:
            for k in ("id", "tema", "type", "agent", "materiale", "forventet"):
                self.assertTrue(t.get(k), f"{t.get('id')}: {k}")
            self.assertIn(t["agent"], agenter)
            self.assertIn(t["type"], ("kode", "modell", "kode+modell"))
            if "kode" in t["type"]:
                self.assertIn("kode", t)

    def test_kodebaserte(self):
        sk, km, hid = last("slektskontroll"), last("kildemodell"), last("hendelses_id")
        for t in T:
            k = t.get("kode") or {}
            if "slektskontroll" in k:
                pers = [dict(p, fodt_kilder=[tuple(x) for x in p.get("fodt_kilder", [])]) for p in k["slektskontroll"]]
                self.assertIn(k["forventet_kode"], {f["kode"] for f in sk.kontroller(pers)}, t["id"])
            if "kildemodell" in k:
                self.assertEqual(km.uavhengige_opphav(k["kildemodell"]["dokumenter"], k["kildemodell"]["opphav"]),
                                 k["kildemodell"]["forventet_opphav"], t["id"])
            if "hendelses_id" in k:
                h = k["hendelses_id"]; reg = hid.tom()
                eid = hid.koble(reg, [{"nr": 1, "hendelser": [("1900", h["gammel"], "K", None, "S")]}])[0][0]
                r = hid.analyser(reg, [{"nr": 1, "hendelser": [("1900", h["ny"], "K", None, "S")]}])
                self.assertIn(eid, r[h["forventet"]], t["id"])


if __name__ == "__main__":
    unittest.main()
