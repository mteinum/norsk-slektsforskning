"""Lokale prøver uten nett, postkonto eller persondata."""
import json
import subprocess
import sys
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import arkivsvar as svar
sys.path.pop(0)


def brev(nr="2001/123", tekst="Vedlagt følger kopi.", vedlegg=True, fra="test@example.org"):
    m = EmailMessage()
    m["From"] = fra
    m["Subject"] = "Angående sak " + nr
    m["Date"] = "Mon, 01 Jan 2001 23:15:00 +0000"
    m["Message-ID"] = "<" + nr + "@example.org>"
    m.set_content(tekst)
    if vedlegg:
        m.add_attachment(b"Testutdrag", maintype="text", subtype="plain", filename="../../test.txt")
    return m


class Import(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.f = self.root / "forskning"
        self.f.mkdir()
        self.inn = self.root / "inn"
        self.inn.mkdir()
        self.reg = self.f / "arkivbestillinger.csv"
        self.logg = self.f / "arkiv-sendelogg.md"
        self.logg.write_text("### AB01 · del 1 · dato\nBekreftet, sak **2001/123**.\n", encoding="utf-8")
        self.rad = dict.fromkeys(svar.register.FELT, "")
        self.rad.update({"ID": "AB01", "Institusjon": "Nasjonalarkivet", "Prioritet": "1",
                         "Dokumentbeskrivelse": "Test", "Status": "Sendt", "Dato sendt": "2001-01-01"})
        svar.register.skriv(self.reg, [self.rad])

    def lag(self, m, fil="1"):
        (self.inn / (fil + ".eml")).write_bytes(m.as_bytes())

    def kjør(self, lagre=True, kode=0):
        cmd = [sys.executable, str(SCRIPTS / "arkivsvar.py"), "--eml", str(self.inn),
               "--prosjekt", str(self.root), "--fra", "test@example.org"]
        r = subprocess.run(cmd + (["--lagre"] if lagre else []), capture_output=True, text=True)
        self.assertEqual(r.returncode, kode, r.stderr)
        return r.stdout

    def test_arkiv_og_gjentakelse(self):
        self.lag(brev())
        self.kjør(False)
        self.assertFalse((self.root / "privat").exists())
        self.assertFalse((self.f / "arkivsvar.md").exists())
        self.kjør()
        arkiv, = (self.root / "privat/arkivsvar").iterdir()
        self.assertEqual((arkiv / "original.eml").read_bytes(), (self.inn / "1.eml").read_bytes())
        self.assertEqual((arkiv / "vedlegg-001.utdrag.txt").read_text(), "Testutdrag")
        self.assertFalse((self.root / "privat/test.txt").exists())
        self.assertIn("1 kjente", self.kjør())
        r, = svar.register.les(self.reg)
        self.assertEqual((r["Status"], r["Dato besvart"]), ("Mottatt", "2001-01-02"))
        self.assertNotIn("Testutdrag", (self.f / "arkivsvar.md").read_text())

    def test_kvittering_og_pris(self):
        self.lag(brev(tekst="Takk for din henvendelse. Vedlagt følger kopi."))
        self.assertIn("Kvittering", self.kjør())
        self.assertEqual(svar.register.les(self.reg), [self.rad])
        self.assertEqual(svar.klassifiser({}, "Vedlagt følger et tilbud.", True), "Kontroller")
        self.assertEqual(svar.klassifiser({}, "Vi har ikke funnet oppføringen.", False), "Mottatt")

    def test_avvis(self):
        self.lag(brev(fra="annen@example.org"))
        self.lag(brev("2001/124"), "2")
        self.lag(brev(tekst="Gjelder også 2001/124"), "3")
        self.assertIn("3 avvist", self.kjør(kode=1))
        self.assertFalse((self.root / "privat").exists())

    def test_flere_deler(self):
        with self.logg.open("a") as f:
            f.write("### AB01 · del 2 · dato\nsak **2001/124**\n")
        self.lag(brev())
        self.kjør()
        self.assertEqual(svar.register.les(self.reg), [self.rad])
        self.lag(brev("2001/124"), "2")
        self.kjør()
        self.assertEqual(svar.register.les(self.reg)[0]["Status"], "Mottatt")

    def test_delvis_sendt_og_senere_status(self):
        self.lag(brev())
        for status in ("Utkast klart", "Integrert"):
            self.rad.update({"Status": status, "Dato sendt": "" if status == "Utkast klart" else "2001-01-01",
                             "Dato besvart": "" if status == "Utkast klart" else "2001-01-02"})
            svar.register.skriv(self.reg, [self.rad])
            self.kjør()
            self.assertEqual(svar.register.les(self.reg), [self.rad])

    def test_konflikt(self):
        self.lag(brev())
        self.kjør()
        self.lag(brev(tekst="Annen melding med samme ID"))
        self.kjør(kode=1)
        self.logg.write_text(self.logg.read_text()*2)
        self.kjør(kode=1)

    def test_html(self):
        m = brev(vedlegg=False)
        m.set_content("<p>Ingen treff</p><blockquote>2001/124</blockquote>", subtype="html")
        self.lag(m)
        self.assertIn("Mottatt", self.kjør())

    def test_manglende_pdf_verktøy(self):
        m = brev(vedlegg=False)
        m.add_attachment(b"ugyldig PDF", maintype="application", subtype="pdf", filename="a.pdf")
        self.lag(m)
        self.kjør()
        meta, = self.root.glob("privat/arkivsvar/*/metadata.json")
        self.assertEqual(json.loads(meta.read_text())["vedlegg"][0]["uttrekk"], "Manuell lesing")

    @patch.dict("os.environ", ARKIV_IMAP_BRUKER="test", ARKIV_IMAP_PASSORD="dummy")
    @patch("arkivsvar.imaplib.IMAP4_SSL")
    def test_skrivebeskyttet_imap(self, ssl):
        klient = ssl.return_value.__enter__.return_value
        klient.select.return_value = ("OK", [])
        klient.uid.side_effect = [("OK", [b"1"]), ("OK", [b"1 (RFC822.SIZE 4)"]),
                                  ("OK", [(b"1", b"test")])]
        self.assertEqual(list(svar.hent(SimpleNamespace(eml=None, imap="example.org", mappe="Arkiv"))),
                         [b"test"])
        klient.select.assert_called_once_with("Arkiv", readonly=True)
        klient.uid.assert_called_with("FETCH", b"1", "(BODY.PEEK[])")


if __name__ == "__main__":
    unittest.main()
