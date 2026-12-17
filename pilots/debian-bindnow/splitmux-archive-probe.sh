#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
apt-get install -y --no-install-recommends gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good
dpkg-query -W -f='${binary:Package}\t${Version}\n' gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good
readelf -Wd /usr/lib/x86_64-linux-gnu/gstreamer-1.0/libgstmultifile.so | grep -E 'BIND_NOW|FLAGS_1'
gst-inspect-1.0 splitmuxsink | sed -n '1,23p'
mkdir -p /tmp/census-splitmux
cd /tmp/census-splitmux
for iteration in $(seq 1 30); do
    if ! timeout --kill-after=3s 20s gst-launch-1.0 -m \
        videotestsrc num-buffers=15 '!' video/x-raw,width=80,height=64,framerate=5/1 '!' videoconvert '!' \
        queue '!' theoraenc keyframe-force=5 '!' splitmuxsink name=splitsink \
        max-size-time=1000000000 async-finalize=true muxer-factory=matroskamux location=refdur-%05d.mkv \
        audiotestsrc num-buffers=11 samplesperbuffer=14400 '!' audio/x-raw,rate=48000 '!' splitsink.audio_%u \
        > pipeline.log 2>&1; then
        tail -20 pipeline.log
        continue
    fi
    records=$(grep 'splitmuxsink-fragment-closed' pipeline.log)
    printf '%s %s\n' "$iteration" "$records"
    last=$(printf '%s\n' "$records" | grep 'fragment-id=(uint)2')
    [[ -n $last ]]
    if [[ $last == *'fragment-duration=(guint64)1000000000'* ]]; then
        printf 'Reproduced a 1.000-second final fragment on archive binaries at run %s\n' "$iteration"
        exit 0
    fi
done
exit 1
