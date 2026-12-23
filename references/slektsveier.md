# Prøv alternative slektsveier og felles aner

Ved usikre foreldreledd, sammenlign scenarier med biologiske stier og hold stefamilie, fosterforhold og ekteskap adskilt.

Fra roten av installasjonen i Codex eller Claude, prøv dette syntetiske eksemplet.

```bash
python3 scripts/slektsveier.py examples/slektsveier.json
```

Legg sikre forbindelser i `ledd` som [barn, voksen, type]. Bruk stabile ID-er. Hvert scenario legger til egne ledd på samme grunnlag. Flytt omstridte ledd ut av grunnlaget. Typene er bio, ekte, ste og foster. Bare bio brukes til generasjonsavstand.

Begge eksemplene gir avstand 2 og 2 til X. Bare hel gir to kjente felles besteforeldre. Tomme plasser kan skjule flere veier. Se på nærmeste felles ane per stipar før du tolker avstanden. Prøv modellenes ulike forventninger i hypotesetest.py. Mermaid-teksten kan vises lokalt. Ingen personregister endres.
