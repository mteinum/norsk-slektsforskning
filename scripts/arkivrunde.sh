#!/bin/zsh
# Start en arkivrunde i Claude Code med Sonnet i hovedøkta.
# Bruk: arkivrunde.sh [PROSJEKT [CLAUDE-ARGUMENT ...]]
# Eksempel: arkivrunde.sh ~/min-slekt "Bruk sparsom profil. Les siste status."
# Uten PROSJEKT brukes gjeldende mappe. Agenter med eget model-felt beholder modellen sin.
set -eu
prosjekt=${1:-.}
if [[ ! -d $prosjekt ]]; then
  print -ru2 -- "feil: finner ikke prosjektmappen $prosjekt"
  print -ru2 -- "Bruk: arkivrunde.sh [PROSJEKT [CLAUDE-ARGUMENT ...]]"
  exit 2
fi
if (( $# )); then shift; fi
if (( ! $+commands[claude] )); then
  print -ru2 -- "feil: finner ikke claude i PATH"
  exit 127
fi
cd -- "${prosjekt:a}"
exec claude --model sonnet "$@"
