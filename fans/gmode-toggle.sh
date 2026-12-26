#!/bin/bash
# Toggle G-Mode: Performance profile (alienware_wmi switches G-Mode with it) and full fans.
# nbfc has to be set to 100 %, or it slows the fans down again.
state=${XDG_RUNTIME_DIR:?}/gmode-previous-profile
if [[ -f $state ]]; then
  nbfc set -a
  # keep a profile picked by hand while G-Mode was on
  if [[ $(powerprofilesctl get) == performance ]]; then
    # power-profiles-daemon 0.30 lands on balanced when going from performance to power-saver directly
    powerprofilesctl set balanced
    powerprofilesctl set "$(<"$state")"
  fi
  rm "$state"
else
  powerprofilesctl get > "$state"
  powerprofilesctl set performance
  nbfc set -s 100
fi
