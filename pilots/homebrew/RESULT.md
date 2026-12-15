# Homebrew Linux shared-library binding pilot

Ubuntu’s GCC specs explain the observed lazy binding in stock Homebrew Linux libraries. Plain GCC 13 and 14 and stock superenv all produced PIEs with full RELRO and shared libraries with partial RELRO. Stock GNU ld received `-z relro` on shared links and received `-z now` on default PIE links. The published SQLite 3.55.0, Zstandard 1.6.0 and FFmpeg 9.1 bottles contain 26 full-RELRO PIEs and nine partial-RELRO DSOs. Every inspected ELF had a `GNU_RELRO` segment.

**Exact one-file change.** In `Library/Homebrew/shims/super/cc` at Brew 7.0.21, insert this immediately before `optional_args = case mode` in `Cmd#args`.

```ruby
    args.unshift("-Wl,-z,now") if linux? && [:ccld, :cxxld].include?(mode) && @args.include?("-shared")
```

Prepending lets a formula’s explicit `-Wl,-z,lazy` or `-Xlinker -z -Xlinker lazy` win, verified in both probe forms. The rule also covers Linux source builds through superenv and applies to configure links that pass `-shared`. [Patch](evidence/shared-now.patch)

**Reach and compatibility.** The change gave full RELRO to 9/9 sampled DSOs in the rebuilt bottles. All 26 stock and candidate PIEs were byte-identical. The sampled SONAMEs, needed libraries and maximum glibc symbol requirements matched. The re-poured bottles passed formula and linkage checks, and the SQLite extension, Python 3.14 SQLite/Zstandard workload and FFmpeg thumbnail dependent all passed. The first FFmpeg attempt stopped when shared disk space crossed the reserve. The retry pair completed above the threshold. The final FFmpeg linker argv used transient response files. The trace preserved the driver flags and linker invocations, and the bottle scans verify the resulting flags.

**Cost.** Compressed bottle sizes moved by +4 B for SQLite, −13 B for Zstandard and +233 B for FFmpeg. The paired median startup deltas were −0.007 ms for `sqlite3 -version`, +0.026 ms for `zstd --version` and +0.095 ms for `ffmpeg -version`. FFmpegthumbnailer measured +0.184 ms. Every stock-to-NOW 95% paired interval included zero, and all 2,160 launches succeeded. The trials used one shared host with warm filesystem caches.

**Ready for a Homebrew Development discussion.** The results give maintainers a concrete policy choice about enabling immediate binding on Linux superenv driver links, with a tested formula-level override. A build-farm rollout decision still needs broader dependency and toolchain coverage. [Evidence, commands, hashes and timings](EVIDENCE.md)
