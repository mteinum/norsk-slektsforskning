#!/bin/zsh
# Kjør JavaScript i en Chrome-fane via AppleScript (krever "Allow JavaScript from Apple Events" i Chrome).
# Bruk: TAB=<fane-id> chrome-js.sh 'javascript'
# Ny fane:  osascript -e 'tell application "Google Chrome" to tell front window to make new tab with properties {URL:"https://..."}' -e 'tell application "Google Chrome" to get id of active tab of front window'
osascript - "$1" "${TAB:?sett TAB=fane-id}" <<'AS'
on run argv
  set js to item 1 of argv
  set tid to (item 2 of argv) as integer
  tell application "Google Chrome"
    set t to (first tab of front window whose id is tid)
    return execute t javascript js
  end tell
end run
AS
