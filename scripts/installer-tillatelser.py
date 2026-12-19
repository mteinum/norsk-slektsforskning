#!/usr/bin/env python3
"""Planlegg og installer lokale Claude Code-regler for ett slektsprosjekt."""
import argparse
import json
from fnmatch import fnmatchcase
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SKRIPT = Path(__file__).resolve().parent
VERTER = """digitalarkivet.no www.digitalarkivet.no media.digitalarkivet.no nye.digitalarkivet.no
nb.no www.nb.no api.nb.no arkivportalen.no www.arkivportalen.no
riksarkivet.se sok.riksarkivet.se hiski.genealogia.fi finna.fi www.finna.fi api.finna.fi
astia.narc.fi digitaltmuseum.no www.digitaltmuseum.no""".split()
SØK = """da-q.sh da-person.sh nb-treff.py nb-avis.py nb-bok-sok.py nb-avis-periode.py
nb-alto-rundt.py nb-omraade.py kirkekalender.py""".split()


def profil(rot):
    for sti in (rot, SKRIPT):
        if not re.fullmatch(r"[\w./-]+", str(sti)):
            raise ValueError("Bruk en sti uten mellomrom eller spesialtegn i Bash-reglene.")
    tillat = ["WebSearch"] + [f"WebFetch(domain:{v})" for v in VERTER]
    for navn in SØK + ["arkivjobb.py", "arkivbilde.py"]:
        fil = SKRIPT / navn
        if fil.is_symlink() or not fil.is_file():
            raise ValueError(f"Mangler vanlig skriptfil: {navn}")
        if navn in SØK:
            prefiks = "python3 " if navn.endswith(".py") else ""
            tillat.append(f"Bash({prefiks}{fil} *)")
    tillat.extend([f"Bash(python3 -I {SKRIPT}/arkivjobb.py {rot} *)",
                   "Bash(python3 -m unittest discover -s tests)"])
    return {"allow": tillat,
            "ask": ["Bash(git push *)", "Bash(git * push)", "Bash(git * push *)",
                    "Edit(./.claude/settings.json)", "Edit(./.claude/settings.local.json)"]}


def unike(par):
    data = {}
    for k, v in par:
        if k in data:
            raise ValueError("Duplisert JSON-nøkkel. Rett fila manuelt.")
        data[k] = v
    return data


def les(fil):
    if fil.is_symlink():
        raise ValueError("Innstillingsfila kan ikke være en symbolsk lenke.")
    rå = fil.read_bytes() if fil.exists() else None
    data = {} if rå is None else json.loads(rå, object_pairs_hook=unike)
    if not isinstance(data, dict) or not isinstance(data.get("permissions", {}), dict):
        raise ValueError(f"Ugyldig struktur i {fil.name}")
    regler = data.get("permissions", {})
    for felt in ("allow", "ask", "deny"):
        verdi = regler.get(felt, [])
        if not isinstance(verdi, list) or not all(isinstance(x, str) for x in verdi):
            raise ValueError(f"Ugyldig permissions.{felt} i {fil.name}")
    return rå, data


def skriv(fil, rå, data):
    tekst = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    fil.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=fil.parent, delete=False) as tmp:
        sti = Path(tmp.name)
    try:
        sti.write_text(tekst, encoding="utf-8")
        if les(fil)[0] != rå:
            raise ValueError("Lokale innstillinger ble endret. Kjør plan igjen.")
        os.replace(sti, fil)
    finally:
        sti.unlink(missing_ok=True)


def dekket(regel, sperrer):
    verktøy = regel.split("(")[0]
    if regel in sperrer or verktøy in sperrer or f"{verktøy}(*)" in sperrer:
        return True
    if verktøy == "WebFetch":
        return any(fnmatchcase(regel, mønster) for mønster in sperrer)
    return False


def kjør(rot, valg):
    mappe = rot / ".claude"
    if not rot.is_dir() or mappe.is_symlink() or rot == Path.home().resolve() or rot == rot.parent:
        raise ValueError("Velg en eksisterende prosjektmappe med lokal .claude-mappe.")
    fil = mappe / "settings.local.json"
    if any((d / ".git").exists() for d in (rot, *rot.parents)):
        sporet = subprocess.check_output(["git", "ls-files", "--", ".claude/settings.local.json"], cwd=rot)
        if sporet:
            raise ValueError("settings.local.json er sporet i Git. Ingen installasjon.")
        if subprocess.run(["git", "check-ignore", "-q", ".claude/settings.local.json"], cwd=rot).returncode:
            print("Merk: legg .claude/settings.local.json i .gitignore før du legger til filer i Git.")
    rå, data = les(fil)
    felles = les(mappe / "settings.json")[1].get("permissions", {})
    lokale = data.setdefault("permissions", {})

    def alle(felt):
        return set(felles.get(felt, []) + lokale.get(felt, []))

    print(f"Mål: {fil}")
    mangler = 0
    for felt, regler in profil(rot).items():
        for regel in regler:
            if regel in alle(felt):
                if valg == "status":
                    print("finnes", felt, regel)
                continue
            if dekket(regel, alle("deny")) or (felt == "allow" and dekket(regel, alle("ask"))):
                print("beholder strengere regel", regel)
                continue
            print("+", felt, regel)
            lokale.setdefault(felt, []).append(regel)
            mangler += 1
    if valg == "install" and mangler:
        skriv(fil, rå, data)
        print(f"La til {mangler} regler.")
    else:
        print(f"Manglende regler: {mangler}. Ingen filer endret.")
    return 1 if valg == "kontroller" and mangler else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("valg", nargs="?", choices=["plan", "install", "status", "kontroller"], default="plan")
    p.add_argument("--prosjekt", type=Path, required=True)
    args = p.parse_args()
    try:
        sys.exit(kjør(args.prosjekt.resolve(), args.valg))
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print(f"Stopp: {e}", file=sys.stderr)
        sys.exit(2)
