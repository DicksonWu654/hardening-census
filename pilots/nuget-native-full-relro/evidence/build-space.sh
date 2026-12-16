space_available() {
    df -h /
    available=$(df -Pk / | awk 'NR == 2 {print $4}')
    if [ "$available" -lt 89128960 ]; then
        printf 'Build deferred: %s KiB free; minimum is 89128960 KiB.\n' "$available" >&2
        return 75
    fi
}

wait_for_build_space() {
    while ! space_available; do
        sleep 45
    done
}
