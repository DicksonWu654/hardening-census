# Independent verification of the hardening rebuilds

## Findings

- **+0.80362%** geometric-mean steady-state instructions across the 20 archived benchmark pairs, recomputed from the six per-trial Callgrind counts for each package. The Python cohort was **+0.89286%** and Node was **+0.44748%**. The corresponding wall-time changes were **−2.13628%**, **+0.66001%**, and **−12.56591%**. Excluding bufferutil gives **+0.41757%** wall time across 19 packages. Fifteen paired wall-time IQRs include zero. A full independent Callgrind rerun gave **+0.81660%** overall, **+0.92002%** for Python and **+0.40397%** for Node.
- **28,766 Python passes and 5,796 Node passes per build mode** in the original per-case records, with zero failures. The Python records contain 296 skips or expected failures per mode. The independent reruns are below.
- All **60 ELF cells** matched. In the hardened artifacts, **26/26** ELFs have full RELRO and a non-executable GNU stack, **24/26** import a stack canary, **9/26** import checked libc calls, and **21/26** carry both CET notes. The 21 are all Python ELFs. The five Node ELFs include one test helper. Across the 25 production objects, the corresponding counts are 25/25 for full RELRO and NX, 24/25 for canaries, 9/25 for checked imports, and 21/25 for CET notes.
- The qualifications concern provenance and interpretation. Fourteen Python pairs have extra compile-default tokens on the hardened **link** command. Frozenlist and propcache lack complete compiler arguments in the build logs. The wrapt launch log combines two runs. The saved trial data still reproduce every displayed benchmark cell. All three patches applied to fresh upstream main clones.

## Artifact inventory and ELF evidence

The 40 builds are 16 Python wheels and four Node package builds per mode. There are **42 stored rebuild files** because each better-sqlite3 build contains two addons. I scanned 26 ELFs per rebuild mode and 25 in the published selections. The published selections were 16 wheels for CPython 3.13 Linux x86-64 and four Linux x86-64 glibc npm prebuilds. I inspected every ELF member of those wheels and selected the glibc addon from each npm tarball. All 20 published SHA-256 values matched the manifest, and the four npm tarball SHA-512 values matched their registry integrity values. The 32 rebuilt wheel hashes matched the last SHA-256 in their respective build logs. Wheel metadata and the npm registry and runtime archive package metadata matched all 20 table versions. Published artifacts were read as archive data.

The archive scanner opened wheel members with `zipfile.ZipFile.open()` and checked the ELF magic and x86-64 ELF header. It opened the four selected npm members with `tarfile.TarFile.extractfile()`. For each object it ran the following GNU Binutils 2.42 commands independently. `nm` and `objdump` agreed on every canary and checked libc import.

```sh
readelf -lW "$elf"
readelf -dW "$elf"
readelf -nW "$elf"
nm -D --undefined-only "$elf"
objdump -T "$elf"
```

C is an undefined `__stack_chk_fail`. F is an undefined `*_chk` libc symbol. R is `GNU_RELRO`, N is `BIND_NOW` or `NOW` from the dynamic tags, X is a `GNU_STACK` segment without execute permission, and I/S are IBT/SHSTK in the GNU x86 feature property. These checks measure the linked objects. CET runtime enforcement and the fraction of functions protected are outside these measurements.

```text
Mode       Cohort  ELFs  C   F   R   N   I   S   X
published  Python    21  0   0  21   0   0   0  21
published  Node       4  2   1   4   0   2   2   4
baseline   Python    21  0   0  21   0   0   0  21
baseline   Node       5  0   0   5   0   0   0   5
hardened   Python    21 20   6  21  21  21  21  21
hardened   Node       5  4   3   5   5   0   0   5
```

Per-package filenames are below. Each basename is under `fix/artifacts/{published,baseline,hardened}/PACKAGE/` in the column indicated. Where one rebuild filename is shown, it occurs separately in both modes.

| Package | Published | Rebuild files per mode |
| --- | --- | --- |
| markupsafe | `markupsafe-3.0.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `markupsafe-3.0.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| msgpack | `msgpack-1.2.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `msgpack-1.2.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| ujson | `ujson-6.1.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | `ujson-6.1.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl` |
| simplejson | `simplejson-4.3.0-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | `simplejson-4.3.0-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` |
| regex | `regex-2026.12.10-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `regex-2026.12.10-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| multidict | `multidict-7.2.1-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `multidict-7.2.1-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| frozenlist | `frozenlist-1.8.0-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | `frozenlist-1.8.0-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` |
| propcache | `propcache-0.5.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `propcache-0.5.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| wrapt | `wrapt-2.5.2-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | `wrapt-2.5.2-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` |
| zstandard | `zstandard-0.26.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | `zstandard-0.26.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| lz4 | `lz4-4.4.5-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `lz4-4.4.5-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| brotli | `brotli-1.2.1-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | `brotli-1.2.1-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| xxhash | `xxhash-4.1.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `xxhash-4.1.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| mmh3 | `mmh3-5.3.2-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` | `mmh3-5.3.2-cp313-cp313-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl` |
| bitarray | `bitarray-3.12.5-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `bitarray-3.12.5-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| hiredis | `hiredis-3.5.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` | `hiredis-3.5.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl` |
| bcrypt | `bcrypt-6.0.0.tgz` | `bcrypt_lib.node` |
| bufferutil | `bufferutil-4.2.0.tgz` | `bufferutil.node` |
| classic-level | `classic-level-3.0.0.tgz` | `classic_level.node` |
| better-sqlite3 | `better-sqlite3-13.2.0.tgz` | `better_sqlite3.node` and `test_extension.node` |

Per-ELF output follows. Lines are ordered published, baseline, hardened. Checked libc imports are in parentheses.

```text
markupsafe
  published markupsafe/_speedups.cpython-313-x86_64-linux-gnu.so:RX
  baseline markupsafe/_speedups.cpython-313-x86_64-linux-gnu.so:RX
  hardened markupsafe/_speedups.cpython-313-x86_64-linux-gnu.so:RNISX
msgpack
  published msgpack/_cmsgpack.cpython-313-x86_64-linux-gnu.so:RX
  baseline msgpack/_cmsgpack.cpython-313-x86_64-linux-gnu.so:RX
  hardened msgpack/_cmsgpack.cpython-313-x86_64-linux-gnu.so:CRNISX
ujson
  published ujson.cpython-313-x86_64-linux-gnu.so:RX
  baseline ujson.cpython-313-x86_64-linux-gnu.so:RX
  hardened ujson.cpython-313-x86_64-linux-gnu.so:CRNISX
simplejson
  published simplejson/_speedups.cpython-313-x86_64-linux-gnu.so:RX
  baseline simplejson/_speedups.cpython-313-x86_64-linux-gnu.so:RX
  hardened simplejson/_speedups.cpython-313-x86_64-linux-gnu.so:CRNISX
regex
  published regex/_regex.cpython-313-x86_64-linux-gnu.so:RX
  baseline regex/_regex.cpython-313-x86_64-linux-gnu.so:RX
  hardened regex/_regex.cpython-313-x86_64-linux-gnu.so:CRNISX
multidict
  published multidict/_multidict.cpython-313-x86_64-linux-gnu.so:RX; multidict/_testcapi.cpython-313-x86_64-linux-gnu.so:RX
  baseline multidict/_multidict.cpython-313-x86_64-linux-gnu.so:RX; multidict/_testcapi.cpython-313-x86_64-linux-gnu.so:RX
  hardened multidict/_multidict.cpython-313-x86_64-linux-gnu.so:CRNISX; multidict/_testcapi.cpython-313-x86_64-linux-gnu.so:CRNISX
frozenlist
  published frozenlist/_frozenlist.cpython-313-x86_64-linux-gnu.so:RX
  baseline frozenlist/_frozenlist.cpython-313-x86_64-linux-gnu.so:RX
  hardened frozenlist/_frozenlist.cpython-313-x86_64-linux-gnu.so:CRNISX
propcache
  published propcache/_helpers_c.cpython-313-x86_64-linux-gnu.so:RX
  baseline propcache/_helpers_c.cpython-313-x86_64-linux-gnu.so:RX
  hardened propcache/_helpers_c.cpython-313-x86_64-linux-gnu.so:CRNISX
wrapt
  published wrapt/_wrappers.cpython-313-x86_64-linux-gnu.so:RX
  baseline wrapt/_wrappers.cpython-313-x86_64-linux-gnu.so:RX
  hardened wrapt/_wrappers.cpython-313-x86_64-linux-gnu.so:CFRNISX(__snprintf_chk)
zstandard
  published zstandard/_cffi.cpython-313-x86_64-linux-gnu.so:RX; zstandard/backend_c.cpython-313-x86_64-linux-gnu.so:RX
  baseline zstandard/_cffi.cpython-313-x86_64-linux-gnu.so:RX; zstandard/backend_c.cpython-313-x86_64-linux-gnu.so:RX
  hardened zstandard/_cffi.cpython-313-x86_64-linux-gnu.so:CFRNISX(__fprintf_chk); zstandard/backend_c.cpython-313-x86_64-linux-gnu.so:CFRNISX(__fprintf_chk)
lz4
  published lz4/_version.cpython-313-x86_64-linux-gnu.so:RX; lz4/block/_block.cpython-313-x86_64-linux-gnu.so:RX; lz4/frame/_frame.cpython-313-x86_64-linux-gnu.so:RX
  baseline lz4/_version.cpython-313-x86_64-linux-gnu.so:RX; lz4/block/_block.cpython-313-x86_64-linux-gnu.so:RX; lz4/frame/_frame.cpython-313-x86_64-linux-gnu.so:RX
  hardened lz4/_version.cpython-313-x86_64-linux-gnu.so:CRNISX; lz4/block/_block.cpython-313-x86_64-linux-gnu.so:CRNISX; lz4/frame/_frame.cpython-313-x86_64-linux-gnu.so:CRNISX
brotli
  published _brotli.cpython-313-x86_64-linux-gnu.so:RX
  baseline _brotli.cpython-313-x86_64-linux-gnu.so:RX
  hardened _brotli.cpython-313-x86_64-linux-gnu.so:CFRNISX(__memcpy_chk,__memset_chk,__snprintf_chk)
xxhash
  published xxhash/_xxhash.cpython-313-x86_64-linux-gnu.so:RX
  baseline xxhash/_xxhash.cpython-313-x86_64-linux-gnu.so:RX
  hardened xxhash/_xxhash.cpython-313-x86_64-linux-gnu.so:CRNISX
mmh3
  published mmh3.cpython-313-x86_64-linux-gnu.so:RX
  baseline mmh3.cpython-313-x86_64-linux-gnu.so:RX
  hardened mmh3.cpython-313-x86_64-linux-gnu.so:CRNISX
bitarray
  published bitarray/_bitarray.cpython-313-x86_64-linux-gnu.so:RX; bitarray/_util.cpython-313-x86_64-linux-gnu.so:RX
  baseline bitarray/_bitarray.cpython-313-x86_64-linux-gnu.so:RX; bitarray/_util.cpython-313-x86_64-linux-gnu.so:RX
  hardened bitarray/_bitarray.cpython-313-x86_64-linux-gnu.so:CFRNISX(__memcpy_chk); bitarray/_util.cpython-313-x86_64-linux-gnu.so:CRNISX
hiredis
  published hiredis/hiredis.cpython-313-x86_64-linux-gnu.so:RX
  baseline hiredis/hiredis.cpython-313-x86_64-linux-gnu.so:RX
  hardened hiredis/hiredis.cpython-313-x86_64-linux-gnu.so:CFRNISX(__snprintf_chk,__sprintf_chk,__vsnprintf_chk)
bcrypt
  published package/prebuilds/linux-x64/bcrypt.glibc.node:RX
  baseline bcrypt_lib.node:RX
  hardened bcrypt_lib.node:CFRNX(__snprintf_chk)
bufferutil
  published package/prebuilds/linux-x64/bufferutil.node:CRISX
  baseline bufferutil.node:RX
  hardened bufferutil.node:CRNX
classic-level
  published package/prebuilds/linux-x64/classic-level.node:RX
  baseline classic_level.node:RX
  hardened classic_level.node:CFRNX(__fprintf_chk,__snprintf_chk,__vsnprintf_chk)
better-sqlite3
  published package/prebuilds/linux-x64.node:CFRISX(__memcpy_chk,__memmove_chk,__memset_chk)
  baseline better_sqlite3.node:RX; test_extension.node:RX
  hardened better_sqlite3.node:CFRNX(__memcpy_chk,__memmove_chk,__memset_chk); test_extension.node:RNX
```

## Benchmark recomputation and build comparability

The archived `results/bench/PACKAGE.json` files are the lowest-level records available. They contain the individual instruction counts and wall samples. The original runner invoked `valgrind --tool=callgrind --callgrind-out-file=/dev/null`, captured stderr, parsed `I refs`, and discarded the remaining raw output. No historical Callgrind data files or individual stderr records were available. The independent recomputation used those per-trial extracts directly, without the producer's table, summary, ELF JSON, or verification script.

For each package I divided the median of the three hardened counts by the median of the three baseline counts. The headline is `expm1(mean(log(hardened_median / baseline_median))) * 100`. For wall time I used the median and inclusive quartiles of the 15 individual hardened/baseline elapsed-time ratios. Per-mode times use the median and inclusive quartiles of the 15 samples. The width of a paired IQR describes those runs. It is not a confidence interval.

The raw counts are in acquisition order within each mode. Diagnostic samples are excluded from the headlines.

| Package | CPU / wall iterations / Callgrind iterations | Baseline I refs | Hardened I refs | Change |
| --- | --- | --- | --- | --- |
| markupsafe | 30/1891/356 | 329261354, 329273365, 329255238 | 332543180, 332561278, 332561291 | +1.00% |
| msgpack | 30/346/65 | 314040857, 311607854, 311643634 | 318672880, 317800100, 316533757 | +1.98% |
| ujson | 30/2478/466 | 311262528, 311262473, 311222408 | 324723797, 324738167, 324761958 | +4.33% |
| simplejson | 30/82/15 | 288190524, 287771686, 287757752 | 290279419, 289401031, 289421440 | +0.57% |
| regex | 24/29/5 | 228748123, 228749406, 228755628 | 240018643, 240019350, 240018566 | +4.93% |
| multidict | 30/37868/7128 | 441015783, 443354925, 442542680 | 442428238, 443141211, 443346502 | +0.14% |
| frozenlist | 24/1349/254 | 308990362, 309007364, 308994703 | 308344322, 308346344, 308991216 | -0.21% |
| propcache | 30/42884/8072 | 364079149, 363764337, 363820622 | 363392762, 363328348, 363489701 | -0.12% |
| wrapt | 26/95/18 | 321821266, 322969244, 322926530 | 324473908, 324475733, 324518207 | +0.48% |
| zstandard | 26/1270/239 | 185588968, 185585537, 185593771 | 185719240, 185714330, 185731511 | +0.07% |
| lz4 | 26/1240/233 | 176339446, 176355329, 176339756 | 176403279, 176413027, 176397210 | +0.04% |
| brotli | 26/169/32 | 406063257, 406064631, 406058452 | 406285144, 406288302, 406286776 | +0.06% |
| xxhash | 24/108131/20354 | 506159409, 506749534, 506403552 | 506851424, 509171634, 506159433 | +0.09% |
| mmh3 | 26/3160/595 | 289647625, 289635930, 289625364 | 289638200, 289633506, 289703485 | 0.00% |
| bitarray | 30/1199/226 | 444632274, 444620808, 444628474 | 444626956, 444626947, 444642345 | 0.00% |
| hiredis | 30/1172/221 | 273172798, 273164619, 273160538 | 276182736, 276224467, 276245357 | +1.12% |
| bcrypt | 28/189/36 | 170593634, 170593634, 170593608 | 170602176, 170602228, 170602176 | +0.01% |
| bufferutil | 28/63136/11884 | 344444309, 344438609, 344428741 | 344571332, 344590219, 344570376 | +0.04% |
| classic-level | 28/239/45 | 160445921, 159439170, 159599541 | 160357639, 160396870, 160336713 | +0.48% |
| better-sqlite3 | 28/65010/12237 | 130890034, 130889145, 130730640 | 132554262, 132580001, 132560051 | +1.28% |

The benchmark wrappers use one process to schedule both modes in a single container, the same CPU and iteration count per pair, the same workload script and input generation, and separate paths for the two artifacts. Node uses the same runtime bundle for both modes and `node --jitless`. Python uses the same executable and dependency directory. All 360 stored pairs have matching result checksums, mode-correct native paths, and alternating order. The checksum covers the reported final result, which is just the first byte for the bufferutil workload. It does not prove byte-for-byte equality of every intermediate result. The trial records omit the interpreter build ID, benchmark-image digest, source hashes and full subprocess argv. Historical pair identity follows from the runner and launch evidence, with the wrapt exception below. The Python runner uses isolated mode and does not fix hash randomization across subprocesses, and the workloads can still have allocator or scheduling variation.

```sh
rg -n 'taskset|valgrind|--jitless|Callgrind|checksum' fix/scripts/bench.py
rg -n 'hardening-census-(python-bench|node-bench24)' fix/scripts/run.sh
rg 'exporting manifest list' fix/logs/{python-bench-image,node-bench24-image}.log
jq -r '[.cpu,.iterations,.callgrind_iterations,.wall[0].base.native]|@tsv' fix/results/bench/wrapt.json
rg -n 'mXjokeoJZi|yOeJOmWpqh' logs/fixproto.log
rg --text '^wrapt (base|hard)' fix/logs/bench/wrapt.log | tail -8
```

```text
python-bench manifest list: bc4214816e752582451150f93c011d07fc8b0d02176c117249f3b7394d4dd5e9
node-bench24 manifest list: 8af60bdbc820c2a22dcf048d800088de218ca1d655e1ca56c846ccdd02dd3036
wrapt JSON: 26    95    18    /tmp/tmp.mXjokeoJZi/base/wrapt/_wrappers.cpython-313-x86_64-linux-gnu.so
wrapt concurrently running: bench.py wrapt 26 /tmp/tmp.mXjokeoJZi … python
wrapt concurrently running: bench.py wrapt 30 /tmp/tmp.yOeJOmWpqh … python
wrapt base 86 wall
wrapt hard 86 wall
wrapt base 16 Callgrind
wrapt hard 16 Callgrind
wrapt hard 16 Callgrind
wrapt base 16 Callgrind
wrapt base 18 Callgrind
wrapt hard 18 Callgrind
```

The producer transcript shows the initial Node benchmark used the `hardening-census-node-bench24` tag. The current recorded image digest was built after the saved bcrypt and bufferutil trials, so it cannot identify their historical image by digest. Each archived pair still ran in one container. The fresh Node trials used the recorded digest above and printed Node 24.20.0.

Nineteen package launch logs match every stored mode, order and iteration count, including the three initial calibration runs. For wrapt the two concurrent workers wrote to the same log. The saved JSON native paths map to the CPU 26 process in the producer's process snapshot. Its arithmetic is reproducible, but its historical stdout log is unreliable for verifying every launch. If wrapt is omitted, the original 19-package instruction geometric mean is **+0.82070%**. The fresh wrapt run below measured +0.37% instructions and −3.27% wall time, with a paired wall IQR of [−11.13%, +1.53%].


### Fresh benchmark from native Callgrind files

I ran all 20 workloads again against the selected rebuilds in the preserved benchmark images, using the CPU and Callgrind iteration counts above. Each container ran both modes with three alternating-order pairs and one copy of the driver. I used `python -IB` for the Python workload and `node --jitless` for Node. Both modes used the same candidate extraction procedure, benchmark input generation and runtime. During these runs, Callgrind wrote a distinct native output file for each subprocess.

```sh
gcc -O2 -shared -fPIC /fix/scripts/instruction-region.c -o "$work/region.so"
taskset -c "$cpu" valgrind --tool=callgrind --instr-atstart=no \
  --callgrind-out-file="$output" --error-exitcode=98 python -IB \
  /fix/scripts/python-workload.py "$package" "$target" /fix/tooling/python-testdeps "$iterations"
gcc -O2 -shared -fPIC -I/usr/local/include/node /fix/scripts/instruction-region.c \
  /fix/scripts/instruction-region-node.c -o "$work/region.node"
taskset -c "$cpu" valgrind --tool=callgrind --instr-atstart=no \
  --callgrind-out-file="$output" --error-exitcode=98 node --jitless \
  /fix/scripts/node-workload.cjs "$package" "$target" "$iterations"
rg '^(events:|totals:)' "$output"
```

The runner passed the matching region library as `CENSUS_PROFILE_REGION` and used `UV_THREADPOOL_SIZE=1`. Every native trace has `events: Ir`, and all 120 native `totals:` lines exactly match the same invocation's stderr `I refs`. Python used 3.13.18 and Valgrind 3.24.0. Node used 24.20.0 and Valgrind 3.19.0. The counts below are pasted from that comparison and preserve the counters after scratch cleanup.

| Package | Baseline native Callgrind totals | Hardened native Callgrind totals | Fresh change |
| --- | --- | --- | ---: |
| markupsafe | 329295189, 329295080, 329301196 | 332595406, 332571035, 332601350 | +1.00% |
| msgpack | 311696565, 313996929, 312333545 | 318385827, 318821557, 317689234 | +1.94% |
| ujson | 311389010, 311413008, 311411245 | 324930690, 324898803, 324877033 | +4.33% |
| simplejson | 287075159, 287038854, 287472575 | 289133020, 290021279, 289146766 | +0.72% |
| regex | 228870539, 228870734, 228871283 | 240143357, 240142152, 240142709 | +4.93% |
| multidict | 443508469, 441391381, 446067295 | 442396674, 443365850, 443173545 | -0.08% |
| frozenlist | 306718208, 306715233, 306717600 | 306732508, 306730427, 306735398 | 0.00% |
| propcache | 363409142, 363820719, 363368556 | 363368898, 364095279, 363368923 | -0.01% |
| wrapt | 321493099, 321861526, 321863384 | 323042244, 323041957, 323042771 | +0.37% |
| zstandard | 185600901, 185588797, 185588757 | 185715601, 185724003, 185722073 | +0.07% |
| lz4 | 176340626, 176336662, 176324492 | 176391121, 176395051, 176391266 | +0.03% |
| brotli | 406065758, 406067747, 406067360 | 406293855, 406293832, 406293999 | +0.06% |
| xxhash | 507441532, 506057585, 506057702 | 509273390, 506505365, 508133734 | +0.41% |
| mmh3 | 289673699, 289633132, 289673958 | 289671255, 289633950, 289661179 | 0.00% |
| bitarray | 444624686, 444651729, 444617049 | 444626945, 444623064, 444619389 | 0.00% |
| hiredis | 272780696, 272774768, 272773842 | 275834579, 275853446, 275856807 | +1.13% |
| bcrypt | 170596524, 170596524, 170596524 | 170605092, 170605092, 170605092 | +0.01% |
| bufferutil | 345512837, 345498480, 345515219 | 345654305, 345654823, 345660793 | +0.04% |
| classic-level | 159571260, 159586829, 159506869 | 160500206, 160407709, 160440156 | +0.54% |
| better-sqlite3 | 130734349, 131211819, 131371914 | 132558873, 132716925, 132561633 | +1.03% |

```text
All 20 archive +0.803624% fresh +0.816596%
Python 16 archive +0.892858% fresh +0.920018%
Node 4 archive +0.447476% fresh +0.403970%
Maximum per-package difference (0.3217945047066628, 'xxhash')
```

The fresh run agreed in scale with the archived headline. The largest per-package movement was xxhash, from +0.09% to +0.41%. Small deltas in either direction should be read as measured values for those runs. All fresh baseline/hardened workload checksums matched. Nineteen packages also matched their archived checksums directly. For bcrypt, the runner was changed after the archived run to hash `JSON.stringify(result)` instead of `String(result)`. I reran the fixed passphrase and salt on both addons with Node 24.20.0 and got the archived and current hashes from those two encodings, respectively.

```text
bcrypt baseline and hardened, String digest:
9cc5119778106c9114136eb8df07a3369f2bda38c8e563b6afba3d6dee2d3065
bcrypt baseline and hardened, JSON.stringify digest:
45918b3ee1621f85b1d171e5b89d914c122072003f17029fe5e137addfbe4ab4
bufferutil fresh wall paired median −43.80% [−46.67%, −40.82%]
bufferutil fresh baseline median 267.89 [264.35, 278.68] ms
bufferutil fresh hardened median 154.00 [144.99, 157.67] ms
wrapt fresh wall paired median −3.27% [−11.13%, +1.53%]
wrapt fresh baseline median 162.46 [149.48, 164.67] ms
wrapt fresh hardened median 148.72 [140.48, 159.63] ms
```

### Compiler and linker arguments

I tokenized the actual invocation lines with `shlex.split`, normalized the temporary-directory identifiers, removed exactly `-fstack-protector-strong`, `-D_FORTIFY_SOURCE=2`, `-fcf-protection=full` and `-Wl,-z,relro,-z,now` from the hardened commands, and compared the command multisets. All Python build logs show cibuildwheel 4.4.0, CPython 3.13.18 paths and the same pinned manylinux 2.28 image `sha256:0f9ea13290d1f6b5c77cffbade29e127b0b1905a240afa4d79a18f5276c1a08d`. Recorded isolated build dependency versions match within each Python pair. The Node logs show node-gyp 13.2.0 and Node 24.20.0 x64 in both modes, and the Node build wrapper stages a common source tree for each pair. Some modes were completed by a later retry, so exact per-mode container image IDs cannot be reconstructed from the build logs. The bcrypt lock hashes agree. Per-mode lock files are absent for the other three selected addons, so their historical dependency identity is supported by the shared-tree runner and compile commands.

```sh
rg '^[[:space:]]*(gcc|g\+\+|cc|c\+\+|clang|clang\+\+|ar|gcc-ar) ' fix/logs/{baseline,hardened}/msgpack/build.log
rg '^[[:space:]]*(gcc|g\+\+|cc|ar) ' fix/logs/{baseline,hardened}/better-sqlite3/build.log
readelf --debug-dump=info "$elf" | rg DW_AT_producer
```

| Package | Driver commands per mode | Non-hardening differences found |
| --- | ---: | --- |
| markupsafe | 2 | Extra compile defaults on hardened shared link |
| msgpack | 2 | Same link-only addition |
| ujson | 13 | Defaults already in baseline C++ link and repeated on hardened link. Both use `-Wl,--strip-all` |
| simplejson | 2 | Extra compile defaults on hardened shared link |
| regex | 3 | Same link-only addition |
| multidict | 4 | Same on both links |
| frozenlist | 0 | Command lines absent. GCC 14.2.1 DWARF agrees on C++17, `-g -O3 -march=x86-64 -mtune=generic -fno-strict-overflow -fPIC` |
| propcache | 0 | Command lines absent. GCC 14.2.1 DWARF gives the same options as frozenlist, with C17 |
| wrapt | 2 | Extra compile defaults on hardened shared link |
| zstandard | 5 | Same on both links |
| lz4 | 13 | Same on all three links |
| brotli | 37 | Extra compile defaults on hardened shared link |
| xxhash | 4 | Same link-only addition. Both use the x86 dispatch definition |
| mmh3 | 3 | Extra compile defaults on hardened shared link |
| bitarray | 4 | Same on both links |
| hiredis | 11 | Extra compile defaults on hardened shared link. Both use `-Wl,-Bsymbolic` |
| bcrypt | 4 | None after removing preset flags. Release `-O3 -m64` in both |
| bufferutil | 2 | None after removing preset flags. Release `-O3 -m64` in both |
| classic-level | 45 | None after removing preset flags. Release `-O3 -m64` in both, including the dependency targets |
| better-sqlite3 | 6 | None after removing preset flags. Release `-O3 -m64` and production `-flto` in both |

The 14 visible Python pairs use the same non-hardening compilation options, including `-O3 -g -DNDEBUG`. Their hardened linker driver inherits `-fno-strict-overflow -Wsign-compare -DNDEBUG -g -O3 -Wall` from the injected compile environment. These are compile-driver options applied to already compiled objects. The observed Python links have no LTO invocation. The logs therefore show a literal argv difference without a demonstrated optimization, architecture, or debug-mode change. In the two silent builds, DWARF reports the additional stack and CET flags in hardened mode, while the logs show the FORTIFY and linker environment. Full argv parity remains unverified for those two.

```text
msgpack baseline link, shortened:
gcc -pthread -shared …/_cmsgpack.o -o …/_cmsgpack.cpython-313-x86_64-linux-gnu.so
msgpack hardened link, shortened:
gcc -pthread -shared -Wl,-z,relro,-z,now -fno-strict-overflow -Wsign-compare -DNDEBUG -g -O3 -Wall -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fcf-protection=full …/_cmsgpack.o -o …/_cmsgpack.cpython-313-x86_64-linux-gnu.so
frozenlist baseline: GNU C++17 14.2.1 … -mtune=generic -march=x86-64 -g -O3 -fno-strict-overflow -fPIC
frozenlist hardened: GNU C++17 14.2.1 … -mtune=generic -march=x86-64 -g -O3 -fno-strict-overflow -fstack-protector-strong -fcf-protection=full -fPIC
propcache baseline: GNU C17 14.2.1 … -mtune=generic -march=x86-64 -g -O3 -fno-strict-overflow -fPIC
propcache hardened: GNU C17 14.2.1 … -mtune=generic -march=x86-64 -g -O3 -fno-strict-overflow -fstack-protector-strong -fcf-protection=full -fPIC
```

I reran all 48 hardened-wheel repairs in the pinned manylinux 2.28 container, with networking disabled and separate scratch output for each call. Every exit status matched the corresponding archived log. The maximum glibc values come from independent `objdump -T` inspection. Both ujson build logs record `CXXABI_1.3.9` and a minimum manylinux 2.24 policy despite its maximum `GLIBC_2.14` import.

```sh
auditwheel repair --plat "$policy" -w "$scratch" /fix/artifacts/hardened/"$package"/*.whl
```

```text
48/48 auditwheel repair exit codes agree
manylinux2014_x86_64  15 exit=0, 1 exit=2
manylinux_2_28_x86_64 16 exit=0
manylinux_2_34_x86_64 16 exit=0
ujson manylinux2014_x86_64 exit=2
auditwheel: error: cannot repair "/fix/artifacts/hardened/ujson/ujson-6.1.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl" to "manylinux2014_x86_64" ABI because of the presence of too-recent versioned symbols.
```

## Anomalies

### bufferutil wall time

The archived paired median is **−40.01%** with IQR **[−42.03%, −38.63%]** and **+0.04%** instruction overhead. Independently recomputed historical controls give **+0.10%** [−5.53%, +4.69%] for baseline/baseline and **+59.72%** [+48.80%, +69.44%] for hardened/baseline. The control runs have different calibrated iteration counts, so their timing ratios should not be treated as algebraic inverses. The direction follows the binary in the archived swap. The microbenchmark masks and unmasks a fixed 32 KiB buffer with four fixed mask bytes. The logged rebuilds both use `-O3`; the native instructions include the same vectorized XOR sequence at shifted addresses, with added canary prologue and epilogue in the hardened addon. The fresh run on the same pinned CPU and iteration counts measured −43.80% wall [−46.67%, −40.82%] with +0.04% instructions. The results support a timing difference for this build pair and workload. It does not isolate a hardware or compiler mechanism or establish a general throughput gain.

### Node CET, better-sqlite3, bitarray and MarkupSafe

- **Node CET cells are valid.** The four Node hardened command sets include strong stack protection, FORTIFY=2 and RELRO/NOW. They omit `-fcf-protection` and CET linker options. All five rebuilt hardened Node objects lack both notes. Selected published bufferutil and better-sqlite3 objects carry both note bits and report Ubuntu GCC 11.4 in `.comment`. The local rebuilds report Debian GCC 12.2. The exact published flags cannot be recovered from the notes. Relative to those two published binaries, the prototype adds immediate binding and has no linked CET notes.
- **better-sqlite3 C and F are both 1/2 for the build outputs.** The production `better_sqlite3.node` has both, for **1/1** production coverage. The second object, `test_extension.node`, is a small SQLite test helper. Its C source calls SQLite callbacks and has no local arrays or fortifiable copy, and its ELF imports neither marker despite receiving the compile flags. Both objects have full RELRO and NX. The published cell covers the one production prebuild.
- **bitarray C is 2/2 and F is 1/2.** `_bitarray` imports `__stack_chk_fail` and `__memcpy_chk`. `_util` imports the canary and ordinary `memcpy`, with no `*_chk` import. Both use the same hardened options and carry full RELRO, NX and both CET notes. The table's literal `C F 1/2` is valid under its token convention, where an unsuffixed C means all objects. Spell out both denominators to avoid reading it as C and F each in one of two.
- **MarkupSafe C is 0/1 and F is 0/1.** Its actual compile line includes the strong protector and FORTIFY=2. The escape routines use scalars and pointers to Python Unicode storage, and `PyUnicode_New` allocates the result. The hardened ELF imports ordinary `memcpy`. Disassembly shows no canary access. The source and emitted code explain why this compiler has no canary or checked-copy import to show. The object retains full RELRO, NX and both CET notes.

Representative raw output from those checks follows. The GNU property and dynamic-tag lines can be reproduced with the commands in the ELF section. The hot-loop and canary addresses are from `objdump -d --disassemble=Unmask fix/artifacts/{baseline,hardened}/bufferutil/bufferutil.node`.

```text
Published bufferutil and better-sqlite3:
  NT_GNU_PROPERTY_TYPE_0   Properties: x86 feature: IBT, SHSTK
  GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0
Hardened bufferutil:
  (FLAGS) BIND_NOW
  (FLAGS_1) Flags: NOW
  GCC: (Debian 12.2.0-14+deb12u1) 12.2.0
  U __stack_chk_fail@GLIBC_2.4
  baseline Unmask:   1330 movdqu (%rsi),%xmm0; 1338 pxor %xmm1,%xmm0
  hardened Unmask:   119a mov %fs:0x28,%rax; 1350 movdqu (%rsi),%xmm0; 1358 pxor %xmm1,%xmm0
Hardened better_sqlite3.node:
  (FLAGS) SYMBOLIC BIND_NOW
  U __memcpy_chk@GLIBC_2.3.4
  U __memmove_chk@GLIBC_2.3.4
  U __memset_chk@GLIBC_2.3.4
  U __stack_chk_fail@GLIBC_2.4
Hardened test_extension.node:
  (FLAGS) BIND_NOW
  GNU_STACK … RW
  nm -D --undefined-only: only weak _ITM_deregisterTMCloneTable, _ITM_registerTMCloneTable, __cxa_finalize, __gmon_start__
Hardened bitarray/_bitarray:
  U __memcpy_chk@GLIBC_2.3.4
  U __stack_chk_fail@GLIBC_2.4
Hardened bitarray/_util:
  U __stack_chk_fail@GLIBC_2.4
  U memcpy@GLIBC_2.14
Hardened MarkupSafe _speedups:
  NT_GNU_PROPERTY_TYPE_0   Properties: x86 feature: IBT, SHSTK
  (FLAGS) BIND_NOW
  U memcpy@GLIBC_2.14
```

## Independent suite reruns

I chose bufferutil as the npm addon because the anomalous benchmark makes direct confirmation of its native suite particularly relevant. Both Python tests used CPython 3.13.18 and pytest 9.2.0 from the preexisting test dependency directory. I extracted the candidate wheel into a private path, imported its extension before starting pytest, and printed its absolute path and SHA-256. Tests came from the corresponding release source. Regex's `test_main` calls `unittest.main` and is an alternate runner for tests already collected by pytest. Bufferutil used Node 24.20.0, Mocha from the preserved runtime bundle, and `test.js` from the matching source tag. I placed exactly one candidate addon in each private `build/Release` tree and used a loader hook to require that specific file.

The repeatable test harness commands are shown below, with `/audit` mounted from scratch and `/fix` mounted read-only. Each Docker invocation used `--network none --read-only --cap-drop ALL --security-opt no-new-privileges` and writable scratch tmpfs. No npm or pip install or build hook was needed for the reruns. Bufferutil also passed an independent Node 24.20.0 launch under bubblewrap with the network namespace isolated.

```sh
python -IB /audit/python-tests.py msgpack baseline
python -IB /audit/python-tests.py msgpack hardened
python -IB /audit/python-tests.py regex baseline
python -IB /audit/python-tests.py regex hardened
sh /audit/node-tests.sh
```

The Python scratch runner unpacked with `ZipFile.extractall` and `TarFile.extractall(filter="data")`, imported the extension after adding the private wheel directory to `sys.path`, then used these pytest arguments.

```text
msgpack: --import-mode=importlib -p no:cacheprovider RELEASE/test
regex:   --import-mode=importlib -p no:cacheprovider RELEASE/regex/tests/test_regex.py -k "not test_main"
```

The Node runner extracted the same runtime tarball once per mode, overlaid the release-tag test and used the following command from each staged root, with `CANDIDATE` set to the absolute path of its copied `bufferutil.node`.

```sh
node --version
node --require /audit/trace.cjs node_modules/mocha/bin/mocha.js --no-color
```

The loader trace printed the SHA-256 and required the path to equal `CANDIDATE`. Below are the command output excerpts. All six runs exited zero.

```text
msgpack baseline
3.13.18 (main, Dec  4 2026, 22:31:58) [GCC 14.2.0]
/scratch/baseline/msgpack/wheel/msgpack/_cmsgpack.cpython-313-x86_64-linux-gnu.so 5847bb8ee0eb8899625de5abfba7dc47242400ad3efd48dfef023f4f29def001
================== 160 passed, 1 skipped, 3 warnings in 1.08s ==================
exit=0
msgpack hardened
3.13.18 (main, Dec  4 2026, 22:31:58) [GCC 14.2.0]
/scratch/hardened/msgpack/wheel/msgpack/_cmsgpack.cpython-313-x86_64-linux-gnu.so c5982ec7305a4bd8a2a091d1500bd251293f0ef610bd738e33703f826c18e8fc
================== 160 passed, 1 skipped, 3 warnings in 0.85s ==================
exit=0
regex baseline
3.13.18 (main, Dec  4 2026, 22:31:58) [GCC 14.2.0]
/scratch/baseline/regex/wheel/regex/_regex.cpython-313-x86_64-linux-gnu.so 209f3aa3fd1d34ce636a517eac5bedb4fa59eb44f170e5d8c48fd6d20f6b0c12
====================== 105 passed, 1 deselected in 1.46s =======================
exit=0
regex hardened
3.13.18 (main, Dec  4 2026, 22:31:58) [GCC 14.2.0]
/scratch/hardened/regex/wheel/regex/_regex.cpython-313-x86_64-linux-gnu.so 4ae6a27be538269691928e16a3475c0af77601135aded55129e7d122784a531f
====================== 105 passed, 1 deselected in 1.13s =======================
exit=0
baseline
v24.20.0
Native addon: /scratch/baseline/build/Release/bufferutil.node 0b8490b39424c21e3bbd910e78bcf8268080203e2384aeb6a6046fdfc756d7f6
  8 passing (8ms)
hardened
v24.20.0
Native addon: /scratch/hardened/build/Release/bufferutil.node 9f851664cbf71b40be1c2b2a3922fe0b0280add0176993d5ca44c72669115eb2
  8 passing (8ms)
exit=0
```

The three suites independently yielded **273 passes, zero failures, one skip and one deselection per mode**. For the other 17 suites I counted the archived JUnit XML testcase nodes, Jest/Mocha result objects, or individual TAP result lines and checked the recorded exits. Classic-level had `1..5344` and 5,344 `ok` cases per mode. These per-case records support the cohort totals, including the **34,562 combined passes per mode**. A search of the 40 archived suite logs found no stack-smashing or FORTIFY-abort diagnostics.

## Upstream patches and drafts

I made new depth-one clones of the public `main` branches and checked each clean clone before applying its patch. The current remote main commits matched the three pins in `fix/results/upstream.txt`.

```sh
root=$PWD
for repo in pypa/cibuildwheel pypa/manylinux nodejs/node-gyp; do
    name=${repo##*/}
    checkout="$root/verify/scratch/main-$name"
    git clone --depth 1 --single-branch --branch main "https://github.com/$repo.git" "$checkout"
    git -C "$checkout" rev-parse HEAD
    git -C "$checkout" status --porcelain
    git -C "$checkout" apply --check -v "$root/fix/patches/$name.patch"
    git -C "$checkout" apply --stat "$root/fix/patches/$name.patch"
    git -C "$checkout" apply "$root/fix/patches/$name.patch"
    git -C "$checkout" diff --check
done
```

```text
Cloning into 'verify/scratch/main-cibuildwheel'...
c00fd09edf27d24e38c7ca523f71e198115bee93
Checking patch bin/generate_schema.py...
Checking patch cibuildwheel/options.py...
Checking patch cibuildwheel/platforms/linux.py...
Checking patch cibuildwheel/resources/cibuildwheel.schema.json...
Checking patch cibuildwheel/resources/defaults.toml...
Checking patch docs/options.md...
exit=0
Cloning into 'verify/scratch/main-manylinux'...
0c5223f109bd1da8ac68cbf7cddadba935f64df8
Checking patch docker/Dockerfile...
Checking patch docker/build_scripts/build_utils.sh...
Checking patch docker/build_scripts/hardening-flags.sh...
Checking patch docker/manylinux-entrypoint...
Checking patch docker/manylinux-hardening...
exit=0
Cloning into 'verify/scratch/main-node-gyp'...
a92cc1c755e6fcc304efaf69170f1123f143e185
Checking patch addon.gypi...
exit=0
cibuildwheel: 6 files changed, 82 insertions
manylinux: 5 files changed, 38 insertions, 9 deletions
node-gyp: 1 file changed, 10 insertions
git diff --check: exit 0 in all three scratch clones
```

The cibuildwheel Python files parse, its schema and defaults declare false, and `bash -n` passes on the manylinux scripts. The installed cibuildwheel Linux backend file and node-gyp `addon.gypi` match the independently patched clones byte-for-byte.

| Patch | Opt-in and minimality |
| --- | --- |
| cibuildwheel | Defaults to false, with the effect gated in the Linux backend. The schema, configuration, implementation and documentation changes are scoped to one preset. The setuptools heuristic includes any backend that lists setuptools as a build requirement, so behavior across backends is broader than the CPython trials. The new per-identifier property is missing from the compatible-wheel reuse check. If a build batch mixes settings and an earlier wheel satisfies a later identifier, the earlier wheel can be reused regardless of the later preset. The cohort builds use one identifier per run. The patch is a scoped prototype, with mixed-override behavior unresolved. |
| manylinux | The entrypoint sources the helper only for `MANYLINUX_HARDENING=1`. It shares hardening strings with the existing image build flags, whose expanded defaults stay the same. The runtime change is small. For an unset language variable it also introduces `-O2`, which can replace backend optimization defaults. Explicitly empty or `-O0` values can leave FORTIFY ineffective. The CET probe checks compiler acceptance, while the manylinux2014 fixture demonstrates that accepted flags can still yield a linked ELF without either note. |
| node-gyp | Minimal, one Linux condition with a default of zero. GYP's Make generator uses common `cflags` for both C and C++. This sets compile and link flags for the selected builds and omits CET. The observed preset result is scoped to the selected toolchain and packages. |

I inspected all four drafts. A case-insensitive search for `CVE|CWE|vulnerab|security boundary|mitigat` returned no claims in the drafts. Their measured scope is Linux ELF markers, compatibility, test counts and workloads.

- **cibuildwheel.md.** The archived Python aggregates and pass/ELF counts agree. The claim to preserve “explicitly configured values” should say the original text is retained before the appended options. A preexisting FORTIFY or lazy-binding option can conflict with, or lose precedence to, the appended option. MarkupSafe's single append smoke test shows the three sentinel environment values were present. It does not establish compatibility with every compiler, backend, or mixed per-identifier override.
- **manylinux.md.** The +0.89% instruction and +0.66% wall figures are from cibuildwheel-managed builds. “Same-flag” overstates equivalence between the presets: the image helper injects `-O2` when language flags are unset and the cibuildwheel cohort used `-O3`. The direct fixture corroborates the ELF marker claims, including the absence of CET notes from the linked manylinux2014 fixture. Attribute the overhead numbers to cibuildwheel's 16-wheel cohort and the image results to the fixture.
- **node-gyp.md.** The case and TAP totals, +0.45% instructions, −12.57% wall and canary/FORTIFY/full-RELRO production counts agree. “Repeatable” is supported for bufferutil's fixed mask/unmask workload on this machine by the archived controls and fresh run. The four-addon wall mean depends on that workload. The local Node preset did not reproduce IBT/SHSTK notes found on two published prebuilds. Describe the prototype as adding the three observed classes of markers to rebuilds from stock node-gyp.
- **maturin.md.** The native 1.16.0 controls support the tested linker-driver path. The earlier Zig run supports the narrower `LDFLAGS` observation. The exact one-flag workaround and the encoded form were not both independently run on every linker. The measured positive control passed `-Wl,-z,relro,-z,now` via `RUSTFLAGS`. The source assigns `CARGO_ENCODED_RUSTFLAGS` when maturin changes the selected Rust flags, which supports the description of how additions are passed. Scope the workaround to GCC-compatible link drivers and distinguish the native reproduction from prior Zig evidence.

```text
manylinux2014 fixture ON: GCC 10.2.1, CFLAGS=-O2 … -fcf-protection=full, now=true, ibt=false, shstk=false
manylinux_2_28 fixture ON: GCC 14.2.1, CFLAGS=-O2 … -fcf-protection=full, now=true, ibt=true, shstk=true
cibuildwheel append smoke: CFLAGS=-O3 -DCENSUS_KEEP_C=1 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fcf-protection=full
cibuildwheel append smoke: CXXFLAGS=-O3 -DCENSUS_KEEP_CXX=1 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fcf-protection=full
cibuildwheel append smoke: LDFLAGS=-Wl,--as-needed -Wl,-z,relro,-z,now
maturin 1.16.0 ambient LDFLAGS=-Wl,-z,lazy: relro=true, now=true
maturin 1.16.0 RUSTFLAGS=-C link-arg=-Wl,-z,lazy: relro=true, now=false
maturin 1.16.0 RUSTFLAGS=-C link-arg=-Wl,-z,relro,-z,now: relro=true, now=true
```

The original fixture logs for these excerpts are the two `fix/logs/manylinux-*-1.log` files, `fix/logs/append-smoke/markupsafe/build.log` and `fix/logs/maturin.log`. The command inputs for the last three lines are in `fix/scripts/probe-maturin.sh`.

## Cell-by-cell verdicts for the archived table

Every compiled-artifact flag cell, every per-case test cell, every recomputed metric and every policy cell reproduces the displayed value. **CORRECTED** below identifies a presentation ambiguity or an evidence qualification. For wrapt it additionally presents the independent replacement measurement. **CONFIRMED** is scoped to the archived comparison and its stated workloads. The two Cython rows require a qualification for the flag-only interpretation. Small differences between fresh and archived instruction deltas are shown for all packages in the fresh table.

| Package | Version | Published | Baseline | Hardened | Tests B / H | Instructions | Wall delta and median [IQR] B / H | Policies and max glibc | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| markupsafe | 3.0.4 | R X | R X | R N I S X | 79/0 (1 skip/xfail) / 79/0 (1 skip/xfail) | +1.00% | +1.85% [-14.44%, +16.16%] unresolved<br>151.67 [144.45, 173.64] / 154.43 [140.74, 174.26] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. C 0/1 and F 0/1 for the sole ELF despite the flags. |
| msgpack | 1.2.4 | R X | R X | C R N I S X | 160/0 (1 skip/xfail) / 160/0 (1 skip/xfail) | +1.98% | +7.92% [-8.91%, +23.19%] unresolved<br>163.85 [138.53, 176.82] / 166.90 [138.23, 191.74] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| ujson | 6.1.0 | R X | R X | C R N I S X | 477/0 (1 skip/xfail) / 477/0 (1 skip/xfail) | +4.33% | -1.05% [-13.35%, +17.41%] unresolved<br>174.15 [163.44, 189.94] / 192.52 [160.18, 197.46] ms | ✗ / ✓ / ✓ · 2.14 | CONFIRMED. |
| simplejson | 4.3.0 | R X | R X | C R N I S X | 262/0 (20 skip/xfail) / 262/0 (20 skip/xfail) | +0.57% | +2.37% [-5.82%, +13.58%] unresolved<br>180.22 [165.02, 194.72] / 178.67 [164.75, 200.82] ms | ✓ / ✓ / ✓ · 2.4 | CONFIRMED. |
| regex | 2026.12.10 | R X | R X | C R N I S X | 105/0 / 105/0 | +4.93% | +2.02% [-9.77%, +7.81%] unresolved<br>139.61 [133.52, 145.64] / 140.35 [136.98, 143.04] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| multidict | 7.2.1 | R X | R X | C R N I S X | 4294/0 (175 skip/xfail) / 4294/0 (175 skip/xfail) | +0.14% | -2.54% [-7.53%, +7.57%] unresolved<br>216.74 [205.83, 240.73] / 214.81 [207.67, 238.81] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| frozenlist | 1.8.0 | R X | R X | C R N I S X | 104/0 / 104/0 | -0.21% | +2.04% [-3.13%, +7.42%] unresolved<br>162.39 [153.25, 169.31] / 164.90 [157.69, 172.12] ms | ✓ / ✓ / ✓ · 2.4 | CORRECTED. Compile argv unavailable. Archived −0.21%, fresh 0.00%. Visible DWARF optimization and architecture match. |
| propcache | 0.5.4 | R X | R X | C R N I S X | 61/0 / 61/0 | -0.12% | +1.63% [-10.49%, +15.51%] unresolved<br>180.42 [145.78, 198.33] / 170.92 [159.70, 190.67] ms | ✓ / ✓ / ✓ · 2.14 | CORRECTED. Compile argv unavailable. Archived −0.12%, fresh −0.01%. Visible DWARF optimization and architecture match. |
| wrapt | 2.5.2 | R X | R X | C F R N I S X | 1375/0 (43 skip/xfail) / 1375/0 (43 skip/xfail) | +0.48% | +2.37% [-4.16%, +6.40%] unresolved<br>157.16 [146.81, 160.61] / 160.91 [148.26, 166.14] ms | ✓ / ✓ / ✓ · 2.4 | CORRECTED. Archived +0.48% instructions and +2.37% wall have a mixed launch log. Fresh +0.37% instructions and −3.27% wall [−11.13%, +1.53%]. |
| zstandard | 0.26.0 | R X | R X | C F R N I S X | 251/0 (44 skip/xfail) / 251/0 (44 skip/xfail) | +0.07% | -6.60% [-13.47%, -4.61%]<br>130.00 [128.11, 133.10] / 119.81 [116.07, 123.53] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| lz4 | 4.4.5 | R X | R X | C R N I S X | 19804/0 / 19804/0 | +0.04% | +1.61% [+0.06%, +5.82%]<br>105.37 [100.79, 110.31] / 107.06 [102.76, 110.73] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| brotli | 1.2.1 | R X | R X | C F R N I S X | 595/0 / 595/0 | +0.06% | -0.40% [-9.70%, +7.59%] unresolved<br>141.17 [136.01, 149.00] / 143.05 [133.79, 150.24] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| xxhash | 4.1.0 | R X | R X | C R N I S X | 310/0 (5 skip/xfail) / 310/0 (5 skip/xfail) | +0.09% | +0.66% [-3.73%, +5.85%] unresolved<br>166.51 [161.94, 182.17] / 164.05 [162.97, 171.88] ms | ✓ / ✓ / ✓ · 2.14 | CONFIRMED. |
| mmh3 | 5.3.2 | R X | R X | C R N I S X | 103/0 / 103/0 | 0.00% | +2.21% [-0.35%, +4.81%] unresolved<br>175.71 [169.69, 181.81] / 176.02 [173.90, 180.72] ms | ✓ / ✓ / ✓ · 2.4 | CONFIRMED. |
| bitarray | 3.12.5 | R X | R X | C 2/2 F 1/2 R N I S X | 721/0 (6 skip/xfail) / 721/0 (6 skip/xfail) | 0.00% | -9.45% [-19.13%, -3.26%]<br>203.45 [191.23, 207.82] / 185.50 [159.55, 191.51] ms | ✓ / ✓ / ✓ · 2.14 | CORRECTED. Explicit C 2/2 and F 1/2. The original shorthand encodes those values. |
| hiredis | 3.5.0 | R X | R X | C F R N I S X | 65/0 / 65/0 | +1.12% | +7.36% [-0.24%, +12.66%] unresolved<br>149.38 [138.15, 169.90] / 157.31 [145.01, 167.96] ms | ✓ / ✓ / ✓ · 2.17 | CONFIRMED. |
| bcrypt | 6.0.0 | R X | R X | C F R N X | 75/0 / 75/0 | +0.01% | -1.26% [-2.60%, +4.49%] unresolved<br>158.06 [151.91, 161.43] / 156.31 [155.63, 160.30] ms | — | CONFIRMED. |
| bufferutil | 4.2.0 | C R I S X | R X | C R N X | 8/0 / 8/0 | +0.04% | -40.01% [-42.03%, -38.63%]<br>267.60 [258.49, 272.80] / 160.27 [152.91, 163.14] ms | — | CONFIRMED. −40.01% is the archived workload change. Fresh −43.80% reproduced the direction and scale. |
| classic-level | 3.0.0 | R X | R X | C F R N X | 5344/0 / 5344/0 | +0.48% | +0.85% [-8.27%, +9.87%] unresolved<br>181.15 [172.92, 212.58] / 185.45 [173.66, 201.27] ms | — | CONFIRMED. |
| better-sqlite3 | 13.2.0 | C F R I S X | R X | C 1/2 F 1/2 R N X | 369/0 / 369/0 | +1.28% | -2.16% [-6.20%, -0.20%]<br>98.95 [93.85, 112.94] / 99.47 [92.55, 106.38] ms | — | CONFIRMED. C 1/2 and F 1/2 cover both build outputs. Each is 1/1 for the production addon. |
