"""Velg kanal for interaktive kilder uten å kontakte nettleser eller nettverk."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse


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


# --- Aktiv fane etter eksplisitt godkjenning -------------------------------------------------
# Brukeren slipper å finne en numerisk TAB-ID. Bare ID og vertsnavn (domene) for den aktive fanen i det
# fremste Chrome-vinduet hentes; andre faner kartlegges ikke. AppleScript trekker ut vertsnavnet selv
# (uten sti, query, fragment, brukerinfo og port), så hele URL-en forlater aldri Chrome. ID-en skrives
# ikke til stdout, men til en midlertidig fil (0600) som slettes med --slipp eller når kontrollen stopper.

AS_VERT = ('on vert(u)\n set AppleScript\'s text item delimiters to {"/", "?", "#"}\n set d to text items of u\n'
           ' if (count of d) < 3 then\n  set AppleScript\'s text item delimiters to ""\n  return ""\n end if\n'
           ' set h to item 3 of d\n set AppleScript\'s text item delimiters to "@"\n set h to last text item of h\n'
           ' set AppleScript\'s text item delimiters to ":"\n set h to first text item of h\n'
           ' set AppleScript\'s text item delimiters to ""\n return h\nend vert\n')
AS_AKTIV = AS_VERT + 'tell application "Google Chrome" to get {id of active tab of front window, my vert(URL of active tab of front window)}'
AS_FANE = (AS_VERT + 'tell application "Google Chrome"\n repeat with w in windows\n  repeat with t in tabs of w\n'
           '   if (id of t as text) is "{id}" then return my vert(URL of t)\n  end repeat\n end repeat\n'
           ' return ""\nend tell')


def _rens(tekst):
    """Fjern alt som ligner en URL fra tekst som kan vises (feilmeldinger)."""
    return re.sub(r"[A-Za-z][A-Za-z0-9+.-]*://\S+", "[url fjernet]", str(tekst))


def _osascript(skript):
    r = subprocess.run(["osascript", "-e", skript], capture_output=True, text=True, timeout=15)
    if r.returncode != 0:
        raise RuntimeError(_rens(r.stderr.strip()) or "osascript feilet")
    return r.stdout.strip()


def domene(verdi):
    """Vertsnavn fra et vertsnavn eller (forsvar i dybden) en full URL. Returnerer aldri sti eller query."""
    v = (verdi or "").strip()
    if "://" not in v:
        v = "//" + v
    try:
        return (urlparse(v).hostname or "").lower()
    except ValueError:
        return ""


def domene_godkjent(url, domener):
    vert = domene(url)
    return bool(vert) and any(vert == d or vert.endswith("." + d) for d in domener)


def aktiv_fane(domener, kjør=_osascript):
    """Returner (id, domene) for aktiv fane hvis domenet er godkjent, ellers (None, grunn)."""
    try:
        svar = kjør(AS_AKTIV)
    except Exception as e:  # Chrome lukket, ingen tillatelse til Apple Events osv.
        return None, f"Fikk ikke lest aktiv fane: {_rens(e)}"
    fane_id, _, vert = svar.partition(", ")
    if not fane_id.strip().isdecimal():
        return None, "Ugyldig svar fra Chrome."
    if not domene_godkjent(vert, domener):
        return None, f"Aktiv fane har domenet «{domene(vert)}», som ikke er godkjent for oppdraget."
    return fane_id.strip(), domene(vert)


def kontroller_fane(fane_id, domener, kjør=_osascript):
    """«ok» hvis fanen finnes og fortsatt er på et godkjent domene, ellers en stoppgrunn."""
    if not str(fane_id).isdecimal():
        return "stopp: ugyldig fane-ID"
    try:
        vert = kjør(AS_FANE.replace("{id}", str(fane_id)))
    except Exception as e:
        return f"stopp: {_rens(e)}"
    if not vert:
        return "stopp: fanen er lukket"
    if not domene_godkjent(vert, domener):
        return f"stopp: fanen har navigert til «{domene(vert)}», som ikke er godkjent"
    return "ok"


def lagre_midlertidig(fane_id):
    d = tempfile.mkdtemp(prefix="nettleservalg-")
    fil = os.path.join(d, "fane")
    fd = os.open(fil, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(str(fane_id))
    return fil


def slipp(fil):
    if fil and os.path.basename(os.path.dirname(fil)).startswith("nettleservalg-") and os.path.exists(fil):
        os.remove(fil)
        os.rmdir(os.path.dirname(fil))


def valgt_url(url, domener, kjør=_osascript):
    """Søk kun etter én uttrykkelig valgt offentlig HTTPS-adresse uten parametre."""
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(?:/[A-Za-z0-9_./~-]*)?", url) or not domene_godkjent(url, domener):
        return None, "Velg en HTTPS-adresse på godkjent domene uten parametre."
    skript = '''set funnet to ""
tell application "Google Chrome"
  repeat with vindu in windows
    repeat with f in tabs of vindu
      considering case
        if (URL of f as text) is equal to "ADRESSE" then
          if funnet is not "" then return "flere"
          set funnet to (id of f as text)
        end if
      end considering
    end repeat
  end repeat
end tell
return funnet'''
    try:
        svar = kjør(skript.replace("ADRESSE", url))
    except Exception:
        return None, "Fanesøk feilet."
    if not re.fullmatch("[1-9][0-9]*", svar):
        return None, "Forventet nøyaktig én fane med valgt URL."
    return svar, domene(url)


def main():
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", action="store_true",
                        help="Claude har funnet Claude in Chrome-verktøy i denne økten.")
    parser.add_argument("--applescript", action="store_true",
                        help="Brukeren har uttrykkelig tillatt AppleScript for valgt TAB.")
    parser.add_argument("--manuell", action="store_true",
                        help="Utelukk all nettleserstyring, også når andre flagg er satt.")
    valg = parser.add_mutually_exclusive_group()
    valg.add_argument("--valgt-url", action="store_true", help="Med godkjenning, les eksakt URL fra standard input.")
    valg.add_argument("--aktiv-fane", action="store_true",
                        help="Brukeren har uttrykkelig godkjent bruk av den aktive Chrome-fanen for oppdraget.")
    parser.add_argument("--domener", default="",
                        help="Kommaseparerte domener oppdraget gjelder (f.eks. riksarkivet.se).")
    parser.add_argument("--kontroller-fane", metavar="FIL", help="Kontroller fanen i FIL før bruk.")
    parser.add_argument("--slipp", metavar="FIL", help="Slett den midlertidige fanefila.")
    a = parser.parse_args()
    domener = [d.strip().lower() for d in a.domener.split(",") if d.strip()]
    if a.slipp:
        slipp(a.slipp); print(json.dumps({"sluppet": True})); return
    if a.kontroller_fane:
        if a.manuell or not domener:
            grunn = "manuell modus" if a.manuell else "mangler --domener"
            print(json.dumps({"status": "stopp: " + grunn})); return
        if not os.path.exists(a.kontroller_fane):
            print(json.dumps({"status": "stopp: fanefila finnes ikke"}, ensure_ascii=False)); return
        status = kontroller_fane(Path(a.kontroller_fane).read_text().strip(), domener)
        if status != "ok":
            slipp(a.kontroller_fane)
        print(json.dumps({"status": status}, ensure_ascii=False)); return
    if (a.aktiv_fane or a.valgt_url) and not a.manuell:
        if platform.system() != "Darwin" or not shutil.which("osascript"):
            print(json.dumps({"kanal": "manuell", "grunn": "AppleScript krever macOS og osascript."}, ensure_ascii=False)); return
        if not domener:
            print(json.dumps({"kanal": "manuell", "grunn": "Oppgi --domener for oppdraget."}, ensure_ascii=False)); return
        if a.valgt_url and not a.applescript:
            parser.error("--valgt-url krever --applescript")
        fane_id, info = valgt_url(sys.stdin.readline().strip(), domener) if a.valgt_url else aktiv_fane(domener)
        if not fane_id:
            print(json.dumps({"kanal": "manuell", "grunn": info}, ensure_ascii=False)); return
        fil = lagre_midlertidig(fane_id)
        print(json.dumps({"kanal": "applescript", "grunn": f"Valgt fane på {info} er godkjent av brukeren for dette oppdraget.",
                          "domene": info, "fanefil": fil}, ensure_ascii=False)); return
    kanal, grunn = velg(chrome=a.chrome, applescript=a.applescript, manuell=a.manuell)
    print(json.dumps({"kanal": kanal, "grunn": grunn}, ensure_ascii=False))


if __name__ == "__main__":
    main()
