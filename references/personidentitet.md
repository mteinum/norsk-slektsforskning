# Sammenlign kandidater på tvers av språk og landegrenser

På Nordkalotten, prøv navnevarianter og dokumenterte flytteledd mot to adskilte kandidater. Bevar avvik i dato, sted og familie.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/personidentitet.py examples/personidentitet.json
```

Bruk [ordrett verdi, kilde-ID] per felt. Før fødsel og dåp separat, likeså bosted og fødested, gårdsnavn, familienavn, patronym, språk, foreldre og faddere. Bruk historisk-geografi.py for jurisdiksjon og før avvikende kalender som eget felt.

Søkegruppene fra navnevarianter.py brukes bare for navn, fornavn og patronym. Suppler med kildebelagte grupper per felt for lokale norske, samiske, kvenske, svenske og finske skrivemåter. Tabellen foreslår mulige varianter uten automatisk likestilling. Flytting følger formatet i navnevarianter.py. Prioriter kilde som knytter avreise til ankomst, og test alternative familier før eventuell manuell identifikasjon.
