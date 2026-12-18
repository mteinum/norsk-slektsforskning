# Familier og kildeopphav

Gi family-reconstructor en avgrenset oppdragspakke. Lag én rad per opplysning.

| Kandidat | Ordrett felt | Dato | Kildetype | Side og løpenr. | Lesestatus | Informantgruppe |
|---|---|---|---|---|---|---|
| A | Født | 04.02.1800 | Dåp | 7, nr. 2 | Egen lesning | H1 |

Vei nærhet til hendelsen, informant og avskrift. Behold avvik. Før dåpsdato separat. Dødssted, bosted, registreringsdistrikt og gravsted har egne felt. En kolonne for tidligere fødte utelater normalt barnet på raden. Kontroller dette på naboposter. Hvis tidligere barn ikke kan identifiseres, beskriv tidsintervallet og mulige tellefeil. Ikke slutt at et ukjent barn er dødt ved motstridende tall.

## Eksterne forslag og kandidatfamilier

Etter første selvstendige pass kan forskningslederen importere egne notater fra MyHeritage, Geni eller KI som kommaseparert UTF-8 med overskrift id,kilde,påstand. Bruk lokale koder og ingen opplysninger om levende. Hold råmaterialet utenfor Git. Verktøyet bruker en manuelt tilrettelagt CSV, ingen innlogging eller automatisk uthenting.

~~~sh
python3 scripts/forskningslogg.py tips.csv --importer tips.json
python3 scripts/forskningslogg.py runde.json
python3 scripts/rundemaaling.py slutt start.json --data kode/personer.py --funn runde.json
~~~

Kopier aktuelle tips til egen rundelogg etter førstegjennomgangen. Behold dem ukontrollert og legg eventuelle uavhengige kontroller på egne rader. Et eksempel på runde.json følger.

~~~json
[
  {"id":"K1","type":"kandidat","kilde":"L1","medlemmer":["A","B"],"kobling":"åpen"},
  {"id":"S1","type":"negativt","kilde":"L2","søkt":"A","omfang":"s. 2–8","hull":"s. 4","forventning":"meldt i annet sogn er mulig"},
  {"id":"O1","type":"original","kilde":"L3","referanse":"s. 7","resultat":"rettet løpenummer"}
]
~~~

Typen avvik bruker samme felter som original. Blokkert krever visning og årsak. Tallene er loggposter per type, ingen automatisk opptelling av nye bevis. En kandidatfamilie står uten anenumre til koblingen er vurdert særskilt. Send kildeoversikt og motargumenter til evidence-reviewer.

## Opphav ved anetap

Kjør python3 assets/latex/anetabell.py kode/personer.py --streng for strukturert kontroll av sannsynlige koblinger. Eksempel på felt i én ANETAP-rad i Python:

~~~python
opphav = [
    dict(gruppe="H1", kilde="L1", grunn="Forelder oppgitt av familien", støtter_kobling=True, uavhengig=True),
    dict(gruppe="H1", kilde="L2", grunn="Samme informant", støtter_kobling=True, uavhengig=False),
    dict(gruppe="H2", kilde="L3", grunn="Dokumenterer kun bryllupet", støtter_kobling=False, uavhengig=True),
]
~~~

Her teller bare én gruppe. Det kreves to relevante grupper og ingen uavklart motstrid for å bestå denne kontrollen. Begrunn relevans og avhengighet for hver enkelt relasjon. En avskrift og originalen tilhører samme gruppe. At foreldrene giftet seg gir ikke i seg selv et nytt opphav for farskapet. Verktøyet kontrollerer kodingen, fagfellen må kontrollere begrunnelsene. Eldre tekstlister gir varsel ved normal CLI-kjøring. Bruk streng kontroll før publisering.
