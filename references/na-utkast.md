# Innsyn hos Nasjonalarkivet

Velg [riktig skjema](https://www.nasjonalarkivet.no/samleside-for-skjema/) ut fra dokumentet. Bruk eksempelvis vigsel for en vigselsinnførsel, skifte for en dødsfallsmelding og generell forespørsel for historiske arkivserier uten eget skjema. Ikke bruk botidsskjemaet automatisk ved slektsforskning. Kontroller formål, dato, geografi og om saken gjelder politi eller straff. Avklar usikre valg før innsending.

Legg `na-utkast.json` ved siden av registeret. Eksempel med oppdiktet ID og sted:

```json
[
  {
    "ID": "AB-01",
    "Del": "1",
    "Skjema": "Generell",
    "Tid": "1910",
    "Sted": "Eksempelvik",
    "Politisak": "Nei",
    "Kort": "Skoleprotokoll for Eksempelvik 1910",
    "Innsyn": "Er skoleprotokollen fra 1910 bevart, og hvor kan jeg bestille den til lesesalen?",
    "Kilder": "",
    "Merknad": "Kontroller depot før bruk."
  }
]
```

Alle felt er tekst på én linje. Kilder og Merknad kan være tomme. Bruk Generell, Skifte, Eiendom, Militær, Vigsel eller Fødsel og dåp. Politisak er Ja, Nei eller Avklar. Bruk delnummer for separate spørsmål under samme AB. Behold historikk og begrunnelser i forskningsnotatene. Merk delnummer i sendeloggen og fjern sendt del fra aktive utkast. Ikke marker hele AB-en sendt mens deler gjenstår.

```sh
python3 scripts/arkivbestilling.py forskning/arkivbestillinger.csv na-check
python3 scripts/arkivbestilling.py forskning/arkivbestillinger.csv na-md
```

Begge kommandoene kjører også registerkontrollen. De krever utkast for alle usendte poster med institusjon som begynner med Nasjonalarkivet eller Arkivverket. De avviser sendte ID-er, like innsynstekster og duplikate delnummer. Vanlig `check` fungerer fortsatt uten JSON.

Kort, Innsyn og Kilder har maksimalt 230, 300 og 200 tegn etter generelt skjema kontrollert 20.12.2026. Skriv arkivkode og navn, serie, stykke og eventuell mappe. Bruk inntil ti relevante vedlegg i det generelle skjemaet. Særskjemaer har egne felt. Verktøyet bruker samme redaksjonelle lengdegrenser for forslag til disse, men validerer ikke innloggede skjemaer, arkivsignaturer, vedlegg eller rett til innsyn. En godkjent kontroll er ingen sendetillatelse.
