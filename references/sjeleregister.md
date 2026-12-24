# Finn sjeleregistre med historiske betegnelser og sted

Bruk [Digitalarkivets veiledning](https://www.digitalarkivet.no/content/1492/sjeleregister)
og finn historiske sokn og prestegjeld før søket.

```sh
python3 scripts/sjeleregister.py Tromsø Helgøy --fra 1760 --til 1775
```

Åpne lenkene og kontroller perioden i katalogen. Verktøyet sender ingen persondata og henter ingen sider.
Med `--katalog lokal.json` filtreres egne katalognotater på eksakt sted uten hensyn til bokstavstørrelse, overlappende år og tittel. Oppgi stedsvarianter som flere argumenter. Eksempel på format med fiktive data:

```json
[{"sted":"Eksempel","fra":1760,"til":1770,"tittel":"Mandtal","id":"A"}]
```

Brede titler kan gjelde skatt eller andre lister. Sjekk prestearkiv, visitas og innbundne lister i kirkeboka. Les overskriften før du vurderer fravær. En ungdomsliste dekker ikke alle beboere. Før hushold, alder, tjenestefolk og eventuell lesekunnskap hver for seg med bildelenke. Bosted alene avgjør ikke slektskap.
