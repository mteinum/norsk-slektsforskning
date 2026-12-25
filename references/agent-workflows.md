# Spesialistagenter og arbeidsflyt

Agentene ligger i `agents/` og installeres med `scripts/installer-agenter.py`. De er Claude Code-subagenter
(Markdown med YAML-frontmatter). Kontrollert mot Claude Code 2.1.332 og dokumentasjonen på
code.claude.com/docs/en/sub-agents (desember 2026).

## Hvordan Claude Code bruker dem

- **Plassering:** `.claude/agents/` i prosjektet (anbefalt) eller `~/.claude/agents/` for brukeren.
  Prosjektets definisjon går foran brukerens ved samme navn. Plugin-agenter har lavest prioritet.
- **Oppdagelse:** nye og endrede filer oppdages uten omstart og brukes ved neste delegering. Det finnes
  ingen dokumentert kommando som lister alle oppdagede definisjoner; kontroller ved å delegere med
  navn («Bruk paleographer til …») eller `claude --agent <navn>`.
- **Delegering:** automatisk ut fra `description`, eller eksplisitt ved navn / @-omtale. Hovedagenten
  kaller dem med Agent-verktøyet (`subagent_type: <navn>`).
- **Kontekst:** hver agent starter med tom kontekst: sin egen tekst, prosjektets CLAUDE.md, oppdraget
  og miljøinfo. Den ser ikke hovedsamtalen. Bare sluttsvaret går tilbake.
- **Skills forhåndslastes ikke.** Feltet `skills:` ville lastet hele SKILL.md inn i hver agent. Agentene
  leser i stedet `research-protocol.md` og 1–3 små referanser. Det sparer tokens.
- **MCP-verktøy:** alle agentene har `disallowedTools: "mcp__*"` i tillegg til en eksplisitt `tools`-liste,
  slik at e-post-, dokument- og kalenderkoblinger i økten ikke blir tilgjengelige for fagagentene.
  (Kontrollert: agentene lastes og rapporterer bare verktøyene i lista. At jokertegnet faktisk sperrer
  hver MCP-server, er ikke verifisert uavhengig.)
- **Modellvalg.** Paleografen bruker den [fulle modell-ID-en](https://code.claude.com/docs/en/sub-agents#choose-a-model)
  `claude-opus-5-6` for å beholde samme versjon ved lesing av gotisk håndskrift.
  De øvrige rollene bruker modellaliaser.
- **Rekkefølge for modellvalg.** Claude Code bruker den første som er satt av `model` i selve agentkallet,
  `model:` i agentdefinisjonen, miljøvariabelen `CLAUDE_CODE_SUBAGENT_MODEL` og modellen i samtalen som starter agenten
  ([dokumentasjon](https://code.claude.com/docs/en/sub-agents#choose-a-model), kontrollert 25.12.2026).
  `general-purpose` arver derfor Opus når hovedøkta kjører Opus. Se [reglene under](#modellvalg-ved-delegering).

## Agentene

| Agent | Modell | Verktøy | Brukes til | Ikke til |
|---|---|---|---|---|
| norwegian-archivist | sonnet | Read, Grep, Glob, Bash, Write, WebFetch, WebSearch | norske originalkilder, søkeomfang | svenske/finske/tyske arkiver, avgjørende håndskrift |
| swedish-archivist | sonnet | samme | Riksarkivet, husförhör, flytt, soldatnavn | captcha uten åpnet økt |
| finnish-archivist | sonnet | samme | finske sogn, Astia, HisKi, SSHY, rippikirjat og flytting | avgjørende håndskrift og endelig identitetsvurdering |
| war-historian | opus | samme | tapsmeldinger, fangearkiver, domstoler, krigsdagbøker | å tilskrive personer kamphandlinger uten kilde |
| newspaper-researcher | sonnet | samme | NB-aviser, annonser, felles opphav | bøker med NB-tilgang |
| paleographer | claude-opus-5-6 | Read | diplomatisk transkripsjon, blindlesning | søk, identitetsvurdering |
| family-reconstructor | sonnet | Read | søsken, barnetall og kandidatfamilier | nye kildesøk og avgjørelser om aner |
| genealogist | opus | Read, Grep, Glob, Bash, Write | identitet, husstander, FAN, motstrid | store arkivsøk |
| historical-geographer | sonnet | Read, Grep, Glob, Bash, Write, WebFetch, WebSearch | steder, eiendom, grenser, GeoJSON | personidentifikasjon |
| photo-historian | sonnet | samme | datering, proveniens, metadata | identifikasjon ved utseende |
| evidence-reviewer | opus | Read, Grep, Glob, WebFetch, WebSearch | avkrefte konklusjoner | å skrive filer |
| book-editor | sonnet | Read, Grep, Glob, Bash, Edit, Write | boktekst, LaTeX, visuell kontroll | persondata |
| data-auditor | sonnet | Read, Grep, Glob, Bash, Edit, Write | validering, ID-er, tester, personvern | å endre historiske opplysninger |

Haiku er ikke valgt for noen fagrolle: rutinekontroller kjøres som skript. Sett `model: haiku` på en
kopi av `data-auditor` hvis du vil ha en billig mekanisk kontrollør.

### Eksempeloppdrag (oppdiktede personer)

- **norwegian-archivist:** «Finn begravelsen til Ola Eksempelsen, død ca. 1850 i Eksempelbygd. Søk 1848–1852,
  alle navneformer. Lever standardformatet i `forskning/arbeid/ola-begravelse.md`.» → treff eller negativt
  søk med omfang, utsnitt, cache-nøkler.
- **finnish-archivist:** «Følg begge kandidatene fra dåpsregisteret i oppdragspakken til neste
  rippikirja. Les maksimalt åtte bilder. Oppgi gård, sidehenvisninger og hvor kjeden brytes.»
  Se [finske arkiver](finnish-archives.md).
- **swedish-archivist:** «Følg Per Persson, f. ca. 1820 i Eksempelsocken, i husförhörslängdene 1815–1845 til
  død eller utflytting.» → husstand, flyttedatoer, bildeid per side.
- **war-historian:** «Finn tapsmeldingen for et fly som styrtet ved Eksempeløya i mai 1942.» → samtidig
  melding, kildegenealogi for nettdatabasene, nivå A/B/C.
- **newspaper-researcher:** «Søk dødsannonser for Kari Eksempel, Eksempelby, 1950–1955.» → treff med side,
  utsnitt og opphavsvurdering.
- **paleographer:** «Transkriber innførsel nr. 19 i vedlagte bilde (`cache/…/abc.jpg`). Ingen forventning
  oppgis.» → diplomatisk og normalisert tekst, `[?]` per ord, sammenligningsord.
- **genealogist:** «Er Hans Hansen i vielsen 1840 og Hans Hansen i FT 1865 samme mann? Materialet ligger i
  `forskning/arbeid/hans/`.» → kandidatmatrise, bevis/identitet 0–4, GPS-konklusjon.
- **historical-geographer:** «Lokaliser handelsstedet Eksempelvik ca. 1840.» → koordinat med presisjon og kilde.
- **photo-historian:** «Dater og beskriv vedlagte fotografi; finn originalen.» → dateringsintervall,
  proveniens, rettigheter.
- **evidence-reviewer:** «Prøv konklusjonen ‹A er far til B› i `forskning/arbeid/b-far.md`.» → holder /
  med forbehold / holder ikke, med mangler.
- **book-editor:** «Skriv avsnittet om B ut fra vurderingene i … og bygg boka.» → tekst, sidetall, visuell
  kontroll.
- **data-auditor:** «Kontroller dataene etter dagens endringer.» → testresultater, ID-rapport, personvern.

## Forskningsleder (hovedagenten)

1. **Del opp spørsmålet** i delspørsmål som kan besvares av én agent hver, med tydelig avgrensning
   (kilde, periode, sted, navneformer) og en egen arbeidsfil.
2. **Velg spesialist** etter tabellen. Gi korte oppdrag: spørsmål, kjent materiale (stier, ikke innhold),
   hva som allerede er lest, og hvor resultatet skal skrives.
3. **Unngå overlapp:** to agenter får aldri samme kilde eller samme arbeidsfil. Før en logg over hvem som
   har hvilke bind.
4. **Nettleser:** hovedagenten følger [automatisk nettleservalg](../SKILL.md#automatisk-nettleservalg-ved-oppstart).
   Bare hovedagenten bruker nettleseren. Gi spesialistene tillatte kildebilder eller lenker.
   Ved manuell bruk åpner brukeren siden selv. Ikke send oppdraget videre til andre agenter for å omgå avslag.
5. **Gjenbruk:** slå opp i kildecachen (`scripts/kildecache.py`) før henting; gi paleografen cache-stien.
6. **Samle resultater** i standardformatet, og se etter motstrid mellom agentene.
7. **Uavhengig kontroll** for viktige funn (se under).
8. **Godkjenn dataendringer:** bare hovedagenten endrer autoritative filer, én om gangen.
9. **Rundeavslutning** etter integrasjon. Bruk `book-editor` når boka skal oppdateres.

### Rundeavslutning

Bruk gjerne [rundemaaling.py](costs-and-token-usage.md#mål-én-forskningsrunde-fra-riktig-startpunkt) før og etter arbeidet i et betrodd prosjekt med personer.py.

- Før første endring registrerer hovedagenten starttid, modell, kildeversjon (commit og lokale avvik eller datakopi), antall hendelser per kategori og målt forbruk. Bruk en ny økt per runde når det passer. Fortsetter samme økt, trekk fra avlesningen ved start. Oppgi «ikke målt» hvis grunnlaget mangler.
- Skill kildearbeid fra bokproduksjon. I sparsom profil kan Sonnet lede en avgrenset undersøkelse. Samle tillatte nettleseroppslag i korte økter, gi agenten en fil med relevante observasjoner og unngå store svar i hovedsamtalen. Ikke gjenta søk uten ny grunn. Stopp ved avtalt grense, noter hull, siste bilde og neste konkrete oppslag. Ubrukt budsjett kan stå igjen.
- Har brukeren en hypotese fra et slektstre, hold den utenfor første oppdragspakke og filnavn. Lås første søkelogg før en egen hypotesetest med egen logg. Hvis agenten allerede har sett kandidaten, merk søket som informert. Et vanlig agentkall i prosjektet gir ingen garanti for blindlesning.
- Etter integrasjon skal `data-auditor` gjennomgå endrede påstander før sluttstatus og før commit av bok. Send startpunkt, berørte filer, kildereferanser og utkast til nøkkeltall. Én kontroll dekker begge når grunnlaget er uendret. Ved rettelser kontrolleres bare avvikene på nytt. Uten installert agent gjør hovedagenten samme sjekk og merker den som egenkontroll. Ved kvotestopp lagres foreløpig status med utestående kontroll.
- Sluttstatus oppgir funn, alternative forklaringer, uavklarte avvik, neste side og målt forbruk. Skill mellom listepris og abonnementskvote. Oppgi om bok og kart venter. Ved ny tilgangsinformasjon, oppdater neste steg før overlevering.

### Standard kontrollflyt for viktige funn

1. Arkivagent finner originalen (bildeid, cache).
2. Paleograf transkriberer originalbildet. Ved avgjørende eller vanskelig håndskrift: **to separate
   paleografoppdrag** med samme bilde, uten forventet svar og uten å se hverandres lesning
   (`transcription.md`). To KI-lesninger av samme bilde er én kilde.
3. Genealog vurderer identitet og sammenheng.
4. Evidence-reviewer prøver å avkrefte.
5. Hovedagenten setter bevisstyrke (bevis, identitet) og S/B/T.
6. Autoritative data oppdateres (ID-register, vurdering med `gjelder`).
7. Book-editor kontrollerer fremstillingen.
8. Data-auditor kontrollerer resultatet.

Tilpass omfanget: et rutinefunn trenger ikke steg 2–4; en ny ane eller en avgjørende dato gjør det.

## Ressursbruk

- **Måling:** `/usage` viser tokenbruk og estimert kostnad for økten (på abonnement ikke regningen; subagenter inngår i plan-oppdelingen);
  `/context` viser hva som fyller konteksten; `/tasks` viser kjørende subagenter og modell.
  Agentenes transkripsjoner lagres som `agent-<id>.jsonl` og inneholder tokentall per svar.
- **Spar tokens:** korte oppdrag; gi stier, ikke innhold; la agenten lese bare protokollen og 1–3
  referanser; ikke la flere agenter lese hele forskningsarkivet; bruk cache i stedet for ny henting.
- **Modellvalg.** Bruk Sonnet for søk, aviser, kart, redigering og kode. Bruk Opus 5.6 for gotisk
  håndskrift og Opus for identitet, motstrid, krigshistorisk bevisføring og fagfellevurdering.

### Modellvalg ved delegering

- Start arkivrunder med [arkivrunde.sh](../scripts/arkivrunde.sh), som kjører `claude --model sonnet` i prosjektmappa.
  Bruk Opus i hovedøkta når runden skal avgjøre motstrid eller identitet.
- Bruk en navngitt fagagent når en passer. Ikke send arkivsøk, håndskrift eller identitetsvurdering til
  `general-purpose`, som mangler fagagentenes regler og arver modellen fra hovedøkta.
- Må du bruke `general-purpose` til søk, katalogarbeid eller sammenstilling, oppgi `model: sonnet` i kallet.
- Ikke overstyr `norwegian-archivist`, `swedish-archivist` eller `finnish-archivist` til Opus. Blir håndskriften
  avgjørende, send utsnittet til isolert blindlesning. Blir identiteten uklar, send observasjonene til `genealogist`.
- Ikke overstyr `paleographer`, `genealogist`, `evidence-reviewer` eller `war-historian` til en rimeligere modell
  for å spare.
- Kontroller modellen med `/tasks` mens agenten kjører, og med `agentbruk.py --session ØKT-ID` etterpå.

Vil du ha Sonnet som standard for agenter uten eget modellvalg, legg dette i prosjektets `.claude/settings.json`:

```json
{"env": {"CLAUDE_CODE_SUBAGENT_MODEL": "sonnet"}}
```

Fagagentene beholder modellen i egen definisjon. Ikke sett `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`. Da overstyres også
`paleographer`, `genealogist`, `evidence-reviewer` og `war-historian`.

## Arbeidsprofiler og ressursbruk

Kostnad er en del av forskningsledelsen, men aldri på bekostning av kildekritikken: blindlesning ved avgjørende
håndskrift, fagfellevurdering før viktige funn registreres og full dokumentasjon av søkeomfang gjelder i alle profiler.
Bakgrunn og tall: `costs-and-token-usage.md`.

**Forskningslederen før hvert oppdrag:**

1. Avgrens spørsmålet (kilde, periode, sted, navneformer) og skriv det i en oppdragspakke (`oppdragspakke.py`).
2. Velg modell etter oppgaven (tabellen over); bruk ikke Opus til ren arkivlesing.
3. Gi stier og utdrag, ikke hele forskningsarkivet. La agenten lese protokollen og 1–3 filer.
4. Bruk `kildecache/` og eksisterende utsnitt; hent ikke samme bilde på nytt. Send utsnitt av innførselen, ikke hele
   oppslag, når det er nok. Store oppslag koster opptil ca. 4 800 tokens per gang de sendes.
5. Sett en stoppgrense (antall bilder eller sider) for søk som kan bli resultatløse, og be om rapport ved grensen.
6. Mål etterpå med `scripts/agentbruk.py --session ØKT-ID` (hovedøkt og underagenter; isolerte kjøringer med
   `--tilknyttet`) og oppgi tallene i forskningsrapporten: rapportert, estimert og ukjent kostnad holdes adskilt.
7. Avgjørende håndskrift: bruk `scripts/blindlesning.py` (isolerte paleografer), ikke paleografen via Agent-verktøyet
   i prosjektmappa, der git-status og filnavn kan avsløre forventede navn.
8. Kirkelige datoer: regn ut med `scripts/kirkekalender.py`, aldri fra minnet.
9. Hold hovedøkta liten: ny økt per runde med statusfil, ingen bildelesing i hovedøkta, korte agentsvar
   (se `costs-and-token-usage.md`, «Hvorfor forskningslederen koster mest»).

**Profiler (frivillige; brukeren velger, og profilen står i oppdraget):**

| Profil | Passer for | Modeller | Bilder per oppdrag | Agenter samtidig | Veiledende budsjett per oppdrag |
|---|---|---|---|---|---|
| **Sparsom** | Første forsøk, ett konkret spørsmål, én person i én kirkebok | Sonnet for ledelse og arkiv. Behold fagfelle og isolerte blindlesninger ved avgjørende funn | 5–10, utsnitt der det går | 1 | 30–60k nye inn-tokens (målt: ca. 0,3–0,5 USD API-listepris) |
| **Standard** | En avgrenset forskningsrunde med flere kilder | Sonnet for arkiv, katalog og kode; Opus for genealog, paleograf og fagfelle | 20–40 | 2–4 | 60–220k nye inn-tokens (målt: ca. 0,5–2,3 USD) |
| **Grundig** | Systematisk gjennomgang av bind, store identitetsspørsmål | Som standard, med flere blindlesninger og fagfelle på hvert viktig funn | Etter avtale, med registrert bildeintervall | inntil 4 | Avtales med brukeren; mål underveis. Hovedøkta kommer i tillegg og kan koste like mye som agentene |

Budsjettene i tabellen og i agentdefinisjonene er **veiledende**: agenten forsøker å holde dem og forklarer avvik.
Det eneste som håndheves teknisk i Claude Code, er grenser som `claude -p --max-budget-usd` og `--max-turns`
(print-modus), og abonnementets eller organisasjonens egne grenser. Profilene innfører ingen skjulte begrensninger.

**Ved større runder:** gi brukeren en samlet status underveis (oppdrag fullført, bilder lest, målt forbruk så langt)
og spør før en ny bølge av oppdrag dersom forbruket nærmer seg det avtalte.

## Tillatelser (prosjektets `.claude/settings.json`)

Se [prosjektlokal installasjon](tillatelser.md) for å planlegge og kontrollere tillatelser uten å endre delte regler.

Syntaks kontrollert mot code.claude.com/docs/en/permissions (desember 2026):

- `Bash(magick *)` tillater `magick …` (prefiks; `Bash(magick:*)` er likeverdig). Sammensatte kommandoer
  (`&&`, `|`, `;`) må ha hver del tillatt. Allow-regler matcher ikke forbi vilkårlige miljøvariabler
  (`TAB=1 kommando` kan derfor kreve godkjenning).
- Skript tillates med full sti: `Bash(/sti/til/scripts/da-person.sh *)`, og Python-skript som
  `Bash(python3 /sti/til/scripts/nb-treff.py *)`. `~` er ikke dokumentert i Bash-regler; bruk full sti.
- `WebFetch(domain:digitalarkivet.no)` gjelder bare domenet; underdomener krever i tillegg
  `WebFetch(domain:*.digitalarkivet.no)`.
- Lesing utenfor prosjektet (skillens referanser): `permissions.additionalDirectories`.
- Prosjektets allow-regler og `additionalDirectories` brukes først når mappa er godkjent som klarert
  arbeidsområde (også i `claude -p`).
- Gi aldri generell `Bash`, `Bash(python3 *)` eller nettverkstillatelse (`curl *`).
- `tools` i agenten avgrenser hvilke verktøy som finnes; tillatelsene avgjør om kallet går uten spørsmål.

## Kontroll av agentdefinisjoner

Claude Code har ingen dokumentert validator for subagent-frontmatter: filer med ugyldig YAML eller uten
`description` hoppes stille over (feilen står bare i debug-loggen, `claude --debug`). `/doctor` melder
ugyldige innstillinger og dupliserte agentnavn. Bruk derfor
`python3 scripts/installer-agenter.py kontroller --prosjekt DIR` (frontmatter, navn, modell, verktøy,
uerstattede plassholdere og stier som ikke finnes på maskinen) etter hver installasjon og på hver ny maskin.
Stiene i installerte agenter er maskinspesifikke; installer på nytt med riktig `--skill-dir` etter kloning.

## Oppdragspakker, blindlesning og forbruk

- `scripts/oppdragspakke.py ny|bilde|kilde|observasjon` lager en liten pakke per oppdrag og nøytrale,
  forstørrede og kontrastjusterte utsnitt for blindlesning (originalen lenkes, ikke kopieres).
- Paleografen har bare `Read`; hovedagenten lager bildene.
- `scripts/agentbruk.py` skiller input, cache creation, cache reads, output og listepris. I piloten var
  «300 000 inn-tokens» for fagfellen 46 000 nye tokens og 254 000 cache-lesninger: samme kontekst sendes
  på nytt i hver av de 15 rundene. Færre runder og mindre startkontekst gir lavere forbruk.
- Agentene evalueres med `references/agent-evaluering.md`.

## Kjente begrensninger (pilot desember 2026)

- I headless-modus (`claude -p --agent`) avvises verktøy som ikke er tillatt i prosjektets innstillinger
  eller med `--allowedTools`. Paleografen trenger `magick`/`sips` for å forstørre; gi den ferdige utsnitt
  eller tillat disse kommandoene.
- WebFetch sender sider gjennom en liten modell og er ikke ordrett. Bruk `curl` når ordlyden betyr noe.
- Agent-verktøyet i en økt ser bare agentene i øktens arbeidsmappe (og brukerens). Start økten i prosjektet.
- Opus-agenter som får lese mange filer, blir dyre (flere hundre tusen inn-tokens). Gi utvalgte stier.

## Installasjon

```
python3 scripts/installer-agenter.py plan    --prosjekt ~/prosjekt   # tørrkjøring
python3 scripts/installer-agenter.py install --prosjekt ~/prosjekt
python3 scripts/installer-agenter.py diff    --prosjekt ~/prosjekt genealogist
python3 scripts/installer-agenter.py status  --bruker                 # ~/.claude/agents (valgfritt)
```

Lokalt endrede filer overskrives ikke; ny kildeversjon legges som `<navn>.md.ny`. `--force` lager `.bak`.
`{{SKILL_DIR}}` byttes ut med stien til skillen (`--skill-dir`).

## Plugin som fremtidig distribusjon

| Fordeler | Ulemper |
|---|---|
| Versjonert og delbar; ett installasjonssteg | Navn får prefiks (`<plugin>:<navn>`) |
| Navnerom hindrer kollisjon med lokale agenter | `permissionMode`, `hooks` og `mcpServers` ignoreres i plugin-agenter |
| Kan samle agenter, skill, hooks og MCP i én pakke | Lavest prioritet; lokale agenter med samme navn vinner |
| `claude plugin validate` fanger ugyldig frontmatter | Krever plugin-markedsplass eller lokal installasjon |

Anbefaling: behold installasjonsverktøyet nå; vurder plugin når agentene er stabile.
