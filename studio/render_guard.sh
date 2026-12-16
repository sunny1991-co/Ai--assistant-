#!/usr/bin/env bash
# Runs a long render and keeps the GitHub runner alive around it. Every minute it writes one line of memory, disk
# and load; if memory or disk is nearly gone it stops the render itself (with the biggest processes in the log),
# so the step fails with a reason instead of the whole runner dying ("lost communication", no log at all).
# Usage: render_guard.sh <command> [args...]
MIN_MEM_MB=${GUARD_MIN_MEM_MB:-1500}
MIN_DISK_MB=${GUARD_MIN_DISK_MB:-2000}
setsid nice -n 10 "$@" &
pid=$!
start=$SECONDS
why=""
while kill -0 "$pid" 2>/dev/null; do
  for _ in $(seq 12); do kill -0 "$pid" 2>/dev/null || break; sleep 5
    mem=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
    disk=$(df -Pm "${RUNNER_TEMP:-/tmp}" | awk 'NR==2 {print $4}')
    if [ "$mem" -lt "$MIN_MEM_MB" ]; then why="memory almost gone (${mem} MB free)"; fi
    if [ "$disk" -lt "$MIN_DISK_MB" ]; then why="disk almost full (${disk} MB free)"; fi
    [ -n "$why" ] && break 2
  done
  echo "[guard] $(( (SECONDS - start) / 60 )) min: memory free ${mem:-?} MB, disk free ${disk:-?} MB, load $(cut -d' ' -f1 /proc/loadavg)"
done
if [ -n "$why" ]; then
  echo "::error::Render stopped by the guard: $why"
  ps -eo pid,rss,pcpu,etime,args --sort=-rss | head -12 | cut -c1-200
  kill -TERM -- "-$pid" 2>/dev/null; sleep 10; kill -KILL -- "-$pid" 2>/dev/null
  exit 1
fi
wait "$pid"
