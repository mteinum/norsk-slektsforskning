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
    reservert = aktive.copy()
    plan = []
    for j in sorted(jobb, key=lambda x: -x["nytte"]/x["budsjett"]):
        if j["status"] != "klar" or j["brukt"] >= j["budsjett"]:
            continue
        if len(reservert) >= data["grense"] or any(overlapper(j, p) for p in reservert):
            continue
        plan.append(j["id"])
        reservert.append(j)
    fordeling = {j["bok"]: j["agent"] for j in reservert if "bok" in j}
    return dict(plan=plan, bokfordeling=fordeling if not konflikt else {}, konflikt=konflikt, over_grense=len(aktive) > data["grense"],
                oppslag=len(oppslag), unike=len(set(oppslag)), brukt=bruk,
                cache=sorted(set(data.get("cache", [])) | set(oppslag)),
                stopp=[j["id"] for j in jobb if j["brukt"] >= j["budsjett"]])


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
