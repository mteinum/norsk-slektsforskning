#!/bin/zsh
# Personsøk i Digitalarkivet med rå URL-parametre (dekker kirkebøker OG folketellinger).
# Bruk: da-q.sh "firstname=Ola&lastname=Nordmann&birth_year_from=1870&birth_year_to=1880"
# Felter: firstname lastname birth_year_from birth_year_to birth_place domicile event_year_from event_year_to
curl -s -A "Mozilla/5.0" "https://www.digitalarkivet.no/en/search/persons/advanced?$1" |
perl -0ne 'my @u=split /<div class="unit"/; shift @u; for (@u){ my ($l)=/href="(https:\/\/www.digitalarkivet.no\/en\/[^"]+)"/; s/<[^>]+>/ /g; s/\s+/ /g; print "$l |$_\n" }' | cut -c1-330
