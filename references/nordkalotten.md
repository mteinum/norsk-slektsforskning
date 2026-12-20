# Fra et norsk spor til Sverige og Finland

Start med ordrett navn og oppgitt sted i den norske kilden. Avklar sogn og periode
før utenlandske søk. Sjekk [finske kilder](finnish-archives.md) og [metoder](metoder.md).
Kjør med S satt til scripts-mappen.

```sh
python3 "$S/navnevarianter.py" --navn 'Heikki Iisakinpoika' --region nordkalotten --aar 1840
python3 "$S/navnevarianter.py" --kjede forskning/kandidat-A.json
```

Én fil per kandidat. Bruk tomt objekt for en ny undersøkelse.

```json
{"fødsel":{"sted":"A","kilde":"Bok 1 s. 8"},
 "husstand":{"sted":"A","kilde":"Bok 2 s. 30","kobling":"Samme foreldre og fødselsdato, bok 1 s. 8"}}
```

Leddene er fødsel, husstand, utflytting, innflytting, nettverk, familie og ettertid.
Hvert hull blir et oppdrag. Beskriv tvil og alternative kandidater i forskningsloggen.
Programmet sjekker at dokumentasjon er oppgitt. En fagfelle må vurdere den.
Tilpass oppdrag til faktisk flytteretning og bevarte kilder.

## Samiske og kvenske kilder

Bevar kildens skrivemåte, språk og opphav i egne felt. Før lokale navn, tilnavn,
gårdsnavn og soldatnavn med kilde og dato før du prøver dem som fulle navn med
gjentatt --variant. Prøv parallelle stedsnavn på begge sider av grensen.
Sammenhold foreldre, søsken, faddere, arbeidssted og flytteattester.
Undersøk hvem som førte språk- og befolkningsrubrikker og hva skjemaet spurte om.
Unngå å utlede etnisitet fra personnavn, språk, bosted eller en enkelt tellingskategori.

Navnelisten er en liten søkehjelp for norsk, svensk og finsk. Kombinasjoner kan blande
språk og vise ulike navn. Året følger oppdraget som kontekst. Verktøyet begrenser
automatisk kombinasjoner til 100 og sender ingen søk til arkivene.
