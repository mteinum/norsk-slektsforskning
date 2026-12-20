# Historisk oppslag i Nord-Norge

Kjør fra skillmappen.

```sh
python3 scripts/historisk-geografi.py --sted Seida --aar 1911 --hendelse fodsel
python3 scripts/historisk-geografi.py --sted Kåfjord --aar 1931 --fylke Troms
```

[nordnorge.json](nordnorge.json) er et utvalg av søkeperioder fra Nasjonalarkivets
fylkesoversikter. Se oppslagsordet for prestegjeldet på lenket side.
Tana kommunes navneliste gir moderne navneinnganger. En navnevariant kan være
en mer spesifikk grend. Ingen antakelse om historisk språkbruk eller identitet.
Seida er et åpent spørsmål med to søkeforslag, uten dokumentert grense i registeret.

Årsgrensene er inklusive og angir dekningen i utvalget. Overlapp i vedtaksår er tilsiktet.
Et tomt treff sier ingenting om arkivtap. Kontroller alltid bok, sokn og enkelteiendom.
Bruk --register for en lokal kopi med flere oppslag etter samme skjema.
Legg bare inn kildebelagte opplysninger. Bruk grad kontroller ved tvil.
For skifte, helse og eiendom må de sivile distriktene undersøkes særskilt.

Sivile spor har eget tidsrom, kilde og type. Embetslisten dokumenterer embetenes
historie. Kontroller at den aktuelle gården hørte dit. Legg til lokale rader i
sivile for eksempel med type legedistrikt, jordmordistrikt eller lensmannsdistrikt.
