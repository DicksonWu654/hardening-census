# Replay

Use a Linux x64 Docker host and a writable checkout of the evidence directory. Use an empty .trial path and keep 85 GiB free on the host root filesystem. The source hashes, dependency version constraints and runtime floors are in inputs/sources.json and cohort.json. npm dependencies resolve during staging. Each source pair uses one install, and the runner records the resulting lockfile hash.

Keep the local node-gyp checkout on the candidate commit cited in RESULT.md. To recreate that checkout from upstream, check out the base commit in RESULT.md, apply patch.diff with git am, and name that directory node-gyp.

```sh
bash stage.sh
python3 run_trial.py host
docker exec npm-relro-wave3 python3 /evidence/scan_published.py
docker exec npm-relro-wave3 python3 /evidence/published_suites.py
```

The source runner accepts package IDs from cohort.json to run a subset. It uses two workers and three compile jobs per worker. It checks root free space before each source build, and pauses at the floor with its checks in the foreground. It removes each source build tree after recording the logs. If a source suite has a nonzero exit, inspect the build, suite and dlopen logs before classifying it as a linker regression.

Use lmdb--fast-v8 to prepare the ABI-tagged V8 build, or append --old-abi to a package ID to build against the earliest runtime's headers. For example, python3 -I run_trial.py host lmdb--fast-v8 re2--old-abi runs those two checks.

Run canvas--font-retry and node-liblzma--workspace-retry to reproduce the suite retries used in the summary. The first uses Mocha's longer per-test timeout. The second retrieves the published WASM and glue, regenerates its inline data, and builds the upstream workspace packages before running the existing suites.

The published runs use the exact npm or release asset listed in their JSON records. The runtime check opens each addon twice in fresh processes. The suite driver uses the project's existing suite and verifies that it loaded the chosen binary. Its eager run changes only the chosen addon's dlopen flags.

Recompute the report with python3 -B report.py after updating inputs/disk-status.json for the replay. After the runs finish, remove the trial container and .trial tree. Remove the pinned image if you pulled it for this trial.
