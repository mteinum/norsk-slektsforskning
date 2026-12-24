# Beregn kildedekning per person fra leselogger

Kjør fra metodebiblioteket:

```sh
python3 scripts/persondekning.py examples/persondekning.json > dekning.json
```

Bruk [eksemplet](../examples/persondekning.json) som mal. Samle én profil per person-ID. Legg eksisterende poster fra `kildedekning.py` i `kilder` med et ekstra felt `type`, for eksempel `kirkebok` eller `sjøinnrullering`. Bruk `typer` for forventede kilder uten logg. Felt for leveår (fra, til), sted, fylke og yrke er valgfrie.

Rapporten grupperer automatisk etter person og type, beholder spørsmål, kilde og intervaller og teller overlapp i samme logg én gang. Samle gjentatte lesninger i samme post. Samme kilde kan undersøkes for ulike spørsmål. Sider og bilder summeres ikke på tvers av spørsmål.

**Lest** betyr at alle planlagte intervaller er lest i original. Det sier ingenting om andre bind eller om personen ble funnet. **Delvis** betyr at noe originalmateriale gjenstår. **Avskrift** betyr at bare transkripsjon er undersøkt for hele eller deler av utvalget. **Blokkert** brukes når alt er sperret eller defekt. Skill **ulest** fra **ikke registrert**. Oppbevar rapporter med personopplysninger i forskningsprosjektet.
