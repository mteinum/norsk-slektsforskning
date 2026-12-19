"""Sammenlign kildehenvisninger uten å anta at samme side betyr samme innførsel."""
from collections import defaultdict
import re

from kvalitetskontroll import funn, kjør


def kontroller(data, rapporter=()):
    grupper = defaultdict(list)
    for p in data["P"]:
        for i, h in enumerate(p.get("hendelser", []), 1):
            sted = f"nr. {p['nr']}/H{i}"
            kilde = " ".join(h[2].casefold().split())
            url = (h[3] or "").strip()
            if not kilde:
                yield funn("mangler_kilde", sted, "Tomt kildefelt", "feil")
                continue
            da = re.search(r"^https?://media\.digitalarkivet\.no/view/(\d+)/(\d+)(?:[/?#]|$)", url)
            bilde = re.search(r"\bbilde\s*(\d+)\b", kilde)
            side = re.search(r"\b(fol|s|side)\.?\s*(\d+[ab]?)\b", kilde)
            post = re.search(r"\bnr\.?\s*(\d+[a-z]?)\b", kilde)
            bok = re.search(r"\b(klokkerbok|ministerialbok)", kilde)
            if da and bilde and int(bilde[1]) != int(da[2]):
                yield funn("bilde_url", sted, f"Oppgitt bilde {bilde[1]}, lenken viser {da[2]}")
            if da and bok:
                grupper["boktype", da[1]].append((sted, bok[1]))
            if da and side and post:
                felt = "fol" if side[1] == "fol" else "side"
                grupper["bildenummer", da[1], felt, side[2], post[1]].append((sted, da[2]))
            if da and side:
                grupper["sidetall", da[1], da[2], side[1]].append((sted, side[2]))
            if url and (post or bilde or "evt-" in kilde):
                grupper["kildelenke", kilde].append((sted, url))
            # Del bare ordrett transkripsjon når samme avgrensede felt har fått en nøkkel.
            if len(h) > 5 and isinstance(h[-1], dict) and "transkripsjon_id" in h[-1]:
                meta = h[-1]
                nøkkel = meta["transkripsjon_id"]
                tekst = meta.get("transkripsjon")
                if not isinstance(nøkkel, str) or not nøkkel.strip() or not isinstance(tekst, str) or not tekst.strip():
                    raise ValueError(f"{sted} mangler transkripsjon eller nøkkel")
                grupper["transkripsjon", nøkkel].append((sted, " ".join(tekst.split())))
    for nøkkel, rader in grupper.items():
        kode = nøkkel[0]
        if len({verdi for _, verdi in rader}) < 2:
            continue
        steder = ", ".join(sted for sted, _ in rader)
        tekst = "Ulike verdier for samme referanse"
        if kode not in ("transkripsjon", "kildelenke"):
            tekst = ", ".join(f"{sted}={verdi}" for sted, verdi in rader)
        yield funn(kode, steder, tekst, "manuell" if kode in ("sidetall", "kildelenke") else "avvik")


if __name__ == "__main__":
    raise SystemExit(kjør({"kilder": kontroller}))
