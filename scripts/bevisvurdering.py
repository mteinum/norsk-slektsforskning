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
  avhengighetstype  original | avledet | felles_opphav | uavhengig | ukjent
               original      = kilden er selv opphavet (et dokument, en innførsel)
               avledet       = gjengir en annen kilde (avskrift, transkripsjon, bok som siterer)
               felles_opphav = bygger på samme opphav som en annen brukt kilde (to aviser med
                               samme pressetekst, tre nettsteder fra samme tapsliste)
               uavhengig     = eget opphav, uavhengig av de andre kildene for påstanden
               ukjent        = ikke vurdert eller ikke mulig å avgjøre
  opphav       tekst eller kilde-ID: hva en avledet/felles-opphav-kilde bygger på
  vurdert      dato for siste vurdering (ÅÅÅÅ-MM-DD)
  kilde_id     valgfri kilde-ID når vurderingen gjelder én av flere kilder til samme hendelse
  gjelder      avtrykk («h:» + 8 heks) av hendelsen da den ble vurdert (hendelses_id.hash_for).
               Er hendelsen endret siden, må vurderingen kontrolleres på nytt. Slik følger
               en vurdering aldri stille med når en påstand skrives om.
  påstand      hva vurderingen gjelder når den ikke er hele hendelsen («fødselsår», «alder»).
               En samtidig kilde kan være sterk for én opplysning og svak for en annen
               (en avis fra 1954 om et intervju, men ikke om et fødselsår på 1800-tallet).

Prinsipper (inspirert av Genealogical Proof Standard, ikke en offisiell implementasjon):
- En originalkilde er ikke automatisk pålitelig; vurder hvem som skrev og hvorfor.
- Påstanden og identiteten vurderes hver for seg. En samtidig kirkebok kan gi bevis 4
  for at «en Erik Aronsen» giftet seg, men identitet 2 for at det er anens far.
- Den svakeste av bevis og identitet avgjør hvor bastant teksten kan være.
- Avhengige kilder teller ikke som uavhengig bekreftelse.
"""
import re
KILDETYPER = {"O", "A", "K", "B", "M", "R"}
AVHENGIGHET = {"original", "avledet", "felles_opphav", "uavhengig", "ukjent"}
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
    at = v.get("avhengighetstype")
    if at is not None and at not in AVHENGIGHET:
        feil.append(f"ugyldig avhengighetstype {at!r}")
    if at in ("avledet", "felles_opphav") and not v.get("opphav"):
        adv.append(f"avhengighetstype {at} uten opphav")
    if "vurdert" in v and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v["vurdert"])):
        feil.append("vurdert må være ÅÅÅÅ-MM-DD")
    if "gjelder" in v and not re.fullmatch(r"h:[0-9a-f]{8}", str(v["gjelder"])):
        feil.append("gjelder må være et avtrykk h:xxxxxxxx")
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


def uavhengige(vurderinger):
    """Antall uavhengige opphav blant flere vurderinger av samme påstand: kilder med samme
    opphav (felles_opphav/avledet) telles én gang. Ukjent avhengighet telles ikke som uavhengig."""
    opphav = set()
    for v in vurderinger:
        at = v.get("avhengighetstype", "ukjent")
        if at in ("original", "uavhengig"):
            opphav.add(v.get("kilde_id") or v.get("begrunnelse"))
        elif at in ("avledet", "felles_opphav"):
            opphav.add(v.get("opphav"))
    return len(opphav)
