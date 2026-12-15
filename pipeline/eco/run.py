import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


PIPELINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PIPELINE), str(PIPELINE / 'eco')]

from archives import ARCHIVE_LIMIT, NATIVE_LIMIT, check_space, download_artifact, extract
from fetchlib import MAX_DATA, MIN_FREE
from sources import BUILDERS


TARGETS = dict.fromkeys(BUILDERS, 300) | {'conda-forge': 1000}


def read_rows(path):
    if path.exists():
        with path.open() as stream:
            yield from map(json.loads, stream)


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.new')
    with temp.open('w') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=True) + '\n')
    temp.replace(path)


def candidates(ecosystem, path):
    if not path.exists():
        check_space(path.parents[2])
        write_rows(path, BUILDERS[ecosystem]())
    rows = list(read_rows(path))
    print(f'{ecosystem}: {len(rows)} ranked artifact candidates', flush=True)
    return rows


def provenance(about):
    info = json.loads(about.get('about.json', '{}'))
    evidence = {}
    for name, contents in about.items():
        if not name.startswith('recipe/'):
            continue
        lines = []
        for line in contents.splitlines():
            if re.search(r'https?://|CFLAGS|CXXFLAGS|CPPFLAGS|LDFLAGS|RUSTFLAGS|CGO_|gcc|clang|rust|go-compiler|go-nocgo', line, re.I):
                if re.search(r'authorization|password|secret|token|credential|api.key', line, re.I):
                    continue
                lines.append(line.strip()[:400])
            if len(lines) == 70:
                break
        if lines:
            evidence[name] = lines
    return info, evidence


def scan(row, root, stage):
    result = subprocess.run([sys.executable, '-I', str(PIPELINE / 'scan.py'), '--ecosystem', 'pypi',
                             '--package=' + row['name'], '--version=' + row['version'],
                             '--artifact=' + row['artifact'], '--root', str(root), '--out-elf', str(stage / 'elf'),
                             '--out-libs', str(stage / 'libs')], capture_output=True, timeout=900)
    diagnostics = result.stderr.decode(errors='replace')
    if result.returncode or any(line.startswith(f'{root}/') for line in diagnostics.splitlines()):
        raise RuntimeError(f'scanner exited {result.returncode}: {diagnostics[:1200]}')
    from platforms import classify
    binaries = list(read_rows(stage / 'elf'))
    for binary in binaries:
        binary['ecosystem'] = row['ecosystem']
        binary['platform'] = classify(binary, row, root / binary['path'])
    libraries = [dict(item, ecosystem=row['ecosystem']) for item in read_rows(stage / 'libs')]
    return binaries, libraries


def process(row, states, data):
    try:
        with TemporaryDirectory(prefix=f'{row["ecosystem"]}-', dir=data / 'tmp') as directory:
            scratch = Path(directory)
            path = scratch / 'artifact'
            digest = download_artifact(row, path)
            root = scratch / 'payload'
            about = extract(row, path, root, data)
            binaries, libraries = scan(row, root, scratch)
            record = dict(row, archive_sha256=digest)
            if about:
                metadata, evidence = provenance(about)
                record['repository_url'] = metadata.get('dev_url') or metadata.get('home')
                record['build'] = dict(record['build'], recipe_evidence=evidence,
                                       conda_build_version=metadata.get('conda_build_version'),
                                       rattler_build_version=metadata.get('rattler_build_version'))
            return write_state(states, row, record, binaries, libraries)
    except Exception as error:
        print(f'{row["ecosystem"]} rank {row["rank"]} {row["name"]}: {type(error).__name__}: {error}', flush=True)
        return dict(status='error', error=f'{type(error).__name__}: {error}')


def write_state(states, row, record, binaries, libraries):
    status = 'native' if binaries else 'no-native'
    result = dict(status=status, artifact=record, binaries=len(binaries),
                  elf=sum(binary['format'] == 'elf' for binary in binaries),
                  loadable=sum(binary['format'] == 'elf' and binary.get('elf_type') in {'DYN', 'EXEC'}
                               and not binary['parse_error'] for binary in binaries))
    with TemporaryDirectory(prefix='stage-', dir=states) as directory:
        stage = Path(directory) / 'result'
        stage.mkdir()
        write_rows(stage / 'elf.jsonl', binaries)
        write_rows(stage / 'bundled_libs.jsonl', libraries)
        write_rows(stage / 'done.jsonl', [result])
        stage.replace(states / str(row['rank']))
    return result


def qualifies(result, ecosystem, states, rank):
    if result['status'] != 'native':
        return False
    if ecosystem != 'conda-forge':
        return bool(result['loadable'])
    if 'elf' in result:
        return bool(result['elf'])
    return any(binary['format'] == 'elf' for binary in read_rows(states / str(rank) / 'elf.jsonl'))


def publish(data, ecosystem, rows, states, statuses, target):
    sampled = []
    done = []
    errors = []
    for row in rows:
        rank = row['rank']
        result = statuses.get(rank)
        if result is None:
            break
        if result['status'] == 'error':
            errors.append({**row, 'error': result['error']})
        else:
            done.append(dict(result, artifact=row['artifact'], rank=rank, name=row['name'], url=row['url']))
            if qualifies(result, ecosystem, states, rank):
                sampled.append(result['artifact'])
        if len(sampled) == target:
            break
    output = states.parent
    write_rows(output / 'done.jsonl', done)
    write_rows(output / 'errors.jsonl', errors)
    write_rows(data / 'manifests' / 'eco' / f'{ecosystem}.jsonl', sampled)
    for name in ('elf.jsonl', 'bundled_libs.jsonl'):
        write_rows(output / name, (row for artifact in sampled for row in read_rows(states / str(artifact['rank']) / name)))
    return len(sampled), len(errors)


def census(data, ecosystem, rows, target, pool, workers):
    output = data / 'results' / 'eco' / ecosystem
    states = output / 'artifacts'
    states.mkdir(parents=True, exist_ok=True)
    statuses = {}
    tasks = {}
    submitted = resolved = native = last_publish = 0
    previous_size = sum(1 for _ in read_rows(data / 'manifests' / 'eco' / f'{ecosystem}.jsonl'))
    while True:
        while resolved < submitted and (result := statuses.get(rows[resolved]['rank'])) is not None:
            native += qualifies(result, ecosystem, states, rows[resolved]['rank'])
            resolved += 1
            if native == target:
                break
        finished = native == target or resolved == len(rows)
        if finished or (native >= previous_size and resolved - last_publish >= 40):
            count, errors = publish(data, ecosystem, rows, states, statuses, target)
            print(f'{ecosystem}: {count}/{target} packages, {resolved} inspected, {errors} unresolved', flush=True)
            last_publish = resolved
        if finished:
            for task in tasks:
                task.result()
            return
        qualified = sum(qualifies(result, ecosystem, states, rank) for rank, result in statuses.items())
        while submitted < len(rows) and len(tasks) < workers and qualified < target:
            row = rows[submitted]
            rank = row['rank']
            existing = next(read_rows(states / str(rank) / 'done.jsonl'), None)
            if existing:
                if any(existing['artifact'][field] != row[field] for field in ('url', 'integrity')):
                    raise ValueError(f'inconsistent artifact snapshot at {ecosystem} rank {rank}')
                statuses[rank] = existing
                qualified += qualifies(existing, ecosystem, states, rank)
            else:
                budget = min(row['size'], ARCHIVE_LIMIT) * 2 + NATIVE_LIMIT
                reserved = sum(amount for _, amount in tasks.values())
                required = reserved + budget
                if check_space(data) + required >= MAX_DATA or shutil.disk_usage(data).free - required < MIN_FREE:
                    if tasks:
                        break
                    raise RuntimeError('Artifact would exceed the data or free-space limit')
                tasks[pool.submit(process, row, states, data)] = rank, budget
            submitted += 1
        if tasks:
            ready, _ = wait(tasks, return_when=FIRST_COMPLETED)
            for task in ready:
                rank, _ = tasks.pop(task)
                statuses[rank] = task.result()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['index', 'scan', 'spot', 'report'])
    parser.add_argument('ecosystems', choices=tuple(BUILDERS), nargs='+')
    parser.add_argument('--data', default=PIPELINE.parent / 'data', type=Path)
    parser.add_argument('--reports', default=PIPELINE.parent / 'reports' / 'eco', type=Path)
    parser.add_argument('--workers', default=8, type=int, choices=range(1, 9))
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('--limit must be positive')
    data = args.data.resolve()
    (data / 'tmp').mkdir(parents=True, exist_ok=True)
    os.environ['TMPDIR'] = str(data / 'tmp')
    with (data / 'tmp' / 'conda-distro.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.phase == 'index':
            with ThreadPoolExecutor(min(args.workers, 5)) as pool:
                futures = {ecosystem: pool.submit(candidates, ecosystem, data / 'manifests' / 'eco' / '_candidates' / f'{ecosystem}.jsonl')
                           for ecosystem in dict.fromkeys(args.ecosystems)}
                failures = []
                for ecosystem, future in futures.items():
                    try:
                        future.result()
                    except Exception as error:
                        failures.append(f'{ecosystem}: {error}')
                if failures:
                    raise SystemExit('\n'.join(failures))
            return
        with ThreadPoolExecutor(args.workers) as pool:
            for ecosystem in dict.fromkeys(args.ecosystems):
                if args.phase == 'scan':
                    rows = candidates(ecosystem, data / 'manifests' / 'eco' / '_candidates' / f'{ecosystem}.jsonl')
                    census(data, ecosystem, rows, args.limit or TARGETS[ecosystem], pool, args.workers)
                else:
                    from reporting import report, spot
                    if args.phase == 'spot':
                        spot(data, ecosystem, pool)
                    else:
                        report(data, args.reports.resolve(), ecosystem, args.limit or TARGETS[ecosystem])


if __name__ == '__main__':
    main()
