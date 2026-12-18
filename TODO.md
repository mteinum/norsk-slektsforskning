# TODO (norsk-slektsforskning)

## Ferdig i v0.1 (se CHANGELOG.md)

- `scripts/blindlesning.py`: isolerte blindlesninger (forbered, kontroller, les, sammenlign).
- `scripts/kirkekalender.py`: dansk-norsk kirkekalender med dokumenterte regler (`references/kirkekalender.md`).
- `scripts/agentbruk.py --session`: kostnad for en hel økt.

## Før v0.1.0 (release-blokkere, prioritert)

1. ~~Merge av PR #5~~ Merget (b680dc4). Gjenstår: gjennomgang og merge av rettelsene fra røyktesten (lokal gren
   `fix/blindlesning-delstreng`), deretter tag og release.
2. ~~Røyktest av `blindlesning.py les --kjor` med ekte `claude -p`~~ Gjort 18.12.2026 (standard isolasjon, Opus,
   syntetisk bilde): returkode 0, 0,197 USD, 6 runder, transkripsjon lik fasiten, grad B2. Den avdekket to feil som er
   rettet (falsk delstrenglekkasje, kommentarer i diplomatisk uttrekk). Streng isolasjon (`--bare`) er ikke røyktestet
   (krever API-nøkkel).
3. ~~Gjennomgå README fra en ny brukers ståsted~~ Gjort i sluttkontrollen (ren klon, midlertidig HOME og
   prosjekt, alle lokale lenker og ankre OK).

## Funn fra sluttkontrollen (P2/P3)

- P2 `blindlesning.py forbered`: manglende `--forventet-fil` gir Python-traceback, og en halvferdig fasitmappe er
  allerede laget. Les termene før mapper opprettes, og gi en lesbar feil.
- P2 `blindlesning.py sammenlign`: en lekkasje i én lesemappe senker graden for alle lesere (konservativt). Vurder
  per-leser-vurdering når lekkasjen bare finnes i én mappe.
- P2 `agentbruk.py`: samme advarsel gjentas én gang per motstridende melding; slå sammen med antall.
- P3 `agentbruk.py --session --tilknyttet svar.json`: samme kjørings JSONL kan stå som usikker kandidat (telles ikke).
- P3 `tests/test_aktiv_fane.py`: ResourceWarning (fil ikke lukket) i én test.
- P2 `blindlesning.py kontroller`: advar når lesemappas sti inneholder et git-repos navn, brukernavnet eller deler av
  brukerens e-post (røyktesten: stien og e-posten røpet slektsnavnet; graden ble likevel riktig B2).
- P3 `blindlesning.py sammenlign`: markdown viser kostnad med ulike antall desimaler (0.1966856 / 0.197).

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
