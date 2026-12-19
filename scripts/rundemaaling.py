"""Mål endringer i P mellom to lokale målepunkter. Kjør bare betrodd personer.py."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys


def avtrykk(verdi):
    return hashlib.sha256(json.dumps(verdi, sort_keys=True).encode()).hexdigest()


def punkt(personer):
    rader, personer_nr, faste = [], set(), set()
    for p in personer:
        nr = p["nr"]
        if nr in personer_nr:
            raise ValueError("Duplikat i personnumre")
        personer_nr.add(nr)
        for h in p["hendelser"]:
            if h[4] not in ("S", "B", "T"):
                raise ValueError("Ugyldig hendelsesmerke")
            innhold = avtrykk([nr, *h[:4]])
            nøkkel = "rad:" + innhold
            if len(h) > 5 and isinstance(h[5], str) and h[5].startswith("EVT-"):
                nøkkel = "id:" + avtrykk(h[5])
                if nøkkel in faste:
                    raise ValueError("Duplisert hendelses-ID")
                faste.add(nøkkel)
            rader.append([nøkkel, innhold, h[4]])
    return dict(versjon=1, utc=datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                personer=len(personer_nr), rader=sorted(rader))


def sammenlign(før, etter):
    if før["versjon"] != 1 or etter["versjon"] != 1:
        raise ValueError("Ukjent format")
    a, b = [Counter(map(tuple, p["rader"])) for p in (før, etter)]
    ut, inn = a - b, b - a
    endret = ommerket = 0
    for gammel in list(ut):
        for ny in list(inn):
            if gammel[0] == ny[0]:
                n = min(ut[gammel], inn[ny])
                ut[gammel] -= n
                inn[ny] -= n
                endret += n * (gammel[1] != ny[1])
                ommerket += n * (gammel[2] != ny[2])
    def antall(rader, merke):
        return sum(n for rad, n in rader.items() if rad[2] == merke)
    merker = {}
    for k in "SBT":
        start, slutt = antall(a, k), antall(b, k)
        merker[k] = dict(start=start, slutt=slutt, netto=slutt-start,
                         lagt_til=antall(inn, k), fjernet=antall(ut, k))
    return dict(fra=før["utc"], til=etter["utc"], merker=merker, endret_med_id=endret,
                ommerket=ommerket, personer_netto=etter["personer"]-før["personer"],
                uten_fast_id=any(r[0].startswith("rad:") for r in set(a) | set(b)))


def kostnad(rapport, nye_s):
    s = rapport["sum"]
    full = s["fullstendig"] and s["runder"] > 0 and not any(
        "uten tidsstempel" in a for f in rapport["filer"] for a in f["advarsler"])
    pris = s["total_usd"] if full else None
    return dict(modellrunder=s["runder"], listepris_usd=pris,
                usd_per_tilføyd_s_rad={k: v / nye_s for k, v in pris.items()} if pris and nye_s else None)


def main():
    import kvalitetskontroll
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kommando", choices=["start", "slutt"])
    parser.add_argument("grunnlag", type=Path)
    parser.add_argument("--data", type=Path, default=Path("kode/personer.py"))
    parser.add_argument("--session", help="Valgfri Claude-økt for kostnad ved slutt")
    parser.add_argument("--funn", type=Path, help="Lokal JSON-logg for kun denne runden")
    parser.add_argument("--rapport", type=Path, action="append", default=[], help="Vurderinger til sluttkontrollen")
    args = parser.parse_args()
    if args.rapport and args.kommando != "slutt":
        parser.error("--rapport brukes ved slutt")
    if args.funn and args.kommando != "slutt":
        parser.error("--funn brukes ved slutt")
    if args.session and args.kommando != "slutt":
        parser.error("--session brukes ved slutt")
    try:
        data = kvalitetskontroll.les(args.data)
        nå = punkt(data["P"])
        if args.kommando == "start":
            with args.grunnlag.open("x", encoding="utf-8") as fil:
                json.dump(nå, fil)
            print("Startpunkt lagret", nå["utc"])
            return
        før = json.loads(args.grunnlag.read_text(encoding="utf-8"))
        resultat = sammenlign(før, nå)
        resultat["kvalitet"] = (kvalitetskontroll.sjekk(data, args.rapport) if data["P"]
                                  else {"personer": 0, "kontroller": [], "antall": {}, "funn": []})
        if args.funn:
            valider = runpy.run_path(str(Path(__file__).with_name("forskningslogg.py")))["kontroller"]
            resultat["loggposter"] = valider(json.loads(args.funn.read_text(encoding="utf-8")))
        if args.session:
            cmd = [sys.executable, Path(__file__).with_name("agentbruk.py"), "--session", args.session,
                   "--fra", før["utc"], "--til", nå["utc"], "--format", "json", "--uten-kandidater"]
            rapport = json.loads(subprocess.check_output(cmd))
            resultat["økt"] = kostnad(rapport, resultat["merker"]["S"]["lagt_til"])
        print(json.dumps(resultat, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, subprocess.CalledProcessError) as feil:
        parser.error(str(feil))


if __name__ == "__main__":
    main()
