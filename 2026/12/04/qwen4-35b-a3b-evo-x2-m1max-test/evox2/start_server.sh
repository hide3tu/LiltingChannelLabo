#!/bin/bash
# usage: start_server.sh <logname> [extra llama-server args...]
D=$(cd "$(dirname "$0")" && pwd)
LOG=$1; shift
systemctl --user stop qwen4-server 2>/dev/null; systemctl --user reset-failed qwen4-server 2>/dev/null; sleep 3
systemd-run --user --unit=qwen4-server --working-directory=$D bash -c "exec $HOME/.local/llama.cpp/llama-b12973/llama-server -m $HOME/models/qwen4/Qwen4-35B-A3B-${Q:-Q8_0}.gguf --host 127.0.0.1 --port 8080 -np 1 -fa on --jinja $* > $D/$LOG 2>&1"
t0=$(date +%s)
until curl -sf -m 2 http://127.0.0.1:8080/health >/dev/null || ! systemctl --user is-active -q qwen4-server; do sleep 1; done
echo "ready after $(( $(date +%s)-t0 ))s active=$(systemctl --user is-active qwen4-server)"
free -m | sed -n 2,3p
echo "gtt_used=$(cat /sys/class/drm/card*/device/mem_info_gtt_used) vram_used=$(cat /sys/class/drm/card*/device/mem_info_vram_used)"
grep -E 'Pss_Anon|Pss_File|SwapPss' /proc/$(pgrep -x llama-server)/smaps_rollup | tr '\n' ' '; echo
