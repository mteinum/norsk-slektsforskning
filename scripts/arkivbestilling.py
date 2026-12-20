#!/usr/bin/env python3
"""Register over arkivhenvendelser (CSV, UTF-8, deterministisk sortert på ID).

Bruk:
  arkivbestilling.py FIL init
  arkivbestilling.py FIL add ID felt=verdi ...        (Status settes til «Identifisert» hvis ikke oppgitt)
  arkivbestilling.py FIL set ID felt=verdi ...        (f.eks. Status=Sendt "Dato sendt=2027-01-05")
  arkivbestilling.py FIL list [STATUS]
  arkivbestilling.py FIL check                         (gyldige statuser, datoer, påkrevde felt, filreferanser)
  arkivbestilling.py FIL na-check                      (sjekk na-utkast.json ved siden av registeret)
  arkivbestilling.py FIL na-md                         (skriv kontrollerte korttekster til stdout)
  arkivbestilling.py FIL md                            (skriver en Markdown-tabell til stdout)

Statusflyt: Identifisert → Utkast klart → Godkjent → Sendt → Avventer svar → Tilbud mottatt
            → Bestilt → Mottatt → Transkribert → Analysert → Integrert
«Sendt» krever «Dato sendt»; status etter «Avventer svar» krever «Dato besvart».
«Lokal filreferanse» regnes fra mappen som inneholder CSV-filen. Skill flere stier med semikolon.
Verktøyet sender ingenting. Det fører bare registeret.
"""
import csv, os, re, sys
import json

FELT = ["ID", "Institusjon", "Land", "Kontaktinformasjon", "Arkivsignatur", "Dokumentbeskrivelse",
        "Personer", "Forskningsspørsmål", "Prioritet", "Status", "Dato sendt", "Dato besvart",
        "Kostnad", "Publiseringsrettigheter", "Lokal filreferanse"]
STATUS = ["Identifisert", "Utkast klart", "Godkjent", "Sendt", "Avventer svar", "Tilbud mottatt",
          "Bestilt", "Mottatt", "Transkribert", "Analysert", "Integrert"]
DATO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def les(fil):
    if not os.path.exists(fil):
        return []
    with open(fil, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        if r.fieldnames != FELT:
            sys.exit(f"Feil kolonner i {fil}: {r.fieldnames}")
        return list(r)


def skriv(fil, rader):
    rader.sort(key=lambda r: r["ID"])
    with open(fil, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FELT, lineterminator="\n")
        w.writeheader()
        w.writerows(rader)


def tildel(rad, par):
    for p in par:
        k, _, v = p.partition("=")
        if k not in FELT:
            sys.exit(f"Ukjent felt: {k}. Gyldige: {', '.join(FELT)}")
        rad[k] = v


def sjekk(fil, rader):
    feil, sett = [], set()
    base = os.path.dirname(os.path.abspath(fil))
    for r in rader:
        i = r["ID"]
        if not i.strip() or i.strip().startswith("-"):
            feil.append("Tom eller ugyldig ID")
        if i in sett:
            feil.append(f"{i}: duplikat-ID")
        sett.add(i)
        if r["Status"] not in STATUS:
            feil.append(f"{i}: ugyldig status «{r['Status']}»")
            continue
        n = STATUS.index(r["Status"])
        for k in ("Institusjon", "Dokumentbeskrivelse", "Prioritet"):
            if not r[k].strip():
                feil.append(f"{i}: mangler {k}")
        for k in ("Dato sendt", "Dato besvart"):
            if r[k] and not DATO.match(r[k]):
                feil.append(f"{i}: {k} må være ÅÅÅÅ-MM-DD")
        if n >= STATUS.index("Sendt") and not r["Dato sendt"]:
            feil.append(f"{i}: status {r['Status']} uten Dato sendt")
        if n >= STATUS.index("Tilbud mottatt") and not r["Dato besvart"]:
            feil.append(f"{i}: status {r['Status']} uten Dato besvart")
        if n < STATUS.index("Sendt") and r["Dato sendt"]:
            feil.append(f"{i}: Dato sendt satt, men status er {r['Status']}")
        for ref in filter(None, (s.strip() for s in r["Lokal filreferanse"].split(";"))):
            if not os.path.exists(os.path.join(base, ref)):
                feil.append(f"{i}: filreferansen finnes ikke: {ref}")
    return feil


NA_GRENSER = {"Kort": 230, "Innsyn": 300, "Kilder": 200}
NA_SKJEMA = {"Generell", "Skifte", "Eiendom", "Militær", "Vigsel", "Fødsel og dåp"}


def na_sjekk(rader, saker):
    """Kontroller aktive utkast, også når flere deloppslag har samme register-ID."""
    aktive = {r["ID"] for r in rader
              if r["Institusjon"].strip().casefold().startswith(("arkivverket", "nasjonalarkivet"))
              and not r["Dato sendt"] and r["Status"] in STATUS[:STATUS.index("Sendt")]}
    if not isinstance(saker, list):
        return ["Forventet en liste med NA-utkast"]
    feil, sett, dekket, tekster = [], set(), set(), set()
    felt = {"ID", "Del", "Skjema", "Tid", "Sted", "Politisak", "Merknad", *NA_GRENSER}
    for nr, sak in enumerate(saker, 1):
        if not isinstance(sak, dict) or set(sak) != felt:
            feil.append(f"Utkast {nr}: feil felt. Forventet {', '.join(sorted(felt))}")
            continue
        if any(not isinstance(v, str) or v != v.strip() or len(v.splitlines()) > 1
               or (not v and k not in ("Kilder", "Merknad")) for k, v in sak.items()):
            feil.append(f"Utkast {nr}: bruk én tekstlinje per felt uten ytre mellomrom")
            continue
        i, delnr = sak["ID"], sak["Del"]
        navn = f"{i}/{delnr}"
        if i not in aktive:
            feil.append(f"{navn}: ukjent, annen mottaker eller allerede sendt")
        if navn in sett or sak["Innsyn"].casefold() in tekster:
            feil.append(f"{navn}: gjentatt delnummer eller innsynstekst")
        sett.add(navn)
        tekster.add(sak["Innsyn"].casefold())
        dekket.add(i)
        if sak["Skjema"] not in NA_SKJEMA or sak["Politisak"] not in ("Ja", "Nei", "Avklar"):
            feil.append(f"{navn}: kontroller skjema og politisak")
        for k, maks in NA_GRENSER.items():
            # Nettleserens maxlength teller UTF-16-kodeenheter.
            antall = len(sak[k].encode("utf-16-le")) // 2
            if antall > maks:
                feil.append(f"{navn}: {k} har {antall} tegn, maks {maks}")
    return feil + [f"{i}: mangler NA-utkast" for i in sorted(aktive - dekket)]


def na_md(saker):
    yield "# Nasjonalarkivet · korte utkast"
    yield ("Generert fra `na-utkast.json`. [Register](arkivbestillinger.csv) · "
           "[Skjemaoversikt](https://www.nasjonalarkivet.no/samleside-for-skjema/)")
    yield ("Bruk ett oppslag om gangen. Kontroller sendestatus og tidligere deloppslag først. "
           "Velg særskjema når det passer. Grensene 230/300/200 gjelder det generelle skjemaet. "
           "Sjekk arkivnavn og signatur i katalogen. Kopier kun selve felttekstene. "
           "Dato, sted og spørsmål om politi, straffesak eller straffedom fylles ut separat. "
           "Interne merknader skal ikke sendes.")
    for s in saker:
        yield f"## {s['ID']} · del {s['Del']} · {s['Skjema']}"
        yield f"**Tid** {s['Tid']} · **Sted** {s['Sted']} · **Politi/straffesak** {s['Politisak']}"
        for k, maks in NA_GRENSER.items():
            if s[k]:
                n = len(s[k].encode("utf-16-le")) // 2
                yield f"**{k} ({n}/{maks})**\n\n{s[k]}"
        if s["Merknad"]:
            yield f"> Internt · {s['Merknad']}"


def na_kontroll(fil, rader, cmd, args):
    if args or not os.path.isfile(fil):
        sys.exit("Oppgi en eksisterende registerfil og na-check eller na-md")
    try:
        with open(os.path.join(os.path.dirname(fil), "na-utkast.json"), encoding="utf-8") as f:
            saker = json.load(f)
    except (ValueError, OSError) as e:
        sys.exit(str(e))
    feil = sjekk(fil, rader) + na_sjekk(rader, saker)
    if feil:
        sys.exit("\n".join(feil))
    if cmd == "na-md":
        print("\n\n".join(na_md(saker)))
    else:
        print(f"OK ({len(saker)} NA-utkast, {len({s['ID'] for s in saker})} registerposter)")


def main():
    if any(arg in ("-h", "--help") for arg in sys.argv[1:]):
        print(__doc__)
        return
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    fil, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    if cmd in ("add", "set"):
        if not args or not args[0].strip() or args[0].strip().startswith("-"):
            sys.exit("Oppgi en ID som ikke begynner med bindestrek.")
        if any(p.startswith("ID=") or "=" not in p for p in args[1:]):
            sys.exit("Bruk felt=verdi. ID oppgis bare som eget argument.")
    elif cmd in ("init", "check", "md") and args:
        sys.exit(__doc__)
    rader = les(fil)
    if cmd in ("na-check", "na-md"):
        return na_kontroll(fil, rader, cmd, args)
    if cmd == "init":
        if rader:
            sys.exit("Registeret finnes allerede.")
        skriv(fil, [])
    elif cmd == "add":
        if any(r["ID"] == args[0] for r in rader):
            sys.exit(f"{args[0]} finnes allerede")
        rad = {k: "" for k in FELT}
        rad["ID"], rad["Status"] = args[0], "Identifisert"
        tildel(rad, args[1:])
        rader.append(rad)
        skriv(fil, rader)
    elif cmd == "set":
        rad = next((r for r in rader if r["ID"] == args[0]), None)
        if not rad:
            sys.exit(f"Fant ikke {args[0]}")
        tildel(rad, args[1:])
        skriv(fil, rader)
    elif cmd == "list":
        for r in rader:
            if not args or r["Status"] == args[0]:
                print(f"{r['ID']:7} {r['Prioritet']:3} {r['Status']:15} {r['Institusjon']} – {r['Arkivsignatur']}")
    elif cmd == "check":
        feil = sjekk(fil, rader)
        print("\n".join(feil) if feil else f"OK ({len(rader)} henvendelser)")
        sys.exit(1 if feil else 0)
    elif cmd == "md":
        vis = ["ID", "Prioritet", "Status", "Institusjon", "Arkivsignatur", "Dokumentbeskrivelse", "Lokal filreferanse"]
        print("| " + " | ".join(vis) + " |\n|" + "---|" * len(vis))
        for r in sorted(rader, key=lambda r: (r["Prioritet"], r["ID"])):
            print("| " + " | ".join(r[k].replace("|", "/") for k in vis) + " |")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
