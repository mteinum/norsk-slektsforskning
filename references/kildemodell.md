# Kildemodell, permanente ID-er og datamigrering

Gjelder prosjekter der slektsdataene ligger som hendelsestupler `(dato, tekst, kilde, url, S/B/T)`
per person. Modellen er et lag oppå dataene og krever ingen omskriving.

## Fem nivåer som ikke må blandes

| Nivå | Hva det er | ID | Telles som |
|---|---|---|---|
| Hendelse | én historisk påstand om én person | `EVT-nnnnnn` (`scripts/hendelses_id.py`) | hendelser |
| Kildehenvisning | kildeteksten og url-en slik de står i hendelsen | `SRC-nnnnnn` (url, ellers normalisert tekst) | henvisninger |
| Kildeobservasjon | én hendelse sett i ett dokument | hendelse × dokument | observasjoner |
| Dokument | protokollen, boka, avisnummeret, databasen | bib-nøkkel eller annen dokumentnøkkel | dokumenter |
| Opphav | det dokumentet bygger på | opphavskart `{dokument: opphav}` | uavhengige opphav |

`scripts/kildemodell.py` lager observasjonene og tallene. Rapporter alltid alle fem tallene, ikke
bare «antall kilder».

**Fallgruver som modellen fanger:**
- Samme url sitert med ulike kildetekster («Kirkebok X» og «Kirkebok X 1869–78») blir to
  dokumenter i referanselista. `kontroller()` melder `url_flere_dokumenter`. Rett kildeteksten.
- En url identifiserer en *post* (en person i en folketelling, en innførsel), ikke et dokument.
  Ulike personer i samme folketelling har ulike url-er, men samme dokument. Tell derfor dokumenter
  via dokumentnøkkelen, ikke via url.
- En hendelse som viser til to dokumenter («FT 1910 og 1920») har bare én url. Den kan ikke brukes
  til å sammenligne dokumenter.
- To aviser med samme pressetekst er to dokumenter, men ett opphav. Tre nettdatabaser som oppgir
  samme tapsliste er tre dokumenter, men ett opphav.
- En samtidig kilde er ikke sannferdig i alt den sier. Vurder hver opplysning for seg (feltet
  `påstand` i bevisvurderingen): en avis fra 1954 er samtidig for intervjuet, men et sekundært og
  svakt vitne om et fødselsår på 1800-tallet.

## Permanente hendelses-ID-er (versjon 2)

Krav: gyldige ID-er bevares, slettede gjenbrukes aldri, nye hendelser får nye ID-er, omsortering er
ufarlig, tekst- og datorettelser bevarer identiteten, en bevisvurdering følger aldri stille med til
en annen påstand, tvetydige tilfeller rapporteres.

| Endring | Hva skjer |
|---|---|
| Omsortering, regenerering | eksakt treff, samme ID |
| Bare datoen rettet (samme tekst, kilde, url) | sterk kobling, samme ID, logget |
| Språklig rettelse, klasse A (≥ 85 % lik, samme dato, kilde, url) | sterk kobling, samme ID, logget |
| Klasse B (småord inn/ut, omordning, omformulering) | uavklart («svak») |
| Klasse C (endret påstand: navn, tall, slektskap, usikkerhet, negasjon …) | uavklart («endret»), anbefal ny ID |
| Samme dato og kilde, men en annen påstand | **uavklart**, aldri automatisk |
| Dato og tekst rettet samtidig | uavklart |
| Kildehenvisning eller url endret | uavklart («kildeendring») |
| Flyttet til en annen person / endret personnummer | uavklart («flyttet») |
| Splitting eller sammenslåing | uavklart (flere kandidater) |
| Slettet uten kandidat | pensjonert, gjenbrukes aldri |
| Identiske hendelser | ulike ID-er, rapportert som dubletter |
| ID som 6. element i tupelen | autoritativ; pensjonert ID avvises |

Klassene (`klassifiser(a, b)` i `scripts/hendelses_id.py`): **A** er sikker språklig rettelse (store/små
bokstaver, tegnsetting, typografi, `[?]` eller et eksplisitt godkjent stavepar som døpt/døbt).
Ordlikhet alene kan aldri gi A. Det gjelder også dobbel konsonant i navn. **B** er mulig samme
hendelse og krever manuell vurdering. **C** er ny eller endret påstand (navn, sted, tall, slektskapsord,
sivilstand, usikkerhetsmarkør, negasjon, bevisstyrke, byttet ord). Bare A kan arve ID automatisk. Begrensning:
ordbasert; et nytt yrke med liten forbokstav som bare settes inn, blir B. Rapporten viser klasse og begrunnelse.

Arbeidsflyt:

```
hendelses_id.py data.py ider.json                      # tørrkjøring + kontrollrapport (exit 1 ved uavklart)
hendelses_id.py data.py ider.json --koble EVT-000123=h:1a2b3c4d --skriv
hendelses_id.py data.py ider.json --pensjoner EVT-000124 --skriv
```

`h:`-avtrykket står i rapporten for hver ny hendelse. Skriving avbrytes hvis noe er uavklart, og
hvis en ID ville forsvinne uten å bli pensjonert. Alle koblinger som ikke er eksakte, logges i
registeret (`logg`) med før- og etter-avtrykk.

**Bevisvurderinger:** lagre `gjelder` (avtrykket av hendelsen da den ble vurdert). Når hendelsen
endres, skal eksporten og testene si fra, slik at vurderingen kontrolleres på nytt.

**Migrering fra versjon 1:** versjon 2 leser versjon 1-registre. Kjør tørrkjøring, kontroller at
alle hendelser får eksakt treff, skriv, og sammenlign ID-settet før og etter (det skal være likt).

## Når bør ID-en flyttes inn i dataene?

Et eksplisitt ID-felt i den autoritative datamodellen er det mest robuste. Det forutsetter at dataene
er strukturerte (JSON/YAML/CSV) og ikke bygges prosedyralt (rettelser som filtrerer og erstatter
lister). Til da: bruk registeret med strenge regler og eksplisitte avgjørelser, og la nye hendelser
gjerne bære ID-en som 6. element.
