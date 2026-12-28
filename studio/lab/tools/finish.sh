#!/bin/bash
# finish.sh CLIP...: enlarged clip (srx.py) mixed 40:60 with the plain one so that skin stays skin, 30 frames, fine grain -> film/clips/CLIP.mp4 (run in the film's folder)
S=/tmp/claude-0/s/645502887385/scratchpad; T=/home/user/Ai--assistant-/studio/lab/tools; mkdir -p mix film/clips
one(){ c=$1; [ film/clips/$c.mp4 -nt clips_hd/$c.mp4 ] && return
 ffmpeg -nostdin -v error -y -i clips_hd/$c.mp4 -i clips/$c.mp4 -filter_complex "[1:v]scale=1920:1108:flags=lanczos,unsharp=5:5:.7[b];[0:v]scale=1920:1108[a];[a][b]blend=all_expr='A*.4+B*.6',format=yuv420p" -c:v libx264 -crf 10 -preset veryfast mix/$c.mp4 && $S/ve/bin/python $T/between.py mix/$c.mp4 mix/b_$c.mp4 1920 1080 >/dev/null && ffmpeg -nostdin -v error -y -i mix/b_$c.mp4 -vf "noise=alls=6:allf=t,format=yuv420p" -c:v libx264 -crf 15 -preset veryfast mix/f_$c.mp4 && mv mix/f_$c.mp4 film/clips/$c.mp4 && rm -f mix/$c.mp4 mix/b_$c.mp4 && echo $c ok; }
for c in "$@"; do one $c & while [ $(jobs -r | wc -l) -ge 3 ]; do sleep 1; done; done; wait
