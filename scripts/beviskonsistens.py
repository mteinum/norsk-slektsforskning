"""Sammenlign grader for samme påstand, med egne felt for bevis og identitet."""
from collections import defaultdict
import json
import re

from kvalitetskontroll import funn, kjør


def fra_rapport(sti, nr):
    tekst = sti.read_text(encoding="utf-8")
    if sti.suffix == ".json":
        rader = json.loads(tekst)
        if not isinstance(rader, list):
            raise ValueError("Forventet en liste vurderinger")
        for i, rad in enumerate(rader, 1):
            yield f"rapport {nr}, rad {i}", rad
    else:
        antall = 0
        for i, linje in enumerate(tekst.splitlines(), 1):
            if linje.strip().startswith("<!-- vurdering "):
                if not linje.strip().endswith("-->"):
                    raise ValueError(f"Ufullstendig vurdering på linje {i}")
                antall += 1
                yield f"rapport {nr}, linje {i}", json.loads(linje.strip()[len("<!-- vurdering "):-3])

        if not antall:
            raise ValueError(f"Rapport {nr} mangler vurderingsmarkører")


def vurderinger(data, rapporter):
    for i, r in enumerate(data.get("VURDERINGER", []), 1):
        yield f"VURDERINGER {i}", r
    for r in data.get("ANETAP", []):
        nøkkel = f"ane-{r['ane']}-{r['samme_som']}"
        yield nøkkel, dict(r, id=nøkkel)
    for i, sti in enumerate(rapporter, 1):
        yield from fra_rapport(sti, i)


def kontroller(data, rapporter=()):
    grupper = defaultdict(list)
    for sted, rad in vurderinger(data, rapporter):
        if not isinstance(rad, dict) or not isinstance(rad.get("id"), str) or not rad["id"].strip():
            raise ValueError(f"{sted} trenger id for påstanden")
        if not any(k in rad for k in ("bevis", "identitet", "status")):
            raise ValueError(f"{sted} mangler vurdering")
        for felt in ("bevis", "identitet", "status"):
            if felt not in rad:
                continue
            v = rad[felt]
            if felt == "status":
                if not isinstance(v, str) or not v.strip():
                    raise ValueError(f"{sted} mangler status")
                v = v.casefold().strip()
            elif type(v) is not int or v not in range(5):
                raise ValueError(f"{sted} trenger {felt} 0–4")
            grupper[rad["id"].strip(), felt].append((sted, v))
    for (_, felt), rader in grupper.items():
        if len({v for _, v in rader}) > 1:
            yield funn("ulik_" + felt, ", ".join(f"{s}={v}" for s, v in rader),
                       "Samme påstand har ulike vurderinger")
    # Fritekst er kun et søkespor. En person kan ha flere ulike dåpskandidater.
    for p in data["P"]:
        for j, notat in enumerate(p.get("usikkert") or [], 1):
            for i, h in enumerate(p.get("hendelser", []), 1):
                typeord = re.match(r"^(dåp|fødsel|vielse|død|konfirmasjon)\b", h[1], re.I)
                if not typeord:
                    continue
                for felt in ("identitet", "bevis"):
                    treff = re.search(rf"\b{felt}\s*[:=]?\s*([0-4])\b", h[1], re.I)
                    if not treff:
                        continue
                    andre = re.findall(rf"\b{felt}\s*[:=]?\s*([0-4])\b", notat, re.I)
                    if felt == "identitet":
                        andre += re.findall(rf"\b{typeord[1]}\w*[^;\n]{{0,80}}?\b(?:mulig|sannsynlig|"
                                            r"dokumentert)\s*\(([0-4])\)", notat, re.I)
                    if any(a != treff[1] for a in andre) and re.search(rf"\b{typeord[1]}\w*", notat, re.I):
                        yield funn("mulig_gradavvik", f"nr. {p['nr']}/H{i}, usikkert {j}",
                                   f"Sammenlign {felt} {treff[1]} med {', '.join(andre)}", "manuell")


if __name__ == "__main__":
    raise SystemExit(kjør({"bevis": kontroller}))
