# msgpack-python release-wheel hardening

**Offer NOW for x86-64 manylinux.** The linker flag `-Wl,-z,relro,-z,now` gives the extension full RELRO. The NOW-only wheel kept stock’s optimization and glibc requirements, passed the installed native suite in all eight release lanes, and showed no measurable import or pack/unpack slowdown in two CPython 3.14 runs.

| CPython 3.14 variant | Pack/unpack median, run 1 / run 2 (µs) | Median paired change, run 1 / run 2 |
| --- | ---: | ---: |
| Stock | 26.498 / 31.533 | — |
| Stack-only | 27.374 / 32.603 | +3.97% / +5.54% |
| NOW-only | 26.528 / 30.247 | +0.10% / −4.21% |
| Stack + NOW | 27.869 / 31.744 | +4.70% / −0.30% |
| CET-only | 26.750 / 31.511 | +1.30% / +1.67% |
| NOW + CET | 27.241 / 32.263 | +1.21% / +0.70% |

The stock import medians were 2.198 and 2.293 ms. Every variant’s paired import IQR included zero in both runs. Keep `-fstack-protector-strong` as a separate option with a measured pack/unpack cost. Offer `-fcf-protection=full` as an x86-64 follow-up after Fedora validation. CET alone and with NOW showed no repeatable wall-time penalty on this glibc 2.17 setup, where shadow stacks were inactive. Perf recorded +1.24% paired instructions and +6.93% cycles for stack-only, and +0.99% instructions and +3.30% cycles for NOW+CET. The NOW+CET cycle IQR spans zero. Both CET wheels were tested on CPython 3.14. [Full timing intervals and build evidence](EVIDENCE.md)

In `setup.py`, add this gate before the extension is constructed.

```python
manylinux_x86_64 = (
    sys.platform == "linux"
    and os.environ.get("CIBUILDWHEEL_BUILD_IDENTIFIER", "").endswith("-manylinux_x86_64")
)
```

Add this argument to `Extension("msgpack._cmsgpack", ...)`.

```python
extra_link_args=["-Wl,-z,relro,-z,now"] if manylinux_x86_64 else [],
```

All 35 rebuilt wheels across the two comparisons passed their installed native suites and loaded on glibc 2.17. PyPI’s 1.2.4 wheel passed its own release suite. Nine tests from current main failed against that older wheel. The follow-up builds and runtime ran in Bubblewrap with digest-verified manylinux images after Docker stalled. [NOW-only diff](logs/msgpack-evidence/setup-now.diff) · [NOW+CET diff](logs/msgpack-followup/setup-now-cet.diff) · [Wheel checksums](artifacts/SHA256SUMS)
