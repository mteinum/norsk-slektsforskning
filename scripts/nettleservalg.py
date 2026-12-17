"""Velg kanal for interaktive kilder uten å kontakte nettleser eller nettverk."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil


def velg(*, chrome=False, applescript=False, manuell=False):
    """Claude oppgir øktens verktøy og tillatelser. TAB skal aldri skrives ut."""
    if manuell:
        return "manuell", "Nettleserstyring er slått av for oppdraget."
    if chrome:
        return "chrome", "Claude in Chrome er tilbudt i økten. Bekreft tilgang ved første bruk."
    if not applescript:
        return "manuell", "Ingen Chrome-verktøy meldt og AppleScript er ikke valgt."
    if platform.system() != "Darwin":
        return "manuell", "AppleScript krever macOS."
    if not shutil.which("osascript") or not shutil.which("zsh"):
        return "manuell", "Mangler osascript eller zsh."
    if not Path(__file__).with_name("chrome-js.sh").is_file():
        return "manuell", "Finner ikke chrome-js.sh ved siden av skriptet."
    tab = os.environ.get("TAB", "")
    if not (tab.isascii() and tab.isdecimal() and tab.strip("0")):
        return "manuell", "Brukeren må velge en fane med gyldig TAB."
    return "applescript", "Lokale krav oppfylt. Fane og Chrome-tillatelse er ikke testet."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", action="store_true",
                        help="Claude har funnet Claude in Chrome-verktøy i denne økten.")
    parser.add_argument("--applescript", action="store_true",
                        help="Brukeren har uttrykkelig tillatt AppleScript for valgt TAB.")
    parser.add_argument("--manuell", action="store_true",
                        help="Utelukk all nettleserstyring, også når andre flagg er satt.")
    kanal, grunn = velg(**vars(parser.parse_args()))
    print(json.dumps({"kanal": kanal, "grunn": grunn}, ensure_ascii=False))


if __name__ == "__main__":
    main()
