#!/bin/zsh
# Skriv ut personene i en post (kirkebok) eller husstanden (folketelling).
# Bruk: da-rec.sh URL [URL ...]
for u in "$@"; do echo "=== $u"; curl -s -A "Mozilla/5.0" "$u" | perl -0ne 's/<script.*?<\/script>//gs; s/<style.*?<\/style>//gs; s/<[^>]+>/ /g; s/&nbsp;/ /g; s/&#039;/\x27/g; s/\s+/ /g; my $i=index($_,"Persons involved"); $i=index($_,"Residents") if $i<0; my $j=index($_,"Source information"); $j=length($_) if $j<0; my $t=substr($_,$i,$j-$i); $t=~s/ (Serial no\.|0\d\d )/\n$1/g; print "$t\n"'; done
