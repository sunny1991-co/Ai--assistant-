#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/makeover-android
adb shell pm path com.android.chrome
python -m http.server 8765 --bind 127.0.0.1 --directory web >/tmp/makeover-android/server.log 2>&1 &
server=$!
trap 'kill "$server" || true; adb reverse --remove tcp:8765 || true; adb forward --remove tcp:9222 || true' EXIT
adb reverse tcp:8765 tcp:8765
adb shell am force-stop com.android.chrome
adb shell am set-debug-app --persistent com.android.chrome
adb shell 'echo "chrome --no-first-run --disable-fre --no-default-browser-check" > /data/local/tmp/chrome-command-line'
adb shell am start -W -a android.intent.action.VIEW -d http://127.0.0.1:8765/makeover-join.html com.android.chrome
adb forward tcp:9222 localabstract:chrome_devtools_remote
# Fail fast if Chrome did not open its devtools socket, instead of hanging for 45 minutes.
ready=0
for i in $(seq 1 30); do
  if curl -fsS --max-time 2 http://127.0.0.1:9222/json/version > /tmp/makeover-android/chrome-version.json; then ready=1; break; fi
  sleep 2
done
if [ "$ready" -ne 1 ]; then
  adb shell dumpsys activity activities | tail -80
  adb logcat -d -t 300 > /tmp/makeover-android/logcat.txt
  echo "Android Chrome CDP socket not available"; exit 1
fi
cat /tmp/makeover-android/chrome-version.json
timeout 13m node web/tests/makeover-android.test.mjs
ffprobe -v error -show_streams -show_format -of json /tmp/makeover-android/final.mp4 > /tmp/makeover-android/ffprobe.json
python - <<'PY'
import json
p=json.load(open('/tmp/makeover-android/ffprobe.json'))
v=next(s for s in p['streams'] if s['codec_type']=='video')
assert v['codec_name']=='h264' and (v['width'],v['height'])==(720,1280),v
assert abs(float(p['format']['duration'])-40)<.15,p['format']['duration']
assert int(v['nb_frames'])==960,v
print('Android Chrome: 40-second 720x1280 MP4 with 960 frames verified')
PY
ffmpeg -v error -xerror -i /tmp/makeover-android/final.mp4 -f null -
