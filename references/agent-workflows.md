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
- **Modell:** `model:` bruker alias (`sonnet`, `opus`, `haiku`, `inherit`), ikke versjonsnummer. Endre
  aliaset i fila, eller overstyr alt med `CLAUDE_CODE_SUBAGENT_MODEL`.

## Agentene

| Agent | Modell | Verktøy | Brukes til | Ikke til |
|---|---|---|---|---|
| norwegian-archivist | sonnet | Read, Grep, Glob, Bash, Write, WebFetch, WebSearch | norske originalkilder, søkeomfang | svenske/tyske arkiver, avgjørende håndskrift |
| swedish-archivist | sonnet | samme | Riksarkivet, husförhör, flytt, soldatnavn | captcha uten åpnet økt |
| war-historian | opus | samme | tapsmeldinger, fangearkiver, domstoler, krigsdagbøker | å tilskrive personer kamphandlinger uten kilde |
| newspaper-researcher | sonnet | samme | NB-aviser, annonser, felles opphav | bøker med NB-tilgang |
| paleographer | opus | Read, Bash, Write | diplomatisk transkripsjon, blindlesning | søk, identitetsvurdering |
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
9. **Bok, tester, commit:** `book-editor` og `data-auditor` etter integrasjon; små, logiske commits.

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

- **Måling:** `/usage` viser tokenbruk og estimert kostnad for økten (subagenter inngår i plan-oppdelingen);
  `/context` viser hva som fyller konteksten; `/tasks` viser kjørende subagenter og modell.
  Agentenes transkripsjoner lagres som `agent-<id>.jsonl` og inneholder tokentall per svar.
- **Spar tokens:** korte oppdrag; gi stier, ikke innhold; la agenten lese bare protokollen og 1–3
  referanser; ikke la flere agenter lese hele forskningsarkivet; bruk cache i stedet for ny henting.
- **Modellvalg:** sonnet for søk, aviser, kart, redigering og kode; opus for håndskrift, identitet,
  motstrid, krigshistorisk bevisføring og fagfellevurdering.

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
