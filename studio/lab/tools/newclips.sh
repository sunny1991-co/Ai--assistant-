#!/bin/bash
# newclips.sh BATCH...: takes finished batches cine-quiz-BATCH.tar into clips/ and makes one picture of all to look at (new.jpg)
S=/tmp/claude-0/s/645502887385/scratchpad; cd $S/sona2; rm -rf in; mkdir in
for b in "$@"; do mkdir in/$b; bash $S/tools/getday.sh cine-quiz-$b.tar $S/sona2/in/$b >/dev/null; done
rm -f s_*.png; for f in in/*/*.mp4; do c=$(basename $f .mp4); cp $f clips/$c.mp4; ffmpeg -nostdin -v error -y -i $f -vf "fps=1.5,scale=420:-2,tile=6x1" -frames:v 1 s_$c.png; done
montage s_*.png -tile 1x -geometry +2+4 new.jpg; ls s_*.png
