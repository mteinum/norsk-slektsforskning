# Kontroller skifter med eksakte beløp og alternative arvelodder

Ved skifte, kontroller regneenheten og skill gjeld, arv, arbeid og tidligere utbetalinger før alternative lodd prøves.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/skifteberegning.py examples/skifteberegning.json
```

Enhet er antall mellomenheter per stor enhet og minste per mellomenhet. Bruk f.eks. [4,24] eller [6,16] bare etter kontroll i dokumentet. Beløp er [stor, mellom, liten]. Resultatene er i minste enhet, også negative differanser og eksakte brøker. Negativ rest betyr høyere utlegg enn modellen forutsier.

Start med brutto bo, trekk gjeld, arbeid og utgift én gang. Før bare faktisk fordelt arv fra dette boet som arv. Hold avviste krav og forskudd utenfor til det er avklart hvordan de skal regnes. Kontroller område, rettstidspunkt, original lovtekst, eventuelle unntak, testament og lokal praksis. Registrer hver vekting med konkret kilde og gyldighetsintervall. Prøv alternative regler separat ved tvil. Ingen historisk rettsregel følger automatisk av et årstall eller treff i beløp.
