#!/bin/sh
# sample wired memory / llama-server RSS every N sec -> logs/memwatch.log
N=${1:-5}
while true; do
  W=$(vm_stat | awk '/Pages wired down/{gsub("\\.","",$4); printf "%.1f", $4*16384/1073741824}')
  F=$(vm_stat | awk '/Pages free/{gsub("\\.","",$3); printf "%.1f", $3*16384/1073741824}')
  P=$(pgrep -f "llama-(server|bench)|mlx_vlm.server|ollama runner" | head -1)
  R=$( [ -n "$P" ] && ps -o rss= -p $P | awk '{printf "%.1f",$1/1048576}' || echo "-")
  MP=$(memory_pressure 2>/dev/null | awk '/System-wide memory free percentage/{print $5}')
  echo "$(date +%H:%M:%S) wired=${W}GiB free=${F}GiB server_rss=${R}GiB free_pct=${MP}"
  sleep $N
done
