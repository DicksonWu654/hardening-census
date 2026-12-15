# Validation evidence

On 12 December 2026, the released census parser and `census-scan` agreed on the identity and format of every native member across 30 wheels and 10 npm registry tarballs. The inputs came from the frozen manifests in `data/manifests/`. There were no archived wheel or tarball files in `data/` at the start. The validation staged exact copies from the manifest URLs under `data/tmp/` and checked every archive’s SHA-256 and size before scanning.

| Measurement | Result |
| --- | ---: |
| Archive SHA-256 matches | 40/40 |
| Wheel members matched to the census | 286/286 |
| npm members matched to the census | 31/31 |
| Slices parsed | 317/317 |
| Regular entries inspected by magic | 6,156 |
| Skipped entries, unclassified regular entries, or analysis errors | 0 |
| Matching shared raw fields against `data/results/elf.jsonl` | 8,636/8,636 |
| Matching checksec-py field comparisons | 2,120/2,120 |
| Matching LLVM field comparisons | 1,872/1,872 |

The 317 native members comprised 305 ELF, six PE and six Mach-O files. Identity comparisons used each native member’s normalized path, whole-member SHA-256 and format. Raw-field comparisons used 28 census ELF fields, 10 PE fields and six fields per Mach-O slice. Checksec-py 0.7.5 compared RELRO, canary, NX, PIE, RPATH and RUNPATH on 305 ELF files and FORTIFY categories on 290 ELF files with a glibc hint. The comparison normalized the spelling of no RELRO and mapped checksec’s DSO/relocatable PIE states to null. It used Ubuntu’s libc file directly and disabled the `lddwrap` discovery path. LLVM 18.1.3 compared six ELF observations, five PE observations and two Mach-O observations per slice. The LLVM Mach-O check covered PIE and the code-signature command. The LLVM PE check covered dynamic base, high-entropy VA, NX compatibility, CFG instrumentation and the security cookie.

Among the 305 ELF members, 288 of 304 dynamic images lacked the full RELRO marker, 282 of 304 ELF files with canary-symbol evidence available lacked a canary marker, and 268 of 273 applicable ELF files lacked checked FORTIFY imports under the glibc import heuristic. All 305 had a non-executable GNU stack header. Across all formats, the report recorded 720 present, 1,724 absent, 357 inapplicable and 626 unknown observations. The sample is a set of verification inputs.

## Sample selection and replay

The wheels were the 29 highest-ranked PyPI rows with a manifest SHA-256 and a matching binary result, plus the manifest’s msgpack row. The npm rows were the highest-ranked matching manifest entry for each of these artifact packages.

- `@esbuild/linux-x64`, `lightningcss-linux-x64-gnu`, `@img/sharp-libvips-linux-x64`, `@img/sharp-linux-x64`, `@parcel/watcher-linux-x64-glibc`
- `better-sqlite3`, `bcrypt`, `@parcel/watcher-linux-x64-musl`, `bufferutil`, `@swc/core-linux-x64-gnu`

The pinned parsers were installed from SHA-256-verified wheels. Scans ran from `pipeline/` under bubblewrap with a network namespace, read-only input and parser mounts, an isolated environment and a 2 GiB address-space limit. Comparison tools read temporary byte copies of native members, with paths assigned by the driver. No archive member was executed, installed or imported.

Commands used in the replay, with paths abbreviated below:

```sh
uv pip install --offline --no-index --find-links "$wheelhouse" --require-hashes \
  -r ../scanner-cli/build-requirements.lock -r ../scanner-cli/requirements.lock
uv build --wheel --offline --no-build-isolation --out-dir "$wheelhouse" ../scanner-cli
python3 -I -B -m census_scan scan "$archive" --json "$report" --origin-kind "$kind" --origin "$url"
python3 -I -B -m census_scan diff "$old_report" "$new_report"
python3 -I -B "$venv/bin/census-scan" --help
llvm-readobj --elf-output-style=GNU --program-headers --dynamic-table --notes --symbols "$member"
llvm-readobj --file-headers --coff-load-config "$member"
llvm-objdump --macho --private-headers "$slice"
shellcheck -s bash ../scanner-cli/examples/scan-container.sh
bash -n ../scanner-cli/examples/scan-container.sh
```

The checksec comparison invoked `checksec.elf.ELFSecurity`, and all 40 sample reports plus the CPython 3.14 msgpack and macOS universal wheel controls passed `jsonschema.Draft202012Validator`. The universal control was `charset_normalizer-3.5.3-cp310-cp310-macosx_10_9_universal2.whl`, SHA-256 `885f202d6e4e2298bea9802ffc6d8c7dc45394199a8dd9e1492f05fe32dce311`. It yielded two Mach-O members, each with an x86-64 slice and an ARM64 slice.

## Published controls and comparison

The two sample reports describe the published artifacts.

| Report | Archive SHA-256 | Static evidence |
| --- | --- | --- |
| [msgpack 1.2.4 CPython 3.14 x86-64](samples/msgpack-published-cp314.json) | `5d65b791ce4283e02b6267742ad540899155e1b32887b9cbdda47f38f5a076b5` | One extension, partial RELRO, no canary or SHSTK marker |
| [Parcel watcher 2.6.0 glibc x64](samples/parcel-watcher-published-2.6.0.json) | `71577edb66f1f63e7b8b9c47cb69347bb9724b2a2ce9c9a1bd47ea985a9777c9` | One addon, partial RELRO and a canary marker |

- Parcel watcher glibc 2.5.1 → 2.6.0 yielded one stack-canary-marker improvement on `package/watcher.node`. Reversing the inputs yielded one new gap. Full RELRO remained absent in both published glibc versions.
- bufferutil 4.0.9 → 4.2.0 yielded three added native paths and one removed native path. The Darwin universal member was replaced by separate x64 and ARM64 members, and a Linux ARM64 member was added.
- Parcel watcher 2.6.0 glibc → musl exercised an applicability transition. FORTIFY changed from absent to inapplicable and appeared under coverage. The comparison also reported full RELRO and immediate binding as present in the musl report. This comparison spans different libc targets.

The Action and workflow examples passed shell and configuration syntax checks. Container execution and a hosted GitHub run remain unverified.
