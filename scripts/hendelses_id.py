#!/usr/bin/env python3
"""Permanente ID-er for hendelser og kilder, uten å endre dataformatet.

Problem: Hendelser lagres som tupler (dato, tekst, kilde, url, S/B/T) i en liste per person.
Rekkefølge, tekst og dato kan endres ved redigering, så de kan ikke brukes som identitet.

Løsning: et lite ID-register (JSON) ved siden av dataene:

  {"neste_hendelse": 249, "neste_kilde": 174,
   "hendelser": {"EVT-000001": {"nr": 2, "dato": "...", "kilde": "...", "url": "...", "tekst": "..."}},
   "kilder":    {"SRC-000001": {"nøkkel": "https://..."}},
   "pensjonert": ["EVT-000017"]}

- En ID tildeles én gang og endres aldri. Pensjonerte ID-er gjenbrukes aldri.
- Ved hver kjøring kobles dagens hendelser til registeret:
  1. eksakt: samme person, dato, kilde, url og tekst
  2. ellers beste kandidat hos samme person med samme kilde eller url, der enten datoen eller
     teksten er lik, eller teksten er minst 60 % lik. Det gjør at ID-en overlever både
     tekstretting og datorettelse, og omsortering.
  3. uten treff får hendelsen en ny ID.
  Registrerte hendelser som ikke lenger finnes, pensjoneres.
- Kilde-ID: nøkkelen er url hvis den finnes, ellers kildeteksten (normalisert).
- Registeret oppdateres bare når noe er nytt, og skrives sortert, slik at det blir deterministisk.

Bruk som modul:
  reg = last(sti); par = koble(reg, personer); lagre(reg, sti)
  par -> liste av (event_id, source_id, nr, hendelsestuple)
"""
import json, os, re, difflib

TERSKEL = 0.6


def tom():
    return {"neste_hendelse": 1, "neste_kilde": 1, "hendelser": {}, "kilder": {}, "pensjonert": []}


def last(sti):
    if not os.path.exists(sti):
        return tom()
    with open(sti, encoding="utf-8") as f:
        return json.load(f)


def lagre(reg, sti):
    reg = dict(reg)
    reg["hendelser"] = dict(sorted(reg["hendelser"].items()))
    reg["kilder"] = dict(sorted(reg["kilder"].items()))
    reg["pensjonert"] = sorted(set(reg["pensjonert"]))
    tekst = json.dumps(reg, ensure_ascii=False, indent=1, sort_keys=False) + "\n"
    if os.path.exists(sti) and open(sti, encoding="utf-8").read() == tekst:
        return False
    with open(sti, "w", encoding="utf-8") as f:
        f.write(tekst)
    return True


def kildenøkkel(kilde, url):
    if url:
        return url.strip()
    return re.sub(r"\s+", " ", kilde or "").strip().lower()


def _likhet(a, b):
    return difflib.SequenceMatcher(None, a or "", b or "").ratio()


def _ny(reg, felt, prefiks):
    n = reg[felt]
    reg[felt] = n + 1
    return f"{prefiks}-{n:06d}"


def koble(reg, personer):
    """personer: liste av dict med 'nr' og 'hendelser' (tupler). Returnerer liste av
    (event_id, source_id, nr, hendelse) i dataenes rekkefølge. Endrer reg på stedet."""
    # kilde-ID-er
    kilde_id = {v["nøkkel"]: k for k, v in reg["kilder"].items()}
    # kandidater per person
    ledige = {}
    for eid, v in reg["hendelser"].items():
        ledige.setdefault(v["nr"], {})[eid] = v
    resultat = []
    brukt = set()
    alle = [(p["nr"], h) for p in personer for h in p["hendelser"]]
    # runde 1: eksakte treff
    tildelt = {}
    for i, (nr, h) in enumerate(alle):
        for eid, v in ledige.get(nr, {}).items():
            if eid in brukt:
                continue
            if (v["dato"], v["kilde"], v.get("url") or "", v["tekst"]) == (h[0], h[2], h[3] or "", h[1]):
                tildelt[i] = eid; brukt.add(eid); break
    # runde 2: beste fuzzy treff
    for i, (nr, h) in enumerate(alle):
        if i in tildelt:
            continue
        best, bestpoeng = None, 0.0
        for eid, v in ledige.get(nr, {}).items():
            if eid in brukt:
                continue
            samme_kilde = v["kilde"] == h[2] or ((v.get("url") or "") and v.get("url") == h[3])
            if not samme_kilde:
                continue
            lik = _likhet(v["tekst"], h[1])
            poeng = lik + (0.5 if v["dato"] == h[0] else 0)
            if (v["dato"] == h[0] or lik >= TERSKEL) and poeng > bestpoeng:
                best, bestpoeng = eid, poeng
        if best:
            tildelt[i] = best; brukt.add(best)
    # runde 3: nye ID-er, og oppdater lagret fingeravtrykk
    for i, (nr, h) in enumerate(alle):
        eid = tildelt.get(i) or _ny(reg, "neste_hendelse", "EVT")
        reg["hendelser"][eid] = {"nr": nr, "dato": h[0], "kilde": h[2], "url": h[3] or "", "tekst": h[1]}
        brukt.add(eid)
        nøkkel = kildenøkkel(h[2], h[3])
        sid = kilde_id.get(nøkkel)
        if not sid:
            sid = _ny(reg, "neste_kilde", "SRC")
            reg["kilder"][sid] = {"nøkkel": nøkkel}
            kilde_id[nøkkel] = sid
        resultat.append((eid, sid, nr, h))
    # pensjoner hendelser som ikke finnes lenger
    for eid in list(reg["hendelser"]):
        if eid not in brukt:
            reg["pensjonert"].append(eid)
            del reg["hendelser"][eid]
    return resultat
