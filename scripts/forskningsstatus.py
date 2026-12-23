"""Avstem forskningsrunder, åpne spørsmål og Git-grener."""
import argparse
import json
from pathlib import Path

import re
import subprocess


def analyser(data):
    register = {}
    for rad in data["vurderinger"]:
        if any(type(rad[k]) is not int or not 0 <= rad[k] <= 4 for k in ("bevis", "identitet")):
            raise ValueError("Grad utenfor 0–4")
        if type(rad["runde"]) is not int or rad["runde"] < 0 or not rad["kilde"]:
            raise ValueError("Mangler runde eller kilde")
        register.setdefault(rad["id"], []).append(rad)
    aktive, konflikter, neste = {}, [], []
    for k, rader in register.items():
        nr = max(r["runde"] for r in rader)
        siste = [r for r in rader if r["runde"] == nr]
        aktive[k] = siste
        if len({(r["bevis"], r["identitet"]) for r in siste}) > 1:
            konflikter.append(k)
        neste.extend(r["neste"] for r in siste if r.get("neste"))
    gamle = [r for r in data.get("referanser", [])
             if r["id"] not in aktive or r["runde"] < aktive[r["id"]][0]["runde"]]
    return dict(aktive=aktive, konflikter=konflikter, kontroller=gamle,
                neste=neste, undersøkt=data.get("undersøkt", []))


def prosjekt(rot):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(rot), *args], text=True).splitlines()

    filer = []
    for p in (rot / "forskning").glob("status*.md"):
        m = re.search(r"runde-(\d+)", p.name)
        if m:
            filer.append((int(m[1]), p.name))
    grener = {}
    for ref in git("for-each-ref", "--no-merged=HEAD", "--format=%(refname)", "refs/remotes"):
        if not ref.endswith("/HEAD"):
            grener[ref] = git("diff", "--name-only", "HEAD..." + ref, "--", "forskning/")
    return dict(statusfiler=sorted(filer, reverse=True), grener=grener, commit=git("rev-parse", "HEAD")[0])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--prosjekt", type=Path)
    p.add_argument("--kontrollpunkt", type=Path)
    p.add_argument("--modus", choices=["oppstart", "konflikter", "avslutt"], default="oppstart")
    a = p.parse_args()
    data = json.loads(a.fil.read_text(encoding="utf-8"))
    resultat = analyser(data)
    if a.prosjekt:
        resultat.update(prosjekt(a.prosjekt))
    if a.kontrollpunkt:
        with a.kontrollpunkt.open("x", encoding="utf-8") as f:
            json.dump(dict(register=data, status=resultat), f, ensure_ascii=False, indent=2)
    if a.modus == "konflikter":
        resultat = {k: resultat[k] for k in ("kontroller", "konflikter")}
    print(json.dumps(resultat, ensure_ascii=False, indent=2))
    if a.modus == "avslutt" and (resultat["konflikter"] or resultat["kontroller"]):
        raise SystemExit(1)
