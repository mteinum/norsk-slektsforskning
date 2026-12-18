# Kildetype og bevisstyrke

Merkingen S/B/T (samtidig kilde, bok, tolkning) blander to spørsmål:

1. **Hva slags kilde er det?**
2. **Hvor godt dokumenterer den akkurat denne påstanden, og gjelder den riktig person?**

Eksempler (generelle):
- En arkivkatalog dokumenterer at en mappe finnes og hva katalogen sier om den. Den dokumenterer ikke innholdet i dokumentet før det er lest.
- En kirkebok dokumenterer at «Ola Olsen» giftet seg. At han er anens far, kan likevel være en tolkning.
- Et sammenstilt register (soldatregister, fangeregister) uten kildeangivelse per post kan ha avskriftsfeil. Kontroller dato mot primærkilder.
- To bøker av samme forfatter teller ikke som to uavhengige kilder.

## Informantavhengighet

For hver påstand, noter kilden, hvem som ga opplysningen, mulig avskrift og hva den uttrykkelig sier. Ukjent informant gir usikker uavhengighet. Ved uenighet behold begge vurderingene med begrunnelse. Bruk det svakeste forsvarlige utsagnet inntil motstriden er vurdert. En tallverdi for en enkeltkilde bestemmer aldri automatisk hypotesens status etter [forskningsprotokollen](research-protocol.md).

Ved anetap vurderes hver foreslått likhet for seg. En opplysning om en morbror skiller ikke alene mellom helsøsken og halvsøsken.

## Tilleggsmodell (bakoverkompatibel)

Behold S/B/T på hendelsene. Legg vurderingen i en egen struktur som peker på hendelsen. Feltene og validering står i `scripts/bevisvurdering.py`:

| Felt | Verdier |
|---|---|
| kildetype | O original kontrollert, A avskrift, K katalog, B bok, M muntlig, R register |
| bevis | 4 direkte, 3 sterkt underbygget, 2 sannsynlig, 1 mulig, 0 uavklart |
| identitet | samme skala, for om personen i kilden er personen i treet |
| samtidig, original | sann/usann |
| motstrid, avhengighet, begrunnelse | fritekst |

Skalaen 0–4 er en arbeidsskala for prosjektet, ikke en etablert genealogisk standard. Den faglige referanserammen er Genealogical Proof Standard: fullstendig søk, presise kildehenvisninger, analyse og korrelasjon, løsning av motstrid og en skriftlig begrunnelse.

## Regler for tekst som bygger på vurderingen

- Teksten kan ikke være mer bastant enn den svakeste av bevis og identitet.
- Ved bevis eller identitet ≤ 2: skriv hvem som sier det («ifølge …»), ikke det som fakta.
- Ikke omklassifiser alle hendelser mekanisk. Vurder dem når de faktisk gjennomgås.
- Ikke la en original være automatisk pålitelig. Vurder hvem som skrev, når og hvorfor.

## Kildeavhengighet

Tre gjengivelser av ett dokument er ikke tre uavhengige kilder. Hver vurdering kan derfor ha:

| avhengighetstype | betyr | eksempel (generelt) |
|---|---|---|
| original | kilden er selv opphavet | kirkebokinnførselen |
| avledet | gjengir en annen kilde | Digitalarkivets transkripsjon av innførselen; en bok som siterer et brev |
| felles_opphav | bygger på samme opphav som en annen kilde | to aviser som trykker samme pressetekst; flere nettdatabaser fra samme tapsliste; bøker og foredrag av samme forfatter |
| uavhengig | eget opphav | en folketelling og en kirkebok for samme person |
| ukjent | ikke vurdert | et register som ikke oppgir kilde |

`opphav` sier hva en avledet kilde eller en kilde med felles opphav bygger på. `uavhengige()` teller hvor mange uavhengige opphav en påstand har. Avhengige kilder teller én gang, og ukjent avhengighet teller ikke.

Typiske feller: et slektstre som bygger på bygdeboka, en transkripsjon og bildet den er laget fra, en lokalhistoriker som skriver om samme hendelse i flere bøker, og nettsteder som deler samme database.

## Permanente ID-er

Vurderinger knyttes til hendelser og kilder med permanente ID-er (`EVT-000001`, `SRC-000001`), ikke til radnummer, dato eller tekst. Se `scripts/hendelses_id.py`: et ID-register ved siden av dataene kobler hendelser til ID-er også etter tekst- og datoretting og omsortering. Slettede ID-er gjenbrukes aldri.


## Kontroller påstander før bokbygging

[Anetabell og anetap](anetabell.md) viser hvordan du registrerer hver ekstra aneplass og sammenligner eksplisitte kildeutsagn om datoer og foreldre med `assets/latex/anetabell.py`.
