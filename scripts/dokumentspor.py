"""Finn manglende bilag og unngå doble arkivbestillinger."""
import argparse
import json
from pathlib import Path

# Arkivskapere og serier er søkeforslag som må kontrolleres i katalogen.
SPOR = {
    "ekteskapsbevilling": [("søknad", "kanselli", "innlegg og journal"),
                           ("slektsattest", "prest eller biskop", "korrespondanse og kopibok")],
    "skifte": [("regning", "skiftemyndighet", "skiftebilag"),
               ("avkall", "verge eller sorenskriver", "tingbok og pantebok"),
               ("arvevarsel", "skiftemyndighet", "brev til fraværende arvinger")],
    "pantebok": [("originalskjøte", "partene", "gårdsarkiv og private dokumenter")],
    "kallsbrev": [("søknad", "kanselli", "innlegg"),
                  ("eksamensattest", "biskop", "kallsbrev med vedlegg")],
    "avslag": [("supplikk", "mottakende myndighet", "journal og resolusjon")],
    "familiebrev": [("svarbrev", "avsender eller arkiv", "postjournal og kopibok")],
    "fangekort": [("dom", "domstol", "domsprotokoll og sakarkiv"),
                  ("tiltale", "påtalemyndighet", "saksmappe")],
    "flytting": [("flytteattest", "avreise- og ankomstsogn", "attester og flyttelister")],
    "skole": [("elevinnførsel", "skole eller kommune", "elevprotokoll")],
    "eiendom": [("fullmakt", "tinglysing eller partene", "bilag og privatarkiv")],
}


def analyser(data):
    år = data["år"]
    if type(år) is not int or not 1 <= år <= 9999 or not data["sted"].strip():
        raise ValueError("År og sted kreves")
    oppslag = list(SPOR[data["type"]])
    oppslag.extend((t, "kontroller dokumentets avsender", "følg ordlyden")
                   for t in data.get("henvisninger", []) if t.strip())
    funnet = set(data.get("lest", []))
    ut = []
    for navn, skaper, serie in dict.fromkeys(oppslag):
        saker = [s for s in data.get("saker", []) if s["spor"].casefold() == navn.casefold()]
        status = "lest" if navn in funnet else "avstem sak" if saker else "kontroller katalog"
        ut.append(dict(spor=navn, status=status, saker=saker, mulig_arkivskaper=skaper,
                       søk=serie, sted=data["sted"], år=[år-1, år, år+1], fra=data["kilde"]))
    return ut


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path, help="Lokal JSON-fil")
    args = parser.parse_args()
    try:
        data = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(analyser(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
