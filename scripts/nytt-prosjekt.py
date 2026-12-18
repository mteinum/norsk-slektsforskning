"""Forbered et nytt lokalt slektsprosjekt. Vis plan som standard."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

SKRIPT = Path(__file__).resolve().parent
FILER = {
    ".gitignore": """privat/
kildecache/
oppdrag/
.claude/settings.local.json
__pycache__/
*.privat.*
""",
    "README.md": """# Familiehistorie

Start Claude fra denne mappen. Velg ett spørsmål om en avdød person.
Før søkeomfang og kilder i forskning/. Kontroller Git-status før hver commit.
Kjør `python3 -m unittest discover -s tests` for å kontrollere privatmappen.
""",
    "CLAUDE.md": """# Forskningsledelse

Bruk norsk-slektsforskning. Les forskning/status.md og forskning/kildetilganger.md ved oppstart.
Start sparsomt med ett spørsmål. Kontroller kildecachen før nye oppslag.
Hold eksterne hypoteser utenfor første søk. Skill kildens ord, identitet og konklusjon.
Bare hovedagenten styrer en godkjent nettleser. Bare hovedagenten integrerer funn.
Bruk fagfelle ved nye aner og data-auditor før sluttstatus og bokcommit.
Noter siste bilde, hull og neste oppslag. Vent med bokbygging til den er bestilt.

Ingen søk på levende personer. Hold private opplysninger i privat/ utenfor Git.
Ikke send henvendelser eller publiser uten uttrykkelig godkjenning.
""",
    "forskning/status.md": """# Forskningsstatus

## Spørsmål

## Startpunkt og budsjett

## Observasjoner og kildehenvisninger

## Uavklart og neste oppslag
""",
    "forskning/kildetilganger.md": """# Tilganger

Ingen passord, personlige lenker eller øktdata.

| Tjeneste og offentlig startside | År og utgaver | Kanal | Vilkår for utsnitt og lagring |
|---|---|---|---|
""",
    "tests/test_personvern.py": '''"""Kontroller Git-indeksen uten å skrive private filnavn i loggen."""
from pathlib import Path
import subprocess
import unittest

ROT = Path(__file__).resolve().parents[1]


class Personvern(unittest.TestCase):
    def test_privatområde(self):
        def git(*args):
            return subprocess.run(["git", "-C", str(ROT), *args], check=True,
                                  stdout=subprocess.PIPE).stdout

        git("check-ignore", "--no-index", "-q", "privat/ny fil.txt")
        self.assertFalse(bool(git("ls-files", "-z", "--", "privat/")),
                         "Private filer er lagt i Git-indeksen")
''',
}
MAPPER = ("privat", "kildecache", "oppdrag", "forskning/sokelogger", "forskning/bevisvurderinger",
          "forskning/epost-utkast", "kode", "kart", "utsnitt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mappe", type=Path)
    parser.add_argument("--opprett", action="store_true", help="Opprett nytt Git-repo og installer prosjektagenter")
    args = parser.parse_args()
    rot = args.mappe.expanduser().absolute()
    if rot.exists() or rot.is_symlink():
        parser.error("Velg en ny mappe. Eksisterende mapper endres aldri.")
    print("Nytt lokalt Git-repo med prosjektagenter:", rot)
    print("\n".join((*MAPPER, *FILER, "forskning/arkivbestillinger.csv")))
    if not args.opprett:
        print("Plan. Bruk --opprett for å opprette prosjektet.")
        return
    if any(os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")):
        parser.error("Kjør fra en vanlig terminal uten overstyrte Git-stier.")
    try:
        rot.mkdir(mode=0o700, parents=True)
        for navn in MAPPER:
            (rot / navn).mkdir(mode=0o700, parents=True)
        for navn, tekst in FILER.items():
            fil = rot / navn
            fil.parent.mkdir(parents=True, exist_ok=True)
            with fil.open("x", encoding="utf-8") as ut:
                ut.write(tekst)
        def kjør(*cmd):
            subprocess.run(cmd, cwd=rot, check=True)

        kjør("git", "init", "-q", "-b", "main")
        kjør(sys.executable, SKRIPT / "arkivbestilling.py", "forskning/arkivbestillinger.csv", "init")
        for cmd in ("install", "kontroller"):
            kjør(sys.executable, SKRIPT / "installer-agenter.py", cmd, "--prosjekt", ".")
        kjør(sys.executable, "-m", "unittest", "discover", "-s", "tests")
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Oppsett stoppet. Kontroller eventuell delvis opprettet mappe {rot}. {exc}\n")
    print("Klart. Start claude i", rot)


if __name__ == "__main__":
    main()
