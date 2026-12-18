"""Valider anetap og lag en nummerert tabell fra betrodd personer.py."""
import argparse
import calendar
import contextlib
from datetime import date
import io
from pathlib import Path
import re
import runpy
import sys

STATUS = {"dokumentert", "sannsynlig", "mulig", "utilstrekkelig dokumentert", "svekket", "avkreftet"}
TEGN = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
        **{x: "\\" + x for x in "&%$#_{}"}}


def esc(tekst):
    return "".join(TEGN.get(x, x) for x in " ".join(tekst.split()))


def nummer(n):
    if type(n) is not int or n < 1:
        raise ValueError("Anenummer må være et positivt heltall")
    return n


def modell(data):
    personer = {}
    for p in data["P"]:
        nr = nummer(p["nr"])
        if nr in personer:
            raise ValueError(f"Duplikat nr. {nr}")
        personer[nr] = p
    koblinger = {}
    for a in data.get("ANETAP", []):
        nr, mål = nummer(a["ane"]), nummer(a["samme_som"])
        if nr in personer or nr in koblinger or mål not in personer or nr == 1:
            raise ValueError(f"Ugyldig kobling for nr. {nr}")
        if nr % 2 != mål % 2 or mål == 1:
            raise ValueError(f"Uforenlige aneplasser for nr. {nr}")
        if any(type(a[k]) is not int or a[k] not in range(5) for k in ("bevis", "identitet")):
            raise ValueError(f"Ugyldig skala for nr. {nr}")
        if a["status"] not in STATUS or not a["grunnlag"].strip():
            raise ValueError(f"Status eller grunnlag mangler for nr. {nr}")
        if a["status"] == "dokumentert" and (a["identitet"] < 3 or a["bevis"] < 4):
            raise ValueError(f"Dokumentert kobling nr. {nr} mangler tilstrekkelig bevis eller identitet")
        koblinger[nr] = a

    # Prøv også mulige koblinger. En ane skal aldri bli sin egen forfar.
    ferdig = set()
    def besøk(nr, sti):
        if nr in sti:
            raise ValueError(f"Sirkel ved nr. {nr}")
        if nr in ferdig:
            return
        for forelder in (2*nr, 2*nr+1):
            k = koblinger.get(forelder)
            mål = k["samme_som"] if k and k["status"] != "avkreftet" else forelder
            if mål in personer:
                besøk(mål, sti | {nr})
        ferdig.add(nr)

    for nr in personer:
        besøk(nr, set())
    return personer, koblinger


def tidsrom(verdi):
    if not re.fullmatch(r"[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?", verdi):
        raise ValueError("Oppgi år, år-måned eller full ISO-dato")
    t = list(map(int, verdi.split("-")))
    år, måned = t[0], t[1] if len(t) > 1 else 1
    start = date(år, måned, t[2] if len(t) == 3 else 1)
    if len(t) == 3:
        return start, start
    måned = 12 if len(t) == 1 else måned
    return start, date(år, måned, calendar.monthrange(år, måned)[1])


def opphavsgrupper(rad, streng=False):
    """Tell bare eksplisitt relevante og uavhengig vurderte opplysninger i nytt format."""
    opphav = rad.get("opphav", [])
    if not isinstance(opphav, list):
        return set()
    if all(isinstance(v, str) for v in opphav):
        return set() if streng else {v.strip().casefold() for v in opphav if v.strip()}
    grupper = set()
    for v in opphav:
        if not isinstance(v, dict) or not all(isinstance(v.get(k), str) and v[k].strip()
                                              for k in ("gruppe", "kilde", "grunn")):
            raise ValueError("Oppgi gruppe, kilde og grunn for hvert opphav")
        if v.get("støtter_kobling") is True and v.get("uavhengig") is True:
            grupper.add(v["gruppe"].strip().casefold())
    return grupper


def avvik(data, streng=False):
    personer, koblinger = modell(data)
    funn = []
    for nr, a in koblinger.items():
        if a["status"] == "sannsynlig":
            if len(opphavsgrupper(a, streng)) < 2 or a.get("motstrid"):
                funn.append(f"Nr. {nr} trenger kontroll av uavhengige opphav og motstrid")
    grupper = {}
    for i, rad in enumerate(data.get("PASTANDER", []), 1):
        nr, felt = nummer(rad["nr"]), rad["felt"]
        if nr not in personer or not rad["kilde"].strip():
            raise ValueError(f"Ukjent person eller tom kilde i påstand {i}")
        if felt in ("far", "mor"):
            verdi = nummer(rad["verdi"])
            if verdi not in personer or verdi == nr:
                raise ValueError(f"Ugyldig forelder i påstand {i}")
            spenn = (verdi, verdi)
        elif felt in ("født", "døpt", "død", "begravet", "jordfestet"):
            spenn = tidsrom(rad["verdi"])
        else:
            raise ValueError(f"Ukjent felt i påstand {i}")
        grupper.setdefault((nr, felt), []).append((i, spenn))
    for (nr, felt), rader in grupper.items():
        for j, (i, (lo, hi)) in enumerate(rader):
            for k, (a, b) in rader[:j]:
                if hi < a or b < lo:
                    funn.append(f"Nr. {nr}, {felt}: påstand {k} og {i} er uforenlige")
    return funn


def tabell(data):
    personer, koblinger = modell(data)
    vis = {nummer(n) for n in data["TABELL_NUMRE"]}
    if not vis or not vis <= personer.keys():
        raise ValueError("Velg eksisterende personer i TABELL_NUMRE")
    rader = {}
    for nr in vis:
        p = personer[nr]
        if p.get("levende") or p.get("privat"):
            raise ValueError(f"Nr. {nr} er merket levende eller privat")
        rader[nr] = [p["navn"], p["liv"], p.get("tabellstatus", "Ikke vurdert")]
    for nr, a in koblinger.items():
        mål = a["samme_som"]
        if mål in vis and nr//2 in vis and a["status"] != "avkreftet":
            rader[nr] = [f"Se nr. {mål}", "", f'{a["status"]} (bevis {a["bevis"]}, identitet {a["identitet"]})']
    ut = ["% anetabell.py", r"\begin{longtable}{@{}r p{.28\linewidth} p{.19\linewidth} p{.30\linewidth}@{}}",
          r"Nr. & Navn & Levetid & Vurdering \\ \hline\endhead"]
    for nr, rad in sorted(rader.items()):
        ut.append(f"{nr} & " + " & ".join(map(esc, rad)) + r" \\")
    return "\n".join([*ut, r"\end{longtable}", ""])


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("data", type=Path)
    g = a.add_mutually_exclusive_group()
    g.add_argument("--skriv", type=Path, help="oppdater generert .tex-fil")
    g.add_argument("--sjekk", type=Path, help="sjekk tidligere generert .tex-fil")
    a.add_argument("--streng", action="store_true", help="Krev grupperte opphav for sannsynlig anetap")
    x = a.parse_args()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            data = runpy.run_path(str(x.data))
        if any(r.get("status") == "sannsynlig" and isinstance(r.get("opphav"), list)
               and any(isinstance(v, str) for v in r["opphav"]) for r in data.get("ANETAP", [])):
            print("Tekstliste med opphav. Uavhengighet er ikke kontrollert. Bruk --streng.", file=sys.stderr)
        feil = avvik(data, streng=x.streng)
        if feil:
            print("\n".join(feil), file=sys.stderr)
            return 1
        if x.skriv or x.sjekk:
            innhold = tabell(data)
            if x.sjekk:
                if x.sjekk.read_text(encoding="utf-8") != innhold:
                    print("Anetabellen er utdatert", file=sys.stderr)
                    return 1
            else:
                if x.skriv.suffix != ".tex" or x.skriv.is_symlink() or x.skriv.resolve() == x.data.resolve():
                    a.error("Velg en egen generert .tex-fil")
                if x.skriv.exists() and not x.skriv.read_bytes().startswith(b"% anetabell.py"):
                    a.error("Vil ikke overskrive en håndskrevet fil")
                x.skriv.write_text(innhold, encoding="utf-8")
        else:
            print("Kontrollert", len(data.get("ANETAP", [])), "koblinger og", len(data.get("PASTANDER", [])), "påstander")
    except (ValueError, KeyError, AttributeError, TypeError, OSError) as e:
        a.error(str(e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
