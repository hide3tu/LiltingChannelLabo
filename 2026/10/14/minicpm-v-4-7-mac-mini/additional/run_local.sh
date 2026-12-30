#!/bin/sh
set -eu
: "${MINICPM_PYTHON:?Set MINICPM_PYTHON}"
: "${MINICPM_BINARY:?Set MINICPM_BINARY}"
cd "$(dirname "$0")"
# Pilot image/on/1 already completed. Rotate input formats within each seed.
for trial in 1 2 3; do
 for format in text json; do
  "$MINICPM_PYTHON" run.py minicpm --format "$format" --thinking off --trial "$trial" --binary "$MINICPM_BINARY"
  "$MINICPM_PYTHON" run.py minicpm --format "$format" --thinking on --trial "$trial" --binary "$MINICPM_BINARY"
 done
 if [ "$trial" != 1 ]; then
  "$MINICPM_PYTHON" run.py minicpm --format image --thinking on --trial "$trial" --binary "$MINICPM_BINARY"
 fi
 done
# Alternate off/on ordering across cases to reduce order and temperature effects.
index=0
for case in v01 v02 v03 v04 v05 v06 v07 v08 v09 v10; do
 index=$((index + 1))
 if [ $((index % 2)) -eq 1 ]; then modes='off on'; else modes='on off'; fi
 for mode in $modes; do
  "$MINICPM_PYTHON" run.py minicpm --case "$case" --thinking "$mode" --binary "$MINICPM_BINARY"
 done
done
