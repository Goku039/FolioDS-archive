#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
songs="$d/Folio/Sound Studio"
mkdir -p "$songs"
ffmpeg -nostdin -loglevel error -f lavfi -i 'anoisesrc=d=1:r=44100:a=0.02' -ac 1 "$songs/A.mp3"
ffmpeg -nostdin -loglevel error -f lavfi -i 'anoisesrc=d=1:r=48000:a=0.02' -ac 2 "$songs/B.MP3"
echo broken > "$songs/invalid.mp3"
ln -s A.mp3 "$songs/link.mp3"
touch "$songs/empty.mp3"
c++ -std=c++17 -Iui/src -DBANANA_ALSA tools/folio/test-media.cpp ui/src/sound.cpp -lpthread -ldl -lasound -o "$d/test"
timeout 15 "$d/test" "$d"
