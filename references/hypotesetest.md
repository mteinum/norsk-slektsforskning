# Hvilket oppslag kan skille forklaringene?

Lagre prosjektets egne saker i forskning/hypoteser.json. Et syntetisk eksempel følger.

```json
{"H1":{"modeller":["tidligere","inkludert"],
 "tester":[
  {"id":"økning","forventet":{"tidligere":"+1","inkludert":"+1"},
   "funn":"+1","kilde":"K1 s. 8","opphav":"skjema A"},
  {"id":"første barn","forventet":{"tidligere":"0","inkludert":"1"}}],
 "historikk":[{"dato":"1920-01-01","modell":"tidligere","status":"åpen",
 "grunn":"Begge modeller gir samme økning."}]}}
```

Kjør fra prosjektet med S satt til scripts-mappen.

```sh
python3 "$S/hypotesetest.py" forskning/hypoteser.json --sak H1
```

Avtal ett entydig utfall per modell og oppslag før lesning. Bruk samme ordlyd
for like utfall og ? for ukjent forutsigelse. Utelat funn til observasjonen er klar.
Koder sammenlignes bokstavelig. Ved flere mulige utfall bør du dele opp spørsmålet.
Planen rangerer etter antall modellpar med forskjellige kjente forutsigelser.
Vurder kildens tilgjengelighet og relevans selv. Ingen sannsynlighet beregnes.

Oppgi samme opphav for avskrifter og felles informanter. Merk usikkert opphav
eksplisitt. Feltet bygger_på er en liste med test-ID-er. Oppgitte sirkler avvises.
Programmet kan ikke oppdage skjulte avhengigheter i fritekst. Legg til en datert
begrunnelse i historikk ved hver ny vurdering. Bare fagfellen endrer bevisgrad.
