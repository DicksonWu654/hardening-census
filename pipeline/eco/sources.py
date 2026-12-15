import base64
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import gzip
import hashlib
import io
import json
import lzma
import re
import subprocess
import tarfile
from urllib.parse import quote, urlsplit
import xml.etree.ElementTree as ET

from fetchlib import read_json, request


CONDA = 'https://conda.anaconda.org/conda-forge/linux-64/'
ANACONDA = 'https://api.anaconda.org/repocore/channels/conda-forge/artifacts'
DEBIAN = 'https://deb.debian.org/debian/'
DEBIAN_SECURITY = 'https://deb.debian.org/debian-security/'
UBUNTU = 'https://archive.ubuntu.com/ubuntu/'
UBUNTU_SECURITY = 'https://security.ubuntu.com/ubuntu/'
UBUNTU_POP = 'https://web.archive.org/web/20220627175121id_/http://popcon.ubuntu.com/by_inst'
FEDORA = 'https://dl.fedoraproject.org/pub/fedora/linux/'
ALPINE = 'https://dl-cdn.alpinelinux.org/alpine/'
LIMIT = 200_000_000


def today():
    return datetime.now(UTC).date().isoformat()


def get(url, size=250_000_000):
    def read(response):
        data = response.read(size + 1)
        if len(data) > size:
            raise ValueError(f'metadata exceeds {size:,} bytes at {url}')
        return data

    return request(url, urlsplit(url).netloc, read)


def zstd(payload):
    return subprocess.run(['zstd', '-dc'], input=payload, capture_output=True, check=True).stdout


def chunks(inventory, separator):
    for block in inventory.split('\n\n'):
        yield dict(line.split(separator, 1) for line in block.splitlines()
                   if line and not line[0].isspace() and separator in line)


def artifact(ecosystem, rank, name, version, url, size, checksum, weight, metric, source, date,
             repository, build, **metadata):
    return dict(ecosystem=ecosystem, rank=rank, name=name, version=version,
                artifact=urlsplit(url).path.rsplit('/', 1)[-1], url=url, size=int(size),
                integrity=checksum, popularity=weight, popularity_metric=metric,
                popularity_source=source, popularity_date=date, repository_url=repository,
                build=build, **metadata)


def conda_repodata():
    records = json.loads(zstd(get(CONDA + 'repodata.json.zst')))
    latest = {}
    for section in ('packages', 'packages.conda'):
        for filename, entry in records[section].items():
            name = entry['name']
            key = (entry.get('timestamp', 0), entry.get('build_number', 0),
                   filename.endswith('.conda'), filename)
            if entry.get('sha256') and (name not in latest or key > latest[name][0]):
                latest[name] = key, filename, entry
    return latest


def conda_ranking():
    ranking = []
    seen = set()
    while len(ranking) < 3500:
        offset = len(ranking)
        url = f'{ANACONDA}?limit=50&sort=-download_count&offset={offset}'
        page = read_json(url, 'api.anaconda.org')['items']
        if not page:
            break
        for item in page:
            name = item['name']
            if name in seen:
                raise ValueError(f'Anaconda returned duplicate package {name} at offset {offset}')
            seen.add(name)
        ranking.extend(page)
        if len(ranking) % 500 == 0:
            print(f'conda-forge: fetched {len(ranking)} popularity entries', flush=True)
    if any(left["download_count"] < right["download_count"] for left, right in zip(ranking, ranking[1:])):
        raise ValueError("Anaconda pagination is no longer sorted by download count")
    return ranking


def conda():
    with ThreadPoolExecutor(2) as pool:
        repo = pool.submit(conda_repodata)
        popularity = pool.submit(conda_ranking)
        latest, ranking = repo.result(), popularity.result()
    rows = []
    for rank, item in enumerate(ranking, 1):
        name = item['name']
        if name not in latest:
            continue
        _, filename, entry = latest[name]
        rows.append(artifact('conda-forge', rank, name, entry['version'], CONDA + quote(filename),
                             entry['size'], {'sha256': entry['sha256']}, item['download_count'],
                             'Anaconda channel package download count (all platforms)', ANACONDA,
                             today(), None, {'system': 'conda-forge feedstock CI',
                                             'string': entry['build'],
                                             'number': entry['build_number'],
                                             'timestamp_ms': entry.get('timestamp')},
                             artifact_index=CONDA + 'repodata.json.zst',
                             dependencies=entry.get('depends', [])))
    return rows


def popcon(data):
    if data.startswith(b'\x1f\x8b'):
        data = gzip.decompress(data)
    text = data.decode()
    rows = []
    for line in text.splitlines():
        match = re.match(r'^\s*\d+\s+(\S+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', line)
        if match:
            rows.append((match[1].removesuffix(':amd64'), int(match[2])))
    if len(rows) < 1000:
        raise ValueError('Popcon response does not contain the ranking table')
    return rows


def apt(ecosystem):
    if ecosystem == 'debian':
        version, suite, security = '12', 'bookworm', 'bookworm-security'
        host, security_host = DEBIAN, DEBIAN_SECURITY
        components = ('main', 'contrib', 'non-free', 'non-free-firmware')
        source, date = 'https://popcon.debian.org/by_inst.gz', None
    else:
        version, suite, security = '24.04', 'noble', 'noble-security'
        host, security_host = UBUNTU, UBUNTU_SECURITY
        components = ('main', 'universe', 'restricted', 'multiverse')
        source, date = UBUNTU_POP, '2022-06-27'
    popularity_data = get(source, 60_000_000)
    if not date:
        header = gzip.decompress(popularity_data).split(b'\n', 12)
        match = re.search(rb'\d{4}-\d{2}-\d{2}', b'\n'.join(header[:12]))
        date = match[0].decode() if match else today()
    popularity = popcon(popularity_data)
    candidates = {name for name, _ in popularity}
    indexes = {}
    for base, pocket in ((host, suite), (security_host, security), (host, suite + '-updates')):
        release = get(f'{base}dists/{pocket}/Release').decode()
        hashes = release.split('\nSHA256:\n', 1)[-1].split('\nSHA512:', 1)[0]
        paths = {line.split()[-1] for line in hashes.splitlines() if len(line.split()) == 3}
        for component in components:
            path = f'{component}/binary-amd64/Packages.xz'
            if path not in paths:
                continue
            url = f'{base}dists/{pocket}/{path}'
            for entry in chunks(lzma.decompress(get(url)).decode(), ': '):
                name = entry.get('Package')
                if name not in candidates or entry.get('Architecture') != 'amd64':
                    continue
                if name in indexes:
                    previous = indexes[name][0]['Version']
                    if subprocess.run(['dpkg', '--compare-versions', entry['Version'], 'lt', previous]).returncode == 0:
                        continue
                indexes[name] = entry, base, url, pocket
    rows = []
    seen = set()
    for rank, (name, count) in enumerate(popularity, 1):
        if name in seen or name not in indexes:
            continue
        seen.add(name)
        entry, base, url, pocket = indexes[name]
        if int(entry['Size']) > LIMIT or name.endswith(('-dbgsym', '-dbg')):
            continue
        rows.append(artifact(ecosystem, rank, name, entry['Version'], base + quote(entry['Filename']),
                             entry['Size'], {'sha256': entry['SHA256']}, count, 'Popcon installed submissions',
                             source, date, entry.get('Homepage'),
                             {'system': f'{ecosystem.title()} build farm', 'source': entry.get('Source', name),
                              'pocket': pocket}, release=version, artifact_index=url))
    return rows


def dependency_counts(requirements, providers):
    counts = Counter()
    for name, dependencies in requirements.items():
        resolved = set().union(*(providers.get(dep, set()) for dep in dependencies))
        counts.update(resolved - {name})
    return counts


def fedora_primary(base):
    repomd = ET.fromstring(get(base + 'repodata/repomd.xml'))
    primary = repomd.find('./{*}data[@type="primary"]')
    url = base + primary.find('{*}location').attrib['href']
    payload = get(url)
    if hashlib.sha256(payload).hexdigest() != primary.findtext('{*}checksum'):
        raise ValueError(f'Fedora primary checksum does not match {url}')
    data = zstd(payload) if url.endswith('.zst') else gzip.decompress(payload)
    reader = ET.iterparse(io.BytesIO(data), events=('start', 'end'))
    _, root = next(reader)
    for event, pkg in reader:
        if event != 'end' or pkg.tag.rsplit('}', 1)[-1] != 'package':
            continue
        arch = pkg.findtext('{*}arch')
        if arch in {'x86_64', 'noarch'}:
            fmt = pkg.find('{*}format')
            ver = pkg.find('{*}version').attrib
            yield (pkg.findtext('{*}name'), arch, ver,
                   pkg.find('{*}size').attrib['package'], pkg.findtext('{*}checksum'),
                   base + quote(pkg.find('{*}location').attrib['href']), pkg.findtext('{*}url'),
                   fmt.findtext('{*}sourcerpm'), url,
                   {e.attrib['name'] for e in fmt.findall('./{*}requires/{*}entry')},
                   {e.attrib['name'] for e in fmt.findall('./{*}provides/{*}entry')})
        root.clear()


def rpm_version(row):
    version = row[2]
    segments = tuple((2, int(part)) if part.isdigit() else (0 if part == '~' else 1, part)
                     for part in re.findall(r'\d+|[a-zA-Z]+|[~^]', version['ver'] + '-' + version['rel']))
    return int(version.get('epoch', 0)), segments, row[5]


def fedora():
    release_index = FEDORA + 'releases/'
    version = str(max(map(int, re.findall(rb'href="(\d+)/"', get(release_index)))))
    bases = (f'{FEDORA}releases/{version}/Everything/x86_64/os/',
             f'{FEDORA}updates/{version}/Everything/x86_64/')
    packages = {}
    for base in bases:
        current = {}
        for row in fedora_primary(base):
            key = row[:2]
            if key not in current or rpm_version(row) > rpm_version(current[key]):
                current[key] = row
        packages.update(current)
    requires = defaultdict(set)
    provides = defaultdict(set)
    for row in packages.values():
        requires[row[0]].update(name for name in row[-2] if not name.startswith('rpmlib('))
        for capability in row[-1] | {row[0]}:
            provides[capability].add(row[0])
    weights = dependency_counts(requires, provides)
    source = ' '.join(base + 'repodata/repomd.xml' for base in bases)
    rows = []
    candidates = sorted((row for row in packages.values() if row[1] == 'x86_64'),
                        key=lambda row: (-weights[row[0]], row[0]))
    for rank, (name, _, ver, size, checksum, url, home, srpm, index, _, _) in enumerate(candidates, 1):
        if int(size) > LIMIT or name.endswith(('-debuginfo', '-debugsource')):
            continue
        version_string = f"{ver['ver']}-{ver['rel']}"
        if ver.get('epoch', '0') != '0':
            version_string = f"{ver['epoch']}:{version_string}"
        rows.append(artifact('fedora', rank, name, version_string, url, size, {'sha256': checksum},
                             weights[name], 'distinct direct reverse-dependent package names',
                             source, today(), home, {'system': 'Fedora Koji build farm', 'source': srpm},
                             release=version, artifact_index=index))
    return rows


def alpine():
    info = get(ALPINE + 'latest-stable/releases/x86_64/latest-releases.yaml')
    release = re.search(rb'^  branch: (v\d+\.\d+)$', info, re.M)[1].decode()
    indexes = {part: f'{ALPINE}{release}/{part}/x86_64/APKINDEX.tar.gz'
               for part in ('main', 'community')}
    packages = {}
    for part, url in indexes.items():
        with tarfile.open(fileobj=io.BytesIO(get(url)), mode='r:gz', ignore_zeros=True) as archive:
            for entry in chunks(archive.extractfile('APKINDEX').read().decode(), ':'):
                if entry.get('P') and entry['P'] not in packages:
                    packages[entry['P']] = entry, part
    provides = defaultdict(set)
    requires = {}
    for name, (entry, _) in packages.items():
        requires[name] = {re.split('[=<>~]', dep, 1)[0] for dep in entry.get('D', '').split()
                          if not dep.startswith('!')}
        for spec in [name, *entry.get('p', '').split()]:
            provides[re.split('[=<>~]', spec, 1)[0]].add(name)
    weights = dependency_counts(requires, provides)
    rows = []
    for rank, name in enumerate(sorted(packages, key=lambda name: (-weights[name], name)), 1):
        entry, part = packages[name]
        if entry.get('A') != 'x86_64' or int(entry['S']) > LIMIT or name.endswith('-dbg'):
            continue
        if not entry['C'].startswith('Q1'):
            raise ValueError(f'Unexpected APK checksum encoding for {name}')
        version = entry['V']
        url = indexes[part].rsplit('/', 1)[0] + '/' + quote(f'{name}-{version}.apk')
        source = f'https://gitlab.alpinelinux.org/alpine/aports/-/tree/{entry["c"]}/{part}/{entry["o"]}'
        rows.append(artifact('alpine', rank, name, version, url, entry['S'],
                             {'apk_control_sha1': base64.b64decode(entry['C'][2:]).hex()}, weights[name],
                             'distinct direct reverse-dependent package names', ' '.join(indexes.values()), today(),
                             entry.get('U'), {'system': 'Alpine builders', 'source': source},
                             release=release, artifact_index=indexes[part]))
    return rows


BUILDERS = {'conda-forge': conda, 'debian': lambda: apt('debian'), 'ubuntu': lambda: apt('ubuntu'),
            'fedora': fedora, 'alpine': alpine}
