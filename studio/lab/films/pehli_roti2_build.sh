cd /tmp/claude-0/s/645502887385/scratchpad/roti/film
until [ -f clips_hd/rt19.mp4 ] && [ -f clips_hd/rt18.mp4 ] && [ -f clips_hd/rt14.mp4 ]; do sleep 5; done
T=/home/user/Ai--assistant-/studio/lab/tools
../../ve/bin/python $T/film.py f.py ../draft3.mp4 > ../build.log 2>&1; tail -3 ../build.log
../../ve/bin/python $T/dissolve.py . ../draft3.mp4 ../film3.mp4 && ffmpeg -nostdin -v error -y -i ../film3.mp4 -c:v libx264 -crf 23 -preset medium -c:a copy -movflags +faststart ../pub/short.mp4
../../ve/bin/python /home/user/Ai--assistant-/studio/final_check.py ../pub --short-max 175 | tail -3
for k in 0 1 2; do ffmpeg -nostdin -v error -y -ss $((k*30)) -t 30 -i ../pub/short.mp4 -vf "fps=1.4,scale=190:-2,tile=11x4" -frames:v 1 /tmp/claude-0/s/645502887385/scratchpad/chk/r$k.jpg; done
