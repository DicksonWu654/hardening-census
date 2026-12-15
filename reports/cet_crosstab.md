# PyPI CET shadow-stack cross-tab

I counted projects in frozen `data/results/packages.jsonl` with `ecosystem == "pypi"`, `binary_count > 0` and `bundled.binary_count > 0`. One row represents one project in the selected x86-64 manylinux wheel population. `cet_shstk_all=true` means every eligible file in the group carries the GNU shadow-stack property. `false` means at least one eligible file lacks it.

| First-party `cet_shstk_all` | Bundled false | Bundled true | Total |
| --- | ---: | ---: | ---: |
| false | 107 | 48 | 155 |
| true | 0 | 0 | 0 |
| Total | 107 | 48 | 155 |

In 107 projects (69.03%), at least one first-party file and at least one bundled file lacked the marker. In 48 (30.97%), all bundled files carried it and at least one first-party file lacked it. Two bundled-only projects are outside the cross-tab.

Ownership is inferred from archive layout and supporting metadata. The count covers the selected wheels, all eligible languages and file properties at the time of the scan. An unmarked file may never load. The marker alone cannot establish whether shadow stacks are enforced or whether an import succeeds. That requires the loader, interpreter, hardware and actual load path, including a run with another thread active.

From the extracted release root, run `python3 -I -B pipeline/reproduce.py cet`. The input SHA-256 is `79a0477b9c8eae5dd88e2d65b4eabd6311ac3741cab2902e1c133ac9b0926c6f`.
