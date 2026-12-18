# TODO (norsk-slektsforskning)

## scripts/blindlesning.py (ikke påbegynt)

Behov fra en praktisk forskningsrunde (desember 2026), der fire paleografiske lesninger av samme dåpsinnførsel ble
gjennomført:

- **Lekkasje gjennom git-status:** Agenter som startes med Agent-verktøyet i prosjektmappa, får øktens git-status i
  konteksten. Utsnitt med beskrivende filnavn i `utsnitt/` (f.eks. `r8_<sted>_dap<år>_<by>.jpg`) avslørte sted, år og
  forventede navn. To paleografer oppdaget det selv og meldte «blind: nei». `oppdragspakke.py bilde` gir nøytrale
  navn i pakken, men det hjelper ikke når andre filer i repoet har avslørende navn.
- **Lekkasje gjennom oppdragsteksten:** Et spørsmål som «står det et ord som angir at det er flere barn» er ledende.
- **Det som virket:** en egen mappe utenfor git (`claude -p --agent paleographer --allowedTools Read`), kopi av
  agentdefinisjonen med referansestier skrevet om til lokale kopier, bildet som `bilde.jpg` (markert med ramme) og
  `bilde-utsnitt.jpg`, og en fast, nøytral instruks. Kostnad ca. 0,3 USD per lesning (Opus).

Skriptet bør:
1. Lage en isolert mappe utenfor ethvert git-repo, med nøytrale filnavn, markert side og forstørret utsnitt.
2. Kopiere paleograf-agenten og bare `transcription.md` og `research-protocol.md` dit, og kontrollere at ingen fil
   eller sti i mappa inneholder forventede navn (liste gis av hovedagenten og brukes bare til kontrollen).
3. Bruke en standardisert nøytral instruks (se `references/transcription.md`, «Isolasjon og standardinstruks»).
4. Kjøre N uavhengige lesninger (`claude -p`, `--output-format json`), lagre svar, kostnad og blindhetserklæring.
5. Lage en ordnivå-sammenligning (enighet mellom blinde lesninger, avvik, usikre ord) og merke ikke-blinde lesninger.
6. Ha syntetiske tester (ingen personopplysninger) for lekkasjekontrollen og sammenligningen.

## scripts/kirkekalender.py (ikke påbegynt; etter at pågående forskning er ferdig)

Deterministisk historisk kirkekalender for norske (dansk-norske) kirkebøker:

- Påske (gregoriansk fra 1700 i Danmark-Norge; juliansk før) og bevegelige helligdager: søndager etter påske og
  trinitatis, advent, fastetid, store bededag (4. fredag etter påske; når den ble innført og
  avskaffet i Norge må dokumenteres med kilde, ikke fra minnet), Kristi himmelfart, pinse, 2. og 3. juledag, helligtrekonger, kyndelsmesse, maria
  budskap m.fl.
- Historiske betegnelser og forkortelser slik de står i kirkebøker («3. Sønd: efter Paaske», «24. Dom: efter Trin:»,
  «Dom. Septuag.», «2. Juledag», «Bededag»), også latinske former.
- Dokumenterte regler med kilde for hver regel og hvert år de gjelder (helligdagsreformen 1770 osv.).
- Utdata: dato, ukedag, og en merknad når betegnelsen er tvetydig. Ingen gjetting: ukjent betegnelse gir feil.
- Syntetiske tester mot kjente påskedatoer og kontrollerte eksempler.

Erfaring: en arkivar regnet «3. søndag etter påske 1791» om til en onsdag; riktig overskrift var «Bededag»
(store bededag 20.05.1791). Datoer utledet fra kirkeårsoverskrifter skal regnes ut med verktøy, ikke fra minnet.
