"""Kjør fra roten med valgfri base-SHA for å sjekke dokumentasjon i diffen."""
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml


def git(*args):
    return subprocess.check_output(["git", *args]).decode().split("\0")[:-1]


def validate(base):
    paths = set(git("ls-files", "-z"))
    readme = "scripts/README.md"
    docs = Path(readme).read_text()
    metadata = Path("SKILL.md").read_text().split("---\n", 2)
    if len(metadata) != 3 or metadata[0] or not metadata[2].strip():
        yield "SKILL.md mangler metadata eller brødtekst"
    else:
        fields = yaml.safe_load(metadata[1])
        if not isinstance(fields, dict) or fields.get("name") != "norsk-slektsforskning":
            yield "Ugyldig navn i SKILL.md"
        elif not isinstance(fields.get("description"), str) or not fields["description"].strip():
            yield "Mangler beskrivelse i SKILL.md"

    if base and base != "0" * 40:
        changed = git("diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--", "scripts/")
        if any(p.endswith((".py", ".sh")) for p in changed) and readme not in changed:
            yield "Oppdater scripts/README.md sammen med skriptendringene"

    for ref in re.findall(r"\]\(([^)#]+\.(?:py|sh))", docs):
        if str(Path("scripts") / ref) not in paths:
            yield f"Foreldet skriptlenke i {readme}: {ref}"
    for name in sorted(paths):
        p = Path(name)
        if "privat" in p.parts or p.name in {
            "sperreliste.local", "lokal.md", ".env", "hendelser.csv", "cookies.txt", "cookies.json"
        } or p.suffix.lower() in {".ged", ".gedcom"}:
            yield f"Mulig privat prosjektfil: {name}"
            continue
        if name.startswith("scripts/") and p.suffix in {".py", ".sh"}:
            if f"]({p.relative_to('scripts')})" not in docs:
                yield f"Mangler lenke i {readme}: {name}"
        if name.startswith("examples/") and p.suffix == ".json":
            if not isinstance(json.loads(p.read_text()), (list, dict)):
                yield f"Forventet objekt eller liste i {name}"
        if p.suffix in {".py", ".sh", ".md", ".tex", ".json", ".yml", ".yaml", ".sty"}:
            body = p.read_text()
            if re.search(r"(?:/(?:Users|home)/|[A-Za-z]:\\Users\\)[\w.-]+[/\\]", body):
                yield f"Absolutt sti til brukerområde i {name}"
            if p.suffix == ".md":
                for ref in re.findall(r"(?<![\w-])(?:scripts|agents|references|examples)/[\w.-]+\.(?:py|sh|md|json)\b", body):
                    if ref not in paths:
                        yield f"{name} viser til en fil som mangler: {ref}"


if __name__ == "__main__":
    errors = list(validate(sys.argv[1] if len(sys.argv) > 1 else None))
    if errors:
        raise SystemExit("\n".join(errors))
