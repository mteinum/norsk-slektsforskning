"""Kontroller blindlesning og sammenlign håndskrift med kontrolltegn."""
import argparse
import json
from pathlib import Path

from collections import defaultdict


def analyser(data):
    bank = {t["id"]: t for t in data["tegn"]}
    if len(bank) != len(data["tegn"]):
        raise ValueError("Duplisert tegn")
    grupper = defaultdict(list)
    mål = []
    sett = set()
    for s in data["svar"]:
        nøkkel = s["leser"], s["id"]
        if nøkkel in sett or not 0 <= s.get("sikkerhet", 0) <= 100:
            raise ValueError("Duplikat eller feil sikkerhet")
        sett.add(nøkkel)
        t = bank[s["id"]]
        if not t.get("fasit"):
            mål.append(s)
        else:
            grupper[s["leser"], t["hånd"], t["skrift"]].append((t["fasit"], s))
    kontroll = []
    for (leser, hånd, skrift), svar in grupper.items():
        feil = [[f, s["svar"], s.get("sikkerhet")] for f, s in svar if f != s["svar"]]
        kontroll.append(dict(leser=leser, hånd=hånd, skrift=skrift, feil=feil,
                              rette=len(svar)-len(feil), antall=len(svar)))
    return {"kontroll": kontroll, "uavklart": mål}


def plansje(data, fil, ut):
    from PIL import Image, ImageOps
    import random
    import csv

    if ut.exists():
        raise ValueError("Velg en ny mappe")
    rader = data["tegn"][:]
    random.SystemRandom().shuffle(rader)
    bilder = []
    for t in rader:
        if t["skrift"] == "signatur" and t.get("egenhendig") is not True:
            raise ValueError("Bare bekreftet egenhendig signatur")
        with Image.open(fil.parent / t["bilde"]) as im:
            bilder.append(ImageOps.exif_transpose(im).convert("RGB"))
    ut.mkdir(mode=0o700)
    with (ut / "fasit.csv").open("w", newline="", encoding="utf-8") as f:
        for i, t in enumerate(rader, 1):
            csv.writer(f).writerow([i, t["id"]])
    bilder[0].save(ut / "leseark.pdf", save_all=True, append_images=bilder[1:], resolution=150)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--plansje", type=Path)
    a = p.parse_args()
    sak = json.loads(a.fil.read_text(encoding="utf-8"))
    if a.plansje:
        plansje(sak, a.fil, a.plansje)
    else:
        print(json.dumps(analyser(sak), ensure_ascii=False, indent=2))
