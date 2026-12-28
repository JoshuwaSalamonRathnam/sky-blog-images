#!/usr/bin/env bash
# Makes the Instagram copy of each 9:16 master: masters/<path>.mp4 -> ig/<path>.mp4
# Instagram refuses video wider than 1920 px, so the 4K master (2160 wide) can't be used as it is.
# Copy: 1080x1920 H.264, AAC 128 kbps, no edit list, moov first. An existing copy is never remade.
# Usage: tools/make_ig_reels.sh masters/2026/12/a.mp4 [more masters...]
set -euo pipefail
for src in "$@"; do
  case "$src" in masters/*.mp4) ;; *) echo "skip (not a master): $src"; continue ;; esac
  [ -f "$src" ] || { echo "skip (deleted): $src"; continue; }
  out="ig/${src#masters/}"
  { [ -f "$out" ] || git cat-file -e "HEAD:$out" 2>/dev/null; } && { echo "exists: $out"; continue; }
  IFS=x read -r w h < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$src")
  [ $((w * 16)) -eq $((h * 9)) ] || { echo "skip (not 9:16, ${w}x${h}): $src"; continue; }
  mkdir -p "$(dirname "$out")"
  ffmpeg -nostdin -v error -y -i "$src" -vf "scale=1080:1920:flags=lanczos,setsar=1" \
    -c:v libx264 -preset medium -crf 18 -maxrate 3M -bufsize 6M -bf 0 -pix_fmt yuv420p \
    -c:a aac -b:a 128k -ar 48000 -ac 2 -use_editlist 0 -movflags +faststart "$out.tmp.mp4"
  mv "$out.tmp.mp4" "$out"
  echo "made: $out ($(stat -c %s "$out") bytes)"
done
