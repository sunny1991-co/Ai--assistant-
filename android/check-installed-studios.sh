#!/usr/bin/env bash
set -euo pipefail
for view in khoj makeover sanatan; do
  adb shell am force-stop in.sahayak.ai
  result=$(adb shell am start -W -n in.sahayak.ai/.MainActivity --es view "$view")
  grep -q 'Status: ok' <<<"$result"
  adb shell pidof in.sahayak.ai
done
