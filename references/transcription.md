# Transkripsjon av håndskrift og trykk

Gjelder `paleographer` og alle som siterer originaler.

Bruk **Claude Opus 5.6** (`claude-opus-5-6`) til gotisk håndskrift. Les innførselen i sammenheng og kontroller usikre navn, datoer og beløp i egne utsnitt. Behold usikkerheten dersom avskriftene spriker. Enighet mellom lesere av samme bilde gir fortsatt bare én historisk kilde.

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
  `cd BLINDMAPPE && claude -p --agent paleographer --model claude-opus-5-6 --allowedTools Read --output-format json "<instruks>"`.
- Gi bildene nøytrale navn: `bilde.jpg` (hele siden eller oppslaget, innførselen markert med ramme) og
  `bilde-utsnitt.jpg` (forstørret). Ingen stedsnavn, år eller personnavn i filnavn, mappenavn eller instruks.
- Still ingen ledende spørsmål: ikke spør om et bestemt ord, navn, tall eller forhold står i innførselen.
- Bruk denne instruksen ordrett:

  > Skriv av hele den markerte teksten i det vedlagte bildet så bokstavtro som mulig.
  > Bevar original skrivemåte, tegnsetting, forkortelser og linjeskift.
  > Marker usikre bokstaver og alternative lesninger.
  > Oppgi deretter en normalisert transkripsjon på originalspråket og norsk oversettelse.
  > Ikke søk i andre kilder. Ikke forsøk å identifisere personene utover det som står i dokumentet.

- Registrer blindhetsgraden per lesning som **B0–B3** (se tabellen under). Agentens egen `blind: ja/nei` er en del av
  registreringen; «blind: nei» gir alltid B0.
- Sammenlign på ordnivå: enighet mellom de blinde lesningene, opplysninger bare én har lest, uenighet, og ord som
  fortsatt er usikre.

### Verktøy: `scripts/blindlesning.py`

1. `forbered --bilde FIL --utsnitt x0,y0,x1,y1 --antall 2 [--forventet-fil termer.txt]` lager isolerte lesemapper
   utenfor git med nøytrale navn (`bilde.jpg` med markert innførsel, `bilde-utsnitt.jpg`, 2× og kontrast; metadata
   fjernet, ingen symlenker, originalen uendret), standardinstruksen og paleografens systemprompt. Forventede navn,
   steder, datoer og hypoteser lagres bare i en fasitmappe med tilfeldig navn og brukes bare til lekkasjekontroll.
2. `kontroller MAPPE` (gratis): lekkasjer i filnavn, instruks, systemprompt og metadata; git eller CLAUDE.md oppover;
   termer i brukerens CLAUDE.md og auto memory. Melder isolasjonsnivå og blindhetsgrad.
3. `les MAPPE` viser kommandoene for Claude Opus 5.6 (tørrkjøring). `--kjor` kjører betalt, én leser om gangen, bare etter bestått
   kontroll, med `--max-budget-usd` og `--max-turns`. Kostnad hentes med `agentbruk.py`.
4. `sammenlign MAPPE`: original per leser, ordnivå-avvik (navn, dato/tall, forkortelser), usikre ord, leserens egen
   `blind: ja/nei`, verktøyets blindhetsgrad, SHA-256 av originalen og kostnad. Ingen prosent og ingen flertallsfasit.

**Isolasjonsnivå:**

- **Streng** (`--bare`): laster ikke CLAUDE.md, auto memory, skills, underagenter, hooks eller MCP. Krever
  `ANTHROPIC_API_KEY` (API-betaling; abonnementsinnlogging brukes ikke i bare-modus).
- **Standard** (egen mappe utenfor git, `--disable-slash-commands`, `--strict-mcp-config`, `--tools Read`): fjerner
  prosjektets kontekst, men Claude Code laster fortsatt **brukerprofilen**: den globale `~/.claude/CLAUDE.md`, hooks
  fra plugins og brukerinnstillinger, instrukser fra tilkoblede tjenester og øktens brukeropplysninger (f.eks. e-post).
  Er etternavnet i brukerens e-post eller profil det samme som et forventet slektsnavn, er lesningen ikke blind for
  det navnet. Bruk da streng isolasjon (B3), eller registrer lesningen som B0 for det navnet.

Kontrollen er statisk: den ser hva som ligger i mappene og brukerens filer, ikke hva en kjøring faktisk lastet.

**Velg en nøytral plassering.** Leseren ser stien til arbeidsmappa. Bruk standardplasseringen (systemets
midlertidige mappe, `mktemp -d`), ikke en mappe hvis sti inneholder prosjektnavn, slektsnavn eller brukernavn.
I røyktesten (desember 2026) la operatøren lesemappa under en midlertidig mappe oppkalt etter slektsprosjektet,
og leseren meldte at stien og brukerens e-post inneholdt et slektsnavn. Kontrollen ser bare etter de oppgitte termene.

**Blindhetsgrader** (verktøyets vurdering; registreres for hver lesning):

| Grad | Betydning | Begrensning |
|---|---|---|
| **B0** | Forventet lesning kjent: lekkasje funnet, eller leseren melder «blind: nei» | Kontrollesning, ikke blind |
| **B1** | Nøytral instruks, men eksisterende prosjektkontekst (git-repo, CLAUDE.md/.claude; f.eks. paleograf via Agent-verktøyet i prosjektmappa) | Git-status, filnavn og prosjektinstrukser kan avsløre navn uten at kontrollen ser det |
| **B2** | Isolert arbeidsmappe utenfor git, men global brukerkontekst (standard isolasjon) | Brukerens CLAUDE.md, memory, hooks, MCP-instrukser og brukeropplysninger (e-post) lastes; bare CLAUDE.md, memory og skills kontrolleres. Samme etternavn som brukeren = i praksis B0 for det navnet |
| **B3** | Isolert kjøring uten prosjekt- og brukerkontekst (`--bare`), forventede termer oppgitt og ikke funnet | Bildet selv (stempler, påskrifter), modellens forhåndskunnskap og at kontrollen er statisk |

Streng isolasjon uten forventede termer gir B2, fordi lekkasje da ikke er kontrollert. To blindlesninger bør være
B3, eller B2 med begrunnelse i rapporten.

Sammenligningen bruker graden som ble lagret da hver lesning startet. En ny
kontroll kan senke graden ved lekkasje. Å legge til eller fjerne en API-nøkkel
endrer ikke den opprinnelige isolasjonen. Manglende startgrad gir «ikke vurdert»,
med mindre det finnes grunnlag for B0.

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
