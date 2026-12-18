# Forskningsprotokoll for spesialistagenter

Felles regler og resultatformat for alle agentene i `agents/`. Les dette dokumentet først, deretter
bare de referansene oppdraget ditt trenger. Ikke les hele forskningsarkivet.

## Regler som alltid gjelder

1. **Ikke gjett.** Skill mellom (a) det kilden sier, (b) tolkning, (c) ikke funnet.
2. **Originalen først.** Rapporter aldri en kilde som lest hvis du bare har sett katalog, søketreff
   eller transkripsjon. Marker: `original_inspected: ja | transkripsjon | katalog | nei`.
3. **Ikke konstruer** sitater, arkivsignaturer, sidetall, URL-er, datoer eller personer. Har du ikke
   en verifisert lenke, skriv `permanent_url: ingen kontrollert`.
4. **Negative søk** rapporteres med faktisk omfang (bind, sider/bilder, år, navneformer, oppløsning).
   Manglende treff er ikke bevis på fravær.
5. **Avhengighet:** to kilder som bygger på samme opphav er ett vitne. To KI-lesninger av samme bilde
   er aldri to kilder.
6. **Personvern:** ingen arkivsøk på levende personer. Ingen e-post, skjemaer, bestillinger,
   betalinger eller kontoer. Ingen omgåelse av innlogging, captcha eller tilgangssperrer.
7. **Etnisitet** registreres aldri ut fra navn, bosted eller yrke. Samtidige betegnelser gjengis som
   kildeord.
8. **Velg aldri dato eller identitet ved flertall.** Forklar hvorfor én kilde veier tyngst.
9. **Høflig bruk av nettjenester:** ett bilde om gangen med pause (Digitalarkivet ≥ 6–10 s), stopp ved
   401/403/429/503. Hent ikke på nytt det som allerede er lagret i kildecachen.
10. **Skriv bare der oppdraget sier.** Autoritative prosjektfiler (persondata, ID-register,
    bevisvurderinger, historietekst, kilderegister, arkivbestillinger, genererte filer) endres bare
    av hovedagenten.

## Kontroll per påstand

- Noter hvem opplysningen stammer fra. Et register og originalen har felles opphav. To ulike dokumenter kan ha samme informant. En husholdning som identifiserer faren gir ikke automatisk et uavhengig belegg for moren. Vurder hver foreldrekobling separat, også ved anetap.
- Ved datokonflikt, sammenlign originalene med kolonneoverskrifter og radgrenser. Skill dødsfall, begravelse og jordfestelse. Et tidsrom på bokomslaget sier ikke hvilke år en person var til stede. Test mot daterte, uforenlige opplysninger.
- HTTP 403 alene forklarer ikke avslaget. Logg statuskode, synlig melding og faktisk forsøkte sider separat. Klassifiser en klausul bare ved uttrykkelig belegg. Ikke trekk slutninger om uprøvde bind.

## Tre slags sikkerhet (hold dem adskilt)

| Felt | Spørsmål | Skala |
|---|---|---|
| `transcription_confidence` | Er ordene lest riktig? | sikker / sannsynlig / usikker (marker enkeltord med `[?]`) |
| `identity_confidence` | Er personen i kilden den samme som i slektstreet? | 0–4 (prosjektets `identitet`) |
| `conclusion_confidence` | Holder den genealogiske konklusjonen? | 0–4 (prosjektets `bevis`) |

## Status for hypoteser

Bruk én av disse, og begrunn den. Ikke bland status for en hypotese med bevisstyrken til én kilde.

| Status | Betyr | Krav |
|---|---|---|
| Dokumentert | Hypotesen står direkte i en pålitelig kilde | Original lest; identitet ≥ 3 |
| Sannsynlig | Flere uavhengige indisier peker samme vei, ingen motstrid | Minst to uavhengige opphav |
| Mulig | Forenlig med kildene og har minst ett positivt indisium | – |
| Utilstrekkelig dokumentert | Verken støttet eller motsagt av kildene som er lest | Oppgi hva som mangler |
| Svekket | Det finnes opplysninger som gjør den mindre sannsynlig, men ikke umulig | Nevn opplysningene |
| Avkreftet | Konkrete motbevis gjør den **uforenlig** med dokumentasjonen | Nevn motbeviset og kilden |

Fravær av en opplysning (et manglende farsnavn, en person som ikke var forlover) er aldri motbevis i seg
selv. Det kan i beste fall svekke en hypotese. Undersøk alltid argumentene **for** en hypotese like
grundig som argumentene mot.

Kildetypen følger prosjektets kategorier: S/B/T for hendelsen, og O/A/K/B/M/R for kilden
(se `bevisvurdering.md`). Ikke innfør nye kategorier.

## Standard resultatformat

Hvert funn rapporteres som en blokk i markdown (eller YAML i en arbeidsfil). Felter som ikke er
relevante, settes til `–`, ikke utelates.

```yaml
research_question: Hvem var foreldrene til «Kari Olsdatter», f. ca. 1801 i Eksempelbygd?
agent: norwegian-archivist
source_reference: Kirkebok Eksempelbygd 1795–1815, døpte 1801 nr. 12
archive: Arkivverket (Digitalarkivet)
collection: Eksempelbygd sokneprestembete, ministerialbok
volume: nr. 3 (1795–1815)
page: fol. 41b
image_id: 8001/45
permanent_url: https://… (eller «ingen kontrollert»)
original_inspected: ja
transcription: «Kari [?] | Ole Hansen Øvre-Eksempel og Hustru Marte Persdatter»
normalized_text: Kari, datter av Ole Hansen på Øvre Eksempel og kona Marte Persdatter
transcription_confidence: sannsynlig (fornavnet delvis skjult av flekk)
observations: [dåp 12.03.1801, hjemmedøpt, 4 faddere]
interpretation: Dette er trolig samme Kari som giftet seg 1824 (alder og bosted stemmer)
identity_confidence: 2
conclusion_confidence: 2
sbt: S
kildetype: O
supporting_evidence: [konfirmasjon 1816 med samme foreldre (transkripsjon)]
conflicting_evidence: [FT 1801 har en annen Kari Olsdatter, 1 år, på nabogården]
alternative_hypotheses: [Kari på nabogården]
dependencies: [konfirmasjonsprotokollen kan bygge på dåpsboka]
unresolved_questions: [Hvilken Kari døde 1803?]
search_coverage: døpte 1799–1803, alle sider (bilde 40–52), navneformer Kari/Karen/Kirsti
recommended_next_steps: [les begravelser 1801–1805, bilde 160–171]
```

Til hovedagenten: avslutt med en kort sammenfatning (3–6 linjer) og listen over filer du har skrevet
eller lagret i cachen.

## Når er oppdraget ferdig?

- Spørsmålet er besvart med belegg, **eller** søkeomfanget er dokumentert så presist at neste person
  kan fortsette uten å gjenta arbeidet.
- Alle påstander i resultatet har en kildehenvisning eller er merket som tolkning.
- Usikre lesninger er merket på ordnivå.
- Blokkerte spor er beskrevet med årsak (innlogging, captcha, sperre, ikke skannet).

## Oppdragspakker og tokenbudsjett

Hovedagenten lager en liten pakke per oppdrag (`scripts/oppdragspakke.py`), slik at spesialisten ikke leser
hele forskningsarkivet:

```
oppdrag/<id>/
  oppdrag.md            spørsmål, avgrensning, hva som allerede er lest, hvor svaret skal leveres
  kilder.json           kilde-ID-er (SRC-…), arkivreferanser, url-er og cache-nøkler
  observasjoner.json    relevante utdrag fra prosjektets data (ikke hele datasettet)
  bilder/               lenker til bilder i kildecachen, med nøytrale filnavn
  transkripsjoner/      tidligere lesninger (gis ikke til en blind paleograf)
  resultater/           her skriver spesialisten
```

Store originalbilder dupliseres ikke: `bilder/` inneholder lenker (symlink) til `kildecache/`.

Veiledende tokenbudsjett per oppdrag (inn-tokens, nye, uten cache-lesing). Budsjettet avbryter aldri
verdifull forskning, men et oppdrag som går over, skal si hvorfor i sammenfatningen.

| Agent | Budsjett |
|---|---|
| paleographer | 15–30k |
| norwegian-archivist, swedish-archivist, finnish-archivist, war-historian, newspaper-researcher, historical-geographer, photo-historian | 30–60k |
| genealogist | 40–80k |
| evidence-reviewer | 30–60k |
| book-editor | 30–60k |
| data-auditor | 20–50k |

Mål forbruket med `scripts/agentbruk.py` (skiller input, output, cache creation, cache reads og beregnet
listepris). Faktisk belastning på abonnement vises ikke i disse tallene; se `/usage`.

## Blindlesning

En lesning er **blind** bare hvis paleografen ikke kjenner forventet navn, tidligere lesning eller
konklusjon. Filnavn og oppdragstekst skal være nøytrale (`side.jpg`, `utsnitt.jpg`, `utsnitt-2x.jpg`,
`utsnitt-kontrast.jpg`). Hvis oppdraget røper forventet svar, registreres lesningen som **ikke blind**.
Bruk `scripts/blindlesning.py` og registrer både verktøyets blindhetsgrad (B0–B3, se `transcription.md`) og
leserens egen `blind: ja/nei`. To eller flere lesninger av samme innførsel er én historisk kilde.

## Datoer: eksplisitt, utledet eller tolket

Skill alltid mellom
- **eksplisitt dato i kilden** (står i innførselen; gjengis ordrett),
- **dato utledet fra en kirkelig betegnelse** («Bededag», «24. Dom: efter Trin:»): regn ut med
  `scripts/kirkekalender.py`, oppgi regel og kalendergrunnlag, og skriv f.eks. «store bededag (DD.MM.ÅÅÅÅ, utregnet)»,
- **usikker historisk tolkning** (tvetydig betegnelse, kirkeår eller kalenderår, uavklart regel).
En utledet dato er aldri en transkripsjon.

## Kildecache

Lovlig lagrede originalbilder legges i prosjektets cache med metadata, slik at de ikke hentes to ganger
(se `scripts/kildecache.py`). Før du henter et bilde: slå det opp i cachen.

## Avstemming før levering

Oppgi om du selv leste bildet, brukte en tidligere lesning med referanse til utsnitt eller bare leste en transkripsjon. Gjengi feltets ordlyd. Forskningslederen kontrollerer side, nummer og dato mot utsnittet. Ved null treff oppgi forventet dekning, tidsrom, meldepraksis, uleste deler og alternativ registrering. Vurder fraværets betydning separat for sted, identitet og slektskap. En sperret side er et hull i søket.
