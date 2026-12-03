#!/usr/bin/env bash
# Convert source recordings eval/audio/src/<case id>.<any> into browser recording formats:
#   eval/audio/<case id>.webm  (audio/webm, Opus, mono, 48 kHz)  - Chrome MediaRecorder
#   eval/audio/<case id>.mp4   (audio/mp4, AAC, mono, 48 kHz)    - Safari MediaRecorder
# The source file name (without extension) must equal the id of a case in eval/cases/.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
src_dir="$root/eval/audio/src"
out_dir="$root/eval/audio"
cases_dir="$root/eval/cases"
max_file_bytes=$((2 * 1024 * 1024))
max_total_bytes=$((20 * 1024 * 1024))

command -v ffmpeg >/dev/null || { echo "ffmpeg is not in PATH" >&2; exit 1; }
[ -d "$src_dir" ] || { echo "no source directory: $src_dir" >&2; exit 1; }

status=0
converted=0
for src in "$src_dir"/*; do
    [ -f "$src" ] || continue
    name="$(basename "$src")"
    id="${name%.*}"
    if [ ! -f "$cases_dir/$id.json" ]; then
        echo "skip $name: no case eval/cases/$id.json" >&2
        status=1
        continue
    fi
    ffmpeg -nostdin -hide_banner -loglevel error -y -i "$src" -map_metadata -1 \
        -ac 1 -ar 48000 -c:a libopus -b:a 32k -f webm "$out_dir/$id.webm"
    ffmpeg -nostdin -hide_banner -loglevel error -y -i "$src" -map_metadata -1 \
        -ac 1 -ar 48000 -c:a aac -b:a 48k -movflags +faststart -f mp4 "$out_dir/$id.mp4"
    for out in "$out_dir/$id.webm" "$out_dir/$id.mp4"; do
        size=$(wc -c <"$out")
        if [ "$size" -gt "$max_file_bytes" ]; then
            echo "warning: $(basename "$out") is $size bytes (> 2 MB, see ADR 0006)" >&2
        fi
    done
    echo "converted $id"
    converted=$((converted + 1))
done

total=$(cat "$out_dir"/*.webm "$out_dir"/*.mp4 2>/dev/null | wc -c)
if [ "$total" -gt "$max_total_bytes" ]; then
    echo "warning: eval/audio is $total bytes (> 20 MB): reconsider Git LFS (ADR 0006)" >&2
fi
echo "$converted file(s) converted"
exit "$status"
