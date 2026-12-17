#!/usr/bin/env python3
"""Bevisvurdering: et tillegg til sikkerhetsmerkingen S/B/T.

S/B/T sier hva slags kilde en hendelse bygger på (S = samtidig kilde, B = bok/sekundær,
T = tolkning). Det sier ikke hvor godt kilden dokumenterer *akkurat denne påstanden*,
og heller ikke om personen i kilden faktisk er den samme som i slektstreet.
Denne modulen legger til en separat vurdering uten å endre eksisterende data.

Felter i en vurdering (alle valgfrie unntatt kildetype, bevis og begrunnelse):
  kildetype    O = originaldokument kontrollert mot bilde
               A = avskrift/transkripsjon (ikke kontrollert mot bilde)
               K = arkivkatalog (beskriver et dokument som ikke er lest)
               B = bok eller annen sekundærlitteratur
               M = muntlig overlevering
               R = register eller sammenstilt database
  bevis        4 direkte dokumentert, 3 sterkt underbygget, 2 sannsynlig, 1 mulig, 0 uavklart
               (prosjektets egen skala, ikke en etablert standard)
  samtidig     True/False: er kilden skrevet på eller nær tidspunktet?
  original     True/False: er originalen sett?
  identitet    0–4: hvor sikkert er det at personen i kilden er personen i treet?
  motstrid     tekst: hvilke kilder sier noe annet
  avhengighet  tekst: bygger kilden på en annen kilde som allerede er brukt?
  begrunnelse  tekst (påkrevd)

Prinsipper (inspirert av Genealogical Proof Standard, ikke en offisiell implementasjon):
- En originalkilde er ikke automatisk pålitelig; vurder hvem som skrev og hvorfor.
- Påstanden og identiteten vurderes hver for seg. En samtidig kirkebok kan gi bevis 4
  for at «en Erik Aronsen» giftet seg, men identitet 2 for at det er anens far.
- Den svakeste av bevis og identitet avgjør hvor bastant teksten kan være.
- Avhengige kilder teller ikke som uavhengig bekreftelse.
"""
KILDETYPER = {"O", "A", "K", "B", "M", "R"}
SKALA = range(0, 5)
SBT = {"S", "B", "T"}
PAAKREVD = ("kildetype", "bevis", "begrunnelse")
FORVENTET_SBT = {"O": {"S"}, "A": {"S", "T"}, "K": {"S", "B", "T"}, "B": {"B", "T"}, "M": {"B", "T"}, "R": {"B", "T", "S"}}


def valider(v, sbt=None):
    """Returnerer (feil, advarsler) for én vurdering. sbt = hendelsens eksisterende merke."""
    feil, adv = [], []
    for k in PAAKREVD:
        if k not in v or v[k] in ("", None):
            feil.append(f"mangler {k}")
    kt = v.get("kildetype")
    if kt is not None and kt not in KILDETYPER:
        feil.append(f"ugyldig kildetype {kt!r}")
    for k in ("bevis", "identitet"):
        if k in v and v[k] not in SKALA:
            feil.append(f"{k} må være 0–4, ikke {v[k]!r}")
    if sbt is not None and sbt not in SBT:
        feil.append(f"ugyldig S/B/T {sbt!r}")
    if kt in FORVENTET_SBT and sbt in SBT and sbt not in FORVENTET_SBT[kt]:
        adv.append(f"S/B/T={sbt} er uvanlig for kildetype {kt}")
    if kt == "K" and v.get("bevis", 0) >= 4:
        adv.append("katalogpost gir sjelden bevis 4 for innholdet i et ulest dokument")
    if sbt == "S" and v.get("identitet", 4) <= 2:
        adv.append("samtidig kilde, men identiteten er bare sannsynlig: teksten bør si det")
    return feil, adv


def samlet(v):
    """Den svakeste av bevis og identitet (identitet regnes som 4 hvis den ikke er oppgitt)."""
    return min(v.get("bevis", 0), v.get("identitet", 4))


if __name__ == "__main__":
    print(__doc__)
