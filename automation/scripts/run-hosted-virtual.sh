#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
output="$repo_root/artifacts/virtual-ci"
mkdir -p "$output"
export SEAMSCOPE_DEVICE_UDID="${ANDROID_SERIAL:-emulator-5554}"
export SEAMSCOPE_SERIAL_DAEMON_PORT=8765
export SEAMSCOPE_BLE_SUBSCRIBE_TIMEOUT_MS=30000
unset SEAMSCOPE_EVIDENCE_RUN_DIR

case "$SEAMSCOPE_RIG" in
  virtual-ble)
    peer=(python -u "$repo_root/automation/virtual/peripheral.py")
    ready='VIRTUAL PERIPHERAL READY'
    ;;
  emulated-firmware)
    build="$repo_root/.cache/emulated-firmware"
    peer=(python -u "$repo_root/automation/virtual/firmware_peer.py"
      --emulator "$(cat "$build/emulator-path.txt")"
      --image "$build/merged.bin" --elf "$build/seamscope_peripheral.ino.elf")
    ready='EMULATED FIRMWARE READY'
    ;;
  *) echo "Unsupported route: $SEAMSCOPE_RIG" >&2; exit 1 ;;
esac

adb -s "$SEAMSCOPE_DEVICE_UDID" install -r -g "$repo_root/apps/mobile/android/app/build/outputs/apk/release/app-release.apk"
# The default AVD viewport is too short to expose the entire BLE status panel.
adb -s "$SEAMSCOPE_DEVICE_UDID" shell wm size 1080x1920
adb -s "$SEAMSCOPE_DEVICE_UDID" shell wm density 360
adb -s "$SEAMSCOPE_DEVICE_UDID" shell input keyevent 82
adb -s "$SEAMSCOPE_DEVICE_UDID" shell svc bluetooth enable

setsid "${peer[@]}" > "$output/peer.log" 2>&1 &
peer_pid=$!
cleanup() {
  adb -s "$SEAMSCOPE_DEVICE_UDID" logcat -d > "$output/logcat.log" 2>&1 || true
  adb -s "$SEAMSCOPE_DEVICE_UDID" shell dumpsys bluetooth_manager > "$output/bluetooth-manager.log" 2>&1 || true
  kill -TERM -- "-$peer_pid" 2>/dev/null || true
  wait "$peer_pid" 2>/dev/null || true
  tail -n 80 "$output/peer.log"
}
trap cleanup EXIT

for ((second=0; second<150; second++)); do
  if grep -Fq "$ready" "$output/peer.log"; then break; fi
  kill -0 "$peer_pid" 2>/dev/null || break
  sleep 1
done
grep -Fq "$ready" "$output/peer.log"

cd "$repo_root/automation"
result=0
for scenario in healthy-threshold malformed-notification dropped-notification-recovery; do
  export SEAMSCOPE_CASE="$scenario"
  if ! npm run test:e2e:managed 2>&1 | tee "$output/$scenario.log"; then
    result=1
    adb -s "$SEAMSCOPE_DEVICE_UDID" shell uiautomator dump /sdcard/seamscope-window.xml || true
    adb -s "$SEAMSCOPE_DEVICE_UDID" pull /sdcard/seamscope-window.xml "$output/$scenario-ui.xml" || true
  fi
done
exit "$result"
