#!/bin/zsh
# Kjør JavaScript i en Chrome-fane via AppleScript (krever "Allow JavaScript from Apple Events" i Chrome).
# Bruk: TAB=<fane-id> chrome-js.sh 'javascript'
osascript - "$1" "${TAB:?sett TAB=fane-id}" <<'AS'
on run argv
  set js to item 1 of argv
  set tid to item 2 of argv
  tell application "Google Chrome"
    repeat with w in windows
      repeat with t in tabs of w
        if (id of t as text) is tid then
          return execute t javascript js
        end if
      end repeat
    end repeat
    error "Valgt fane finnes ikke lenger."
  end tell
end run
AS
