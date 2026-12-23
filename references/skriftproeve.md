# Kontroller blindlesning og sammenlign håndskrift med kontrolltegn

Ved usikker skrift, bruk nøytrale utsnitt og kjente kontrolltegn fra samme hånd. Skill lesernes treffsikkerhet fra deres egen sikkerhet.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/skriftproeve.py examples/skriftproeve.json
```

Lag en lokal bokstavbank med én rad per utsnitt, hånd og skrift. Utelat fasit for mål. For signaturer brukes skrift signatur, egenhendig true og kontrollpersoner. Bruk bare kontroller med kjent svar. Feil vises som fasit, lesning og egen sikkerhet 0–100. Ett bilde er fortsatt én kilde.

For anonymisert PDF, installer Pillow og legg til bilde (relativ filsti til nøytralt beskåret utsnitt i samme skala) per rad. Kjør med `--plansje NY_MAPPE`. Del bare leseark.pdf etter visuell lekkasjekontroll. Bruk fasit.csv lokalt til å oversette sidenummer til ID. Sammenlign helning, løkker, penneløft, grunnlinje og linjeoverlapp. Registrer kontekst og blindhetsgrad med blindlesning.py. Likhet alene avgjør ingen identitet.
