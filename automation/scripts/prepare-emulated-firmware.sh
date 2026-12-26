#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
output="$repo_root/artifacts/virtual-ci"
build="$repo_root/.cache/emulated-firmware"
mkdir -p "$output" "$build"

arduino-cli core update-index
# The frozen board profile (Arduino core 2.0.13 / IDF 4.4.5) hit a scheduler
# debug exception during BLE initialization in esp-emu 1.6.0. Core 3.3.12
# uses NimBLE and hit a vendor HCI error. Try 3.2.1, which retains Bluedroid.
# The source sketch and frozen profile stay intact.
sketch="$build/seamscope_peripheral"
mkdir -p "$sketch"
cp "$repo_root/firmware/seamscope_peripheral/seamscope_peripheral.ino" "$sketch/"
cat > "$sketch/sketch.yaml" <<'YAML'
profiles:
  emulated:
    fqbn: esp32:esp32:nano_nora
    platforms:
      - platform: esp32:esp32 (3.2.1)
        platform_index_url: https://espressif.github.io/arduino-esp32/package_esp32_index.json
default_profile: emulated
YAML
arduino-cli compile --profile emulated --output-dir "$build" "$sketch"

# Merge the same flash segments used by the pinned Arduino board's upload recipe.
properties="$(arduino-cli compile --profile emulated --show-properties=expanded "$sketch")"
core="$(sed -n 's/^runtime.platform.path=//p' <<< "$properties")"
variant="$(sed -n 's/^build.variant.path=//p' <<< "$properties")"
test -d "$core"
test -d "$variant"
python -m pip install esptool==4.8.1
python -m esptool --chip esp32s3 merge_bin --flash_size 16MB --flash_mode dio --flash_freq 80m \
  -o "$build/merged.bin" \
  0x0 "$build/seamscope_peripheral.ino.bootloader.bin" \
  0x8000 "$build/seamscope_peripheral.ino.partitions.bin" \
  0xe000 "$core/tools/partitions/boot_app0.bin" \
  0x10000 "$build/seamscope_peripheral.ino.bin" \
  0xf70000 "$variant/extra/nora_recovery/nora_recovery.ino.bin"

sha256sum "$build/merged.bin" "$build/seamscope_peripheral.ino.elf" \
  > "$output/firmware-sha256.txt"
cp "$sketch/sketch.yaml" "$output/firmware-build-profile.yaml"

# Use a pinned upstream release and verify its published checksum.
version=1.6.0
archive="esp-emu-$version-x86_64-unknown-linux-gnu.tar.gz"
base_url="https://github.com/espressif/esp-emulator/releases/download/v$version"
cd "$build"
curl --fail --location --retry 3 --output "$archive" "$base_url/$archive"
curl --fail --location --retry 3 --output SHA256SUMS "$base_url/SHA256SUMS"
grep -F "$archive" SHA256SUMS | sha256sum --check
tar -xzf "$archive"
binary="$(find "$build" -type f -name esp-emu -print -quit)"
test -n "$binary"
printf '%s\n' "$binary" > "$build/emulator-path.txt"
ESP_EMU_DISABLE_AUTOUPDATES=1 "$binary" --version | tee "$output/esp-emu-version.txt"
