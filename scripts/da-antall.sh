#!/bin/bash
# da-antall.sh KILDE : antall bilder (binærsøk på visningssider, 2 s pause)
lo=1; hi=2000
while [ $((hi-lo)) -gt 1 ]; do m=$(((lo+hi)/2)); c=$(curl -s -o /dev/null -w "%{http_code}" -A "Mozilla/5.0" "https://media.digitalarkivet.no/view/$1/$m"); [ "$c" = 200 ] && lo=$m || hi=$m; sleep 2; done; echo "$1: $lo"
