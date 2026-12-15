# Fedora shadow stacks and PyPI wheels

**Ready to offer the one-file change to msgpack maintainers for the x86-64 manylinux release lane. Fedora 46 default enablement for marked Python is not ready on this evidence.** The pilot measured Fedora 45 stock and the signed COPR test glibc 2.44.9000-99.fc45 on Zen 4. The rebuilt cases used Bubblewrap after Docker stalled and matched the Fedora runtime ELF hashes. The release decision needs the same checks on the intended Fedora 46 build and default mode. [Evidence and full matrix](EVIDENCE.md) · [FESCo decision](https://forge.fedoraproject.org/fesco/tickets/issues/3636#issuecomment-1071706)

**What broke.** Under the COPR default, published msgpack 1.2.4, MarkupSafe 3.0.4, greenlet 3.5.6 and NumPy 2.5.5 imported and ran in a one-thread process after silently dropping SHSTK. With a second thread already running, each raised `ImportError` and both threads kept the protection. Fedora 45 stock reproduced this with explicit SHSTK hardware-capability and permissive settings. Its literal permissive runs started with SHSTK off and were invalid. With SHSTK forced on, greenlet imported and then died with SIGSEGV on its first switch. The other three published wheels completed their workloads with SHSTK on. This reproduced Esler's three published controls. [Result matrix](logs/matrix.md) · [Esler's results](https://discuss.python.org/t/108354/21)

**What changed.** The repaired CET msgpack wheel ran its native pack/unpack round trip with SHSTK still on in every valid enforcing row, with one or two threads. The matched unmarked rebuild behaved like the PyPI wheel. NumPy's first-party rebuild marked `_multiarray_umath` and still failed on the byte-identical, unmarked OpenBLAS graft. Repairing the same first-party build with a marked OpenBLAS let both threads retain SHSTK through matrix multiplication and a linear solve. The direct OpenBLAS workload reproduced the original failure and the fix. The OpenBLAS rebuild uses Haswell kernels and C LAPACK and serves as a compatibility experiment. [Final ELF properties](logs/wheel-elf.txt)

**What it cost.** The msgpack wheel grew 651 bytes (+0.14%) against the matched rebuild. Both retained the same tags and GLIBC_2.14 symbol requirement and passed 179 existing tests with one skipped. Runtime coverage was Fedora 45 on CPython 3.14. Forty timing samples per cell on a busy shared host gave overlapping ranges for native import and pack/unpack. [Timing and artifact sizes](EVIDENCE.md#cost)

**Exact change.** In msgpack's `setup.py`, add the predicate after `PYPY` and pass the displayed argument to `Extension("msgpack._cmsgpack", ...)`. GCC emitted the property from the compiled object and the marked startup files in the pinned `manylinux_2_28` builder. [One-file diff](logs/msgpack-cet.patch)

```python
manylinux_x86_64 = (
    sys.platform == "linux"
    and os.environ.get("CIBUILDWHEEL_BUILD_IDENTIFIER", "").endswith("-manylinux_x86_64")
)

extra_compile_args=["-fcf-protection=full"] if manylinux_x86_64 else [],
```

**For Fedora and wheel builders.** Treat permissive mode's thread-dependent import failure and silent protection loss as separate compatibility outcomes. A force-on default still needs stack-switching workloads. Inspect the repaired wheel's actual dependency chain and exercise it with a thread already running. Marking first-party extension objects alone left the NumPy failure intact. [Runtime and ELF evidence](EVIDENCE.md#results)
