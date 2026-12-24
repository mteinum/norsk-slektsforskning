"""Lokale prøver uten nett, postkonto eller persondata."""
import base64
import json
import os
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

    def gmail(self, pakke, *valg, kode=0):
        fil = self.root / "gmail.json"
        fil.write_text(json.dumps(pakke))
        cmd = [sys.executable, str(SCRIPTS / "arkivsvar.py"), "--gmail", str(fil),
               "--fra", "test@example.org", "--ab", "AB01", "--sak", "2001/123", *valg]
        r = subprocess.run(cmd, cwd=self.root, env=dict(os.environ, HOME=str(self.root)),
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, kode, r.stderr)
        return r.stdout + r.stderr

    def pakke(self, m):
        return dict(id="a1", thread_id="b2", raw=base64.urlsafe_b64encode(m.as_bytes()).decode().rstrip("="))

    def test_gmail_original(self):
        m = brev()
        g = self.pakke(m)
        self.assertIn("Dokumentleveranse", self.gmail(g))
        self.assertFalse((self.root / "privat").exists())
        self.gmail(g, "--lagre")
        sti, = self.root.glob("privat/arkivsvar/*")
        self.assertEqual((sti / "original.eml").read_bytes(), m.as_bytes())
        meta = json.loads((sti / "metadata.json").read_text())
        self.assertEqual((meta["gmail_id"], meta["thread_id"], meta["melding"]),
                         ("a1", "b2", str(m["Message-ID"])))
        self.assertEqual(svar.register.les(self.reg), [self.rad])
        self.assertIn("1 kjente", self.gmail(dict(g, label_ids=["UNREAD"]), "--lagre"))
        self.assertIn("endret innhold", self.gmail(self.pakke(brev(tekst="endring")), kode=1))
        (sti / "vedlegg-001.txt").write_bytes(b"endret")
        self.assertIn("arkivert vedlegg", self.gmail(g, kode=1))

    def test_gmail_utdrag(self):
        m = brev(vedlegg=False)
        g = dict(id="a1", thread_id="b2", opphav="Gmail full", mangler=["side 2"],
                 headers=[dict(name=k, value=str(v)) for k, v in m.items()],
                 tekst="Vedlagt følger kopi.\n> Send videre", vedlegg=[
                     dict(filename="../../test.txt", mime_type="text/plain", size=3,
                          base64_url_content="YWJj")])
        self.gmail(g, "--lagre", "--type", "Dokumentleveranse")
        sti, = self.root.glob("privat/arkivsvar/*")
        self.assertFalse((sti / "original.eml").exists())
        self.assertIn("ufullstendig", (self.f / "arkivsvar.md").read_text())
        self.assertEqual(json.loads((sti / "utdrag.json").read_text()), g)
        self.assertEqual((sti / "vedlegg-001.txt").read_bytes(), b"abc")
        self.assertIn("1 kjente", self.gmail(g))
        g["vedlegg"][0]["size"] = 4
        self.assertIn("ufullstendig", self.gmail(g, kode=1))

    def test_gmail_tråd_og_avgrensning(self):
        self.gmail(self.pakke(brev(tekst="Kvittering", vedlegg=False)), "--lagre")
        m = brev("2001/124")
        self.gmail(dict(self.pakke(m), id="a2"), "--lagre", kode=1)
        m.replace_header("Subject", "Svar")
        self.gmail(dict(self.pakke(m), id="a2", thread_id="ny"), "--lagre", kode=1)
        self.assertIn("1 nye", self.gmail(dict(self.pakke(m), id="a2"), "--lagre"))
        self.assertEqual(len(list(self.root.glob("privat/arkivsvar/*"))), 2)

    def test_gmail_eldre_import(self):
        m = brev()
        self.lag(m)
        self.kjør()
        self.assertIn("1 kjente", self.gmail(self.pakke(m), "--lagre"))
        self.assertIn("samme Message-ID", self.gmail(self.pakke(brev(tekst="Endring")), kode=1))

    def test_gmail_feil(self):
        for g in [self.pakke(brev(tekst="AB-02")), self.pakke(brev(fra="ukjent@example.org")),
                  dict(self.pakke(brev()), label_ids=["SENT"]), dict(self.pakke(brev()), raw="!"),
                  dict(self.pakke(brev()), thread_id=None)]:
            self.gmail(g, "--lagre", kode=1)
        self.assertFalse((self.root / "privat").exists())

    def test_gmail_to_prosjekter(self):
        nabo = self.root / "nabo"
        f = nabo / "forskning"
        f.mkdir(parents=True)
        svar.register.skriv(f / self.reg.name, [self.rad])
        konfig = self.root / ".config/norsk-slektsforskning/arkivprosjekter"
        konfig.parent.mkdir(parents=True)
        konfig.write_text(f"{self.root}\n{nabo}\n")
        for p in (nabo, self.root):
            ut = subprocess.check_output([sys.executable, str(SCRIPTS / "arkivsvar.py"), "--oversikt"],
                                         cwd=p, env=dict(os.environ, HOME=str(self.root)), text=True)
            self.assertEqual([len(json.loads(x)["saker"]) for x in ut.splitlines()], [1, 0])
        (f / self.logg.name).write_text(self.logg.read_text())
        self.assertIn("flere prosjekter", self.gmail(self.pakke(brev()), "--lagre", kode=1))
        self.assertFalse((self.root / "privat").exists())

    def test_svartyper(self):
        tekster = ("Kvittering", "Foreløpig svar", "Vi kan bekrefte",
                   "Vedlagt følger kopi", "Ingen treff", "Avslag", "Tilbud",
                   "Vi trenger flere opplysninger", "Uklart")
        self.assertEqual(len(tekster), len(svar.TYPER))
        for tekst, navn in zip(tekster, svar.TYPER):
            self.assertEqual(svar.svartype({}, tekst, True), navn)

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
