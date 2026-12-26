#!/bin/bash
# Install, configure and uninstall in a temporary tree, with the preset layouts
# that are supported and those that must be refused. Builds nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
export ROOT KERNEL_PKG=linux
ROOT=$(mktemp -d)
trap 'rm -rf "$ROOT"' EXIT
P=$ROOT/etc/mkinitcpio.d/linux.preset
mkdir -p "$ROOT"/etc/{initcpio,mkinitcpio.d} "$ROOT/sys/class/dmi/id" "$ROOT/efi/EFI/Linux"
echo "G5 5505" >"$ROOT/sys/class/dmi/id/product_name"

fail() { echo "FAIL: $*"; exit 1; }
reset() {  # PRESETS UKI_LINE HOOKS BIOS
    printf '%s\n' "PRESETS=($1)" "$2" >"$P"
    echo "HOOKS=($3)" >"$ROOT/etc/mkinitcpio.conf"
    echo "$4" >"$ROOT/sys/class/dmi/id/bios_version"
    cp "$P" "$ROOT/original"
}
UKI='default_uki="/efi/EFI/Linux/arch-linux.efi"'
BB="base udev autodetect block filesystems resume fsck"

for presets in "'default'" "'default' 'fallback'"; do
    reset "$presets" "$UKI" "$BB" 1.13.0
    ./g5-rebar install
    (. "$P"; [[ ${PRESETS[-1]} == rebar && $rebar_uki == /efi/EFI/Linux/g5-rebar.efi ]]) || fail "preset"
    ! ./g5-rebar install 2>/dev/null || fail "second install was not refused"
    grep -qx SIZE=0 "$ROOT/etc/g5-rebar/g5-rebar.conf"
    ./g5-rebar resize on; grep -qx SIZE=13 "$ROOT/etc/g5-rebar/g5-rebar.conf"
    ./g5-rebar resize off; grep -qx SIZE=0 "$ROOT/etc/g5-rebar/g5-rebar.conf"
    touch "$ROOT/efi/EFI/Linux/g5-rebar.efi"
    ./g5-rebar uninstall
    cmp "$ROOT/original" "$P"
    left=$(find "$ROOT/etc" "$ROOT/efi" -type f ! -name linux.preset ! -name mkinitcpio.conf)
    [[ -z $left ]] || fail "left behind: $left"
done

refused() {
    ! ./g5-rebar install 2>/dev/null || fail "$1 was not refused"
    cmp "$ROOT/original" "$P"; [[ ! -e $ROOT/etc/g5-rebar ]]
}
reset "'default'" "$UKI" "$BB" 1.24.0; refused "other BIOS"
reset "'default'" 'default_image="/boot/initramfs-linux.img"' "$BB" 1.13.0; refused "no UKI"
reset "'default'" "$UKI" "base systemd autodetect block filesystems" 1.13.0; refused "systemd initramfs"
reset "'default' 'custom'" "$UKI" "$BB" 1.13.0; refused "unknown preset"
reset "'default'" "$UKI" "base udev autodetect kms block filesystems" 1.13.0; refused "kms hook"
reset "'default'" "$UKI" "$BB" 1.13.0; echo 'MODULES=(btrfs amdgpu)' >>"$ROOT/etc/mkinitcpio.conf"; refused "early amdgpu"
echo PASS
