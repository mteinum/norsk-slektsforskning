"""Prøv alternative slektsveier og felles aner."""
import argparse
import json
from pathlib import Path

from collections import defaultdict


def modell(par, dybde, ledd):
    foreldre = defaultdict(set)
    sosiale = []
    graf = ["flowchart TD"]
    ids = {}

    def node(navn):
        if not isinstance(navn, str) or not navn.strip():
            raise ValueError("Tom person-ID")
        if navn not in ids:
            ids[navn] = "p" + str(len(ids))
            etikett = "".join(c if c.isalnum() or c in " -_" else "_" for c in navn)
            graf.append(f'  {ids[navn]}["{etikett}"]')
        return ids[navn]

    for barn, voksen, art in ledd:
        a, b = node(barn), node(voksen)
        if barn == voksen:
            raise ValueError("Selvkobling")
        if art == "bio":
            foreldre[barn].add(voksen)
            if len(foreldre[barn]) > 2:
                raise ValueError("Flere enn to foreldre, del i scenarier")
            graf.append(f"  {b} --> {a}")
        elif art in {"ekte", "ste", "foster"}:
            sosiale.append([barn, voksen, art])
            graf.append(f"  {b} -.-|{art}| {a}")
        else:
            raise ValueError(art)

    ferdig = set()

    def sjekk(p, sti):
        if p in sti:
            raise ValueError("Sirkel i foreldrekjeden")
        if p not in ferdig:
            for q in foreldre.get(p, ()):
                sjekk(q, sti | {p})
            ferdig.add(p)

    for p in ids:
        sjekk(p, set())

    mangler = {}

    def stier(p):
        node(p)
        sett = defaultdict(list)
        kø = [[p]]
        while kø:
            sti = kø.pop()
            q = sti[-1]
            sett[q].append(sti)
            if len(sti) <= dybde:
                if len(foreldre[q]) < 2:
                    mangler[q] = 2 - len(foreldre[q])
                kø.extend(sti + [r] for r in sorted(foreldre[q]))
        return sett

    venstre, høyre = map(stier, par)
    felles = []
    for ane in sorted(venstre.keys() & høyre.keys()):
        for a in venstre[ane]:
            for b in høyre[ane]:
                felles.append(dict(ane=ane, stier=[a, b], avstand=[len(a)-1, len(b)-1],
                                   nærmeste=not bool(set(a[:-1]) & set(b[:-1]))))
    return dict(felles=felles, mangler=mangler, sosiale=sosiale, mermaid="\n".join(graf),
                anesammenfall=[sorted(k for k, v in s.items() if len(v) > 1)
                               for s in (venstre, høyre)])


def analyser(data):
    d = data.get("dybde", 5)
    par = data["par"]
    if not 1 <= d <= 12 or len(set(par)) != 2 or len(par) != 2:
        raise ValueError("Oppgi to forskjellige personer og dybde 1–12")
    valg = data.get("scenarier", {})
    if "grunnlag" in valg:
        raise ValueError("Reservert navn")
    return {k: modell(par, d, data["ledd"] + tillegg)
            for k, tillegg in {"grunnlag": [], **valg}.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fil", type=Path, help="Lokal JSON-fil")
    args = parser.parse_args()
    try:
        data = json.loads(args.fil.read_text(encoding="utf-8"))
        print(json.dumps(analyser(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
