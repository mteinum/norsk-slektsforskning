# Endringslogg

Formatet følger [Keep a Changelog](https://keepachangelog.com/no/1.1.0/). Versjonsnumre følger
[Semantic Versioning](https://semver.org/lang/no/).

## [Ikke utgitt] – planlagt v0.1.0

### Lagt til
- `slekt todo [SØKEORD]` og `scripts/todo.py`: viser alle åpne oppgaver i Markdown-filene i prosjektet.
- `scripts/nb-leser.sh`: leser vernede NB-bøker i NBs egen leser i en godkjent Chrome-fane (bla og skjermbilde), og regler i SKILL.md for 403 fra bildetjenesten.
- `bin/slekt`: meny, lokal status og oppstart av Claude Code. Kan vises automatisk med direnv.
- `slekt`: nye valg uten modellkall: `kontroll`, `bestillinger`, `avslutt`, `kostnad`, `agenter [plan]` og `oppdater`.
- `scripts/arkivrunde.sh`: starter en arkivrunde i Claude Code med Sonnet i hovedøkta.
- README: oppsett av direnv og menyen `slekt` i den synlige delen av «Start med Claude Code».
- README: hvordan du oppdaterer skillen, agentene og tillatelsene, og sjekker at de bruker samme skillmappe.
- README: valget mellom Codex og Claude Code, og hvordan modellvalg per agent sparer kvote.
- `finnish-archivist` og norsk kildeguide for finske kirkebøker, historiske sogn og flytting over grensen.
- `scripts/blindlesning.py`: isolerte blindlesninger av avgjørende håndskrift med nøytrale filer utenfor git,
  lekkasjekontroll, standard og streng (`--bare`) isolasjon, tørrkjøring som standard, kostnad via `agentbruk.py`
  og ordnivå-sammenligning uten flertallsfasit.
- `scripts/kirkekalender.py` og `references/kirkekalender.md`: kirkelige betegnelser til dato etter dansk-norske
  regler (juliansk kalender til 1700, påskeregel 1700–1775, helligdagsreformen 1770, store bededag), omvendt
  oppslag og JSON.
- `scripts/agentbruk.py --session`: hovedagent, underagenter og dokumentert tilknyttede kjøringer for en økt,
  med fordeling per rolle og agenttype; overlappende økter listes som usikker tilknytning.
- `scripts/agentbruk.py`: versjonert prisfil (`scripts/priser/`), 5 min/1 t cache, rapportert vs. estimert pris,
  valuta med eksplisitt kurs, budsjetter, `--fra/--til`, markdown/json/tekst.
- `scripts/csvkontroll.py`: generell CSV-validering.
- `references/costs-and-token-usage.md` og README-seksjonen «Hva koster det å bruke denne skillen?».
- Arbeidsprofiler (sparsom, standard, grundig) og sjekkliste for forskningslederen i `references/agent-workflows.md`.
- Metode for transkripsjonsdekning (`references/metoder.md`).

### Endret
- Python 3.10 er ny minsteversjon. Oppgrader Python før du oppdaterer verktøyene hvis du bruker 3.9. Slektsdata trenger ingen migrering. CI og validering av skillen bruker PyYAML 6.0.5.
- `scripts/blindlesning.py forbered` lager to lesemapper som standard, ikke tre. Oppgi `--antall 3` for tidligere
  oppførsel.
- Ny prisfil `scripts/priser/anthropic-2026-12-25.json` med Opus 5.6 og Sonnet 5.6. `agentbruk.py` ga ufullstendig sum
  for økter med disse modellene.
- `references/agent-workflows.md`: regler for modellvalg når oppdrag delegeres til `general-purpose` og arkivarene.
- `scripts/blindlesning.py`: blindhetsgradene B0–B3 (forventet lesning kjent / prosjektkontekst / global
  brukerkontekst / isolert og lekkasjekontrollert) erstatter blind / delvis blind / ikke blind.
- `scripts/kirkekalender.py`: påsken 1724 i Danmark-Norge er 16. april (Søltoft, KU teknisk rapport 05/02; Ingeniøren);
  9. april gjaldt hertugdømmene.
- `scripts/hendelses_id.py`: tekstendringer klassifiseres som A (sikker rettelse), B (manuell vurdering) eller
  C (endret påstand); bare A kan arve hendelses-ID automatisk. `--streng` gir ingen automatisk kobling.
- `scripts/nettleservalg.py`: henter bare vertsnavn fra den aktive fanen.
- `scripts/agentbruk.py`: format avgjøres av innholdet; deduplisering per `message.id` også på tvers av filer;
  ukjent pris eller skadede data gjør summen ufullstendig (aldri 0). Motstridende observasjoner av samme melding
  (ulik usage, modell eller cache-varighet) gir et prisintervall fra hele observasjoner (f.eks. 5–8 USD, aldri summen)
  og ufullstendig sum. Budsjett: bevist overskridelse vises også ved datatap («over (+N) minst»); overlapp med
  grensen gir «kan ikke avgjøres». Filer som er tatt med, listes ikke som usikre kandidater.
- `scripts/blindlesning.py`: sammenligningen bruker graden som ble lagret da lesningen startet; en etterkontroll
  kan bare senke graden (lekkasje, «blind: nei»), aldri heve den. Manglende startgrad gir «ikke vurdert».
- `scripts/blindlesning.py`: verktøyets egne faste tekster (instruks, systemprompt, referansekopier) sjekkes mot hele
  termer; delstrengsøk ga falske lekkasjer i vanlige ord («jeld» i «gjelder») og stoppet gyldige kjøringer. Stier,
  filnavn, metadata og ukjente filer i lesemappene sjekkes fortsatt også for delstrenger.
- `scripts/blindlesning.py sammenlign`: den diplomatiske transkripsjonen hentes fra kodeblokk eller første avsnitt med
  `backticks`, slik at leserens kommentarer ikke gir falske ordavvik; systemprompten ber om kodeblokk.
- `scripts/kirkekalender.py`: flere ulike betegnelser i samme tekst gir alternativer med datoer i stedet for et
  valgt svar; flere navn på samme dag teller som én.
- README: verktøyene vist med installert sti, blindhetsgradene og tørrkjøring før betalte kall.
- Agentdefinisjonene rapporterer ressursbruk og stopper resultatløse søk ved avtalt grense.

### Rettet
- `scripts/chrome-js.sh`: fant ikke fanen når Chrome brukte store fane-ID-er. ID-en sammenlignes nå som tekst.
- Formatert JSON og enkeltmeldinger i `.output`-filer ga 0 tokens i `agentbruk.py`.
- Innsatte ord (navn, årstall, usikkerhetsord) ble godtatt som ren tekstretting i `hendelses_id.py`.
- Christian/Christiana fikk samme hendelses-ID.
