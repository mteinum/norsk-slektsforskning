#!/usr/bin/env python3
"""Kildemodell: skiller hendelser, kildeobservasjoner, dokumenter og opphav.

Bakoverkompatibelt lag over dataformatet (dato, tekst, kilde, url, S/B/T):

  hendelse          én historisk påstand om én person (har EVT-ID)
  kildehenvisning   kildeteksten + url slik den står i hendelsen (har SRC-ID)
  kildeobservasjon  én hendelse sett i ett dokument. En hendelse kan vise til flere dokumenter
                    («FT 1910 og 1920»), så det kan være flere observasjoner per hendelse
  dokument          protokollen, boka, avisnummeret eller databasen (f.eks. en bib-nøkkel)
  opphav            det underliggende opphavet. To aviser som trykker samme pressetekst er
                    to dokumenter, men ett opphav. Oppgis manuelt i et opphavskart

Bruk:
  obs = observasjoner(par, siter)      par fra hendelses_id.koble(); siter(kildetekst) -> [(dok, post)]
  tall = statistikk(obs, opphav)       opphav: {dok: opphavsgruppe}; manglende = eget opphav
  advarsler = kontroller(obs)          url som peker til flere dokumenter (samme post registrert
                                       som ulike dokumenter), og dokumenter som siteres med ulike
                                       kildetekster for samme url
"""
from collections import defaultdict


def observasjoner(par, siter):
    ut = []
    for eid, sid, nr, h in par:
        for dok, post in siter(h[2]):
            ut.append({"event_id": eid, "source_id": sid, "nr": nr, "dokument": dok, "post": post,
                       "url": h[3] or "", "kilde": h[2], "sbt": h[4]})
    return ut


def statistikk(obs, opphav=None):
    opphav = opphav or {}
    dok = {o["dokument"] for o in obs}
    return {"hendelser": len({o["event_id"] for o in obs}),
            "kildehenvisninger": len({o["source_id"] for o in obs}),
            "kildeobservasjoner": len(obs),
            "dokumenter": len(dok),
            "opphav": len({opphav.get(d, d) for d in dok})}


def kontroller(obs):
    per_url = defaultdict(set)
    tekster = defaultdict(set)
    antall = defaultdict(int)
    for o in obs:
        antall[o["event_id"]] += 1
    for o in obs:
        # en hendelse som viser til flere dokumenter («FT 1910 og 1920») har bare én url,
        # som gjelder ett av dem; den kan ikke brukes til å sammenligne dokumenter
        if o["url"] and antall[o["event_id"]] == 1:
            per_url[o["url"]].add(o["dokument"])
            tekster[o["url"]].add(o["kilde"])
    ut = []
    for url, d in sorted(per_url.items()):
        if len(d) > 1:
            ut.append({"type": "url_flere_dokumenter", "url": url, "dokumenter": sorted(d),
                       "kilder": sorted(tekster[url])})
    return ut


def uavhengige_opphav(dokumenter, opphav=None):
    """Antall uavhengige opphav blant dokumentene som støtter én påstand."""
    opphav = opphav or {}
    return len({opphav.get(d, d) for d in dokumenter})
