"""Reserver bildeintervaller og følg agentbudsjett."""
import argparse
import json
from pathlib import Path

import os
import tempfile


def overlapper(a, b):
    if a.get("bok") and a["bok"] == b.get("bok") and a["agent"] != b["agent"]:
        return True
    return a["serie"] == b["serie"] and max(a["fra"], b["fra"]) <= min(a["til"], b["til"])


def analyser(data):
    jobb = data["oppdrag"]
    if data.get("agentgrenser"):
        import math
        for j in jobb:
            for verdi in (j["brukt"], j["budsjett"]):
                if type(verdi) not in (float, int) or not math.isfinite(verdi):
                    raise ValueError("Ugyldig ressursverdi")
    if len({j["id"] for j in jobb}) != len(jobb) or data["grense"] < 1:
        raise ValueError("Duplikat eller ugyldig grense")
    aktive, bruk, oppslag = [], {}, []
    for j in jobb:
        if not (1 <= j["fra"] <= j["til"] and j["budsjett"] > 0 and j["brukt"] >= 0
                and j["status"] in {"klar", "aktiv", "venter", "ferdig"}):
            raise ValueError(j["id"])
        if "bok" in j and (not isinstance(j["bok"], str) or not j["bok"].strip()
                           or j["bok"] != j["bok"].strip()):
            raise ValueError("Bruk en entydig bok-ID")
        if j["status"] in ("aktiv", "venter"):
            aktive.append(j)
        bruk[j["agent"]] = bruk.get(j["agent"], 0) + j["brukt"]
        for bilde in j.get("bilder", []):
            if not j["fra"] <= bilde <= j["til"]:
                raise ValueError("Bilde utenfor intervall")
            oppslag.append(f'{j["serie"]}/{bilde}')
    konflikt = [[a["id"], b["id"]] for i, a in enumerate(aktive)
                for b in aktive[:i] if overlapper(a, b)]
    # Samme agent kan ha flere jobber, også i forskjellige bølger.
    grenser = data.get("agentgrenser", {})
    if not isinstance(grenser, dict) or any(type(v) is not int or v < 1 for v in grenser.values()):
        raise ValueError("Agentgrenser må være positive heltall")
    if set(grenser) - set(bruk):
        raise ValueError("Agentgrense uten tilsvarende agent")
    rest = {a: v - bruk[a] for a, v in grenser.items()}
    ledig = rest.copy()
    for j in aktive:
        if j["agent"] in ledig:
            ledig[j["agent"]] -= max(0, j["budsjett"] - j["brukt"])
    overbooket = [a for a, v in ledig.items() if v < 0]
    reservert = aktive.copy()
    plan = []
    for j in sorted(jobb, key=lambda x: -x["nytte"]/x["budsjett"]):
        if j["status"] != "klar" or j["brukt"] >= j["budsjett"]:
            continue
        if len(reservert) >= data["grense"] or any(overlapper(j, p) for p in reservert):
            continue
        agent = j["agent"]
        behov = j["budsjett"] - j["brukt"]
        if agent in ledig:
            if behov > ledig[agent]:
                continue
            ledig[agent] -= behov
        plan.append(j["id"])
        reservert.append(j)
    fordeling = {j["bok"]: j["agent"] for j in reservert if "bok" in j}
    return dict(plan=plan, bokfordeling=fordeling if not konflikt else {}, konflikt=konflikt, over_grense=len(aktive) > data["grense"],
                oppslag=len(oppslag), unike=len(set(oppslag)), brukt=bruk,
                cache=sorted(set(data.get("cache", [])) | set(oppslag)),
                overbooket=overbooket, agentrest=rest, ledig_etter_plan=ledig,
                stopp=[j["id"] for j in jobb if j["brukt"] >= j["budsjett"]
                       or (j["status"] != "ferdig" and rest.get(j["agent"], 1) <= 0)])


def behandle(fil, reserver=None):
    import fcntl
    if not reserver:
        return analyser(json.loads(fil.read_text(encoding="utf-8")))
    with fil.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(fil.read_text(encoding="utf-8"))
        r = analyser(data)
        if r["konflikt"] or reserver not in r["plan"]:
            raise ValueError("Oppdraget er ikke ledig i planen")
        for j in data["oppdrag"]:
            if j["id"] == reserver:
                j["status"] = "aktiv"
        with tempfile.NamedTemporaryFile("w", dir=fil.parent, delete=False, encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(f.name, fil)
        return analyser(data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fil", type=Path)
    p.add_argument("--reserver")
    a = p.parse_args()
    print(json.dumps(behandle(a.fil, a.reserver), ensure_ascii=False, indent=2))
