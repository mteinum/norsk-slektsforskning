# TODO (norsk-slektsforskning)

## Ferdig i v0.1 (se CHANGELOG.md)

- `scripts/blindlesning.py`: isolerte blindlesninger (forbered, kontroller, les, sammenlign).
- `scripts/kirkekalender.py`: dansk-norsk kirkekalender med dokumenterte regler (`references/kirkekalender.md`).
- `scripts/agentbruk.py --session`: kostnad for en hel økt.

## Før v0.1.0 (release-blokkere, prioritert)

1. **PR #4 må merges** (hendelses-ID, deduplisering, ufullstendige kostnader). Arbeidsgrenen `utvikling/v0.1` bygger
   på den; merge PR #4 først, deretter `utvikling/v0.1` (eller en PR fra den).
2. **Røyktest av `blindlesning.py les --kjor` med ekte `claude -p`** (én lesning, ca. 0,3 USD; krever godkjenning).
   Flagg og JSON-format er bare testet mot en simulert `claude` og en tidligere manuell kjøring. Test både standard
   og, hvis API-nøkkel finnes, streng isolasjon (`--bare`).
3. **Gjennomgå README fra en ny brukers ståsted** etter merge (lenker, rekkefølge, at eksemplene virker fra
   `~/.claude/skills/norsk-slektsforskning`).

## Bør gjøres (ikke blokkerende)

- Kirkekalender: kontroller påsken 1724 (16.04., Søltoft og Ingeniøren) mot en samtidig norsk kirkebok; avklar ankeret for store bededag 1916–1950, Maria budskapsdag før 1771 og når de
  moderne reglene for Maria budskapsdag og allehelgensdag kom (se «Uavklart» i `references/kirkekalender.md`).
  Verktøyet merker dem som usikre.
- Kirkekalender: eget regelsett for Sverige (`SE`), adskilt fra `NO_DK`.
- Blindlesning: legg fasitmappen utenfor lesemappenes overmappe, og test om `claude -p --tools Read` kan lese filer
  utenfor arbeidsmappen.
- Hendelses-ID: prosjektspesifikk liste over godkjente stavepar (i dag tre faste par i koden).
- Agentbruk: Haikus høyere sats over 100 000 tokens, fast mode og US-only inference i prisfila.
- Personvern: sperrelistetesten hoppes over uten `tests/sperreliste.local`; vurder en CI-variabel (`SLEKT_SPERRELISTE`).
- Opprydding av gamle fjerngrener (`docs/*`), etter avtale.
