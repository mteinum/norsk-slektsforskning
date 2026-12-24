"""Mål lokal lesing av historisk håndskrift mot avskriftene i et kurshefte."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from statistics import median
from time import perf_counter

import utdrag


SHA256 = "bdb932d26964a08b8e83ddd822fc232c1ea22226cd1eac3569e6a00d6afdada3"
FASIT_SHA256 = "3f671d91e661a9206f128549896a8c83541cf9007017485503543d437380924b"
DIREKTE = (
    "Dette er dansk-norsk gotisk håndskrift. Gjengi kun teksten i bildet ordrett "
    "med opprinnelig tegnsetting og stavemåte. Stopp etter siste synlige ord."
)
INSTRUKS = (
    "Skriv av den dansk-norske gotiske håndskriften i bildet så ordrett du kan. "
    "Behold navn, datoer, forkortelser og gammel stavemåte. Skriv [?] der du "
    "ikke kan lese et ord. Ikke gjett. Gi bare avskriften uten kommentarer."
)
# ID, PDF-side, bildeutsnitt, linjer fra pdftotext -raw, ordindekser for
# fornavn og intervall for datouttrykk. Alle indeksene er nullbaserte.
UTSNITT = [
    ("15", 15, "835x171+0+0", (2, 5), [6], (1, 3)),
    ("17", 17, "768x292+0+0", (1, 6), [15, 21, 37], (3, 5)),
    ("18", 18, "894x202+0+0", (1, 7), [], None),
    ("19", 19, "652x187+270+218", (2, 7), [8, 10, 18, 30, 32, 41], None),
    ("20a", 20, "440x252+536+0", (1, 6), [5, 10, 13, 16], (0, 4)),
    ("20b", 20, "440x342+536+252", (6, 14), [4, 10, 18, 34, 36], None),
    ("23", 23, "780x210+0+0", (1, 7), [7, 8], None),
]
# Små felt i de samme utsnittene, med ordintervaller i kursavskriften.
FELT = [
    ("15", "282x78+0+0", 0, 3),
    ("17", "511x63+0+0", 0, 5),
    ("17", "353x43+141+78", 15, 17),
    ("18", "203x42+673+16", 5, 6),
    ("19", "118x47+405+0", 8, 9),
    ("19", "164x60+17+101", 30, 32),
    ("20a", "206x65+0+0", 0, 4),
    ("20a", "204x56+189+101", 10, 12),
    ("20a", "346x59+0+193", 16, 18),
    ("20b", "76x58+348+0", 4, 5),
    ("20b", "184x61+0+268", 34, 36),
    ("23", "244x46+524+0", 7, 9),
]


def ordliste(tekst):
    return re.findall(r"[^\W_]+", tekst.casefold())


def avskrift(linjer, side, intervall):
    tekst = " ".join(linjer[slice(*intervall)])
    # Fjern forklaringer, reparer sammenlimte PDF-ord og ett linjeskift.
    tekst = re.sub(r"\([^)]+\)", "", tekst).removesuffix(" Parentes")
    for feil, rett in [("ErAn", "Er An"), ("HoltisAr", "Holtis Ar"),
                       ("afdødeAnne", "afdøde Anne"), ("ThorisAd", "Thoris Ad"),
                       ("Lud- vig", "Ludvig"), ("61Art", "61 Art")]:
        tekst = tekst.replace(feil, rett)
    if side == 19:  # Venstre marg og starten av overskriften er utenfor bildet.
        tekst = tekst.removeprefix("Dom: VI te ")
    return ordliste(tekst)


def eksempler(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Ukjent PDF. Hent kursheftet som er lenket i README.")
    sider = subprocess.check_output(
        ["pdftotext", "-enc", "UTF-8", "-raw", str(pdf), "-"]
    ).decode().split("\f")
    with tempfile.TemporaryDirectory() as mappe:
        for id_, side, felt, linjer, navn, dato in UTSNITT:
            prefiks = Path(mappe) / str(side)
            bilde = Path(f"{prefiks}-000.png")
            if not bilde.exists():
                subprocess.run(["pdfimages", "-f", str(side), "-l", str(side),
                                "-png", str(pdf), str(prefiks)], check=True)
            png = subprocess.check_output(
                ["magick", str(bilde), "-crop", felt, "+repage", "-strip", "png:-"])
            fasit = avskrift(sider[side-1].strip().splitlines(), side, linjer)
            yield id_, png, fasit, [fasit[i] for i in navn], fasit[slice(*dato)] if dato else []


def enkeltfelt(saker):
    oppslag = {rad[0]: rad for rad in saker}
    for i, (id_, felt, fra, til) in enumerate(FELT, 1):
        _, bilde, fasit, navn, dato = oppslag[id_]
        png = subprocess.check_output(
            ["magick", "png:-", "-crop", felt, "+repage", "-resize", "x140",
             "-bordercolor", "white", "-border", "15", "-strip", "png:-"], input=bilde)
        ord_ = fasit[fra:til]
        yield f"F{i:02}", png, ord_, [n for n in navn if n in ord_], dato if fra == 0 else []


def les(modell, png, modus):
    if modell == "tesseract":
        start = perf_counter()
        svar = subprocess.check_output(
            ["tesseract", "stdin", "stdout", "-l", "nor", "--psm",
             "7" if modus == "felt" else "6"], input=png)
        return svar.decode(), perf_counter() - start
    instruks = INSTRUKS if modus == "forsiktig" else DIREKTE
    return utdrag.svar(instruks, "Skriv av bildet.", 48 if modus == "felt" else 512, bilde=png)


def vurder(fasit, navn, dato, svar):
    lest = ordliste(svar)
    referanse = "".join(fasit)
    feil = utdrag.avstand(referanse, "".join(lest))
    datotreff = bool(dato) and any(lest[i:i+len(dato)] == dato for i in range(len(lest)))
    return (feil, len(referanse), sum(n in lest for n in navn), len(navn),
            int(datotreff), int(bool(dato)))


def testsett(pdf):
    saker = list(eksempler(pdf.resolve()))
    tekst = "\n".join(" ".join(rad[2]) for rad in saker)
    if hashlib.sha256(tekst.encode()).hexdigest() != FASIT_SHA256:
        raise ValueError("Avskriften avviker. Kontroller pdftotext og linjeinndeling.")
    return saker


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    p.add_argument("--modell", choices=["tesseract", "gemma4:12b", "qwen3.5:4b"],
                   default="tesseract")
    p.add_argument("--vis", action="store_true", help="Vis også leseforslagene")
    p.add_argument("--modus", choices=["direkte", "forsiktig", "felt"], default="direkte")
    valg = p.parse_args()
    saker = testsett(valg.pdf)
    if valg.modus == "felt":
        saker = list(enkeltfelt(saker))
    if valg.modell != "tesseract":
        utdrag.TEKST = valg.modell
        utdrag.sjekk(valg.modell)
        utdrag.svar("Svar med ett ord.", "Skriv ok.", 10)
    resultater, tider = [], []
    print("ID feil tegn navnetreff navn datotreff datoer sekunder",
          "leseforslag" if valg.vis else "")
    for id_, png, fasit, navn, dato in saker:
        svar, sek = les(valg.modell, png, valg.modus)
        rad = vurder(fasit, navn, dato, svar)
        print(id_, *rad, round(sek, 3), json.dumps(svar, ensure_ascii=False)
              if valg.vis else "", flush=True)
        resultater.append(rad)
        tider.append(sek)
    feil, tegn, treff, navn, dato, antall = map(sum, zip(*resultater))
    print(valg.modell, valg.modus, f"tegnfeil {feil}/{tegn} ({feil/tegn:.1%})",
          f"fornavn {treff}/{navn}", f"datouttrykk {dato}/{antall}",
          f"eksakt {sum(r[0] == 0 for r in resultater)}/{len(saker)}",
          "median s", round(median(tider), 2))


if __name__ == "__main__":
    main()
