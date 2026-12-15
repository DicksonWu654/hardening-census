from elftools.elf.elffile import ELFFile


def classify(binary, artifact, path):
    if binary['parse_error']:
        return 'parse-error'
    if binary['format'] != 'elf':
        return binary['format']
    if binary['elf_type'] not in {'EXEC', 'DYN'}:
        return f"ELF {binary['elf_type']} {binary['machine']}"
    if binary['machine'] != 'EM_X86_64':
        return f"ELF {binary['machine']}"
    with path.open('rb') as stream:
        elf = ELFFile(stream)
        if elf.elfclass != 64:
            return 'x86-64 ELF32'
        if elf['e_ident']['EI_OSABI'] not in {'ELFOSABI_SYSV', 'ELFOSABI_LINUX', 'ELFOSABI_GNU'}:
            return "x86-64 " + elf['e_ident']['EI_OSABI']
        interp = next((seg.get_interp_name() for seg in elf.iter_segments() if seg['p_type'] == 'PT_INTERP'), '')
        dependencies = binary['needed'] + [interp.rsplit('/', 1)[-1], binary.get('soname') or '']
        if any(name.startswith(('ld-musl', 'libc.musl')) for name in dependencies):
            return 'x86-64 Linux musl'
        if any(name.startswith('ld-linux') or name == 'libc.so.6' for name in dependencies):
            return 'x86-64 Linux glibc'
        if any(name.startswith(('ld-elf', 'ld-android')) or name == 'libc.so.7' for name in dependencies):
            return 'x86-64 other OS/libc'
        version_table = elf.get_section_by_name('.gnu.version_r')
        if hasattr(version_table, 'iter_versions') and any(aux.name.startswith('GLIBC_')
                for _, versions in version_table.iter_versions() for aux in versions):
            return 'x86-64 Linux glibc'
        if not dependencies[:-2] and not interp and not binary['is_shared_object']:
            return 'x86-64 static or freestanding'
        if artifact['ecosystem'] == 'alpine':
            return 'x86-64 Linux musl (package target)'
        return 'x86-64 Linux glibc (package target)'
