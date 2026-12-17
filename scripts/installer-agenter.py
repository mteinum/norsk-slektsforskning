#!/usr/bin/env python3
"""Installer, oppdater og sammenlign spesialistagentene (agents/*.md) i et prosjekt eller for brukeren.

  installer-agenter.py plan     --prosjekt DIR        # tørrkjøring (standard): hva ville skjedd
  installer-agenter.py install  --prosjekt DIR        # installer nye, oppdater uendrede
  installer-agenter.py diff     --prosjekt DIR [NAVN] # vis forskjeller mot kildeversjonen
  installer-agenter.py status   --prosjekt DIR
  installer-agenter.py godta    --prosjekt DIR NAVN  # etter manuell fletting: godta dagens fil som lokal versjon
  installer-agenter.py kontroller --prosjekt DIR      # frontmatter, verktøy, modeller, stier som finnes
  --bruker i stedet for --prosjekt bruker ~/.claude/agents (valgfritt; ikke standard)
  --skill-dir DIR  sti som settes inn for {{SKILL_DIR}} (standard: dette repoet)
  --force          overskriv lokalt endrede filer (det lages alltid en .bak-kopi først)

Sikker håndtering:
- Manifestet `.claude/agents/.norsk-slektsforskning.json` lagrer kontrollsummen til det som sist ble
  installert. En fil som avviker fra manifestet, er lokalt endret og overskrives ikke uten --force.
- En fil med samme navn som ikke er installert av dette verktøyet, er en konflikt og røres ikke.
- Manifestet lagrer også kontrollsummen til kildeversjonen. En lokalt tilpasset fil er ikke en
  konflikt så lenge kilden ikke er endret siden; den beholdes stille («lokal tilpasning»).
- Etter manuell fletting av `.md.ny`: kjør `godta NAVN`. Da blir dagens fil registrert som lokal
  versjon av gjeldende kilde, og `.md.ny` fjernes.
- Nye kildeversjoner av endrede filer legges ved siden av som `<navn>.md.ny` slik at de kan flettes
  manuelt (`.ny` leses ikke av Claude Code, som bare leser `.md`).
Avslutningskode: 0 ok, 1 konflikter (plan/install), 2 feil.
"""
import argparse, difflib, hashlib, json, os, shutil, sys

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KILDE = os.path.join(ROT, "agents")
MANIFEST = ".norsk-slektsforskning.json"


def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def kildeagenter(skill_dir):
    ut = {}
    for f in sorted(os.listdir(KILDE)):
        if f.endswith(".md"):
            t = open(os.path.join(KILDE, f), encoding="utf-8").read()
            ut[f[:-3]] = t.replace("{{SKILL_DIR}}", skill_dir)
    return ut


def målmappe(a):
    if a.bruker:
        return os.path.expanduser("~/.claude/agents")
    return os.path.join(os.path.abspath(a.prosjekt), ".claude", "agents")


def les_manifest(m):
    p = os.path.join(m, MANIFEST)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"agenter": {}}


def plan(m, agenter):
    man = les_manifest(m)["agenter"]
    rader = []
    for navn, ny in agenter.items():
        sti = os.path.join(m, navn + ".md")
        if not os.path.exists(sti):
            rader.append((navn, "ny"))
            continue
        nå = open(sti, encoding="utf-8").read()
        if nå == ny:
            rader.append((navn, "oppdatert"))
        elif navn not in man:
            rader.append((navn, "konflikt: fremmed fil med samme navn"))
        else:
            inst = man[navn]["sha256"]
            kilde = man[navn].get("kilde_sha256", inst)
            if kilde == sha(ny):
                rader.append((navn, "lokal tilpasning"))          # kilden er uendret; behold
            elif sha(nå) == inst and inst == kilde:
                rader.append((navn, "oppdateres"))                # urørt kildeversjon; ta ny
            else:
                rader.append((navn, "konflikt: lokalt endret"))
    return rader


def installer(m, agenter, force=False):
    os.makedirs(m, exist_ok=True)
    manifest = les_manifest(m)
    rader = plan(m, agenter)
    ut = []
    for navn, status in rader:
        sti = os.path.join(m, navn + ".md")
        ny = agenter[navn]
        if status in ("ny", "oppdateres") or (status.startswith("konflikt") and force):
            if os.path.exists(sti) and status.startswith("konflikt"):
                shutil.copyfile(sti, sti + ".bak")
            with open(sti, "w", encoding="utf-8") as f:
                f.write(ny)
            manifest["agenter"][navn] = {"sha256": sha(ny), "kilde_sha256": sha(ny)}
            ut.append((navn, "installert" if status == "ny" else "oppdatert" if status == "oppdateres" else "overskrevet (backup .bak)"))
        elif status == "oppdatert":
            manifest["agenter"][navn] = {"sha256": sha(ny), "kilde_sha256": sha(ny)}
            ut.append((navn, "uendret"))
        elif status == "lokal tilpasning":
            ut.append((navn, "lokal tilpasning beholdt"))
        else:
            with open(sti + ".ny", "w", encoding="utf-8") as f:
                f.write(ny)
            ut.append((navn, status + " (ny versjon i " + navn + ".md.ny)"))
    manifest["agenter"] = dict(sorted(manifest["agenter"].items()))
    with open(os.path.join(m, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return ut


def godta(m, agenter, navn):
    sti = os.path.join(m, navn + ".md")
    if navn not in agenter or not os.path.exists(sti):
        raise SystemExit(f"finner ikke {navn}")
    manifest = les_manifest(m)
    manifest["agenter"][navn] = {"sha256": sha(open(sti, encoding="utf-8").read()), "kilde_sha256": sha(agenter[navn])}
    if os.path.exists(sti + ".ny"):
        os.remove(sti + ".ny")
    with open(os.path.join(m, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(dict(manifest, agenter=dict(sorted(manifest["agenter"].items()))), f, ensure_ascii=False, indent=1)
        f.write("\n")


MODELLER = {"sonnet", "opus", "haiku", "fable", "inherit"}
VERKTØY = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "NotebookEdit", "WebFetch", "WebSearch",
           "TodoWrite", "Skill", "ToolSearch", "Monitor", "TaskStop", "SendMessage", "LSP"}


def kontroller(m):
    """Kontroll av installerte agenter (Claude Code har ingen dokumentert validator for subagenter)."""
    import re
    feil = []
    for f in sorted(os.listdir(m)) if os.path.isdir(m) else []:
        if not f.endswith(".md"):
            continue
        t = open(os.path.join(m, f), encoding="utf-8").read()
        fm = re.match(r"^---\n(.*?)\n---\n", t, re.S)
        if not fm:
            feil.append(f"{f}: mangler frontmatter"); continue
        felt = {}
        for linje in fm.group(1).splitlines():
            k, sep, v = linje.partition(": ")
            if not sep:
                feil.append(f"{f}: ugyldig linje {linje!r}"); continue
            v = v.strip()
            if v.startswith('"') and v.endswith('"'):
                v = v[1:-1]
            elif ": " in v:
                feil.append(f"{f}: {k} må stå i anførselstegn")
            felt[k] = v
        if felt.get("name") != f[:-3]:
            feil.append(f"{f}: name ({felt.get('name')}) ulik filnavn")
        if felt.get("model") and felt["model"] not in MODELLER and not felt["model"].startswith("claude-"):
            feil.append(f"{f}: ukjent modell {felt['model']}")
        ukjent = {x.strip() for x in felt.get("tools", "").split(",") if x.strip()} - VERKTØY
        if ukjent:
            feil.append(f"{f}: ukjente verktøy {sorted(ukjent)}")
        if "{{SKILL_DIR}}" in t:
            feil.append(f"{f}: uerstattet {{{{SKILL_DIR}}}}")
        for sti in re.findall(r"`(/[^`\s]+)`", t):
            if not os.path.exists(sti):
                feil.append(f"{f}: stien finnes ikke på denne maskinen: {sti}")
    return feil


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("kommando", choices=["plan", "install", "diff", "status", "godta", "kontroller"], nargs="?", default="plan")
    a.add_argument("navn", nargs="?")
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--prosjekt")
    g.add_argument("--bruker", action="store_true")
    a.add_argument("--skill-dir", default=ROT)
    a.add_argument("--force", action="store_true")
    x = a.parse_args(argv)
    m = målmappe(x)
    agenter = kildeagenter(os.path.abspath(os.path.expanduser(x.skill_dir)))
    if x.kommando == "godta":
        godta(m, agenter, x.navn); print(f"{x.navn}: godtatt som lokal versjon"); return 0
    if x.kommando == "kontroller":
        feil = kontroller(m)
        print("\n".join(feil) or "ok"); return 1 if feil else 0
    if x.kommando in ("plan", "status"):
        rader = plan(m, agenter)
        for navn, s in rader:
            print(f"{navn:24} {s}")
        return 1 if any(s.startswith("konflikt") for _, s in rader) else 0
    if x.kommando == "diff":
        for navn, ny in agenter.items():
            if x.navn and navn != x.navn:
                continue
            sti = os.path.join(m, navn + ".md")
            gammel = open(sti, encoding="utf-8").read() if os.path.exists(sti) else ""
            sys.stdout.writelines(difflib.unified_diff(gammel.splitlines(True), ny.splitlines(True),
                                                       f"installert/{navn}.md", f"kilde/{navn}.md"))
        return 0
    ut = installer(m, agenter, x.force)
    for navn, s in ut:
        print(f"{navn:24} {s}")
    return 1 if any(s.startswith("konflikt") for _, s in ut) else 0


if __name__ == "__main__":
    sys.exit(main())
