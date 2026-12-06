#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/makeover-android
adb shell pm path com.android.chrome
python -m http.server 8765 --bind 127.0.0.1 --directory web >/tmp/makeover-android/server.log 2>&1 &
server=$!
trap 'kill "$server" || true; adb reverse --remove tcp:8765 || true' EXIT
adb reverse tcp:8765 tcp:8765
node web/tests/makeover-android.test.mjs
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
