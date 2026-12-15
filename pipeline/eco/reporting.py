from collections import Counter, defaultdict
import hashlib
import re
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path

from aggregate import compiler
from archives import check_space, download_artifact, extract
from run import read_rows, write_rows


FAMILIES = ('glibc', 'musl')
FORTIFY = ('unfortified', 'partial', 'fortified', 'not_applicable')
RELRO = ('none', 'partial', 'full')
FLAGS = (('Canary', 'canary'), ('BIND_NOW', 'bind_now'), ('NX', 'nx'),
         ('CET IBT', 'cet_ibt'), ('CET SHSTK', 'cet_shstk'))
LABELS = {'conda-forge': 'conda-forge', 'debian': 'Debian', 'ubuntu': 'Ubuntu', 'fedora': 'Fedora', 'alpine': 'Alpine'}
CONDA_FLAGS = ('https://github.com/conda-forge/ctng-compiler-activation-feedstock/blob/'
               '0c50ce4d7f23c6c2b4927735256db7110f1497d0/recipe/build_scripts.sh#L7-L46')


def load(data, ecosystem):
    output = data / 'results' / 'eco' / ecosystem
    manifest = list(read_rows(data / 'manifests' / 'eco' / f'{ecosystem}.jsonl'))
    if not manifest:
        raise ValueError(f'{ecosystem} has no sampled artifacts')
    return output, manifest, list(read_rows(output / 'elf.jsonl'))


def belongs(binary, family):
    return binary['platform'] in {f'x86-64 Linux {family}', f'x86-64 Linux {family} (package target)'}


def rate(count, denominator):
    if not denominator:
        return f'{count:,}/{denominator:,} (n/a)'
    return f'{count:,}/{denominator:,} ({count / denominator:.1%})'


def table(headers, rows):
    def line(values):
        return '| ' + ' | '.join(str(value).replace('|', r'\|').replace('\n', ' ') for value in values) + ' |'

    return '\n'.join([line(headers), line(['---'] * len(headers)), *(line(row) for row in rows)]) + '\n\n'


def package_fortify(binaries):
    statuses = {binary['fortify_status'] for binary in binaries}
    return next(status for status in FORTIFY if status in statuses)


def metrics(binaries, weights):
    groups = defaultdict(list)
    for binary in binaries:
        groups[binary['package']].append(binary)
    total = sum(weights[name] for name in groups)
    measure = []
    for name, field in FLAGS:
        measure.append((name, sum(bool(binary[field]) for binary in binaries),
                        {name for name, rows in groups.items() if all(row[field] for row in rows)}))
    for state in FORTIFY:
        measure.append(('FORTIFY ' + state.replace('_', ' '),
                        sum(binary['fortify_status'] == state for binary in binaries),
                        {name for name, rows in groups.items() if package_fortify(rows) == state}))
    checked = {'partial', 'fortified'}
    measure.append(('FORTIFY any checked import', sum(row['fortify_status'] in checked for row in binaries),
                    {name for name, rows in groups.items() if any(row['fortify_status'] in checked for row in rows)}))
    for state in RELRO:
        measure.append(('RELRO ' + state, sum(binary['relro'] == state for binary in binaries),
                        {name for name, rows in groups.items()
                         if min((row['relro'] for row in rows), key=RELRO.index) == state}))
    return table(('Protection', 'Binaries', 'Packages', 'Popularity weight'),
                 ((name, rate(binary_count, len(binaries)), rate(len(packages), len(groups)),
                   rate(sum(weights[pkg] for pkg in packages), total)) for name, binary_count, packages in measure))


def breakdown(binaries):
    languages = Counter(binary['language'] for binary in binaries)
    compilers = Counter()
    signatures = Counter()
    for binary in binaries:
        comments = set(binary['compiler_comments'])
        families = {result[0] for comment in comments if (result := compiler(comment))}
        compilers.update([' + '.join(sorted(families)) if families else ('Unrecognized' if comments else 'Absent')])
        signatures.update(comments)
    result = table(('Language (scanner evidence)', 'Binaries'),
                   ((name, rate(count, len(binaries))) for name, count in languages.most_common()))
    result += table(('Compiler families from `.comment`', 'Binaries'),
                    ((name, rate(count, len(binaries))) for name, count in compilers.most_common()))
    result += '<details>\n<summary>Exact .comment strings</summary>\n\n'
    result += table(('String', 'Binaries'), ((name, rate(count, len(binaries)))
                    for name, count in signatures.most_common()))
    return result + '</details>\n\n'


def check_readelf(artifact, binary, data):
    with TemporaryDirectory(prefix='readelf-', dir=data / 'tmp') as directory:
        temp = Path(directory)
        package = temp / 'artifact'
        download_artifact(artifact, package)
        root = temp / 'payload'
        extract(artifact, package, root, data)
        path = root / binary['path']
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != binary['sha256']:
                raise ValueError(f'Extracted ELF differs from scan for {artifact["name"]}/{binary["path"]}')
        result = subprocess.run(['readelf', '-W', '-l', '-d', '-s', '-n', str(path)],
                                capture_output=True, text=True, errors='replace', check=True).stdout
    stack = next((line for line in result.splitlines() if line.lstrip().startswith('GNU_STACK')), '')
    has_relro = any(line.lstrip().startswith('GNU_RELRO') for line in result.splitlines())
    has_now = any(('(FLAGS)' in line or '(FLAGS_1)' in line or '(BIND_NOW)' in line)
                  and re.search(r'\b(?:BIND_NOW|NOW)\b', line) for line in result.splitlines())
    note = ' '.join(line.split('feature:', 1)[1] for line in result.splitlines() if 'x86 feature:' in line)
    static_symbols = re.findall(r'\b(__stack_chk_(?:fail_local|fail|guard))\b', result)
    from scan import FORTIFIABLE, FORTIFY_OTHER, fortified_imports
    imports = set(re.findall(r'\b(?:FUNC|NOTYPE|IFUNC|<OS specific>: \d+)\s+\S+\s+\S+\s+UND\s+(\w+)',
                             result.split("Symbol table '.symtab'")[0]))
    checked = sorted(set(fortified_imports(imports)) | (imports & FORTIFY_OTHER))
    ordinary = imports & FORTIFIABLE
    fortify = ('partial' if ordinary else 'fortified') if checked else ('unfortified' if ordinary else 'not_applicable')
    relro = 'none' if not has_relro else ('full' if has_now else 'partial')
    observed = dict(canary=bool(static_symbols), relro=relro, bind_now=has_now,
                    nx=bool(stack) and not any('E' in column for column in stack.split()[6:-1]),
                    cet_ibt=bool(re.search(r'\bIBT\b', note)), cet_shstk=bool(re.search(r'\bSHSTK\b', note)),
                    fortify_status=fortify)
    return dict(package=artifact['name'], rank=artifact['rank'], artifact=artifact['artifact'], path=binary['path'],
                sha256=binary['sha256'], observed=observed,
                differences={key: {'readelf': value, 'scanner': binary[key]} for key, value in observed.items()
                             if value != binary[key]}, evidence={'stack': stack.strip(), 'cet': note,
                                                                'checked_imports': checked,
                                                                'ordinary_imports': sorted(ordinary)})


def spot(data, ecosystem, pool):
    output, manifest, binaries = load(data, ecosystem)
    check_space(data)
    groups = defaultdict(list)
    for binary in binaries:
        if belongs(binary, 'musl' if ecosystem == 'alpine' else 'glibc'):
            groups[binary['package']].append(binary)
    candidates = [row for row in manifest if row['name'] in groups and row['size'] <= 40_000_000]
    quantity = min(10, len(candidates))
    selected = [candidates[i * (len(candidates) - 1) // max(quantity - 1, 1)] for i in range(quantity)]

    def check(artifact):
        binary = min(groups[artifact['name']], key=lambda row: (row['size'], row['path']))
        try:
            return check_readelf(artifact, binary, data)
        except Exception as error:
            return dict(package=artifact['name'], artifact=artifact['artifact'], path=binary['path'],
                        sha256=binary['sha256'], error=f'{type(error).__name__}: {error}')

    records = list(pool.map(check, selected))
    write_rows(output / 'readelf.jsonl', records)
    completed = [row for row in records if 'observed' in row]
    print(f'{ecosystem}: {sum(not row["differences"] for row in completed)}/{len(completed)} readelf spot checks agree, '
          f'{len(records) - len(completed)} unresolved', flush=True)


def conda_exceptions(manifest, binaries, other_binaries):
    result = '## Compiler activation and exceptions\n\n'
    result += ('The Linux x86-64 GCC activation recipe sets `-fstack-protector-strong` in `CFLAGS` and `CXXFLAGS`, '
               '`-D_FORTIFY_SOURCE=2` in `CPPFLAGS`, and `-z relro -z now` in linker flags. A checked import provides '
               'evidence of a fortified call site. The numeric FORTIFY level and stack-protector mode require build evidence. '
               'Full RELRO here requires both GNU_RELRO and BIND_NOW. '
               f'[Compiler activation recipe]({CONDA_FLAGS})\n\n')
    possible = defaultdict(list)
    for binary in binaries:
        if binary['relro'] != 'full' or binary['fortify_status'] in {'unfortified', 'partial'} or not binary['canary']:
            possible[binary['package']].append(binary)
    result += f'{rate(len(possible), len({b["package"] for b in binaries}))} packages carry a loadable ELF with at least one of those marker gaps.\n\n'
    lines = []
    order = {name: index for index, name in enumerate(possible)}
    for name, rows in possible.items():
        tags = {item['language'] for binary in rows for item in binary['language_evidence']}
        tags |= {binary['language'] for binary in rows}
        for tag in tags & {'rust', 'go'}:
            example = next(binary for binary in rows if tag == binary['language'] or
                           any(item['language'] == tag for item in binary['language_evidence']))
            lines.append((tag, name, example['path'], example['canary'], example['fortify_status'], example['relro']))
    for tag in ('rust', 'go'):
        all_names = {row['package'] for row in binaries if row['language'] == tag or
                     any(item['language'] == tag for item in row['language_evidence'])}
        result += f'- {tag.capitalize()} evidence on a file with a marker gap in {rate(sum(row[0] == tag for row in lines), len(all_names))} tagged packages.\n'
    result += '\n'
    result += table(('Toolchain evidence', 'Package', 'Example file', 'Canary', 'FORTIFY', 'RELRO'),
                    sorted(lines, key=lambda row: (row[0], order[row[1]]))[:30])
    static = [binary for binary in other_binaries if binary['platform'] == 'x86-64 static or freestanding']
    if static:
        result += ('The static or freestanding x86-64 population also includes files with Go or Rust markers. '
                   'The absence of dynamic symbols or dynamic binding is expected for many static builds.\n\n')
        result += table(('Toolchain evidence', 'Static x86-64 files'),
                        ((tag.capitalize(), rate(sum(row['language'] == tag or any(
                            item['language'] == tag for item in row['language_evidence']) for row in static), len(static)))
                         for tag in ('go', 'rust')))
        examples = {}
        for binary in static:
            for item in binary['language_evidence']:
                if item['language'] in {'go', 'rust'}:
                    examples.setdefault((item['language'], binary['package']), binary['path'])
        result += table(('Toolchain evidence', 'Package', 'Static example file'),
                        ((tag, name, path) for (tag, name), path in sorted(examples.items())[:20]))
    recipes = []
    for artifact in manifest:
        if artifact['name'] not in possible:
            continue
        evidence = artifact['build'].get('recipe_evidence', {})
        for path, entries in evidence.items():
            for entry in entries:
                if re.search(r'https?://\S+(?:linux[-_]?(?:x64|amd64|x86_64)|manylinux|x86_64[-_]linux)[^\s]*\.(?:tar|zip|whl)'
                             r'|-fno-stack-protector|-U_FORTIFY_SOURCE|-D_FORTIFY_SOURCE=0|\bunset\s+(?:CPPFLAGS|CFLAGS|CXXFLAGS|LDFLAGS)\b'
                             r'|(?:^|\s)(?:CPPFLAGS|CFLAGS|CXXFLAGS|LDFLAGS)=[\x27\x22](?![^\x27\x22]*\$(?:\{)?(?:CPPFLAGS|CFLAGS|CXXFLAGS|LDFLAGS))', entry, re.I):
                    recipes.append((artifact['name'], path, entry))
    result += ('Packaged recipe lines below provide leads for file-level attribution. A platform-specific source URL can '
               'identify an upstream binary. A flag assignment shows a build intervention.\n\n')
    result += table(('Package with a marker gap', 'Recipe file', 'Observed line'), recipes[:45])
    for package, kind, member, evidence, description in (
        ('cudatoolkit', 'Repackaged upstream binaries', 'libcudart',
         'developer.download.nvidia.com',
         'The recipe retrieves NVIDIA’s CUDA installer. The distributed runtime library comes from that payload.'),
        ('tk', 'Build flag override', 'bin/wish', 'CFLAGS="-O3',
         'The packaged build script supplies its own `CFLAGS`.'),
        ('gh', 'Go toolchain', 'bin/gh',
         None, 'The scanner identifies Go code.'),
        ('uv', 'Rust toolchain', 'bin/uv',
         None, 'The scanner identifies Rust code.'),
    ):
        artifact = next((row for row in manifest if row['name'] == package), None)
        if evidence and (not artifact or not any(evidence in line for entries in
                artifact['build'].get('recipe_evidence', {}).values() for line in entries)):
            continue
        example = next((binary for binary in other_binaries if binary['package'] == package and
                        member in binary['path'] and binary['format'] == 'elf' and not binary['parse_error'] and
                        (evidence or any(item['language'] == kind.split()[0].lower() for item in binary['language_evidence']))), None)
        if example:
            result += (f'- **{kind} · `{package}`**. {description} `{example["path"]}` carries '
                       f'canary `{example["canary"]}`, FORTIFY `{example["fortify_status"]}`, and '
                       f'RELRO `{example["relro"]}`.\n')
    result += '\n'
    return result


def method(ecosystem):
    if ecosystem == 'conda-forge':
        return ('Anaconda Repocore’s channel-level `download_count` orders package names by cumulative counts across '
                'platforms. For each intersecting name, the main linux-64 channel index supplies the most recently '
                'timestamped artifact with a SHA-256. The first ranked artifacts containing ELF files enter the sample, '
                'including relocatables. Standalone static libraries stored as ar archives are outside the scanner’s formats. '
                'Feedstock recipes run in conda-forge CI, which builds or repackages the archives served to conda clients.')
    if ecosystem == 'ubuntu':
        return ('Ubuntu Popcon `by_inst` is from the Internet Archive capture on 2022-06-27. The live endpoint and later '
                'captures returned `Thanks!`. The historical ranking predates Ubuntu 24.04 and reflects participating older '
                'Ubuntu installations. It is intersected with the current Noble release, updates and security indexes. '
                'Ubuntu’s Launchpad build farm publishes the binary `.deb` files that APT retrieves.')
    if ecosystem == 'debian':
        return ('Debian Popcon `by_inst` ranks participating installations across Debian releases. The ranking is '
                'intersected with Bookworm release, updates and security indexes. Debian’s build farm publishes '
                'binary `.deb` files that APT retrieves.')
    if ecosystem == 'fedora':
        return ('Fedora Everything release and updates metadata feeds a popularity proxy. Each distinct package name '
                'contributes at most one vote per direct dependency provider, resolving named hard requirements against '
                'all matching `Provides` capabilities. Noarch packages contribute votes. This proxy matches capability '
                'names, including alternatives, and ignores dependency version constraints. Koji builds binary RPMs, '
                'and Bodhi publishes stable updates that DNF retrieves.')
    return ('Alpine `main` and `community` APKINDEX files feed a popularity proxy. Each distinct package name contributes '
            'at most one vote per direct dependency provider. The proxy matches names, command and shared-object '
            'capabilities, counts all matching providers, and ignores version constraints. Alpine’s build infrastructure '
            'runs abuild and publishes binary APKs to the stable mirrors for apk clients.')


def report(data, reports, ecosystem, target):
    output, manifest, binaries = load(data, ecosystem)
    manifest_by_name = {row['name']: row for row in manifest}
    if len(manifest_by_name) != len(manifest) or any(row['ecosystem'] != ecosystem or
            row['artifact'] != manifest_by_name[row['package']]['artifact'] for row in binaries):
        raise ValueError(f'{ecosystem} results and manifest do not reconcile')
    errors = list(read_rows(output / 'errors.jsonl'))
    done = list(read_rows(output / 'done.jsonl'))
    spot_attempts = list(read_rows(output / 'readelf.jsonl'))
    spots = [row for row in spot_attempts if 'observed' in row]
    first = manifest[0]
    name = (LABELS[ecosystem] + ' ' + first.get('release', '')).strip()
    weights = {row['name']: row['popularity'] for row in manifest}
    text = f'# {name} native hardening census\n\n'
    text += method(ecosystem) + '\n\n'
    text += f'Popularity snapshot date {first["popularity_date"]}. '
    text += ' · '.join(f'[Source {i}]({url})' for i, url in enumerate(first['popularity_source'].split(), 1)) + '\n\n'
    selected = {row['name'] for row in manifest}
    sampled_done = [row for row in done if row['name'] in selected]
    if len(sampled_done) != len(manifest) or sum(row['binaries'] for row in sampled_done) != len(binaries):
        raise ValueError(f'{ecosystem} completion records and binary rows do not reconcile')
    text += f'The sample includes {len(manifest):,}/{target:,} requested packages, with {len(binaries):,} native files. '
    text += f'{rate(len(errors), len(done) + len(errors))} ranked artifact attempts before the cutoff remain unresolved. '
    text += f'The candidate cutoff reached source rank {manifest[-1]["rank"]:,}. '
    if ecosystem != 'conda-forge':
        text += 'The 200 MB compressed-size cutoff applies before scanning. The sample requires a loadable ELF. '
    else:
        text += 'The native-file sample includes incidental non-ELF files recognized by the scanner. '
        text += 'The collector bounds expanded native payloads at 3 GB per archive. '
    text += f'{rate(len(done) - len(sampled_done), len(done) + len(errors))} inspected candidates had no qualifying native content. '
    text += 'Artifact links and integrity hashes are in the manifest.\n\n'
    inventory = Counter(binary['platform'] for binary in binaries)
    text += '## Native file inventory\n\n'
    text += table(('Population', 'Files'), ((platform, rate(count, len(binaries))) for platform, count in inventory.most_common()))
    other_platforms = Counter((binary['format'], binary['machine'] or 'unknown') for binary in binaries
                              if binary['format'] in {'pe', 'mach_o'})
    if other_platforms:
        text += table(('Non-ELF format', 'Machine', 'Files'),
                      ((kind, machine, rate(count, sum(other_platforms.values())))
                       for (kind, machine), count in other_platforms.most_common()))
    text += ('The headline covers x86-64 Linux glibc loadable ELF. The optional musl population uses the same measurements. '
             'An interpreter, needed library, SONAME or GLIBC symbol-version requirement supplies direct libc evidence. '
             'When those markers are inconclusive for shared objects, the repository target supplies the inference, shown separately '
             'in the inventory. Statically linked executables without a resolvable libc have their own inventory row. '
             'Package rows give every sampled package with a binary in the population one vote. Each binary’s package weight is '
             'counted once. Boolean protection requires the marker in every eligible binary in that package. Mixed packages use '
             'the weakest applicable FORTIFY category and weakest RELRO category. The “any checked import” row gives a package '
             'credit for a marker in any of its binaries. FORTIFY is inferred from checked and ordinary '
             'imports and on musl reflects the linked ABI. NX means a present non-executable GNU_STACK. CET counts GNU ELF '
             'property notes.\n\n')
    if ecosystem == 'alpine':
        text += ('Alpine uses musl. The FORTIFY columns measure visible checked imports. Inline checks can leave '
                 'ordinary imports and no checked wrapper, so these columns establish the observed import pattern. '
                 '[Scanner semantics](../scanner.md)\n\n')
    for family in FAMILIES:
        rows = [binary for binary in binaries if belongs(binary, family)]
        text += f'## x86-64 Linux {family}\n\n'
        text += f'{rate(len({row["package"] for row in rows}), len(manifest))} sampled packages and {rate(len(rows), len(binaries))} native files.\n\n'
        text += metrics(rows, weights)
        if rows:
            text += breakdown(rows)
        if ecosystem == 'conda-forge' and family == 'glibc':
            text += conda_exceptions(manifest, rows, binaries)
    text += '## Fresh readelf checks\n\n'
    text += (f'{rate(sum(not row["differences"] for row in spots), len(spots))} completed checks agree on every marker. '
             f'{len(spots)}/10 requested checks are recorded. The selected packages are spread evenly through the ranked '
             'sample after limiting fresh downloads to packages at most 40 MB. The smallest loadable binary in each package is '
             'checked.\n\n')
    text += table(('Package', 'File', 'Canary', 'FORTIFY', 'RELRO', 'NOW', 'NX', 'IBT', 'SHSTK', 'Discrepancies'),
                  ((row['package'], row['path'], row['observed']['canary'], row['observed']['fortify_status'],
                    row['observed']['relro'], row['observed']['bind_now'], row['observed']['nx'], row['observed']['cet_ibt'],
                    row['observed']['cet_shstk'], ', '.join(row['differences']) or '—') for row in spots))
    if len(spot_attempts) != len(spots):
        text += table(('Package', 'Unresolved check'), ((row['package'], row['error'])
                      for row in spot_attempts if 'error' in row))
    if errors:
        text += '## Unresolved candidates\n\n'
        text += table(('Source rank', 'Package', 'Error'), ((row['rank'], row['name'], row['error']) for row in errors))
    reports.mkdir(parents=True, exist_ok=True)
    (reports / f'{ecosystem}.md').write_text(text)
    print(f'{ecosystem}: {len(manifest)} packages, {len(binaries)} binaries, {len(spots)} readelf checks', flush=True)
