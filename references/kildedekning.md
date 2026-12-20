# Hvilke sider gjenstår?

Før én rad per kilde, serie, spørsmål og enhet i prosjektets forskning/dekning.json.
Bruk lokale koder. Behold søkeord, leser, dato og resultat i den faglige søkeloggen.
Avgrens til det faktiske søkevinduet. Intervallene inkluderer begge ender og starter på minst 1.

```json
[{"kilde":"K1","serie":"dåp","spørsmål":"A","enhet":"bilde","fra":1,"til":389,
"logg":[[1,24,"original"],[25,26,"sperret"],[30,32,"transkripsjon"]]}]
```

Kjør fra prosjektet med S satt til skillens scripts-mappe.

```sh
python3 "$S/kildedekning.py" forskning/dekning.json --rapport
python3 "$S/kildedekning.py" forskning/dekning.json --hull
python3 "$S/kildedekning.py" forskning/dekning.json --neste-oppdrag
```

Legg til intervaller etter hvert oppdrag. Velg enten side eller bilde per enhet.
Ved overlapp prioriteres original, sperret, defekt, transkripsjon og ulest i denne rekkefølgen.
Rett feilregistreringer i loggen. Bare original teller som lest. Neste oppdrag er første
tilgjengelige hull i filrekkefølge, også der det bare finnes transkripsjon.
En tom oppdragsliste kan skyldes sperrer. Full dekning sier bare at intervallet ble lest for dette spørsmålet.
