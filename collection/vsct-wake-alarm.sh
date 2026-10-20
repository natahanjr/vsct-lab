#!/usr/bin/env bash
# VSCT wake alarm — 2026-10-20 03:00 EAT (00:00Z): wake-up blast before the
# 03:15 EAT guard and 03:30 EAT collection (rows 11-13). Second nudge 03:25 EAT.
set -u
LOG="$HOME/vsct-lab/collection/logs/wake-alarm.log"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
[ -S "$XDG_RUNTIME_DIR/bus" ] && export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
export DISPLAY="${DISPLAY:-:0}"

log() { printf '[%s] %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$*" >> "$LOG"; }
notify() { command -v notify-send >/dev/null 2>&1 && notify-send -u critical -a "VSCT lab" "$1" "$2" >/dev/null 2>&1 || true; }

maxvol() {
  if command -v wpctl >/dev/null 2>&1; then
    wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 >/dev/null 2>&1 || true
    wpctl set-volume @DEFAULT_AUDIO_SINK@ 0.85 >/dev/null 2>&1 || true
  fi
  if command -v pactl >/dev/null 2>&1; then
    pactl set-sink-mute @DEFAULT_SINK@ 0 >/dev/null 2>&1 || true
    pactl set-sink-volume @DEFAULT_SINK@ 85% >/dev/null 2>&1 || true
  fi
}

SOUNDS=(
  /usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga
  /usr/share/sounds/freedesktop/stereo/complete.oga
  /usr/share/sounds/freedesktop/stereo/bell.oga
)
play() {
  maxvol
  local f
  for f in "${SOUNDS[@]}"; do
    [ -f "$f" ] || continue
    command -v pw-play >/dev/null 2>&1 && pw-play "$f" >/dev/null 2>&1 && return 0
    command -v paplay >/dev/null 2>&1 && paplay "$f" >/dev/null 2>&1 && return 0
  done
  if command -v aplay >/dev/null 2>&1; then
    aplay -q /usr/share/sounds/alsa/Front_Center.wav >/dev/null 2>&1 && return 0
  fi
  return 1
}

wait_until() { local now; now=$(date +%s); [ "$now" -ge "$1" ] || sleep $(( $1 - now )); }

T1=$(date -d '2026-10-20T00:00:00Z' +%s)  # 03:00 EAT
T2=$(date -d '2026-10-20T00:25:00Z' +%s)  # 03:25 EAT

log "alarm fired (phase1=$(TZ=Africa/Addis_Ababa date -d @$T1 '+%F %T %Z'), phase2=$(TZ=Africa/Addis_Ababa date -d @$T2 '+%T'))"
wait_until "$T1"
log "phase 1: wake-up blast"
notify "⏰ 03:00 EAT — collection in 30 minutes" "Rows 11-13 start 03:30 EAT: t1078-high K=5 · win-low · win-medium K=5."
for i in 1 2 3 4 5 6; do
  if play; then log "  blast $i ok"; else log "  blast $i: no working audio path"; fi
  sleep 20
done
wait_until "$T2"
log "phase 2: starting-now nudge"
notify "⏰ 03:25 EAT — collection starts in 5 min" "Rows 11-13: t1078-high K=5 · win-low r5 · win-medium K=5."
for i in 1 2 3; do play || true; sleep 15; done
log "alarm done"
