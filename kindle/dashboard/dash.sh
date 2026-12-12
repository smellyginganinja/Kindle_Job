#!/bin/sh
# Kindle Paperwhite 3 dashboard loop.
# Downloads the dashboard picture every 15 minutes and redraws the clock every minute.
BASE="https://raw.githubusercontent.com/smellyginganinja/Kindle_Job/main/out"
DIR="/mnt/us/dashboard"
FETCH_EVERY=15           # minutes
export TZ="NZST-12NZDT,M9.5.0,M4.1.0/3"   # Auckland, with daylight saving
cd "$DIR" || exit 1
mkdir -p out/glyphs

cleanup() {
  lipc-set-prop com.lab126.powerd preventScreenSaver 0
  start lab126_gui 2>/dev/null
  exit 0
}
# Stopping the reading UI also sends TERM/HUP to anything it launched (KUAL, us),
# so ignore those; the KUAL "Stop dashboard" item sends INT instead.
trap '' HUP TERM
trap cleanup INT

# Take over the screen: stop the reading UI, keep the device awake, front light off.
stop lab126_gui 2>/dev/null
sleep 3
lipc-set-prop com.lab126.powerd preventScreenSaver 1
lipc-set-prop com.lab126.powerd flIntensity 0 2>/dev/null
for f in /sys/class/backlight/*/brightness; do echo 0 > "$f" 2>/dev/null; done

get() {  # -k: the Kindle's built-in certificate list is too old for GitHub
  curl -fsSk --max-time 30 -o "out/$1.tmp" "$BASE/$1" && mv "out/$1.tmp" "out/$1"
}

fetch() {
  lipc-set-prop com.lab126.cmd wirelessEnable 1
  i=0; while [ $i -lt 30 ] && ! lipc-get-prop com.lab126.wifid cmState | grep -q CONNECTED; do sleep 1; i=$((i+1)); done
  get dashboard.png
  get clock.env
  for g in 0 1 2 3 4 5 6 7 8 9 colon; do [ -f "out/glyphs/$g.png" ] || get "glyphs/$g.png"; done
  lipc-set-prop com.lab126.cmd wirelessEnable 0   # radio off between fetches saves battery
}

draw_full() {
  [ -f out/dashboard.png ] && eips -f -g out/dashboard.png
}

draw_clock() {
  [ -f out/clock.env ] || return
  # read only NAME=number lines; never execute the downloaded file
  eval "$(grep -E '^CELL[0-4]_[XY]=[0-9]{1,4}$' out/clock.env)"
  t=$(date +%H:%M); i=0
  for c in $(echo "$t" | sed 's/./& /g'); do
    [ "$c" = ":" ] && c=colon
    eval x=\$CELL${i}_X; eval y=\$CELL${i}_Y
    eips -g "out/glyphs/$c.png" -x "$x" -y "$y"
    i=$((i+1))
  done
}

last=-999
while true; do
  now=$(( $(date +%s) / 60 ))
  if [ $((now - last)) -ge $FETCH_EVERY ]; then
    fetch; draw_full; last=$now
  fi
  draw_clock
  sleep $(( 60 - $(date +%S | sed 's/^0//') ))
done
