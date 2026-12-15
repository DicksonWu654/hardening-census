# Parcel watcher x64 glibc prebuild pilot

**Verdict. Ready to offer to the maintainer as an x64 glibc release change.** Include the existing Node 10.0.0 compatibility failure and the native loader's changed error mode.

The one-file patch adds **full RELRO** to the x64 glibc npm addon. The baseline rebuilt from master `b46c53f` in the workflow image matches the published 2.6.0 `watcher.node` byte-for-byte. Both builds ran npm's bundled node-gyp 10.1.0. The candidate's expanded link command contains `-Wl,-z,relro,-z,now`, and the final ELF has `GNU_RELRO`, `BIND_NOW` and `NOW`. The stack-canary import and the five shared-library dependencies match the published binary. The addon retains the same version requirements through GLIBC 2.14, GLIBCXX 3.4.22, CXXABI 1.3.9 and GCC 3.0.

**Cost.** The candidate adds 248 bytes to the uncompressed binary (+0.047%). The locally packed platform tarball is 7 bytes smaller. On Node 26.15.0, 30 fresh-process requires per variant had medians of 8.291 ms baseline and 8.125 ms candidate. The median paired change was +0.028 ms, within the observed spread.

**Runtime.** On Node 26.15.0, both builds passed all 143 upstream Linux tests across inotify and Watchman and rebuilt after an edit under Parcel 2.16.4. The locked Mocha CLI fails in yargs under Node 26. The same Mocha version ran the unchanged cases through its API. The tests and dependent run loaded the verified platform package.

**Older Node.** Both versions fail the top-level import on the advertised minimum Node 10.0.0 at the same optional-chaining expression. The upstream suite also stops at missing `worker_threads`. The direct binding is already unusable on Node 10.0.0 because Node lacks required N-API symbols. The candidate reports the missing symbol during `dlopen`, while the published and baseline binaries exit on a missing symbol during initialization. Both binaries loaded and ran native snapshot and subscription operations on Node 10.16.3 and 10.17.0. The top-level API passed on Node 14.0.0 and 26.15.0.

**Exact change.** Insert this step in `.github/workflows/release.yml` immediately before the existing `yarn prebuild` step.

```yaml
      - name: Enable full RELRO for the x64 glibc prebuild
        if: ${{ matrix.arch == 'x64' && matrix.libc == 'glibc' }}
        shell: bash
        run: |
          printf 'LDFLAGS=%s\n' "${LDFLAGS:+$LDFLAGS }-Wl,-z,relro,-z,now" >> "$GITHUB_ENV"
```

[Evidence and build commands](EVIDENCE.md) · [Workflow patch](logs/parcel-release.patch) · [Artifact hashes](artifacts/SHA256SUMS)
