# Kildetype og bevisstyrke

Merkingen S/B/T (samtidig kilde, bok, tolkning) blander to spørsmål:

1. **Hva slags kilde er det?**
2. **Hvor godt dokumenterer den akkurat denne påstanden, og gjelder den riktig person?**

Eksempler (generelle):
- En arkivkatalog dokumenterer at en mappe finnes og hva katalogen sier om den. Den dokumenterer ikke innholdet i dokumentet før det er lest.
- En kirkebok dokumenterer at «Ola Olsen» giftet seg. At han er anens far, kan likevel være en tolkning.
- Et sammenstilt register (soldatregister, fangeregister) uten kildeangivelse per post kan ha avskriftsfeil. Kontroller dato mot primærkilder.
- To bøker av samme forfatter teller ikke som to uavhengige kilder.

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
