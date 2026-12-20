"""Installer prosjektroller for Codex fra felles rollebeskrivelser."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

ROT = Path(__file__).resolve().parents[1]


def hashtekst(s):
    return hashlib.sha256(s.encode()).hexdigest()


def rolle(fil):
    _, hode, tekst = fil.read_text(encoding="utf-8").split("---\n", 2)
    felt = dict(linje.split(": ", 1) for linje in hode.splitlines() if ": " in linje)
    if felt["name"] != fil.stem or not re.fullmatch("[a-z0-9-]+", fil.stem):
        raise ValueError(f"Ugyldig rollenavn i {fil}")
    instruks = ("Bruk norsk-slektsforskning. SKILL_DIR betyr mappen med aktiv SKILL.md. "
                "Følg prosjektets AGENTS.md og avtalte tilganger. "
                "Bare forskningsleder styrer nettleser. ")
    if "Write" not in felt["tools"].split(", "):
        instruks += "Les og rapporter uten å endre filer. "
    verdier = {"name": fil.stem, "description": json.loads(felt["description"]),
               "developer_instructions": instruks + tekst.replace("{{SKILL_DIR}}", "SKILL_DIR")}
    if "Write" not in felt["tools"].split(", "):
        verdier["sandbox_mode"] = "read-only"
    kropp = "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in verdier.items())
    return "# norsk-slektsforskning " + hashtekst(kropp) + "\n" + kropp


def installer(rot, skriv):
    if not rot.is_dir():
        raise ValueError("Prosjektmappen må finnes")
    mål = rot / ".codex" / "agents"
    regler = rot / "AGENTS.md"
    eldre = rot / "CLAUDE.md"
    if any(f.is_symlink() for f in (rot, mål.parent, mål, regler, eldre)):
        raise ValueError("Symbolsk lenke i prosjektoppsettet")
    endringer = {}
    if not regler.exists():
        bro = "Bruk $norsk-slektsforskning. Les siste status i forskning/ før nye oppslag.\n"
        if eldre.is_file():
            bro += ("Les CLAUDE.md for lokale forskningsregler og personvern. Bruk Codex-oppsettet "
                    "i references/codex.md i skillen for verktøy og roller.\n")
        endringer[regler] = "# Slektsforskning\n\n" + bro
    else:
        print("Beholder AGENTS.md. Kontroller at lokale forskningsregler er med.")
    for fil in sorted((ROT / "agents").glob("*.md")):
        ny = rolle(fil)
        sti = mål / (fil.stem + ".toml")
        if sti.is_symlink():
            raise ValueError(f"Symbolsk lenke {sti}")
        if sti.exists():
            før = sti.read_text(encoding="utf-8")
            if før == ny:
                continue
            hode, _, kropp = før.partition("\n")
            if hode != "# norsk-slektsforskning " + hashtekst(kropp):
                raise ValueError(f"Lokal fil beholdt. Avklar konflikt i {sti}")
        endringer[sti] = ny
    for sti, innhold in endringer.items():
        print("Oppdater" if sti.exists() else "Opprett", sti)
        if skriv:
            sti.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=sti.parent) as tmp:
                fil = Path(tmp) / "ny"
                fil.write_text(innhold, encoding="utf-8")
                fil.replace(sti)
    return len(endringer)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("handling", choices=("plan", "install", "kontroller"))
    p.add_argument("--prosjekt", type=Path, default=Path.cwd())
    a = p.parse_args()
    try:
        antall = installer(a.prosjekt.expanduser().absolute(), a.handling == "install")
        print(antall, "endringer")
        return int(a.handling == "kontroller" and antall > 0)
    except (OSError, KeyError, ValueError) as e:
        p.error(str(e))


if __name__ == "__main__":
    raise SystemExit(main())
