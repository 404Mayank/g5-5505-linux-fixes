#!/bin/bash
# install.sh [remove]
set -e; cd "$(dirname "$0")"
if [ "$1" = remove ]; then
	sudo systemctl disable --now g5-sleep-fix.service || true
	sudo rm -f /etc/systemd/system/g5-sleep-fix.service /usr/lib/systemd/system-sleep/g5-dgpu-hold /usr/local/lib/g5-sleep-fix/g5sleep.aml
	sudo rmdir /usr/local/lib/g5-sleep-fix; sudo systemctl daemon-reload; echo removed; exit
fi
[ "$(cat /sys/class/dmi/id/product_name)" = "G5 5505" ] || { echo "not a Dell G5 5505" >&2; exit 1; }
sudo install -Dm644 g5sleep.aml /usr/local/lib/g5-sleep-fix/g5sleep.aml
sudo install -Dm644 g5-sleep-fix.service /etc/systemd/system/g5-sleep-fix.service
sudo install -Dm755 g5-dgpu-hold /usr/lib/systemd/system-sleep/g5-dgpu-hold
sudo systemctl daemon-reload; sudo systemctl enable --now g5-sleep-fix.service
systemctl is-active g5-sleep-fix.service
