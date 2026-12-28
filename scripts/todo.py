#!/usr/bin/env python3
"""Vis alle åpne oppgaver i Markdown-filene i et prosjekt.

Bruk: todo.py [SØKEORD ...]   (kjøres fra prosjektroten)

Tar med åpne avkryssingsbokser (- [ ]) i alle Markdown-filer som Git ikke ignorerer.
I todo.md tas også avsnitt uten avkryssingsbokser med, som én oppgave per avsnitt.
Flere søkeord må alle finnes i filnavnet, overskriften eller oppgaven.
"""
import os
import re
import subprocess
import sys
import textwrap

BOKS = re.compile(r"^(\s*)[-*+] \[([ xX])\]\s+(.*)$")
OVERSKRIFT = re.compile(r"^#{1,6}\s+(.*)$")
LENKE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")


def filer():
    try:
        ut = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                            capture_output=True, check=True).stdout.decode("utf-8", "surrogateescape")
        navn = ut.split("\0")
    except (OSError, subprocess.CalledProcessError):
        navn = [os.path.relpath(os.path.join(r, f)) for r, _, fs in os.walk(".") for f in fs]
    navn = [n for n in navn if n.lower().endswith(".md") and os.path.isfile(n)]
    # todo.md først, resten alfabetisk.
    return sorted(set(navn), key=lambda n: (os.path.basename(n).lower() != "todo.md", n))


def rens(tekst):
    """Fjern lenkeadresser og utheving, så teksten kan leses i terminalen."""
    return " ".join(LENKE.sub(r"\1", tekst).replace("**", "").split())


def seksjoner(linjer):
    """Gir (overskrift, [(linjenummer, linje)]) og hopper over kodeblokker."""
    overskrift, innhold, kode = "", [], False
    for nr, linje in enumerate(linjer, 1):
        if linje.lstrip().startswith(("```", "~~~")):
            kode = not kode
            continue
        if kode:
            continue
        treff = OVERSKRIFT.match(linje)
        if treff:
            yield overskrift, innhold
            overskrift, innhold = rens(treff.group(1)), []
        else:
            innhold.append((nr, linje))
    yield overskrift, innhold


def bokser(innhold):
    """Åpne avkryssingsbokser, med innrykkede fortsettelseslinjer."""
    funn, gjeldende = [], None
    for nr, linje in innhold:
        treff = BOKS.match(linje)
        if treff:
            gjeldende = None
            if treff.group(2) == " ":
                gjeldende = [nr, len(treff.group(1)), treff.group(3)]
                funn.append(gjeldende)
        elif gjeldende and linje.strip() and len(linje) - len(linje.lstrip()) > gjeldende[1] \
                and not re.match(r"\s*[-*+] ", linje):
            gjeldende[2] += " " + linje.strip()
        else:
            gjeldende = None
    return [(nr, rens(tekst)) for nr, _, tekst in funn]


def avsnitt(innhold):
    funn, gjeldende = [], None
    for nr, linje in innhold:
        if not linje.strip():
            gjeldende = None
        elif gjeldende:
            gjeldende[1] += " " + linje.strip()
        else:
            gjeldende = [nr, linje.strip()]
            funn.append(gjeldende)
    # Et avsnitt som bare er lenker (status, rapport), er ingen oppgave.
    return [(nr, rens(t)) for nr, t in funn if re.search(r"\w", LENKE.sub("", t))]


def oppgaver(sti):
    with open(sti, encoding="utf-8", errors="replace") as f:
        linjer = f.read().splitlines()
    er_todo = os.path.basename(sti).lower() == "todo.md"
    for overskrift, innhold in seksjoner(linjer):
        funn = bokser(innhold)
        if er_todo and overskrift and not any(BOKS.match(l) for _, l in innhold):
            funn = avsnitt(innhold)
        for nr, tekst in funn:
            yield overskrift, nr, tekst


def main(søk):
    søk = [s.casefold() for s in søk]
    antall = antall_filer = 0
    for sti in filer():
        funn = [o for o in oppgaver(sti)
                if all(s in f"{sti} {o[0]} {o[2]}".casefold() for s in søk)]
        if not funn:
            continue
        antall += len(funn)
        antall_filer += 1
        print(f"\n== {sti} ({len(funn)})")
        forrige = None
        for overskrift, nr, tekst in funn:
            if overskrift != forrige:
                print(f"\n  {overskrift or '(uten overskrift)'}")
                forrige = overskrift
            print(textwrap.fill(tekst, width=100, initial_indent=f"  {nr:>5}  ",
                                subsequent_indent=" " * 9, break_long_words=False,
                                break_on_hyphens=False))
    if antall:
        print(f"\n{antall} åpne oppgaver i {antall_filer} filer.")
    else:
        print("Ingen åpne oppgaver funnet.")


if __name__ == "__main__":
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__.strip())
    else:
        main(sys.argv[1:])
