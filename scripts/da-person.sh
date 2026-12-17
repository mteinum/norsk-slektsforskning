#!/bin/zsh
# Personsøk i transkriberte kilder på Digitalarkivet.
# Bruk: da-person.sh "fornavn" "etternavn" FRA-ÅR TIL-ÅR [FILTER-REGEX]
# Eksempel: da-person.sh "Ola" "Olsen" 1850 1880 "Bergen|Os"
fn=${1// /+}; ln=${2// /+}; filt=${5:-.}
curl -s -A "Mozilla/5.0" "https://www.digitalarkivet.no/en/search/persons/advanced?firstname=$fn&lastname=$ln&event_year_from=$3&event_year_to=$4" |
perl -0ne 'while(/<a href="(https:\/\/www.digitalarkivet.no\/en\/view\/\d+\/\w+)"[^>]*>(.*?)<\/a>(.*?)(?=<a href="https:\/\/www.digitalarkivet.no\/en\/view|Facebook Forum)/gs){my($u,$n,$t)=($1,$2,$3);$n=~s/<[^>]+>//g;$t=~s/<[^>]+>/ /g;$t=~s/\s+/ /g;$n=~s/\s+/ /g;print "$u |$n|$t\n"}' | grep -E "$filt"
# Detaljer for én post:
#   curl -s -A "Mozilla/5.0" URL | perl -0ne 's/<script.*?<\/script>//gs;s/<[^>]+>/ /g;s/\s+/ /g;my $i=index($_,"Persons involved");my $j=index($_,"Source information");print substr($_,$i,$j-$i),"\n"'
