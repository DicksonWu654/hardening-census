# Bundled native build provenance

**30 distinct bundled ELF objects across eight registry artifacts.** Five had full RELRO and 25 had partial RELRO. All 30 had a non-executable GNU stack. Nine had a stack-canary marker and four had both x86 CET properties (IBT and SHSTK). Three had checked and plain candidate libc imports, 26 had only plain candidates, and one had neither. Two sharp addon ELFs serve as first-party controls outside the 30.

Eleven bundled objects have a binary-level link to an upstream asset, with four byte-identical matches and seven repair-rewritten matches. Seventeen more map to Pillow’s dependency recipe at its release commit. The two SQLite objects have a verified upstream source ID and a SourceGear packaging commit, with the native build jobs unresolved.

All 25 bundled RELRO gaps require relinking the bundled ELF or replacing it. Pillow can address 16 in its own dependency build, LWJGL can address one in the stb native link, and SourceGear can address two in the SQLite native builds. The other six require another native producer or a replacement input. Those six are the two OpenBLAS ELFs, the two old Fortran runtime ELFs, glibc libvips, and GLFW. Changing flags only on the consuming Python extensions, Node addon, Java code or managed provider leaves all 25 bundled ELF markers as shipped.

## Component to artifact

The artifact keys below identify the archives in [inputs.jsonl](inputs.jsonl). Member SHA-256 prefixes are expanded in [release member records](../METHODS.md#release-files), which records full paths, archive and member digests, build IDs, executable-section hashes, readelf notes, dependencies, and census copies. Marks read left to right as RELRO (F full, P partial), canary (+/–), FORTIFY imports (p both checked and plain, u plain only, na neither), and CET (IS IBT and SHSTK, – neither). Every row had NX. Confidence is **binary** for exact or repair matches corroborated by upstream evidence, **recipe** for a pinned source recipe and shipped evidence, and **source** for source identity with the producing job unresolved.

| Artifact | Component and ELF member | SHA-256 prefix | Marks | Publisher and smallest change | Confidence |
| --- | --- | --- | --- | --- | --- |
| P | AlmaLinux libXau 1.0.9-3.el8 · `libXau-154567c4.so.6.0.0` | `8b5a93469805` | F + p IS | AlmaLinux libXau RPM or a compatible replacement in Pillow’s image. Full RELRO is already shipped. | binary |
| P | libavif 1.4.2 · `libavif-c6062d5f.so.16.4.2` | `d12ec0b69686` | F – u – | Pillow build_libavif compiles the library and its embedded codecs. Full RELRO is already shipped. | recipe |
| P | Brotli 1.2.0, common · `libbrotlicommon-53534446.so.1.2.0` | `72c1ab487e4b` | P – na – | Pillow build_brotli CMake shared link, then repair the wheel. | recipe |
| P | Brotli 1.2.0, decoder · `libbrotlidec-7e5462ba.so.1.2.0` | `1b497acc3d8d` | P – u – | Pillow build_brotli decoder link, then wheel repair. | recipe |
| P | FreeType 2.14.3 · `libfreetype-57f805ba.so.6.20.6` | `5be086dea47f` | P – u – | Pillow’s second FreeType link against bundled HarfBuzz. Recompile embedded bzip2 for compile-time coverage. | recipe |
| P | HarfBuzz 14.5.0 · `libharfbuzz-fb49c9fc.so.0.61450.0` | `4a30b9e3a12a` | P – u – | Pillow build_harfbuzz Meson lane. Preserve the FreeType/HarfBuzz build order. | recipe |
| P | libjpeg-turbo 3.2.0 · `libjpeg-6dc8d115.so.62.4.0` | `cc04bc42fd62` | P – u – | Pillow build_libjpeg_turbo shared link. | recipe |
| P | Little CMS 2.19.1 · `liblcms2-88eaba2f.so.2.0.19` | `4cf9f69016c7` | P – u – | Pillow build_lcms2 shared link. | recipe |
| P | XZ 5.8.4 · `liblzma-de26b416.so.5.8.4` | `ab4d2f260d67` | P – u – | Pillow build_xz shared link. | recipe |
| P | OpenJPEG 2.5.4 · `libopenjp2-e530e1bf.so.2.5.4` | `eea7a2058e0f` | P – u – | Pillow build_openjpeg shared link. | recipe |
| P | libpng 1.6.58 · `libpng16-1d1ba958.so.16.58.0` | `38d5a01026f6` | P – u – | Pillow build_libpng shared link. | recipe |
| P | WebP 1.6.0, SharpYUV ABI 0.1.2 · `libsharpyuv-0066295b.so.0.1.2` | `8abd5c39ee3b` | P – u – | Pillow WebP build. The SharpYUV compiled into libavif has a separate producer invocation. | recipe |
| P | LibTIFF 4.7.2 · `libtiff-20b7e810.so.6.3.0` | `729883f61144` | P – u – | Pillow build_tiff shared link. JPEG, Zstd and XZ have their own links. | recipe |
| P | WebP 1.6.0 · `libwebp-51b0b3f7.so.7.2.0` | `6a97159a7c36` | P – u – | Pillow WebP build, main shared link. | recipe |
| P | WebP 1.6.0, demux · `libwebpdemux-9fe2abcc.so.2.0.17` | `5d728787db55` | P – u – | Pillow WebP build, demux link. | recipe |
| P | WebP 1.6.0, mux · `libwebpmux-8fb1c9f6.so.3.1.2` | `6bdb41f738f0` | P – u – | Pillow WebP build, mux link. | recipe |
| P | libxcb 1.17.0 · `libxcb-9065bb12.so.1.1.0` | `f3707868b0b2` | P – u – | Pillow’s libxcb source build. AlmaLinux supplies the separate libXau. | recipe |
| P | Zstd 1.5.7 · `libzstd-40ad5e7e.so.1.5.7` | `95a5af784501` | P – u – | Pillow build_zstd shared link. | recipe |
| N | MacPython ILP64 OpenBLAS 0.3.34.481.5 · `libscipy_openblas64_-62ab9059.so` | `f68f3cfa97f8` | P – u – | MacPython manylinux 2.28 x86-64 ILP64 link. NumPy pins the new input and repairs again. | binary |
| S | CentOS 7 libgfortran5 8.3.1-2.1.1.el7, via OpenBLAS · `libgfortran-040039e1-0352e75f.so.5.0.0` | `c6090048eccc` | P + u – | MacPython replaces the old runtime in the LP64 wheel with a compatible hardened input, then SciPy repackages. | binary |
| S | AlmaLinux libgfortran 8.5.0-28.el8_10.alma.1 · `libgfortran-83c28eba.so.5.0.0` | `468e71e59e1d` | F + u IS | AlmaLinux GCC runtime build or replacement in SciPy’s image. Full RELRO is already shipped. | binary |
| S | AlmaLinux libquadmath 8.5.0-28.el8_10.alma.1 · `libquadmath-2284e583.so.0.0.0` | `a9307bbaa353` | F + u IS | AlmaLinux GCC runtime or replacement in each wheel image. Full RELRO is already shipped. | binary |
| S | CentOS 7 libquadmath 4.8.5-44.el7, via OpenBLAS · `libquadmath-96973f99-934c22de.so.0.0.0` | `6ed5137f4127` | P + u – | MacPython replaces the old runtime in the LP64 wheel, then SciPy repackages. | binary |
| S | MacPython LP64 OpenBLAS 0.3.31.22.0 · `libscipy_openblas-5f890258.so` | `2a5b4c1a6311` | P – u – | MacPython manylinux2014 x86-64 LP64 link. SciPy pins the new input and repairs again. | binary |
| Jg | GLFW · `libglfw.so` | `79e5112bd6cd` | P – u – | LWJGL-CI/glfw Linux x64 CMake link, then LWJGL repackages the native JAR and ZIP. | binary |
| Js | stb · `liblwjgl_stb.so` | `9cd416280ece` | P – u – | LWJGL Linux x64 Ant compile-native stb link, then classifier JAR and release ZIP. | binary |
| Vg | libvips 8.18.8, glibc · `libvips-cpp.so.8.18.8` | `b0c697d2c03b` | P + p – | sharp-libvips build-linux-x64 final C++ shared link. Publish a new platform tarball and update sharp’s pin. | binary |
| Vm | libvips 8.18.8, musl · `libvips-cpp.so.8.18.8` | `1ab2bcc62a89` | F + u – | sharp-libvips build-linuxmusl-x64. Compile-time coverage changes belong in constituent builds. Full RELRO is already shipped. | binary |
| Q | SQLite 3.53.3, musl RID · `linux-musl-x64/native/libe_sqlite3.so` | `647b7b588652` | P + u – | SourceGear musl x64 SQLite native link, then NuGet packaging. | source |
| Q | SQLite 3.53.3, glibc RID · `linux-x64/native/libe_sqlite3.so` | `b0f5c48026fe` | P + p IS | SourceGear glibc x64 SQLite native link, then NuGet packaging. | source |

A plain import may be intentional or may coexist with inlined FORTIFY checks. The glibc-oriented FORTIFY import signal has limited applicability to musl. Canary symbols and CET notes give no per-function or process-enforcement measurement. [Scanner semantics](../reports/scanner.md)

### Artifact keys and observed copies

| Key | Registry artifact | Additional observed copies |
| --- | --- | --- |
| P | Pillow 13.0.0 cp315 manylinux 2.27/2.28 x86-64, `8f36aa77f74b` | All 18 match exactly in Pillow’s cp314 wheel `e91c2b1cbeae`. The same final libXau occurs in PyAV 19.0.2 `b559ff381bd8`, OpenCV Python 5.1.0.95 `54e3be8acbda`, OpenCV Contrib Python 5.1.0.95 `7f116724aca4`, and PyGraphviz 2.0.4 `bb324ad5012a`. Four Pillow 12.x wheels contain another repaired representation of that AlmaLinux build. |
| N | NumPy 2.6.0rc1 cp315 manylinux 2.27/2.28 x86-64, `6d57e3ccbee7` | Same final OpenBLAS digest in NumPy’s cp314 wheel. Earlier object in MacPython’s scipy_openblas64 wheel. |
| S | SciPy 1.18.1 cp315 manylinux 2.27/2.28 x86-64, `0ac49ea97594` | Same five final digests in SciPy’s cp314 wheel. The AlmaLinux libquadmath digest also occurs in Faiss CPU 1.16.1 `244e8e0a49a9`, CVXOPT 1.3.3 `25c5ae794202`, and Cantera 3.2.0 `01a92b2aa3db`. MacPython’s scipy_openblas32 wheel has earlier stages of the LP64 OpenBLAS and two CentOS runtimes. |
| Vg / Vm | @img/sharp-libvips-linux-x64 1.3.5 `608d48935505` and @img/sharp-libvips-linuxmusl-x64 1.3.5 `477d52ada4f4` | Both exactly match their members in the sharp-libvips v1.3.5 release workspace. The corresponding sharp addon archives refer to them as dependencies. |
| Jg / Js | LWJGL GLFW and stb 3.4.3 natives-linux JARs `aa25296d8fc9` and `5c66a2f11b18` | Both whole JARs match the nested JARs in the official no-javadoc ZIP. Both ELFs also match the direct 3.4.3 native release assets. |
| Q | SQLitePCLRaw.lib.e_sqlite3 3.53.3 NuGet `72cb72477921` | Two Linux x64 RIDs share one package digest. No exact copies appeared in the frozen ELF indexes. |

The seven additional census wheels were identified by member SHA-256 and independently downloaded and rehashed. The coverage of further copies is bounded by the frozen ELF indexes and the additional archives in the manifest.

### Producing jobs and unresolved evidence

- **Pillow.** PyPI’s publish statement binds P to `wheels.yml`, commit `293218ad059d994baf1777d882911bed6a49704a`, run `38960170632/2`. Its manylinux 2.28 x86-64 cibuildwheel lane runs `wheels-dependencies.sh` through `before-all`, using `.github/dependencies.json` for versions. The 17 in-job assignments have recipe confidence. Pre-repair native outputs and the exact revision of the fallback `pillow-depends/main.zip` were unavailable. The libXau revision is listed in the auditwheel SBOM and independently verified against its RPM. [Run](https://github.com/python-pillow/Pillow/actions/runs/38960170632/attempts/2) · [Workflow](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/.github/workflows/wheels.yml) · [Dependency recipe](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/.github/workflows/wheels-dependencies.sh) · [Version pins](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/.github/dependencies.json)
- **NumPy and SciPy.** The embedded source revisions match the peeled release tags `590ea44bf1bbcf761cdb8e66865a7e118d87cbde` and `e4e854eaa8f18d807cd3496028e257e36caa93cc`. PyPI publish statements identify the release repos’ `wheels.yml`, NumPy run `47921787059/1` and SciPy run `32511181155/2`. Each generated build config identifies its MacPython BLAS input. MacPython’s ILP64 archive has a publish statement for `publish.yml` at `cd7567be41362a2de225506f1153ba5d8400fbc9`, run `46458783067/2`. The native matrix lane in `posix.yml` uses manylinux 2.28 and `INTERFACE64=1`. The LP64 archive matches the older manylinux2014 `INTERFACE64=0` lane at tag `db637abddcd6abb7fcb63be7fbe418deeb4729db`, with its exact run unavailable. CentOS runtime RPM revisions appear in MacPython’s auditwheel SBOM and the AlmaLinux revisions in SciPy’s. The downloaded RPMs corroborate both sets. [NumPy release workflow](https://github.com/numpy/numpy-release/blob/09d67171226e2a9e263492ff377fc53f171fd0ba/.github/workflows/wheels.yml) · [SciPy release workflow](https://github.com/scipy/scipy-release/blob/f2dbbd50e96f2e0b78024ef271dd072a4a0636c6/.github/workflows/wheels.yml) · [ILP64 recipe](https://github.com/MacPython/openblas-libs/blob/cd7567be41362a2de225506f1153ba5d8400fbc9/.github/workflows/posix.yml) · [LP64 recipe](https://github.com/MacPython/openblas-libs/blob/db637abddcd6abb7fcb63be7fbe418deeb4729db/.github/workflows/posix.yml)
- **sharp.** The npm provenance subjects match archive SHA-512 for the parent and the four x64 platform packages. sharp-libvips run `46152652527/1` uses commit `2f980c03e4bdb18da89c4761bfd9828d6b4dd158`, with glibc on Rocky 8 and musl on Alpine 3.20. Its glibc final C++ link recipe lacks an explicit NOW flag. The addon’s separate run `46176986882/2` uses commit `7fc8ce09e7ec0f57555ab6dec4f47a0a85a4dea7`. Its glibc addon has partial RELRO and its musl addon has full RELRO. Both show a canary and NX, plain-only FORTIFY candidates and neither CET note. Each addon matches its sharp release workspace member. A glibc addon relink addresses the addon gap. Addressing the sibling’s gap requires sharp-libvips to publish a new binary and sharp to consume it. [libvips run](https://github.com/lovell/sharp-libvips/actions/runs/46152652527/attempts/1) · [libvips link recipe](https://github.com/lovell/sharp-libvips/blob/2f980c03e4bdb18da89c4761bfd9828d6b4dd158/build/posix.sh) · [sharp run](https://github.com/lovell/sharp/actions/runs/46176986882/attempts/2) · [sharp workflow](https://github.com/lovell/sharp/blob/7fc8ce09e7ec0f57555ab6dec4f47a0a85a4dea7/.github/workflows/ci.yml)
- **LWJGL.** Main tag commit `30fac9b95f99cda97312232be25ba55297bf9951` builds stb with generated JNI bindings in its Linux x64 Ant lane. The release packager fetches GLFW and its git sidecar from build.lwjgl.org. The JAR and direct sidecar carry revision `d9d6f0f1f967807ffade6598ea9a631ebaf37a56`. The examined GLFW workflow writes the fifth first-parent revision, so this records a base source revision. Fork tag LWJGL-3.4.3 resolves to `03f63972b7238a179123f4cb3fa2c2539d5a6dea`, whose Linux x64 recipe uses GCC toolset 15, explicitly sets `_FORTIFY_SOURCE=0` and strip-publishes the shared object. The ELF compiler comment corroborates GCC 15. The exact native CI runs and build-image revisions are unresolved. [Ant packaging](https://github.com/LWJGL/lwjgl3/blob/30fac9b95f99cda97312232be25ba55297bf9951/build.xml) · [stb link](https://github.com/LWJGL/lwjgl3/blob/30fac9b95f99cda97312232be25ba55297bf9951/config/linux/build.xml) · [GLFW workflow](https://github.com/LWJGL-CI/glfw/blob/03f63972b7238a179123f4cb3fa2c2539d5a6dea/.github/workflows/lwjgl.yml) · [GLFW release sidecar](https://build.lwjgl.org/release/3.4.3/linux/x64/libglfw.so.git)
- **SQLitePCLRaw.** The NuGet manifest names SourceGear’s sqlite-builds branch `public_package_alternate_name_js` at `e7d537a1576bac9d7452411c4468640fa730de3e`. Both objects contain the published SQLite 3.53.3 source ID `d4c0e51e4aeb96955b99185ab9cde75c339e2c29c3f3f12428d364a10d782c62`. The declared repository and pinned source returned HTTP 404. The exact native jobs, compiler arguments and any changes to the amalgamation remain unresolved. The x64 members have distinct code hashes and libc dependencies. The glibc member has a build ID and CET properties. The musl member has no GNU build ID. [NuGet package](https://www.nuget.org/packages/SQLitePCLRaw.lib.e_sqlite3/3.53.3) · [Declared commit](https://github.com/sourcegear/sqlite-builds/commit/e7d537a1576bac9d7452411c4468640fa730de3e) · [SQLite source ID](https://sqlite.org/releaselog/3_53_3.html)

### Byte identity and repair

Each repair match below has the same executable-section digest across all stages and a changed whole-file SHA-256. The retained build ID agrees whenever present. The downstream eight-character library-name suffix equals the SHA-256 prefix of the immediate input. For old Fortran runtimes the two suffixes reflect two repairs. Loader metadata in the evidence file shows the SONAME renames and, where applicable, the changed dependency name and added search path.

| Trace | SHA-256 prefixes in production order | Executable hash prefix | GNU build ID prefix |
| --- | --- | --- | --- |
| AlmaLinux libXau RPM → Pillow 13.0.0 | `154567c4fde1` → `8b5a93469805` | `b869866496e2` | `824cf8abc4a6` |
| MacPython ILP64 → NumPy | `62ab90598872` → `f68f3cfa97f8` | `42c330ad6c47` | `80b2fa423754` |
| MacPython LP64 → SciPy | `5f8902584161` → `2a5b4c1a6311` | `272b925c0acd` | Absent at both stages |
| CentOS libgfortran5 RPM → MacPython LP64 → SciPy | `040039e193a3` → `0352e75f0719` → `c6090048eccc` | `00a8d46f8377` | `5bbe74eb6855` |
| CentOS libquadmath RPM → MacPython LP64 → SciPy | `96973f995bad` → `934c22ded0e7` → `6ed5137f4127` | `a8ac8df9542c` | `549b4c823477` |
| AlmaLinux libgfortran RPM → SciPy | `83c28ebaf89c` → `468e71e59e1d` | `915885c2182b` | `04dbe32dceb8` |
| AlmaLinux libquadmath RPM → SciPy | `2284e5833f5e` → `a9307bbaa353` | `eddf82c244ab` | `c1c5f8d61f17` |


### Statically linked components

The references below identify edges to an ELF already in the trace. The components have no separate member digests in these artifacts. The marks on the containing ELF describe its final link. Canary, FORTIFY and CET coverage inside an embedded component requires its own compile evidence.

| Containing ELF | Embedded component | Evidence and producer |
| --- | --- | --- |
| Pillow libavif | SharpYUV and dav1d | Local SharpYUV and dav1d build options, defined symbols for both, and neither library in DT_NEEDED. Pillow dependency job. Recipe also selects local libyuv and AOM encoding, with their source revisions and retained code coverage unresolved here. |
| Pillow FreeType | bzip2 1.0.8 | Defined BZ2 symbols, bundled census version string and no bzip2 DT_NEEDED. Pillow FreeType dependency stage. |
| Pillow _imagingft | Raqm 0.11.0 and FriBidi shim | Wheel SBOM and vendor build options plus defined raqm symbols. The shim can call an external FriBidi at runtime, so the SBOM’s FriBidi version does not identify an observed loaded library. Pillow extension job. |
| glibc and musl libvips-cpp | libvips, and codec archives including MozJPEG and WebP | Recipe converts libvips to a static library for the C++ link. It builds codec archives with static linking options, and both packages list component versions. The final objects export vips symbols and have no separate libvips or codec DT_NEEDED edges. This gives strong evidence for libvips and recipe-level evidence for the codecs, whose symbols can be localized. sharp-libvips native jobs. |
| LWJGL liblwjgl_stb | stb headers and implementation | Tagged vendored sources, Linux stb build recipe and defined JNI stb entry points. LWJGL native job. |
| Both libe_sqlite3 objects | SQLite core | Exported sqlite3_sourceid and version functions, embedded SQLite release ID and only a libc DT_NEEDED. SourceGear native build with the exact compile recipe unavailable. |

### Install and loader edges

These are static observations from package metadata, source and the ELF loader tables. Runtime-observed loads number zero under the parse-only instruction.

- **Pillow.** The wheel directly contains all 18 objects. The native dependency table shows _avif → libavif, _imaging → libtiff, libjpeg, OpenJPEG and libxcb, _imagingcms → Little CMS, _imagingft → FreeType and HarfBuzz, and _webp → WebP, WebP mux and WebP demux. From those, libxcb requires libXau, libtiff requires Zstd, XZ and JPEG, FreeType requires HarfBuzz, libpng and the Brotli decoder, HarfBuzz requires FreeType, and the Brotli decoder requires the common library. WebP requires the separately shipped SharpYUV.
- **NumPy/SciPy.** NumPy’s _multiarray_umath and linalg extensions have DT_NEEDED for ILP64 OpenBLAS. In SciPy, _fblas and other extensions need LP64 OpenBLAS. _fblas also needs the AlmaLinux libgfortran directly. LP64 OpenBLAS needs the CentOS-derived libgfortran instead. Each libgfortran in turn needs its matching libquadmath. Both branches are visible in the same wheel under distinct names.
- **sharp.** The parent declares the two addon and two libvips tarballs as optional platform dependencies, and each addon declares its own matching libvips sibling. The addon wrappers resolve the sibling’s binary export and then require the addon. For both libc targets the addon DT_NEEDED is libvips-cpp.so.8.18.8 and its RPATH points at the corresponding sibling. The parent and addon tarballs count as consumers in this edge. Neither contains a second copy of the matching libvips member. [Parent metadata](https://registry.npmjs.org/sharp/0.35.6)
- **LWJGL and SQLite.** A Maven native classifier and its Java consumer are separate artifacts. A NuGet runtime identifier selects one of the e_sqlite3 members for the managed provider. These are packaging or runtime selection relationships. The two Java native objects have only system loader dependencies, and the two SQLite objects each list just their own libc. [LWJGL build](https://github.com/LWJGL/lwjgl3/blob/30fac9b95f99cda97312232be25ba55297bf9951/build.xml) · [SQLitePCLRaw](https://github.com/ericsink/SQLitePCL.raw)

## Measured mitigation uptake

**libXau through Pillow’s image change.** The CentOS 7 `libXau-1.0.8-2.1.el7` RPM has partial RELRO and neither CET property. AlmaLinux 8 `libXau-1.0.9-3.el8` has full RELRO and both CET properties. The RPM members match the repaired wheel members by executable hash and GNU build ID. Both wheel generations show a canary and partial FORTIFY import evidence. Pillow 12.2.0 offered both manylinux lanes, so it gives a same-release, same-ABI comparison. Pillow removed the manylinux2014 lane for 12.3.0, leaving the stronger supplier build in the sampled x86-64 glibc successor wheels. This comparison includes a higher supported glibc floor. [Image lane removal](https://github.com/python-pillow/Pillow/commit/4dc9398402bfe66f8b5a54a92c0840611488bd9d) · [Pillow 12.2.0 wheels](https://pypi.org/project/pillow/12.2.0/#files) · [Pillow 12.3.0 wheels](https://pypi.org/project/pillow/12.3.0/#files)

| Sampled wheel lane | Number of archive digests | Final member SHA-256 prefix | RELRO | CET |
| --- | ---: | --- | --- | --- |
| Pillow 12.2.0 cp313 and cp314 manylinux2014 | 2 | `263cac12d8d8` | Partial | Neither |
| Pillow 12.2.0 cp313 and cp314 manylinux 2.27/2.28 | 2 | `05484d24bf78` | Full | IBT and SHSTK |
| Pillow 12.3.0 cp313 and cp314 manylinux 2.27/2.28 | 2 | `05484d24bf78` | Full | IBT and SHSTK |

**One unique hardened libXau object reached two inspected Pillow 12.3.0 wheel digests** relative to the retired manylinux2014 lane. Including the parallel 12.2.0 controls, the same final object was present in four inspected wheel digests. Within the manylinux 2.27/2.28 lane the 12.2.0 to 12.3.0 change yields zero additional marker gains. The same upstream AlmaLinux code later appeared under a second repaired member hash across six inspected digests (two Pillow 13.0.0 wheels and four other projects). Those copies count as reach and their prior markers were outside the comparison.

**A publisher-owned link change also survived repair.** Pillow commit `3d261a210192509f2c7980f87a922b7b3f3404dc` introduced AVIF to Linux wheels with explicit `-z relro,-z now`. The 11.2.1 cp312 and cp313 controls contained zero native libavif objects. Their 11.3.0 counterparts contained one unique full-RELRO member digest, `c425e503cfeb820cec080fc4b16285ce0a8f0664f58a1a590a8de2332bc3d4fd`, across two archive digests. This is a hardened addition. There are zero existing libavif objects in that baseline to score as a partial-to-full transition. The present-day libavif also has full RELRO in both inspected ABIs. [Pillow AVIF change](https://github.com/python-pillow/Pillow/commit/3d261a210192509f2c7980f87a922b7b3f3404dc) · [Pillow 11.3.0 wheels](https://pypi.org/project/pillow/11.3.0/#files)

## Verification and replay

Join member evidence on archive filename, member path and SHA-256, retaining matches from the main and Maven/NuGet census files. Verify whole archives against the manifest, then stream selected regular members into scratch and run `sha256sum`, `readelf -W -n -d` and `readelf -W -l`. The reused census parser supplies symbol and GNU property interpretations. Archive provenance was checked by comparing registry statement subjects to the downloaded digest and reading the publishing workflow metadata. Signature, chain and transparency-proof verification was outside this digest check. For exact pairs use the member SHA-256. The separately typed executable digest hashes the ordered file-backed executable sections, with the domain `elf-shf-execinstr-v1` followed by NUL, then, for each section, the big-endian uint32 length of its UTF-8 name, the name bytes, the big-endian uint64 size of its contents and the contents. The digest ignores non-executable loader metadata. Matching code can coexist with different data, relocations or mitigation properties. Each candidate was checked against the observed repair metadata and the upstream archive, recipe or RPM. [Census scanner](../pipeline/scan.py) · [PEP 770 SBOM placement](https://peps.python.org/pep-0770/) · [Vendoring fingerprint study](https://arxiv.org/abs/2603.18693)

The pinned inputs record archive URLs, expected hashes and member selectors. From the project root, these commands replay the parse-only extraction and evidence. The replay uses the project’s Python 3.12 venv, GNU readelf 2.42 and the unchanged census scanner (SHA-256 `01e846abaec47e5f9fec1558bcae4c4aa742605d5aa2562518531e297b34d5ae`).

```bash
set -euo pipefail
mkdir -p data/tmp
export TMPDIR="$PWD/data/tmp"
trace_scratch=$(mktemp -d "$TMPDIR/bundled-trace-replay.XXXXXXXX")
trap 'rm -rf -- "$trace_scratch"' EXIT
jq -r '[.url,.sha256,.file] | @tsv' bundled-trace/inputs.jsonl | sort -u |
while IFS=$'\t' read -r url expected file; do
  test "$(df -B1 --output=avail "$TMPDIR" | tail -1)" -gt 56484574848 || exit 1
  nice -n 10 curl -fSsL --retry 3 --retry-max-time 90 --max-filesize 650000000 \
    -A hardening-census/0.1 -o "$trace_scratch/$file" "$url" || exit 1
  printf '%s  %s\n' "$expected" "$trace_scratch/$file" | sha256sum -c - || exit 1
done
cd pipeline
nice -n 10 .venv/bin/python3 -IB ../bundled-trace/trace_elf.py .. "$trace_scratch" \
  ../bundled-trace/inputs.jsonl "$trace_scratch/objects.jsonl"
cmp ../data/bundled-trace/objects.jsonl "$trace_scratch/objects.jsonl"
```
