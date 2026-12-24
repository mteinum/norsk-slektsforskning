# Følg sjøfolk fra rullenummer til mønstring og skip

Start med [Digitalarkivets oversikt](https://www.digitalarkivet.no/content/11/sjøinnrullering).

```sh
python3 scripts/sjoinnrullering.py Tromsø 1890 1910 --patent 001A --skip Eksempel
python3 scripts/sjoinnrullering.py Bergen 1770 1780 --militaer
```

Bruk innrulleringsdistrikt som søkeord. Prøv også mønstringshavn og eldre distriktsnavn. Verktøyet gir kataloglenker, ikke bekreftede serier. Kontroller ytterår manuelt. Bare distrikt og kildetype inngår i lenkene.

1. Slå opp navn og fødselsdata i registeret. Registrer distrikt, serie, rullenummer og patent som tekst. Nummer kan gjenbrukes.
2. Følg henvisninger mellom annotasjonsrulle, hovedrulle og overføring til nytt distrikt. Kontroller skipper og styrmann i sertifikatmateriale. For militært personell, prøv sjølegd og militære ruller separat.
3. Før én rad per reise med fartøy, kjenningssignal hvis kjent, skipper, på- og avmønstringshavn, datoer, stilling og bildelenker. Sammenhold med mannskapsliste og skipsregister.
4. Skill planlagt reise fra dokumentert fartstid. Tom skipskolonne, navnelikt fartøy eller manglende avmønstring gir et åpent spørsmål.
