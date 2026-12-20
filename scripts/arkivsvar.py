#!/usr/bin/env python3
"""Les arkivsvar fra EML eller en dedikert IMAP-mappe. Uten --lagre skrives ingenting."""
import argparse
import fcntl
import hashlib
import imaplib
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

import arkivbestilling as register


GRENSE = 40 * 1024 * 1024
SAK = re.compile(r"(?<![\w/])(?:19|20)\d{2}/\d{1,10}(?!\d)")
DEL = re.compile(r"^### (AB-?\d+) · del (\d+)\b", re.M)
KVITTERING = re.compile(
    r"kvittering|automatisk svar|auto.reply|takk for (din )?henvendelse|takk for at du har tatt kontakt|"
    r"(har mottatt|bekrefter mottak av) (din |dine )?(henvendelse|bestilling|forespørsel)|"
    r"vi svarer deg så rask", re.I)
VENT = re.compile(
    r"avslag|ikke innvilget|mangler opplysninger|vi har mottatt|avslått|delvis|foreløpig|"
    r"betaling|kostnad|gebyr|tilbud|prisoverslag|"
    r"fullmakt|legitimasjon|trenger (vi )?mer|kan ikke|ettersend|vedlegg mangler", re.I)
SVAR = re.compile(r"vedlagt (følger|finner|oversendes|sender)|oversender (her |vedlagt )?(kopi|dokument)|"
                  r"vi har ikke funnet|ingen treff|innsyn (er )?innvilget", re.I)


def saker(logg, rader):
    """Les kun bekreftede deloppslag. Tvilstilfeller må rettes i sendeloggen."""
    tekst = logg.read_text(encoding="utf-8")
    kjente = {r["ID"] for r in rader}
    kobling = {}
    for avsnitt in re.split(r"(?=^#{1,3} )", tekst, flags=re.M):
        m = DEL.match(avsnitt)
        if not m:
            if avsnitt.startswith("### AB"):
                raise ValueError("Ugyldig deloverskrift i sendelogg")
            continue
        nummer = re.findall(r"\bsak\s+\*\*((?:19|20)\d{2}/\d+)\*\*", avsnitt, re.I)
        if (len(nummer) != 1 or nummer[0] in kobling or m.groups() in kobling.values()
                or m[1] not in kjente):
            raise ValueError(f"Kontroller saksnummer og del i {m.group()}")
        kobling[nummer[0]] = m.groups()
    if not kobling:
        raise ValueError("Fant ingen deloppslag med saksnummer i sendeloggen")
    return kobling


class LesbarHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tekst = []
        self.skjult = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "blockquote", "head"):
            self.skjult += 1
        elif tag in ("p", "div", "br", "li", "tr"):
            self.tekst.append("\n")

    def handle_endtag(self, tag):
        if tag in ("style", "script", "blockquote", "head"):
            self.skjult = max(0, self.skjult - 1)

    def handle_data(self, data):
        if not self.skjult:
            self.tekst.append(data)


def brevtekst(m):
    del_ = m.get_body(preferencelist=("plain", "html"))
    if del_ is None:
        return ""
    tekst = del_.get_content()
    if del_.get_content_type() == "text/html":
        vis = LesbarHTML()
        vis.feed(tekst)
        tekst = "".join(vis.tekst)
    return re.split(r"(?im)^\s*(?:>|Fra:|From:|On .+ wrote:|Den .+ skrev |-{3,}.*(?:original|opprinnelig))",
                    tekst, maxsplit=1)[0].strip()


def klassifiser(m, tekst, dokument):
    innhold = f"{m.get('Subject', '')}\n{tekst}"
    if KVITTERING.search(innhold):
        return "Kvittering"
    if m.get("Auto-Submitted", "no").lower() != "no" or VENT.search(innhold):
        return "Kontroller"
    if SVAR.search(tekst) and (dokument or re.search("vi har ikke funnet|ingen treff", tekst, re.I)):
        return "Mottatt"
    return "Kontroller"


def les_brev(raw, tillatt, kobling):
    m = BytesParser(policy=policy.default).parsebytes(raw)
    fra = m.get_all("From", [])
    if len(fra) != 1 or fra[0].defects or len(fra[0].addresses) != 1 or fra[0].addresses[0].addr_spec.lower() not in tillatt:
        raise ValueError("ukjent eller tvetydig avsender")
    tekst = brevtekst(m)
    nummer = set(SAK.findall(str(m.get("Subject", "")) + "\n" + tekst))
    if len(nummer) != 1 or not nummer.issubset(kobling):
        raise ValueError("mangler entydig kjent saksnummer")
    sak = nummer.pop()
    dato = getattr(m.get("Date"), "datetime", None)
    if len(m.get_all("Date", [])) != 1 or not dato or not dato.tzinfo:
        raise ValueError("mangler gyldig dato med tidssone")
    vedlegg = []
    for del_ in m.walk():
        if del_.is_multipart():
            continue
        if del_.get_content_disposition() == "attachment" or del_.get_filename():
            data = del_.get_payload(decode=True)
            if data is None or del_.defects:
                raise ValueError("skadet MIME-vedlegg")
            vedlegg.append((del_, data))
    dokument = any(p.get_content_disposition() == "attachment" and data
                   and p.get_content_type() in ("application/pdf", "text/plain", "image/png",
                                                "image/jpeg", "image/tiff") for p, data in vedlegg)
    info = dict(sak=sak, dato=dato.astimezone(ZoneInfo("Europe/Oslo")).date().isoformat(),
                melding=str(m.get("Message-ID", "")).strip(), sha256=hashlib.sha256(raw).hexdigest(),
                status=klassifiser(m, tekst, dokument), vedlegg=[])
    return info, tekst, vedlegg


def kommando(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ARKIV_IMAP_")}
    return subprocess.run(args, check=True, timeout=60, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL).stdout.decode("utf-8", "replace").strip()


def tekstuttrekk(fil, mime, ocr):
    if mime == "text/plain":
        return fil.read_text(encoding="utf-8-sig"), "tekst"
    if mime == "application/pdf":
        try:
            tekst = kommando("pdftotext", "-enc", "UTF-8", str(fil), "-")
        except FileNotFoundError:
            tekst = ""
        if tekst or not ocr:
            return tekst, "PDF-tekst"
        with tempfile.TemporaryDirectory(dir=fil.parent) as tmp:
            kommando("pdftoppm", "-scale-to", "2000", "-png", str(fil), tmp + "/side")
            sider = sorted(Path(tmp).glob("*.png"), key=lambda p: int(p.stem.split("-")[-1]))
            return "\n\f\n".join(kommando("tesseract", str(p), "stdout", "-l", ocr)
                                for p in sider), "OCR"
    if ocr and mime in ("image/png", "image/jpeg", "image/tiff"):
        return kommando("tesseract", str(fil), "stdout", "-l", ocr), "OCR"
    return "", "Manuell lesing"


def arkiver(rot, info, raw, tekst, vedlegg, ocr):
    rot.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=rot) as navn:
        sti = Path(navn)
        (sti / "original.eml").write_bytes(raw)
        (sti / "brev.txt").write_text(tekst, encoding="utf-8")
        for nr, (del_, data) in enumerate(vedlegg, 1):
            mime = del_.get_content_type()
            suffix = {"application/pdf": ".pdf", "image/png": ".png", "image/jpeg": ".jpg",
                      "image/tiff": ".tif", "text/plain": ".txt"}.get(mime, ".bin")
            fil = sti / f"vedlegg-{nr:03}{suffix}"
            fil.write_bytes(data)
            try:
                innhold, metode = tekstuttrekk(fil, mime, ocr)
            except (OSError, UnicodeError, subprocess.SubprocessError):
                innhold, metode = "", "Manuell lesing"
            if innhold.strip():
                fil.with_suffix(".utdrag.txt").write_text(innhold, encoding="utf-8")
            info["vedlegg"].append(dict(fil=fil.name, navn=del_.get_filename(), mime=mime,
                                        sha256=hashlib.sha256(data).hexdigest(),
                                        uttrekk=metode if innhold.strip() else "Manuell lesing"))
        (sti / "metadata.json").write_text(json.dumps(info, ensure_ascii=False, indent=2)+"\n",
                                           encoding="utf-8")
        sti.rename(rot / info["sha256"])


def oppdater(fil, data):
    if fil.exists() and fil.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=fil.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, fil)


def avstem(fil, rader, kobling, logg):
    rapportfil = fil.with_name("arkivsvar.md")
    tittel = "# Arkivsvar · automatisk mottakslogg"
    if rapportfil.exists() and not rapportfil.read_text(encoding="utf-8").startswith(tittel):
        raise ValueError("Eksisterende arkivsvar.md er ikke en generert rapport")
    deler = defaultdict(list)
    rapport = [tittel, "",
               "Kontroller originaler og maskinuttrekk i privat/arkivsvar før kildeføring.", "",
               "| Del | Sak | Dato | Vurdering | Vedlegg / manuell lesing | SHA-256 (start) |",
               "|---|---|---|---|---|---|"]
    for x in sorted(logg, key=lambda x: (x["dato"], x["sha256"])):
        delnavn = kobling[x["sak"]]
        if x["status"] == "Mottatt":
            deler[delnavn].append(x["dato"])
        antall = len(x["vedlegg"])
        manuell = sum(v["uttrekk"] == "Manuell lesing" for v in x["vedlegg"])
        rapport.append(f"| {delnavn[0] + ' · del ' + delnavn[1]} | {x['sak']} | {x['dato']} | {x['status']} | "
                       f"{antall} / {manuell} | {x['sha256'][:12]} |")
    for r in rader:
        krav = [d for d in kobling.values() if d[0] == r["ID"]]
        if krav and all(deler[d] for d in krav) and r["Status"] in ("Sendt", "Avventer svar", "Bestilt"):
            r["Status"] = "Mottatt"
            r["Dato besvart"] = r["Dato besvart"] or max(min(deler[d]) for d in krav)
    with tempfile.TemporaryDirectory(dir=fil.parent) as tmp:
        kopi = Path(tmp) / fil.name
        register.skriv(kopi, rader)
        if sorted(register.les(fil), key=lambda r: r["ID"]) != rader:
            oppdater(fil, kopi.read_bytes())
    oppdater(rapportfil, ("\n".join(rapport)+"\n").encode())


def hent(args):
    if args.eml:
        for p in sorted(args.eml.iterdir()) if args.eml.is_dir() else [args.eml]:
            if p.is_file() and not p.is_symlink() and p.suffix.lower() == ".eml":
                yield p.read_bytes() if p.stat().st_size <= GRENSE else b""
        return
    with imaplib.IMAP4_SSL(args.imap, ssl_context=ssl.create_default_context(), timeout=30) as klient:
        klient.login(os.environ["ARKIV_IMAP_BRUKER"], os.environ["ARKIV_IMAP_PASSORD"])
        if klient.select(args.mappe, readonly=True)[0] != "OK":
            raise ValueError("IMAP-mappen kunne ikke åpnes")
        ok, treff = klient.uid("SEARCH", None, "ALL")
        if ok != "OK":
            raise ValueError("IMAP-søk feilet")
        for uid in treff[0].split():
            ok, size = klient.uid("FETCH", uid, "(RFC822.SIZE)")
            m = re.search(rb"RFC822.SIZE (\d+)", size[0]) if ok == "OK" and size and size[0] else None
            if not m:
                raise ValueError("Meldingsstørrelse mangler")
            if int(m[1]) > GRENSE:
                yield b""
                continue
            ok, svar = klient.uid("FETCH", uid, "(BODY.PEEK[])")
            if ok != "OK" or not svar or not isinstance(svar[0], tuple):
                raise ValueError("IMAP-henting feilet")
            yield svar[0][1]


def behandle(args, fil):
    rader = register.les(fil)
    feil = register.sjekk(fil, rader)
    if feil:
        raise ValueError("\n".join(feil))
    kobling = saker(fil.with_name("arkiv-sendelogg.md"), rader)
    rot = args.prosjekt / "privat" / "arkivsvar"
    if rot.resolve() != rot.absolute():
        raise ValueError("Privatarkivet kan ikke være en symbolsk lenke")
    logg = {}
    meldinger = set()
    for p in rot.glob("*/metadata.json"):
        if not re.fullmatch("[0-9a-f]{64}", p.parent.name):
            continue
        x = json.loads(p.read_text(encoding="utf-8"))
        if (list(kobling.get(x["sak"], ())) != x["del"] or p.parent.name != x["sha256"]
                or hashlib.sha256((p.parent / "original.eml").read_bytes()).hexdigest() != x["sha256"]):
            raise ValueError("Kontroller arkivert melding mot sendeloggen")
        logg[x["sha256"]] = x
        if x["melding"]:
            meldinger.add(x["melding"])
    datoer = {r["ID"]: r["Dato sendt"] for r in rader}
    nye = duplikat = avvist = 0
    for nr, raw in enumerate(hent(args), 1):
        if hashlib.sha256(raw).hexdigest() in logg:
            duplikat += 1
            continue
        try:
            if not raw or len(raw) > GRENSE:
                raise ValueError("tom melding eller over 40 MiB")
            info, tekst, vedlegg = les_brev(raw, args.fra, kobling)
            if info["dato"] > datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat():
                raise ValueError("meldingsdato i framtiden")
            delnavn = kobling[info["sak"]]
            info["del"] = list(delnavn)
            if info["dato"] < datoer[delnavn[0]]:
                raise ValueError("meldingen er eldre enn innsendingen")
            if info["melding"] and info["melding"] in meldinger:
                raise ValueError("samme Message-ID med forskjellig innhold")
        except (ValueError, LookupError, TypeError, RecursionError) as e:
            print(f"Melding {nr} ikke importert: {e}", file=sys.stderr)
            avvist += 1
            continue
        print(delnavn[0] + ' · del ' + delnavn[1], info["sak"], info["status"], len(vedlegg), "vedlegg")
        if args.lagre:
            arkiver(rot, info, raw, tekst, vedlegg, args.ocr)
        logg[info["sha256"]] = info
        if info["melding"]:
            meldinger.add(info["melding"])
        nye += 1
    if args.lagre and logg:
        if register.les(fil) != rader:
            raise ValueError("Registeret er endret under import. Kjør ny kontroll.")
        avstem(fil, rader, kobling, logg.values())
    print("Lagret" if args.lagre else "Tørrkjøring", nye, "nye,", duplikat, "kjente,", avvist, "avvist")
    return 1 if avvist else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prosjekt", type=Path, default=Path.cwd())
    kilde = parser.add_mutually_exclusive_group(required=True)
    kilde.add_argument("--eml", type=Path, help="Én .eml-fil eller en mappe")
    kilde.add_argument("--imap", help="IMAP-vert med TLS, port 993")
    parser.add_argument("--mappe", help="Dedikert IMAP-mappe med arkivsvar")
    parser.add_argument("--fra", action="append", required=True, type=str.lower, help="Tillatt e-postadresse")
    parser.add_argument("--lagre", action="store_true")
    parser.add_argument("--ocr", metavar="SPRÅK", help="Lokalt Tesseract-språk, f.eks. nor")
    args = parser.parse_args()
    if args.imap and (not args.mappe or args.mappe.strip(' "').upper() == "INBOX"):
        parser.error("Oppgi en egen IMAP-mappe med --mappe")
    if args.eml and not (args.eml.is_dir() or (args.eml.is_file() and args.eml.suffix.lower() == ".eml")):
        parser.error("Velg en eksisterende EML-fil eller mappe")
    if args.ocr and not re.fullmatch("[a-zA-Z_+]+", args.ocr):
        parser.error("Ugyldig OCR-språk")
    args.prosjekt = args.prosjekt.resolve()
    fil = args.prosjekt / "forskning" / "arkivbestillinger.csv"
    os.umask(0o077)
    try:
        fd = os.open(fil.parent, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return behandle(args, fil)
        finally:
            os.close(fd)
    except (ValueError, OSError, KeyError, imaplib.IMAP4.error) as e:
        sys.exit(f"Avbrutt: {e}")


if __name__ == "__main__":
    sys.exit(main())
