# waits for every batch of the gold film and unpacks it
R=repos/sunny1991-co/ai--assistant-; S=/tmp/claude-0/s/645502887385/scratchpad
w(){ until [ "$(gh api $R/actions/runs/$1 --jq .status)" = completed ]; do sleep 60; done; echo "$1 $(gh api $R/actions/runs/$1 --jq .conclusion)"; }
w $1; shift; for b in "$@"; do bash $S/tools/getday.sh $b $S/sona2/$( [[ $b == gpu* ]] && echo n4 || echo clips ); done
