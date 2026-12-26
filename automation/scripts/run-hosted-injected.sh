#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export SEAMSCOPE_DEVICE_UDID="${ANDROID_SERIAL:-emulator-5554}"

adb -s "$SEAMSCOPE_DEVICE_UDID" install -r "$repo_root/apps/mobile/android/app/build/outputs/apk/release/app-release.apk"
adb -s "$SEAMSCOPE_DEVICE_UDID" shell input keyevent 82

cd "$repo_root/automation"
export SEAMSCOPE_RIG=injected
export SEAMSCOPE_CASE=healthy-threshold
npm run test:e2e:managed
