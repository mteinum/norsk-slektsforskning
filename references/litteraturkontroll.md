# Sammenlign utgaver, fotnoter og tidligste leste påstand

Når litteratur gjentar en slektsopplysning, sammenlign korte utdrag og henvisninger. Skill leste sider fra OCR, katalog og søketreff.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/litteraturkontroll.py examples/litteraturkontroll.json
```

Bruk unik ID per utgave, side og påstand. Oppbevar bibliografien med ID-ene. Bare nivå side med kontrollert tekst og sidetall kan bli tidligste leste forekomst i materialet. Noter peker til andre post-ID-er. Kontroller hvilket utsagn hver note gjelder. Bruk korte, lovlige utdrag.

Marker karakteristiske feil som avvik etter kildekontroll. Felles ordsekvenser og avvik gir kandidater for kildeavhengighet. De fastslår ingen retning. Sammenlign nevnt med kontroll fra uavhengige barnelister. Før fravær brukes som motbevis, prøv om forfatteren tilsiktet en full liste og undersøk sammenlignbare familier.
