#!/bin/sh
set -eu
: "${MINICPM_PYTHON:?Set MINICPM_PYTHON to the experiment Python}"
cd "$(dirname "$0")"
for trial in 2 3; do
 "$MINICPM_PYTHON" run.py qwen-vl --case base --thinking on --trial "$trial"
done
for case in v01 v02 v03 v04 v05 v06 v07 v08 v09 v10; do
 "$MINICPM_PYTHON" run.py qwen-vl --case "$case" --thinking off
 "$MINICPM_PYTHON" run.py qwen-vl --case "$case" --thinking on
 "$MINICPM_PYTHON" run.py sol --case "$case" --thinking on
 done
