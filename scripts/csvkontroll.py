#!/usr/bin/env python3
"""Generell kontroll av CSV-filer: kolonneantall, skilletegn, sitering, unike nøkler, datoformat,
obligatoriske felt, tillatte verdier, mønster og kryssreferanser mellom filer.

Bruk (én fil, regler som argumenter):
  csvkontroll.py fil.csv [--delimiter ';'] [--unik KOL]... [--dato KOL]... [--obligatorisk KOL]...
                 [--tillatt KOL=a,b,c]... [--monster KOL=REGEX]...
                 [--ref KOL=ANNEN.csv:ANNENKOL]...
Bruk (spesifikasjon i JSON, flere filer):
  csvkontroll.py --spec spec.json
  {"filer": [{"fil": "a.csv", "delimiter": ";", "unik": ["id"], "dato": ["fodt"],
              "obligatorisk": ["id"], "tillatt": {"status": ["a", "b"]},
              "monster": {"bildeid": "C\\\\d{7}_\\\\d{5}"},
              "ref": [{"kol": "x", "fil": "b.csv", "kol_i_fil": "y"}]}]}
Relative stier i spec tolkes fra specfilas mappe. --dato godtar ISO-dato (ÅÅÅÅ-MM-DD), og
delvis ÅÅÅÅ-MM eller ÅÅÅÅ når --delvis er gitt; tomme felt regnes som manglende bare med --obligatorisk.
Header gir kolonnetallet. Skilletegnet detekteres (; , tab |) og meldes hvis det avviker fra oppgitt.
Utdata: én linje per funn («fil:rad: kode: tekst»); exit 0 uten funn, 1 ved funn, 2 ved bruksfeil.
Verktøyet endrer aldri filer.
"""
import csv, datetime, json, os, re, sys, argparse

KANDIDATER = [";", ",", "\t", "|"]


def detekter(sti):
    with open(sti, encoding="utf-8-sig", newline="") as f:
        linje = f.readline()
    best = max(KANDIDATER, key=lambda d: linje.count(d))
    return best if linje.count(best) else ","


def les(sti, delim):
    """Returnerer (header, [(radnr, felt)], funn)."""
    funn = []
    with open(sti, encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f, delimiter=delim, strict=True)
        rader = []
        try:
            for x in r:
                rader.append((r.line_num, x))
        except csv.Error as e:
            funn.append((sti, r.line_num, "sitering", str(e)))
    if not rader:
        funn.append((sti, 0, "tom", "filen har ingen rader"))
        return [], [], funn
    return rader[0][1], rader[1:], funn


def gyldig_dato(s, delvis=False):
    s = s.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            datetime.date.fromisoformat(s); return True
        if delvis and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", s): return True
        if delvis and re.fullmatch(r"\d{4}", s): return True
    except ValueError:
        pass
    return False


def kontroller(spec, base=""):
    funn = []
    cache = {}

    def hent(fil, delim=None):
        sti = fil if os.path.isabs(fil) else os.path.join(base, fil)
        if sti not in cache:
            d = delim or detekter(sti)
            h, rader, f = les(sti, d)
            cache[sti] = (h, rader, d, f)
        return sti, cache[sti]

    for s in spec["filer"]:
        navn = s["fil"]
        sti, (h, rader, d, f) = hent(navn, s.get("delimiter"))
        funn += [(navn, rn, k, t) for _, rn, k, t in f]
        if s.get("delimiter"):
            det = detekter(sti)
            if det != s["delimiter"]:
                funn.append((navn, 1, "skilletegn", f"oppgitt {s['delimiter']!r}, headerlinja ser ut til å bruke {det!r}"))
        if not h:
            continue
        for k in [*s.get("unik", []), *s.get("dato", []), *s.get("obligatorisk", []),
                  *s.get("tillatt", {}), *s.get("monster", {}), *[x["kol"] for x in s.get("ref", [])]]:
            if k not in h:
                funn.append((navn, 1, "kolonne", f"kolonnen «{k}» finnes ikke i headeren"))
        if len(set(h)) != len(h):
            funn.append((navn, 1, "header", "dupliserte kolonnenavn"))
        gode = []
        for rn, x in rader:
            if not x:
                continue
            if len(x) != len(h):
                funn.append((navn, rn, "kolonneantall", f"{len(x)} felt, header har {len(h)} (manglende sitering av skilletegn?)"))
            else:
                gode.append((rn, dict(zip(h, x))))
        for k in s.get("unik", []):
            sett = {}
            for rn, r in gode:
                if k in r and r[k] != "":
                    if r[k] in sett:
                        funn.append((navn, rn, "unik", f"{k}={r[k]!r} er også på rad {sett[r[k]]}"))
                    else:
                        sett[r[k]] = rn
        for k in s.get("obligatorisk", []):
            for rn, r in gode:
                if k in r and not r[k].strip():
                    funn.append((navn, rn, "obligatorisk", f"«{k}» er tom"))
        for k in s.get("dato", []):
            for rn, r in gode:
                v = r.get(k, "")
                if v.strip() and not gyldig_dato(v, s.get("delvis", False)):
                    funn.append((navn, rn, "dato", f"«{k}»={v!r} er ikke gyldig dato"))
        for k, tillatt in s.get("tillatt", {}).items():
            for rn, r in gode:
                if k in r and r[k] != "" and r[k] not in tillatt:
                    funn.append((navn, rn, "tillatt", f"«{k}»={r[k]!r} er ikke i {tillatt}"))
        for k, m in s.get("monster", {}).items():
            for rn, r in gode:
                if k in r and r[k] != "" and not re.fullmatch(m, r[k]):
                    funn.append((navn, rn, "monster", f"«{k}»={r[k]!r} passer ikke {m}"))
        for ref in s.get("ref", []):
            _, (h2, rader2, _, f2) = hent(ref["fil"], ref.get("delimiter"))
            kk = ref.get("kol_i_fil", ref["kol"])
            if kk not in h2:
                funn.append((navn, 1, "ref", f"«{kk}» finnes ikke i {ref['fil']}"))
                continue
            i = h2.index(kk)
            mål = {x[i] for _, x in rader2 if len(x) > i}
            for rn, r in gode:
                v = r.get(ref["kol"], "")
                if v != "" and v not in mål:
                    funn.append((navn, rn, "ref", f"«{ref['kol']}»={v!r} finnes ikke i {ref['fil']}:{kk}"))
    return funn


def spec_fra_args(a):
    def par(lst):
        return dict(x.split("=", 1) for x in lst)
    s = {"fil": a.fil, "unik": a.unik, "dato": a.dato, "obligatorisk": a.obligatorisk,
         "tillatt": {k: v.split(",") for k, v in par(a.tillatt).items()},
         "monster": par(a.monster), "delvis": a.delvis, "ref": []}
    if a.delimiter:
        s["delimiter"] = a.delimiter
    for x in a.ref:
        kol, rest = x.split("=", 1)
        fil, kk = rest.rsplit(":", 1)
        s["ref"].append({"kol": kol, "fil": fil, "kol_i_fil": kk})
    return {"filer": [s]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("fil", nargs="?")
    p.add_argument("--spec")
    p.add_argument("--delimiter")
    p.add_argument("--unik", action="append", default=[])
    p.add_argument("--dato", action="append", default=[])
    p.add_argument("--delvis", action="store_true")
    p.add_argument("--obligatorisk", action="append", default=[])
    p.add_argument("--tillatt", action="append", default=[])
    p.add_argument("--monster", action="append", default=[])
    p.add_argument("--ref", action="append", default=[])
    a = p.parse_args(argv)
    try:
        if a.spec:
            with open(a.spec, encoding="utf-8") as f:
                spec = json.load(f)
            base = os.path.dirname(os.path.abspath(a.spec))
        elif a.fil:
            spec, base = spec_fra_args(a), ""
        else:
            p.print_usage(sys.stderr); return 2
        funn = kontroller(spec, base)
    except (OSError, ValueError, KeyError) as e:
        print(f"feil: {e}", file=sys.stderr); return 2
    for fil, rad, kode, tekst in funn:
        print(f"{fil}:{rad}: {kode}: {tekst}")
    print(f"{len(funn)} funn" if funn else "ingen funn")
    return 1 if funn else 0


if __name__ == "__main__":
    sys.exit(main())
