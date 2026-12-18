# Transkripsjon av håndskrift og trykk

Gjelder `paleographer` og alle som siterer originaler.

## Nivåer

1. **Diplomatisk transkripsjon:** tegn for tegn slik det står: original staving, store og små
   bokstaver, forkortelser (`Hu:`, `B:e`, `do`, `Spd.`), linjeskift markert med `|`, gjennomstreking
   som `~~tekst~~`, tillegg over linjen som `^tekst^`, rettelser som `[rettet fra «x»]`.
2. **Normalisert tekst:** forkortelser oppløst i hakeparentes (`H[ustr]u`), moderne ordskille, men
   navn og stedsnavn uendret.
3. **Oversettelse** (bare ved behov): i en egen linje, aldri blandet med transkripsjonen.

## Usikkerhet på ordnivå

- `[?]` etter et ord som er lest, men usikkert: `Havøsund [?]`.
- `[…]` for uleselig tekst; angi omfang hvis mulig: `[… ca. 6 bokstaver]`.
- Alternative lesninger: `Kri[?]stensd. / Bri[?]stensd.`.
- Ikke fyll inn ut fra forventning. Les bokstav for bokstav og sammenlign med samme skrivers hånd
  andre steder på siden (bokstavsammenligning).
- Ord delt over linjeskift uten bindestrek er vanlig. Vurder om to linjer hører sammen før du leser
  et navn som ukjent.

## Blindlesning ved avgjørende innførsler

Når en lesning avgjør en slektskobling eller en identitet:

1. To uavhengige paleografoppdrag får **samme originalbilde** (samme utsnitt og oppløsning).
2. Ingen av dem får vite forventet navn, tidligere lesning eller konklusjon.
3. Ingen av dem ser den andres transkripsjon.
4. Hovedagenten sammenligner ord for ord og registrerer enighet, uenighet og usikkerhet.
5. To KI-lesninger av samme bilde er **én kilde** (samme original). De styrker lesningen, ikke
   antallet uavhengige belegg.

### Isolasjon og standardinstruks

Erfaring (desember 2026): paleografer startet i prosjektmappa fikk git-statusen i konteksten, og filnavn i
`utsnitt/` avslørte sted, år og forventede navn. Begge meldte `blind: nei`. Gjør derfor slik:

- Kjør blindlesningen **utenfor prosjektets git-repo**, i en egen mappe med bare paleograf-agenten, lokale kopier av
  `transcription.md` og `research-protocol.md`, og bildet. Eksempel:
  `cd BLINDMAPPE && claude -p --agent paleographer --allowedTools Read --output-format json "<instruks>"`.
- Gi bildene nøytrale navn: `bilde.jpg` (hele siden eller oppslaget, innførselen markert med ramme) og
  `bilde-utsnitt.jpg` (forstørret). Ingen stedsnavn, år eller personnavn i filnavn, mappenavn eller instruks.
- Still ingen ledende spørsmål: ikke spør om et bestemt ord, navn, tall eller forhold står i innførselen.
- Bruk denne instruksen ordrett:

  > Transkriber hele den markerte innførselen i vedlagte kirkebokbilde så bokstavtro som mulig.
  > Bevar original skrivemåte, tegnsetting, forkortelser og linjeskift.
  > Marker usikre bokstaver og alternative lesninger.
  > Oppgi deretter en normalisert transkripsjon på originalspråket og norsk oversettelse.
  > Ikke søk i andre kilder. Ikke forsøk å identifisere personene utover det som står i dokumentet.

- Registrer blindhetsgraden per lesning: **blind** (isolert, nøytral), **delvis blind** (nøytral instruks, men noe
  kontekst kjent) eller **ikke blind**. Agentens egen `blind: ja/nei` er en del av registreringen.
- Sammenlign på ordnivå: enighet mellom de blinde lesningene, opplysninger bare én har lest, uenighet, og ord som
  fortsatt er usikre. Planlagt verktøy: `scripts/blindlesning.py` (se `TODO.md`).

## Språk og skrift

- Gotisk kursiv (norsk/dansk 1700–1800-tall), svensk kurrent og tysk kurrent (Sütterlin etter 1915):
  merk hvilken skrifttype du mener det er.
- Latin i kirkebøker (`Dom.`, `Sexag.`, `p.t.`, `sq.`): oversett i normalisert linje.
- Datoer: kirkelige høytider og søndager («Dom. Sexag. 1810») skal omregnes med kilde for
  omregningen, ellers merkes som tolkning.
- Tall: skill 1/7 og 4/9 ved sammenligning med andre tall på siden.

## Utsnitt

Lag et utsnitt av den avgjørende passasjen (beskåret, ikke manipulert utover kontrast), med filnavn
som sier kilde og innhold. Utsnittet er belegget for lesningen.
