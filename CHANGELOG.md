# Endringslogg

Formatet følger [Keep a Changelog](https://keepachangelog.com/no/1.1.0/). Versjonsnumre følger
[Semantic Versioning](https://semver.org/lang/no/).

## [Ikke utgitt] – planlagt v0.1.0

### Lagt til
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
- `scripts/blindlesning.py`: blindhetsgradene B0–B3 (forventet lesning kjent / prosjektkontekst / global
  brukerkontekst / isolert og lekkasjekontrollert) erstatter blind / delvis blind / ikke blind.
- `scripts/kirkekalender.py`: påsken 1724 i Danmark-Norge er 16. april (Søltoft, KU teknisk rapport 05/02; Ingeniøren);
  9. april gjaldt hertugdømmene.
- `scripts/hendelses_id.py`: tekstendringer klassifiseres som A (sikker rettelse), B (manuell vurdering) eller
  C (endret påstand); bare A kan arve hendelses-ID automatisk. `--streng` gir ingen automatisk kobling.
- `scripts/nettleservalg.py`: henter bare vertsnavn fra den aktive fanen.
- `scripts/agentbruk.py`: format avgjøres av innholdet; deduplisering per `message.id` også på tvers av filer;
  samme id med ulik usage gir advarsel; ukjent pris eller skadede data gjør summen ufullstendig (aldri 0).
- Agentdefinisjonene rapporterer ressursbruk og stopper resultatløse søk ved avtalt grense.

### Rettet
- Formatert JSON og enkeltmeldinger i `.output`-filer ga 0 tokens i `agentbruk.py`.
- Innsatte ord (navn, årstall, usikkerhetsord) ble godtatt som ren tekstretting i `hendelses_id.py`.
- Christian/Christiana fikk samme hendelses-ID.
