# Default full RELRO trial for manylinux_2_28 x86-64

**40 of 40 paired projects recorded.**

| Trial total | Result |
| --- | ---: |
| Projects screened / selected | 155 / 40 |
| Stock / specs native builds succeeded | 40 / 40 |
| Stock / specs project tests passed | 38 / 38 |
| Stock / specs project tests failed | 2 / 2 |
| Stock / specs project tests did not run | 0 / 0 |
| Stock / specs auditwheel repairs succeeded | 40 / 40 |
| Stock / specs repaired ELFs with full RELRO | 22 / 381 |
| Stock / specs repaired ELFs with partial RELRO | 385 / 26 |
| Stock / specs repaired wheels with full RELRO on every ELF | 1 / 35 |
| Stock / specs grafts with partial RELRO | 36 / 19 |
| Projects whose pre-repair members all have full RELRO, stock / specs | 1 / 39 of 40 comparable projects |
| Matched pre-repair member paths that moved from partial to full RELRO | 342 |
| Matched grafts that moved from partial to full RELRO | 17 |
| Projects with paired import timing | 40 (1240 process pairs) |
| Linked ELF probes | 12 |
| Pinned GCC and G++ driver command comparisons | 6/6 passed |
| Published reference wheels scanned | 40 |
| Published reference wheels with a partial-RELRO ELF | 39 |
| ELFs in published wheels | 406 total, 9 full, 397 partial, 0 with no RELRO |

The median project change was -0.004% for compressed wheel size and -0.16% for paired imports. Compressed size changes ranged from -0.042% (yarl) to +0.003% (psycopg-binary). Project-level paired import medians ranged from -1.74% (fonttools) to +1.07% (httptools). The JSON includes every repaired ELF and its origin evidence, the two wheel hashes and lengths, the complete paired import samples, and each stage's status. [Machine-readable results](results.json)

The trial started at 16:43 UTC after the root filesystem cleared the 30 GiB threshold. The last recorded gate at 2026-12-16T18:40:06+00:00 showed 50.12 GB free on `/`, 105.32 GB on `/work` and 77 °C at the CPU package. One pre-launch observation with a 15 GiB threshold was excluded. Both probes and the paired rebuilds used the 30 GiB threshold. [Host observations](logs/build-gate.jsonl)

## GCC specs change

The trial answers the default-on question raised in manylinux issue 59. It uses the GCC driver approach Ralf Gommers tested for other hardening flags on NumPy. [manylinux issue 59](https://github.com/pypa/manylinux/issues/59) · [NumPy specs experiment](https://discuss.python.org/t/108354/20) · [Census toolchain matrix](../../reports/toolchain-matrix.md)

The pinned stock image is `quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e`. The registry returned the matching x86-64 manifest and its image config identifies GCC Toolset 14 on the default `PATH`. The test recipe has one filesystem addition at `/opt/rh/gcc-toolset-14/root/usr/lib/gcc/x86_64-redhat-linux/14/specs`. The file comes from the identical built-in `gcc -dumpspecs` and `g++ -dumpspecs` output from this digest, with `%{shared:-z now}` appended to the `*link` entry. [Image manifest](stock-manifest.json) · [Image config](stock-config.json) · [Dockerfile](Dockerfile) · [Stock specs](gcc-stock.specs) · [Trial specs](gcc-now.specs)

The built images were compared with `docker image inspect`. The specs image adds one layer and retains the stock layer sequence and effective Linux runtime configuration. Docker commit omitted the legacy `ArgsEscaped` metadata field. `docker diff` showed the added specs file and its ancestor directories. Both stock default shared objects were partial RELRO, and both became full RELRO in the test image. Both executable and explicit-lazy outputs remained byte-identical across images. The driver traces show `-z lazy` after the injection. [Image inspection](logs/image-inspect.json) · [Filesystem diff](logs/test-image.log) · [Linked probes](logs/probe-summary.json) · [Container probe](probe.sh)

An initial `%rename` variant failed with `gcc: fatal error: specs file malformed after 36 characters`. GCC permits that directive in an explicitly supplied specs fragment but disallows it in the automatically loaded main file. An append-only main file also dropped stock executable-link arguments in the pinned driver trace. The full built-in specs with a one-line edit passed the comparison. [GCC driver source](https://github.com/gcc-mirror/gcc/blob/releases/gcc-14.2.0/gcc/gcc.cc#L2367-L2397) · [Rejected rename](logs/rejected-rename-spec.log) · [Rejected append-only file](logs/rejected-append-spec.log)

## Project sample

The ranking comes from the census's December 1, 2026 rolling 30-day PyPI downloads snapshot, retaining its original rank and native wheel shortlist. Screening revisited the highest non-yanked stable PyPI release for the top 155 shortlisted candidates on December 16. Eligible candidates had a published x86-64 manylinux wheel usable on CPython 3.13 and a matching source release tag. Release automation and backend settings were checked for an applicable cibuildwheel path, then the first 40 in download order were selected. Their tags resolve to immutable commit hashes. The last selected project ranked 274 in the original snapshot. The published reference for each project is the smallest eligible wheel by compressed size, with filename as tie-breaker. [Census sampling method](../../METHODS.md) · [Screening records](screening.jsonl) · [Cohort](cohort.tsv)

The screen found 30 PyPI provenance records for the selected files. The records identify publishing workflows, including separate release repositories for NumPy, SciPy, scikit-learn and Matplotlib. The target on both images is `cp313-manylinux_x86_64` with CPython 3.13.18. The default runner is cibuildwheel 4.4.0. Frozenlist uses the release workflow's 3.2.0 on both sides because that version accepts its build-group settings. Both variants use the same pinned project sources without patches. Runner profiles record the release setup steps and any adaptations for testing the installed wheel. [Publisher metadata](logs/publication-provenance.jsonl) · [Runner profiles](profiles.json) · [NumPy release workflow](https://github.com/numpy/numpy-release/blob/ef53c697b0dc7898c38b077844ed30ee69dedf5c/.github/workflows/wheels.yml) · [SciPy release workflow](https://github.com/scipy/scipy-release/blob/f2dbbd50e96f2e0b78024ef271dd072a4a0636c6/.github/workflows/wheels.yml) · [scikit-learn release builds](https://github.com/scikit-learn/scikit-learn-release/blob/a3c06705f67d36d31bf9decbdb1c5e6fa28199ff/.github/workflows/build-wheels.yml) · [Matplotlib release workflow](https://github.com/matplotlib/matplotlib-release/blob/fff09636d5353c08fe78496dfdb7d2195cd976db/.github/workflows/wheels.yml)

Candidate omissions include wcwidth's older stable-ABI or free-threaded build selectors, uv's cibuildwheel test fixtures, PyMuPDF's Pyodide use, and pypdfium2's default prebuilt-PDFium publication path for manylinux x86-64. Some repositories could not be resolved to the release tag by the screen. [wcwidth build config](https://github.com/jquast/wcwidth/blob/e7bee81ff11c35fd1bf03de8dbd048a24f7b7f63/pyproject.toml) · [pypdfium2 target profiles](https://github.com/pypdfium2-team/pypdfium2/blob/a618c900bc03ab071e5ee8aea3c196a935cfa8a7/utils/strategy/profiles.json) · [Screening records](screening.jsonl)

The following counts describe the published reference wheels.

| PyPI rank | Project | Source release | Partial ELF | Full ELF | Source configuration |
| ---: | --- | --- | ---: | ---: | --- |
| 7 | charset-normalizer | [3.5.3](https://github.com/jawah/charset_normalizer/tree/0b45fe26ec06006533c4b038fe239a01957e9d71) | 2 | 0 | [1](https://github.com/jawah/charset_normalizer/blob/0b45fe26ec06006533c4b038fe239a01957e9d71/.github/workflows/cd.yml) |
| 10 | pyyaml | [6.0.5](https://github.com/yaml/pyyaml/tree/49e3d3a50246d84656b8670c10a5256119be9de8) | 1 | 0 | [1](https://github.com/yaml/pyyaml/blob/49e3d3a50246d84656b8670c10a5256119be9de8/.github/workflows/ci.yaml) |
| 12 | cffi | [v2.1.1](https://github.com/python-cffi/cffi/tree/fd33e7700f0ebafe6f30bd5053f13327221b77a2) | 1 | 0 | [1](https://github.com/python-cffi/cffi/blob/fd33e7700f0ebafe6f30bd5053f13327221b77a2/.github/workflows/ci.yaml) |
| 18 | numpy | [v2.5.5](https://github.com/numpy/numpy/tree/afcbc6d21a88a7b59c5bfe115198e24ed51b3dae) | 20 | 0 | [1](https://github.com/numpy/numpy/blob/afcbc6d21a88a7b59c5bfe115198e24ed51b3dae/.github/workflows/wheels.yml) · [2](https://github.com/numpy/numpy/blob/afcbc6d21a88a7b59c5bfe115198e24ed51b3dae/pyproject.toml) |
| 30 | markupsafe | [3.0.4](https://github.com/pallets/markupsafe/tree/ece26078ec168ebac69f02877238e68d4b376c91) | 1 | 0 | [1](https://github.com/pallets/markupsafe/blob/ece26078ec168ebac69f02877238e68d4b376c91/.github/workflows/publish.yaml) · [2](https://github.com/pallets/markupsafe/blob/ece26078ec168ebac69f02877238e68d4b376c91/pyproject.toml) |
| 40 | pandas | [v3.1.2](https://github.com/pandas-dev/pandas/tree/c00460c6f8607524c07f0b506fb232256e1dded2) | 45 | 0 | [1](https://github.com/pandas-dev/pandas/blob/c00460c6f8607524c07f0b506fb232256e1dded2/.github/workflows/wheels.yml) · [2](https://github.com/pandas-dev/pandas/blob/c00460c6f8607524c07f0b506fb232256e1dded2/pyproject.toml) |
| 41 | pillow | [13.0.0](https://github.com/python-pillow/Pillow/tree/293218ad059d994baf1777d882911bed6a49704a) | 24 | 2 | [1](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/.github/workflows/wheels.yml) · [2](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/pyproject.toml) |
| 59 | multidict | [v7.3.0](https://github.com/aio-libs/multidict/tree/91ba94c834f85db2ae3260467a97102a3a178f21) | 2 | 0 | [1](https://github.com/aio-libs/multidict/blob/91ba94c834f85db2ae3260467a97102a3a178f21/.github/workflows/reusable-cibuildwheel.yml) · [2](https://github.com/aio-libs/multidict/blob/91ba94c834f85db2ae3260467a97102a3a178f21/pyproject.toml) |
| 61 | yarl | [v1.25.1](https://github.com/aio-libs/yarl/tree/604eb6da83267f4e8faf1512ffeabc23df10052e) | 1 | 0 | [1](https://github.com/aio-libs/yarl/blob/604eb6da83267f4e8faf1512ffeabc23df10052e/.github/workflows/reusable-cibuildwheel.yml) · [2](https://github.com/aio-libs/yarl/blob/604eb6da83267f4e8faf1512ffeabc23df10052e/pyproject.toml) |
| 62 | aiohttp | [v3.14.5](https://github.com/aio-libs/aiohttp/tree/f17c631bddcfd4ec712342db28f1d3381a3fec71) | 4 | 0 | [1](https://github.com/aio-libs/aiohttp/blob/f17c631bddcfd4ec712342db28f1d3381a3fec71/.github/workflows/reusable-cibuildwheel.yml) · [2](https://github.com/aio-libs/aiohttp/blob/f17c631bddcfd4ec712342db28f1d3381a3fec71/pyproject.toml) |
| 64 | websockets | [17.4](https://github.com/python-websockets/websockets/tree/625a59ed613ac60e60d577dd64b8641d59ecb2b1) | 1 | 0 | [1](https://github.com/python-websockets/websockets/blob/625a59ed613ac60e60d577dd64b8641d59ecb2b1/.github/workflows/release.yml) · [2](https://github.com/python-websockets/websockets/blob/625a59ed613ac60e60d577dd64b8641d59ecb2b1/pyproject.toml) |
| 65 | propcache | [v0.5.4](https://github.com/aio-libs/propcache/tree/cc9882f95c6aadbfe7b88898e3f0230e4a38341a) | 1 | 0 | [1](https://github.com/aio-libs/propcache/blob/cc9882f95c6aadbfe7b88898e3f0230e4a38341a/.github/workflows/reusable-build-wheel.yml) · [2](https://github.com/aio-libs/propcache/blob/cc9882f95c6aadbfe7b88898e3f0230e4a38341a/pyproject.toml) |
| 67 | frozenlist | [v1.8.0](https://github.com/aio-libs/frozenlist/tree/48324affeecc2fff8f84f38368f720426c0354cf) | 1 | 0 | [1](https://github.com/aio-libs/frozenlist/blob/48324affeecc2fff8f84f38368f720426c0354cf/.github/workflows/reusable-cibuildwheel.yml) · [2](https://github.com/aio-libs/frozenlist/blob/48324affeecc2fff8f84f38368f720426c0354cf/pyproject.toml) |
| 79 | wrapt | [2.5.2](https://github.com/GrahamDumpleton/wrapt/tree/c82d75db55f9d10cc5b4ba7ba6d267780fcacedd) | 1 | 0 | [1](https://github.com/GrahamDumpleton/wrapt/blob/c82d75db55f9d10cc5b4ba7ba6d267780fcacedd/.github/workflows/build-test-release.yml) |
| 82 | lxml | [lxml-6.2.1](https://github.com/lxml/lxml/tree/a5004e9b37769ef8d57671de3743f87ef8a5d59c) | 7 | 0 | [1](https://github.com/lxml/lxml/blob/a5004e9b37769ef8d57671de3743f87ef8a5d59c/.github/workflows/wheels.yml) · [2](https://github.com/lxml/lxml/blob/a5004e9b37769ef8d57671de3743f87ef8a5d59c/pyproject.toml) |
| 85 | sqlalchemy | [rel_2_1_10](https://github.com/sqlalchemy/sqlalchemy/tree/9de1418ad98e401c64806a0c206d08846b8a2a88) | 8 | 0 | [1](https://github.com/sqlalchemy/sqlalchemy/blob/9de1418ad98e401c64806a0c206d08846b8a2a88/.github/workflows/create-wheels.yaml) · [2](https://github.com/sqlalchemy/sqlalchemy/blob/9de1418ad98e401c64806a0c206d08846b8a2a88/pyproject.toml) |
| 86 | scipy | [v1.18.1](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc) | 109 | 2 | [1](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/.github/workflows/wheels.yml) · [2](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/pyproject.toml) |
| 91 | regex | [2026.12.10](https://github.com/mrabarnett/mrab-regex/tree/a8b727e6ade374db771c0aa3d7e53325f8e7934a) | 1 | 0 | [1](https://github.com/mrabarnett/mrab-regex/blob/a8b727e6ade374db771c0aa3d7e53325f8e7934a/.github/workflows/main.yml) |
| 93 | psutil | [v7.2.2](https://github.com/giampaolo/psutil/tree/9eea97dd6f1d16ea33f5144c8925f1ce7a0688e1) | 1 | 0 | [1](https://github.com/giampaolo/psutil/blob/9eea97dd6f1d16ea33f5144c8925f1ce7a0688e1/.github/workflows/build.yml) · [2](https://github.com/giampaolo/psutil/blob/9eea97dd6f1d16ea33f5144c8925f1ce7a0688e1/pyproject.toml) |
| 107 | coverage | [7.18.0](https://github.com/coveragepy/coveragepy/tree/3fd8953312e9be7e2cf91bb24ab01b1fb84ffeb8) | 1 | 0 | [1](https://github.com/coveragepy/coveragepy/blob/3fd8953312e9be7e2cf91bb24ab01b1fb84ffeb8/.github/workflows/kit.yml) · [2](https://github.com/coveragepy/coveragepy/blob/3fd8953312e9be7e2cf91bb24ab01b1fb84ffeb8/pyproject.toml) |
| 124 | uvloop | [v0.24.0](https://github.com/MagicStack/uvloop/tree/0147bd51dd6fc56bf5a389de6ad7d6e3aa080809) | 1 | 0 | [1](https://github.com/MagicStack/uvloop/blob/0147bd51dd6fc56bf5a389de6ad7d6e3aa080809/.github/workflows/release.yml) · [2](https://github.com/MagicStack/uvloop/blob/0147bd51dd6fc56bf5a389de6ad7d6e3aa080809/pyproject.toml) |
| 129 | httptools | [v0.9.0](https://github.com/MagicStack/httptools/tree/104198474662752f4f4845c79007100829aff442) | 2 | 0 | [1](https://github.com/MagicStack/httptools/blob/104198474662752f4f4845c79007100829aff442/.github/workflows/release.yml) · [2](https://github.com/MagicStack/httptools/blob/104198474662752f4f4845c79007100829aff442/pyproject.toml) |
| 130 | fonttools | [4.69.1](https://github.com/fonttools/fonttools/tree/ff8c937ebb9184b7b6223dcc7ebd006de14927f3) | 7 | 0 | [1](https://github.com/fonttools/fonttools/blob/ff8c937ebb9184b7b6223dcc7ebd006de14927f3/.github/workflows/wheels.yml) |
| 136 | tomli | [2.5.0](https://github.com/hukkin/tomli/tree/a2a578949199336ebc3884eeba4aede87da41ef2) | 5 | 0 | [1](https://github.com/hukkin/tomli/blob/a2a578949199336ebc3884eeba4aede87da41ef2/.github/workflows/tests.yaml) |
| 146 | msgpack | [v1.2.4](https://github.com/msgpack/msgpack-python/tree/a284599c6e2ddb71459f3457a846022d3774ac30) | 1 | 0 | [1](https://github.com/msgpack/msgpack-python/blob/a284599c6e2ddb71459f3457a846022d3774ac30/.github/workflows/wheel.yml) |
| 148 | psycopg2-binary | [2.9.13](https://github.com/psycopg/psycopg2/tree/f650e7afed0c94f596594e8328a0c7fa65a9d0e5) | 15 | 1 | [1](https://github.com/psycopg/psycopg2/blob/f650e7afed0c94f596594e8328a0c7fa65a9d0e5/.github/workflows/packages.yml) |
| 152 | tiktoken | [0.14.0](https://github.com/openai/tiktoken/tree/4e71bbe0c078468e00fefbf94b39849389f346e5) | 0 | 1 | [1](https://github.com/openai/tiktoken/blob/4e71bbe0c078468e00fefbf94b39849389f346e5/.github/workflows/build_wheels.yml) · [2](https://github.com/openai/tiktoken/blob/4e71bbe0c078468e00fefbf94b39849389f346e5/pyproject.toml) |
| 157 | psycopg-binary | [3.3.10](https://github.com/psycopg/psycopg/tree/e81d4474ef809f272d29ddc6b7cfabefc41091f2) | 15 | 1 | [1](https://github.com/psycopg/psycopg/blob/e81d4474ef809f272d29ddc6b7cfabefc41091f2/.github/workflows/packages-bin.yml) |
| 158 | scikit-learn | [1.10.0](https://github.com/scikit-learn/scikit-learn/tree/6bc0bbcca5e0d30fec68ec4be8363e5a1a787516) | 68 | 1 | [1](https://github.com/scikit-learn/scikit-learn/blob/6bc0bbcca5e0d30fec68ec4be8363e5a1a787516/.github/workflows/wheels.yml) · [2](https://github.com/scikit-learn/scikit-learn/blob/6bc0bbcca5e0d30fec68ec4be8363e5a1a787516/cibuildwheel.toml) |
| 170 | matplotlib | [v3.11.2](https://github.com/matplotlib/matplotlib/tree/d3ca9172e392048ec242b90e8423e88d1a3000b2) | 8 | 0 | [1](https://github.com/matplotlib/matplotlib/blob/d3ca9172e392048ec242b90e8423e88d1a3000b2/.github/workflows/cibuildwheel.yml) · [2](https://github.com/matplotlib/matplotlib/blob/d3ca9172e392048ec242b90e8423e88d1a3000b2/pyproject.toml) |
| 177 | zstandard | [0.26.0](https://github.com/indygreg/python-zstandard/tree/bcb8355ec313b7c2653a9eb033572d27e33c06a3) | 2 | 0 | [1](https://github.com/indygreg/python-zstandard/blob/bcb8355ec313b7c2653a9eb033572d27e33c06a3/.github/workflows/wheel.yml) · [2](https://github.com/indygreg/python-zstandard/blob/bcb8355ec313b7c2653a9eb033572d27e33c06a3/pyproject.toml) |
| 178 | kiwisolver | [1.5.1](https://github.com/nucleic/kiwi/tree/166899b656d8caa3b2444f5ab2464e55a50b9554) | 1 | 0 | [1](https://github.com/nucleic/kiwi/blob/166899b656d8caa3b2444f5ab2464e55a50b9554/.github/workflows/release.yml) · [2](https://github.com/nucleic/kiwi/blob/166899b656d8caa3b2444f5ab2464e55a50b9554/pyproject.toml) |
| 184 | contourpy | [v1.4.0](https://github.com/contourpy/contourpy/tree/ae4126a0ff3e853f538a95a2911171952e8aacff) | 1 | 0 | [1](https://github.com/contourpy/contourpy/blob/ae4126a0ff3e853f538a95a2911171952e8aacff/.github/workflows/build_wheels.yml) · [2](https://github.com/contourpy/contourpy/blob/ae4126a0ff3e853f538a95a2911171952e8aacff/pyproject.toml) |
| 198 | librt | [v0.17.0](https://github.com/mypyc/librt/tree/3d73c0d1b3214b185f5181c66cea9333803595c2) | 7 | 0 | [1](https://github.com/mypyc/librt/blob/3d73c0d1b3214b185f5181c66cea9333803595c2/.github/workflows/buildwheels.yml) · [2](https://github.com/mypyc/librt/blob/3d73c0d1b3214b185f5181c66cea9333803595c2/pyproject.toml) |
| 206 | chardet | [7.7.0](https://github.com/chardet/chardet/tree/7a87294fc93a72ef82d4ab1ef18d35e3abf061e7) | 17 | 0 | [1](https://github.com/chardet/chardet/blob/7a87294fc93a72ef82d4ab1ef18d35e3abf061e7/.github/workflows/release.yml) · [2](https://github.com/chardet/chardet/blob/7a87294fc93a72ef82d4ab1ef18d35e3abf061e7/pyproject.toml) |
| 212 | xxhash | [v4.1.0](https://github.com/ifduyue/python-xxhash/tree/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0) | 1 | 0 | [1](https://github.com/ifduyue/python-xxhash/blob/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0/.github/workflows/build.yml) · [2](https://github.com/ifduyue/python-xxhash/blob/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0/pyproject.toml) |
| 228 | asyncpg | [v0.32.0](https://github.com/MagicStack/asyncpg/tree/d701e11a392b0e3b93b7af4a05c1cdadddf75f8f) | 3 | 0 | [1](https://github.com/MagicStack/asyncpg/blob/d701e11a392b0e3b93b7af4a05c1cdadddf75f8f/.github/workflows/release.yml) · [2](https://github.com/MagicStack/asyncpg/blob/d701e11a392b0e3b93b7af4a05c1cdadddf75f8f/pyproject.toml) |
| 242 | rapidfuzz | [v3.14.7](https://github.com/rapidfuzz/RapidFuzz/tree/007c4066c1de773aa9bf117a59ee7b03ec65541a) | 8 | 0 | [1](https://github.com/rapidfuzz/RapidFuzz/blob/007c4066c1de773aa9bf117a59ee7b03ec65541a/.github/workflows/releasebuild.yml) · [2](https://github.com/rapidfuzz/RapidFuzz/blob/007c4066c1de773aa9bf117a59ee7b03ec65541a/pyproject.toml) |
| 267 | tornado | [v6.6.2](https://github.com/tornadoweb/tornado/tree/c8cac7e553d5851192b08eb0f83ed3c2134a4aca) | 1 | 0 | [1](https://github.com/tornadoweb/tornado/blob/c8cac7e553d5851192b08eb0f83ed3c2134a4aca/.github/workflows/build.yml) · [2](https://github.com/tornadoweb/tornado/blob/c8cac7e553d5851192b08eb0f83ed3c2134a4aca/pyproject.toml) |
| 274 | pyzmq | [v27.3.0](https://github.com/zeromq/pyzmq/tree/1043d5b115521f8a5e4078b9ecf3a9e194c8dab1) | 2 | 1 | [1](https://github.com/zeromq/pyzmq/blob/1043d5b115521f8a5e4078b9ecf3a9e194c8dab1/.github/workflows/wheels.yml) · [2](https://github.com/zeromq/pyzmq/blob/1043d5b115521f8a5e4078b9ecf3a9e194c8dab1/pyproject.toml) |

## Paired wheel builds

Each stage shows stock first and specs second. RELRO cells count full, partial and absent in that order. The wheel-member counts cover binaries already present before repair, including first-party extensions. The graft counts cover new native members added under `.libs` by repair. The size change uses the repaired wheels. Import times are per-side medians in milliseconds and the final column is the median of per-pair percentage differences. The benchmark uses the same stock runtime for both wheels. CPython reported `sys.getdlopenflags() == 2` (`RTLD_NOW`) in every timed sample. The measurements cover the selected import under CPython's default loader mode. Applications that open shared libraries with `RTLD_LAZY` can see a different cost. The paired medians describe this run on a shared host. [Raw data](results.json)

| Project | Build | Project tests | Auditwheel | Wheel-member RELRO | Grafted RELRO | Size change, bytes | Import, ms | Paired change |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: |
| charset-normalizer | ok / ok | ok / ok | ok / ok | 0/2/0 → 2/0/0 | 0/0/0 → 0/0/0 | -48 (-0.019%) | 24.678 / 24.497 | +0.04% |
| pyyaml | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -39 (-0.005%) | 36.473 / 36.488 | -0.64% |
| cffi | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -46 (-0.021%) | 0.235 / 0.230 | -1.65% |
| numpy | ok / ok | ok / ok | ok / ok | 0/19/0 → 19/0/0 | 0/1/0 → 0/1/0 | -124 (-0.001%) | 161.054 / 160.412 | -0.03% |
| markupsafe | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -1 (-0.004%) | 6.318 / 6.274 | -0.88% |
| pandas | ok / ok | ok / ok | ok / ok | 0/45/0 → 45/0/0 | 0/0/0 → 0/0/0 | -824 (-0.007%) | 1108.720 / 1104.136 | +0.69% |
| pillow | ok / ok | ok / ok | ok / ok | 0/8/0 → 8/0/0 | 2/16/0 → 18/0/0 | -247 (-0.003%) | 34.472 / 37.988 | +0.46% |
| multidict | ok / ok | ok / ok | ok / ok | 0/2/0 → 2/0/0 | 0/0/0 → 0/0/0 | -3 (-0.001%) | 7.494 / 7.449 | +0.00% |
| yarl | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -49 (-0.042%) | 28.622 / 28.732 | +0.27% |
| aiohttp | ok / ok | fail / fail | ok / ok | 0/4/0 → 4/0/0 | 0/0/0 → 0/0/0 | -65 (-0.003%) | 270.216 / 270.983 | +0.26% |
| websockets | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -9 (-0.004%) | 20.585 / 20.352 | -1.18% |
| propcache | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -42 (-0.018%) | 3.865 / 3.911 | -0.37% |
| frozenlist | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -23 (-0.010%) | 3.002 / 2.942 | -0.54% |
| wrapt | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -8 (-0.003%) | 118.122 / 116.909 | -0.68% |
| lxml | ok / ok | ok / ok | ok / ok | 0/7/0 → 7/0/0 | 0/0/0 → 0/0/0 | -170 (-0.003%) | 14.608 / 14.578 | -1.50% |
| sqlalchemy | ok / ok | ok / ok | ok / ok | 0/8/0 → 8/0/0 | 0/0/0 → 0/0/0 | -196 (-0.004%) | 539.005 / 537.870 | +0.71% |
| scipy | ok / ok | ok / ok | ok / ok | 0/106/0 → 106/0/0 | 2/3/0 → 2/3/0 | -1,744 (-0.005%) | 523.318 / 523.492 | -0.23% |
| regex | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -5 (-0.001%) | 37.309 / 37.355 | -0.99% |
| psutil | ok / ok | fail / fail | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -13 (-0.008%) | 45.688 / 45.761 | +0.70% |
| coverage | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -7 (-0.003%) | 134.850 / 133.562 | -0.46% |
| uvloop | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | +9 (+0.000%) | 93.074 / 94.167 | +0.06% |
| httptools | ok / ok | ok / ok | ok / ok | 0/2/0 → 2/0/0 | 0/0/0 → 0/0/0 | -66 (-0.013%) | 4.630 / 4.659 | +1.07% |
| fonttools | ok / ok | ok / ok | ok / ok | 0/7/0 → 7/0/0 | 0/0/0 → 0/0/0 | -108 (-0.002%) | 285.374 / 280.620 | -1.74% |
| tomli | ok / ok | ok / ok | ok / ok | 0/5/0 → 5/0/0 | 0/0/0 → 0/0/0 | -89 (-0.026%) | 1.570 / 1.573 | +0.35% |
| msgpack | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -32 (-0.007%) | 3.182 / 3.161 | -0.34% |
| psycopg2-binary | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 11/5/0 → 11/5/0 | -43 (-0.001%) | 18.462 / 18.598 | +0.35% |
| tiktoken | ok / ok | ok / ok | ok / ok | 1/0/0 → 1/0/0 | 0/0/0 → 0/0/0 | +0 (+0.000%) | 20.827 / 21.874 | +0.92% |
| psycopg-binary | ok / ok | ok / ok | ok / ok | 0/2/0 → 2/0/0 | 4/10/0 → 4/10/0 | +99 (+0.003%) | 256.442 / 255.673 | -0.09% |
| scikit-learn | ok / ok | ok / ok | ok / ok | 0/68/0 → 68/0/0 | 1/0/0 → 1/0/0 | -1,653 (-0.017%) | 915.485 / 907.231 | -1.56% |
| matplotlib | ok / ok | ok / ok | ok / ok | 0/8/0 → 8/0/0 | 0/0/0 → 0/0/0 | -64 (-0.001%) | 515.419 / 520.822 | +1.05% |
| zstandard | ok / ok | ok / ok | ok / ok | 0/2/0 → 2/0/0 | 0/0/0 → 0/0/0 | -26 (-0.000%) | 3.153 / 3.089 | -0.33% |
| kiwisolver | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -34 (-0.003%) | 2.949 / 2.813 | -0.82% |
| contourpy | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -18 (-0.005%) | 185.095 / 174.511 | +0.79% |
| librt | ok / ok | ok / ok | ok / ok | 0/7/0 → 0/7/0 | 0/0/0 → 0/0/0 | +0 (+0.000%) | 0.270 / 0.245 | -1.72% |
| chardet | ok / ok | ok / ok | ok / ok | 0/17/0 → 17/0/0 | 0/0/0 → 0/0/0 | -114 (-0.007%) | 28.185 / 28.106 | +0.79% |
| xxhash | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -11 (-0.002%) | 1.568 / 1.566 | +0.51% |
| asyncpg | ok / ok | ok / ok | ok / ok | 0/3/0 → 3/0/0 | 0/0/0 → 0/0/0 | -71 (-0.002%) | 150.439 / 144.930 | -1.49% |
| rapidfuzz | ok / ok | ok / ok | ok / ok | 0/8/0 → 8/0/0 | 0/0/0 → 0/0/0 | -193 (-0.006%) | 38.431 / 38.939 | -1.63% |
| tornado | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 0/0/0 → 0/0/0 | -12 (-0.002%) | 3.177 / 3.191 | -0.22% |
| pyzmq | ok / ok | ok / ok | ok / ok | 0/1/0 → 1/0/0 | 1/1/0 → 2/0/0 | -63 (-0.007%) | 27.318 / 27.084 | -0.09% |

Both lxml wheels passed the 2,035-test suite and one isolated external-document case. The tagged release leaves wheel tests disabled. The trial harness uses the checkout for fixtures and test modules and the installed wheel for lxml itself. [Harness](lxml_wheel_tests.py) · [Stock](logs/lxml-stock.log) · [Specs](logs/lxml-now.log)

Earlier lxml timings from paired repaired wheels had median import changes of +0.76%, +5.06%, +0.31%. [Archived timing samples](results.json)

The psycopg-binary timing uses a separate paired build from the same tag and images. The test results and wheel-size comparison use the original database-tested pair. The benchmark selects the binary backend through its companion `psycopg` package. Both replay wheels reproduced the corresponding RELRO counts. The rebuilt ELFs had different hashes. [Timing replay](logs/psycopg-binary-import-replay.json)

The timing-only rebuild invoked the database suite because the first test-skip setting had no effect in this cibuildwheel setup. Both repaired wheels were captured before the suite stopped at the missing `postgres` hostname. The database-backed pair passed on both images. [Stock timing rebuild](logs/psycopg-binary-stock-benchmark-rebuild.log) · [Specs timing rebuild](logs/psycopg-binary-now-benchmark-rebuild.log)

## Specs-side failures

- **aiohttp.** Matched root container permissions. The project's Linux CI command ran against both repaired wheels. The root container user can access the chmod-restricted test fixtures. Three static file and directory permission cases on each image received HTTP 200 or 404 where they expected 403. Each side passed the same 5,728 other tests. [Stock](logs/aiohttp-stock.log) · [Specs](logs/aiohttp-now.log)
- **psutil.** Matched host and CPU affinity failures. Both wheels passed repair and ABI3 audit. The original runs stopped because pytest 9.2.0 rejected `verbosity_subtests = "0"`. A pytest 8.4.2 constraint let the unchanged suite run. Both images then failed `test_interrupts` and `test_cpu_affinity`. The interrupt discrepancy is consistent with procps-ng 3.3.15's 32-bit counter wrapping. The values from `vmstat -s` were within 150 interrupts of the full `/proc/stat` counter modulo 2^32. The affinity test requests CPU 0, outside the lane's CPUs 4–7, and raises `ValueError: CPU number 0 is not eligible; choose between [4, 5, 6, 7]` on both images. [Stock](logs/psutil-stock.log) · [Specs](logs/psutil-now.log)

### Replayed failures

- **pillow.** The initial specs-side dependency setup failed with `fatal: unable to access 'https://code.videolan.org/videolan/dav1d.git/': The requested URL returned error: 502` before linking Pillow. Stock fetched dav1d 1.5.3 at b546257f770768b2c88258c533da38b91a06f737. The VideoLAN endpoint also returned 502 when queried independently. The successful retry used the GitHub mirror of that tag on both sides. [Earlier stock](logs/pillow-stock.log.attempt-2) · [Earlier specs](logs/pillow-now.log.attempt-2) · [Latest stock](logs/pillow-stock.log) · [Latest specs](logs/pillow-now.log)
- **websockets.** The original specs run failed `tests.sync.test_client.ClientTests.test_reconnect` with `AssertionError: 3 != 2`. The suite sets the same duration for the intentional server delay and `open_timeout`, so scheduling can change whether the first connection completes. Stock passed the original run. Both images passed the full 3,143-test replay and every isolated replay. The failure did not reproduce. [Earlier stock](logs/websockets-stock.log.attempt-2) · [Earlier specs](logs/websockets-now.log.attempt-2) · [Latest stock](logs/websockets-stock.log) · [Latest specs](logs/websockets-now.log)
- **Websockets reconnect replay.** The isolated test failed 0/30 times with stock and 0/30 times with the specs wheel. [Replay log](logs/websockets-benchmark.log)
- **uvloop.** The original specs-side run failed at `test_dns.Test_AIO_DNS.test_getaddrinfo_1` with `socket.gaierror: [Errno -2] Name or service not known` resolving example.com. The traceback is from CPython's `socket.getaddrinfo` comparator, before the uvloop call. Stock passed that run, and the unchanged retry passed on both images. [Earlier stock](logs/uvloop-stock.log.attempt-1) · [Earlier specs](logs/uvloop-now.log.attempt-1) · [Latest stock](logs/uvloop-stock.log) · [Latest specs](logs/uvloop-now.log)

### Initial workflow and test setup failures

- **cffi.** `ModuleNotFoundError: No module named 'pytest_pyodide'` The local translation of the upstream dependency setup left the libffi source tree in the project. The CFFI test command then collected libffi’s Emscripten tests. Restore upstream cleanup of the libffi source after installation on both sides.
- **numpy.** `ERROR: Could not open requirements file: [Errno 2] No such file or directory: '/project/requirements/wheel_test_requirements.txt'` The separate release config references a requirements filename absent from the selected release tag. Use the tagged source's own before-test path, requirements/test_requirements.txt, with the same test script.
- **markupsafe.** `runner 'uv-venv-lock-runner' for environment 'py3.13' is not available (plugin may not be installed)` The additional project tox suite requires tox-uv through its dev dependency group. The wheel release job itself has no test command. Install both tox and tox-uv in the cibuildwheel test environment.
- **pillow.** `wheels/multibuild/common_utils.sh: No such file or directory` The checked-out tree lacked Pillow's release submodules, so the dependency bootstrap missed the intended sources. Fetch the release submodules as the publishing workflow does.
- **aiohttp.** `Install submodules when building from git clone` The project’s preparation job initializes llhttp and generates its C sources and the Cython outputs before building the sdist. Initialize release submodules and run the project’s Node 18 and Cython preparation in a disposable stock container. The first paired builds and repairs succeeded. Both test environments lacked pip because the release config uses build[uv]. The follow-up uses uv pip, as in the project CI, to install the same test requirements.
- **frozenlist.** `Unknown enable group: cpython-freethreading.` The release config uses a group supported by cibuildwheel 3.2.0 and removed by 4.4.0. Use the project's cibuildwheel 3.2.0 on both sides.
- **lxml.** `ImportError: cannot import name 'etree' from 'lxml' (/project/src/lxml/__init__.py)` The commented-out wheel test in the tagged config adds the source directory before the installed wheel, then imports etree from the unbuilt source package. Both variants built and repaired normally. The upstream runner accepts --no-src, which prevents the checkout shadowing the installed wheel. The second replay used --no-src on both images. The installed wheel excludes lxml.html.tests, so the suite raised ModuleNotFoundError during collection. The wheel-aware harness adds the checkout's test packages to the installed package search paths and uses the source root for relative test fixtures. It runs the external-document case in a separate process because the original child invocation imports the unbuilt checkout.
- **psutil.** `ERROR: /project/pyproject.toml: config option 'verbosity_subtests' expects one of int | 'auto', got str: '0'` Pytest 9.2.0 rejects the tagged psutil configuration’s string setting. The failure happens while loading pytest options. Pass a pytest 8.4.2 constraint to the unchanged project test command so it reaches the Makefile's dependency install on both sides.
- **tomli.** `Build failed because a pure Python wheel was generated.` The upstream workflow runs its own use_setuptools.py before cibuildwheel and sets TOMLI_USE_MYPYC. Run the upstream preparation script and set its native-build switch on both sides.
- **scikit-learn.** `/project/build_tools/wheels/cibw_before_build.sh: line 12: RUNNER_OS: unbound variable` The source hook reads the GitHub Actions runner OS, which the release workflow passes to the container. Pass RUNNER_OS=Linux and the workflow’s Python hash seed to both builds. The tagged source config has no test dependencies. One intermediate stock run failed at pytest: command not found while the specs run received the missing dependencies. The final pair supplies the test dependencies to both images and runs the same script.
- **librt.** `Build failed because a pure Python wheel was generated.` The packaging checkout needs the release workflow’s Copy library content step to expose the extension sources. Run the repository’s cp -r lib-rt/* . preparation on both sides.
- **chardet.** `Build failed because a pure Python wheel was generated.` The release workflow supplies HATCH_BUILD_HOOK_ENABLE_MYPYC and HATCH_BUILD_HOOK_ENABLE_CUSTOM to the manylinux build. Enable both native hooks in both variants.
- **xxhash.** `cc1: fatal error: deps/xxhash/xxh_x86dispatch.c: No such file or directory` The C implementation lives in the upstream xxHash git submodule. Fetch the recursive release submodules as the publishing workflow does.
- **asyncpg.** `ValueError: 'asyncpg/pgproto/pgproto.pyx' doesn't match any files` The first checkout omitted the upstream pgproto git submodule that the release workflow requests. Fetch the recursive release submodules before making each variant.

The JSON retains each archived paired attempt, including its outcomes, error excerpts and logs. [Workflow replay notes](replay-notes.json) · [Archived attempts](results.json)

## Partial RELRO after the specs-image build

| Project | ELF | Provenance | Comparison with stock |
| --- | --- | --- | --- |
| numpy | `numpy.libs/libscipy_openblas64_-4b78795a.so` | grafted | Identical ELF bytes |
| scipy | `scipy.libs/libgfortran-040039e1-0352e75f.so.5.0.0` | grafted | Identical ELF bytes |
| scipy | `scipy.libs/libquadmath-96973f99-934c22de.so.0.0.0` | grafted | Identical ELF bytes |
| scipy | `scipy.libs/libscipy_openblas-5f890258.so` | grafted | Identical ELF bytes |
| psycopg2-binary | `psycopg2_binary.libs/libcrypto-23143df2.so.3` | grafted | Identical ELF bytes |
| psycopg2-binary | `psycopg2_binary.libs/liblber-21a9317f.so.2.0.200` | grafted | Identical ELF bytes |
| psycopg2-binary | `psycopg2_binary.libs/libldap-d6261561.so.2.0.200` | grafted | Identical ELF bytes |
| psycopg2-binary | `psycopg2_binary.libs/libpq-b54d7856.so.5.17` | grafted | Identical ELF bytes |
| psycopg2-binary | `psycopg2_binary.libs/libssl-797b9c34.so.3` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libcom_err-b041d4bd.so.3.0` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libcrypto-f0e17ec6.so.3` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libgssapi_krb5-1f7916c2.so.2.2` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libk5crypto-d30b95a9.so.3.1` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libkrb5-b752b6c1.so.3.3` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libkrb5support-c458d1fb.so.0.1` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/liblber-f59c3369.so.2.0.200` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libldap-823b46bf.so.2.0.200` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libpq-96c70c82.so.5.18` | grafted | Identical ELF bytes |
| psycopg-binary | `psycopg_binary.libs/libssl-6be5323a.so.3` | grafted | Identical ELF bytes |
| librt | `librt/base64.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |
| librt | `librt/internal.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |
| librt | `librt/random.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |
| librt | `librt/strings.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |
| librt | `librt/threading.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |
| librt | `librt/time.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |
| librt | `librt/vecs.cpython-313-x86_64-linux-gnu.so` | wheel member | Identical ELF bytes |

NumPy's OpenBLAS and SciPy's OpenBLAS, libgfortran and libquadmath came from the same prebuilt inputs in both variants and remained partial RELRO. All four grafts were byte-identical between the two trial wheels for their respective projects. SciPy also grafted the image's libgfortran and libquadmath, which were full RELRO in both variants. [NumPy stock](logs/numpy-stock.log) · [NumPy specs](logs/numpy-now.log) · [SciPy stock](logs/scipy-stock.log) · [SciPy specs](logs/scipy-now.log)

The Psycopg release workflows stage a cached libpq dependency tree before the cibuildwheel job. The trial regenerated each cache once using the pinned stock image and supplied its files read-only to both variants. The table records which of these independently linked libraries stayed partial. [psycopg2-binary dependency build](logs/psycopg2-binary-libpq-cache.log) · [psycopg-binary dependency build](logs/psycopg-binary-libpq-cache.log)

Tiktoken's Rust extension had full RELRO on both images. This matches rustc's target default for the GNU/Linux shared-library path. [Tiktoken stock](logs/tiktoken-stock.log) · [Tiktoken specs](logs/tiktoken-now.log) · [Rust toolchain measurements](../../reports/toolchain-matrix.md)

PyZMQ's grafted libzmq went from partial to full RELRO. Its `before-all` hook links libzmq inside each wheel image, so the GCC default reaches the dependency before auditwheel grafts it. The grafted libsodium already had full RELRO. [PyZMQ stock](logs/pyzmq-stock.log) · [PyZMQ specs](logs/pyzmq-now.log)

Pillow's eight extensions and 16 grafted libraries went from partial to full RELRO. Its dependency hook builds the grafts inside each image before repair. The other two grafts already had full RELRO. [Pillow stock](logs/pillow-stock.log) · [Pillow specs](logs/pillow-now.log)

All seven librt extension ELFs remained partial and were byte-identical across images. The tagged release config selects `CC=clang`. Both logs show `clang -shared` for all seven links. Clang bypasses the GCC driver specs. [librt config](https://github.com/mypyc/librt/blob/3d73c0d1b3214b185f5181c66cea9333803595c2/pyproject.toml) · [librt stock](logs/librt-stock.log) · [librt specs](logs/librt-now.log)

The matched graft count strips auditwheel's hash suffixes and compares paths that are unique in both wheels. The JSON retains exact names, hashes and GNU build IDs, including grafts with ambiguous normalized names. [Per-ELF results](results.json)

## Libraries in published wheels

48 partial-RELRO objects and 8 full-RELRO objects were found in `.libs` directories. Per-file records include paths, ELF hashes, GNU build IDs, needed libraries and SONAMEs. Folder placement alone leaves the origin unresolved. [Per-ELF results](results.json)

| Project | Partial in `.libs` | Files |
| --- | ---: | --- |
| numpy | 1 | `libscipy_openblas64_-4b78795a.so` |
| pillow | 16 | `libbrotlicommon-53534446.so.1.2.0`, `libbrotlidec-7e5462ba.so.1.2.0`, `libfreetype-57f805ba.so.6.20.6`, `libharfbuzz-fb49c9fc.so.0.61450.0`, `libjpeg-6dc8d115.so.62.4.0`, `liblcms2-88eaba2f.so.2.0.19`, `liblzma-de26b416.so.5.8.4`, `libopenjp2-e530e1bf.so.2.5.4`, `libpng16-1d1ba958.so.16.58.0`, `libsharpyuv-0066295b.so.0.1.2`, `libtiff-20b7e810.so.6.3.0`, `libwebp-51b0b3f7.so.7.2.0`, `libwebpdemux-9fe2abcc.so.2.0.17`, `libwebpmux-8fb1c9f6.so.3.1.2`, `libxcb-9065bb12.so.1.1.0`, `libzstd-40ad5e7e.so.1.5.7` |
| scipy | 3 | `libgfortran-040039e1-0352e75f.so.5.0.0`, `libquadmath-96973f99-934c22de.so.0.0.0`, `libscipy_openblas-5f890258.so` |
| psycopg2-binary | 14 | `libcom_err-2abe824b.so.2.1`, `libcrypto-fb8d5b21.so.3`, `libgssapi_krb5-497db0c6.so.2.2`, `libk5crypto-b1f99d5c.so.3.1`, `libkeyutils-dfe70bd6.so.1.5`, `libkrb5-fcafa220.so.3.3`, `libkrb5support-d0bcff84.so.0.1`, `liblber-2f335fb0.so.2.0.200`, `libldap-d3931cbf.so.2.0.200`, `libpcre-9513aab5.so.1.2.0`, `libpq-a17e3caa.so.5.17`, `libsasl2-84219a89.so.3.0.0`, `libselinux-0922c95c.so.1`, `libssl-8bd944e8.so.3` |
| psycopg-binary | 13 | `libcom_err-2abe824b.so.2.1`, `libcom_err-55c5739a.so.3.0`, `libcrypto-68d0580c.so.3`, `libgssapi_krb5-923083ce.so.2.2`, `libk5crypto-459efceb.so.3.1`, `libkeyutils-dfe70bd6.so.1.5`, `libkrb5-f18b4d11.so.3.3`, `libkrb5support-93fbab13.so.0.1`, `liblber-7b3e3cc5.so.2.0.200`, `libldap-fb847fea.so.2.0.200`, `libpq-2d6290c1.so.5.18`, `libsasl2-84219a89.so.3.0.0`, `libssl-aac218c3.so.3` |
| pyzmq | 1 | `libzmq-2f02442c.so.5.2.5` |

Four published grafts were traced to prebuilt input wheels. NumPy's OpenBLAS came from `scipy-openblas64` 0.3.34.237.2. SciPy's OpenBLAS, libgfortran and libquadmath came from `scipy-openblas32` 0.3.31.22.0. For all four files, the original library's SHA-256 prefix matches the suffix auditwheel uses in the published wheel. Three also share a GNU build ID. All four have partial RELRO in both their provider and consumer wheels. Auditwheel's copy and SONAME update preserve the existing binding policy on those objects. [Graft matches](openblas-provenance.json) · [Auditwheel graft implementation](https://github.com/pypa/auditwheel/blob/main/src/auditwheel/repair.py#L164-L192) · [NumPy build requirements](https://github.com/numpy/numpy/blob/afcbc6d21a88a7b59c5bfe115198e24ed51b3dae/requirements/ci_requirements.txt) · [SciPy build requirements](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/requirements/openblas.txt)

## Replaying the trial

The recorded inputs in `cohort.tsv`, `screening.jsonl` and `results.json` pin the projects used for this run. Run the following from the trial directory. Stage the image before starting any project lane.

```sh
mkdir -p tmp logs
export TMPDIR="$PWD/tmp"
export UV_CACHE_DIR="$TMPDIR/uv-cache"
uv venv --python python3.12 tmp/runner
uv venv --python python3.12 tmp/cibw-3.2.0
uv pip sync --python tmp/runner/bin/python logs/cibuildwheel-4.4.0-environment.txt
uv pip sync --python tmp/cibw-3.2.0/bin/python logs/cibuildwheel-3.2.0-environment.txt
nice -n 10 bash stage_image.sh
python3.12 -IB verify_probes.py > logs/probe-summary.json
nice -n 10 ../pipeline/.venv/bin/python -IB run_trial.py --lanes 3 $(awk 'NR>1 {print $1}' cohort.tsv)
python3.12 -IB report.py
python3.12 -IB cleanup_trial.py > logs/cleanup.log
python3.12 -IB report.py
```

The runner skips pairs that already have a recorded result. Use `--retry NAME` for each pair to repeat in the existing directory. Archive the evidence before doing a complete replay. The rebuild driver runs pinned checkout pairs in three four-CPU lanes. Its cibuildwheel wrapper copies the wheels immediately before and after the configured repair step so later wheel-test failures retain scan evidence. Cibuildwheel ran with `disable-host-mount: true`. [Image staging](stage_image.sh) · [Runner](run_trial.py) · [Cibuildwheel capture](cibw_capture.py) · [Workflow replays](replay-notes.json)

To reproduce the published-wheel reference independently, use the recorded screening inputs and run `nice -n 10 ../pipeline/.venv/bin/python -IB published.py`, followed by `nice -n 10 ../pipeline/.venv/bin/python -IB trace_openblas.py > openblas-provenance.json`. [Published-wheel fetcher](published.py) · [OpenBLAS trace](trace_openblas.py)

The launcher dependency versions are recorded for both cibuildwheel installations. Build dependencies follow the release configs and image tooling. Dependency resolution takes place independently for each isolated build. The import benchmark pins the second environment to the first environment's dependency versions. [Cibuildwheel 4.4.0](logs/cibuildwheel-4.4.0-environment.txt) · [Cibuildwheel 3.2.0](logs/cibuildwheel-3.2.0-environment.txt)

The benchmark uses 31 fresh-process pairs per project after one warmup per wheel, with the order randomized within each pair. The measured interval begins just before the selected import. The newest replays also record which native modules were mapped at the end of the import. [Benchmark runner](benchmark_pair.sh) · [Timing script](measure_import.py)

The wheel scan reads archive members by ELF magic and treats `PT_GNU_RELRO` plus `DT_BIND_NOW`, `DF_BIND_NOW` or `DF_1_NOW` as full RELRO. The published-wheel fetcher verifies PyPI's artifact SHA-256 and size and scans the downloaded packages as data. [Published-wheel fetcher](published.py) · [Wheel scanner](scan_wheel.py)

The trial cleanup removed the trial containers and image references and emptied `tmp/`. [Cleanup log](logs/cleanup.log)
