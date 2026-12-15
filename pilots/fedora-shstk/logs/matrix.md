| Runtime | Case | Setting | Threads | Before | Import | After | Result |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| stock | interpreter | unset | 1 | 0 | 0 | 0 | OK |
| stock | interpreter | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | interpreter | off | 1 | 0 | 0 | 0 | OK |
| stock | interpreter | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | interpreter | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | interpreter | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | interpreter | on | 1 | 0 | 0 | 0 | OK |
| stock | interpreter | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | interpreter | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | interpreter | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | interpreter | permissive +hwcaps | 1 | S | S | S | OK |
| stock | interpreter | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | interpreter | on +hwcaps | 1 | S | S | S | OK |
| stock | interpreter | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | msgpack-published | unset | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-published | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-published | off | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-published | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-published | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | msgpack-published | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | msgpack-published | on | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-published | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-published | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-published | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-published | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | msgpack-published | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| stock | msgpack-published | on +hwcaps | 1 | S | S | S | OK |
| stock | msgpack-published | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | markupsafe | unset | 1 | 0 | 0 | 0 | OK |
| stock | markupsafe | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | markupsafe | off | 1 | 0 | 0 | 0 | OK |
| stock | markupsafe | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | markupsafe | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | markupsafe | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | markupsafe | on | 1 | 0 | 0 | 0 | OK |
| stock | markupsafe | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | markupsafe | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | markupsafe | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | markupsafe | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | markupsafe | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_speedups.cpython-314-x86_64-linux-gnu.so) |
| stock | markupsafe | on +hwcaps | 1 | S | S | S | OK |
| stock | markupsafe | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | greenlet | unset | 1 | 0 | 0 | 0 | OK |
| stock | greenlet | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | greenlet | off | 1 | 0 | 0 | 0 | OK |
| stock | greenlet | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | greenlet | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | greenlet | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | greenlet | on | 1 | 0 | 0 | 0 | OK |
| stock | greenlet | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | greenlet | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | greenlet | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | greenlet | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | greenlet | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_greenlet.cpython-314-x86_64-linux-gnu.so) |
| stock | greenlet | on +hwcaps | 1 | S | S | — | SIGSEGV |
| stock | greenlet | on +hwcaps | 2 | S/S | S/S | — | SIGSEGV |
| stock | numpy-published | unset | 1 | 0 | 0 | 0 | OK |
| stock | numpy-published | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-published | off | 1 | 0 | 0 | 0 | OK |
| stock | numpy-published | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-published | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | numpy-published | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | numpy-published | on | 1 | 0 | 0 | 0 | OK |
| stock | numpy-published | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-published | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | numpy-published | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-published | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | numpy-published | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| stock | numpy-published | on +hwcaps | 1 | S | S | S | OK |
| stock | numpy-published | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | openblas-published | unset | 1 | 0 | 0 | 0 | OK |
| stock | openblas-published | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-published | off | 1 | 0 | 0 | 0 | OK |
| stock | openblas-published | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-published | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | openblas-published | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | openblas-published | on | 1 | 0 | 0 | 0 | OK |
| stock | openblas-published | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-published | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | openblas-published | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-published | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | openblas-published | permissive +hwcaps | 2 | S/S | — | S/S | OSError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| stock | openblas-published | on +hwcaps | 1 | S | S | S | OK |
| stock | openblas-published | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | msgpack-builder-stock | unset | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-builder-stock | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-builder-stock | off | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-builder-stock | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-builder-stock | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | msgpack-builder-stock | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | msgpack-builder-stock | on | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-builder-stock | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-builder-stock | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-builder-stock | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-builder-stock | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | msgpack-builder-stock | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| stock | msgpack-builder-stock | on +hwcaps | 1 | S | S | S | OK |
| stock | msgpack-builder-stock | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | msgpack-cet | unset | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-cet | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-cet | off | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-cet | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-cet | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | msgpack-cet | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | msgpack-cet | on | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-cet | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-cet | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | msgpack-cet | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | msgpack-cet | permissive +hwcaps | 1 | S | S | S | OK |
| stock | msgpack-cet | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | msgpack-cet | on +hwcaps | 1 | S | S | S | OK |
| stock | msgpack-cet | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | numpy-firstparty | unset | 1 | 0 | 0 | 0 | OK |
| stock | numpy-firstparty | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-firstparty | off | 1 | 0 | 0 | 0 | OK |
| stock | numpy-firstparty | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-firstparty | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | numpy-firstparty | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | numpy-firstparty | on | 1 | 0 | 0 | 0 | OK |
| stock | numpy-firstparty | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-firstparty | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | numpy-firstparty | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-firstparty | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| stock | numpy-firstparty | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| stock | numpy-firstparty | on +hwcaps | 1 | S | S | S | OK |
| stock | numpy-firstparty | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | numpy-dependency | unset | 1 | 0 | 0 | 0 | OK |
| stock | numpy-dependency | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-dependency | off | 1 | 0 | 0 | 0 | OK |
| stock | numpy-dependency | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-dependency | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | numpy-dependency | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | numpy-dependency | on | 1 | 0 | 0 | 0 | OK |
| stock | numpy-dependency | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-dependency | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | numpy-dependency | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | numpy-dependency | permissive +hwcaps | 1 | S | S | S | OK |
| stock | numpy-dependency | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | numpy-dependency | on +hwcaps | 1 | S | S | S | OK |
| stock | numpy-dependency | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | openblas-dependency | unset | 1 | 0 | 0 | 0 | OK |
| stock | openblas-dependency | unset | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-dependency | off | 1 | 0 | 0 | 0 | OK |
| stock | openblas-dependency | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-dependency | permissive | 1 | 0 | 0 | 0 | OK (invalid permissive control) |
| stock | openblas-dependency | permissive | 2 | 0/0 | 0/0 | 0/0 | OK (invalid permissive control) |
| stock | openblas-dependency | on | 1 | 0 | 0 | 0 | OK |
| stock | openblas-dependency | on | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-dependency | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| stock | openblas-dependency | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| stock | openblas-dependency | permissive +hwcaps | 1 | S | S | S | OK |
| stock | openblas-dependency | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| stock | openblas-dependency | on +hwcaps | 1 | S | S | S | OK |
| stock | openblas-dependency | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | interpreter | unset | 1 | S | S | S | OK |
| copr | interpreter | unset | 2 | S/S | S/S | S/S | OK |
| copr | interpreter | off | 1 | 0 | 0 | 0 | OK |
| copr | interpreter | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | interpreter | permissive | 1 | S | S | S | OK |
| copr | interpreter | permissive | 2 | S/S | S/S | S/S | OK |
| copr | interpreter | on | 1 | S | S | S | OK |
| copr | interpreter | on | 2 | S/S | S/S | S/S | OK |
| copr | interpreter | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | interpreter | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | interpreter | permissive +hwcaps | 1 | S | S | S | OK |
| copr | interpreter | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | interpreter | on +hwcaps | 1 | S | S | S | OK |
| copr | interpreter | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-published | unset | 1 | S | 0 | 0 | OK |
| copr | msgpack-published | unset | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| copr | msgpack-published | off | 1 | 0 | 0 | 0 | OK |
| copr | msgpack-published | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | msgpack-published | permissive | 1 | S | 0 | 0 | OK |
| copr | msgpack-published | permissive | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| copr | msgpack-published | on | 1 | S | S | S | OK |
| copr | msgpack-published | on | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-published | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | msgpack-published | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | msgpack-published | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | msgpack-published | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| copr | msgpack-published | on +hwcaps | 1 | S | S | S | OK |
| copr | msgpack-published | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | markupsafe | unset | 1 | S | 0 | 0 | OK |
| copr | markupsafe | unset | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_speedups.cpython-314-x86_64-linux-gnu.so) |
| copr | markupsafe | off | 1 | 0 | 0 | 0 | OK |
| copr | markupsafe | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | markupsafe | permissive | 1 | S | 0 | 0 | OK |
| copr | markupsafe | permissive | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_speedups.cpython-314-x86_64-linux-gnu.so) |
| copr | markupsafe | on | 1 | S | S | S | OK |
| copr | markupsafe | on | 2 | S/S | S/S | S/S | OK |
| copr | markupsafe | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | markupsafe | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | markupsafe | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | markupsafe | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_speedups.cpython-314-x86_64-linux-gnu.so) |
| copr | markupsafe | on +hwcaps | 1 | S | S | S | OK |
| copr | markupsafe | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | greenlet | unset | 1 | S | 0 | 0 | OK |
| copr | greenlet | unset | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_greenlet.cpython-314-x86_64-linux-gnu.so) |
| copr | greenlet | off | 1 | 0 | 0 | 0 | OK |
| copr | greenlet | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | greenlet | permissive | 1 | S | 0 | 0 | OK |
| copr | greenlet | permissive | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_greenlet.cpython-314-x86_64-linux-gnu.so) |
| copr | greenlet | on | 1 | S | S | — | SIGSEGV |
| copr | greenlet | on | 2 | S/S | S/S | — | SIGSEGV |
| copr | greenlet | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | greenlet | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | greenlet | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | greenlet | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_greenlet.cpython-314-x86_64-linux-gnu.so) |
| copr | greenlet | on +hwcaps | 1 | S | S | — | SIGSEGV |
| copr | greenlet | on +hwcaps | 2 | S/S | S/S | — | SIGSEGV |
| copr | numpy-published | unset | 1 | S | 0 | 0 | OK |
| copr | numpy-published | unset | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | numpy-published | off | 1 | 0 | 0 | 0 | OK |
| copr | numpy-published | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | numpy-published | permissive | 1 | S | 0 | 0 | OK |
| copr | numpy-published | permissive | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | numpy-published | on | 1 | S | S | S | OK |
| copr | numpy-published | on | 2 | S/S | S/S | S/S | OK |
| copr | numpy-published | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | numpy-published | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | numpy-published | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | numpy-published | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | numpy-published | on +hwcaps | 1 | S | S | S | OK |
| copr | numpy-published | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | openblas-published | unset | 1 | S | 0 | 0 | OK |
| copr | openblas-published | unset | 2 | S/S | — | S/S | OSError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | openblas-published | off | 1 | 0 | 0 | 0 | OK |
| copr | openblas-published | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | openblas-published | permissive | 1 | S | 0 | 0 | OK |
| copr | openblas-published | permissive | 2 | S/S | — | S/S | OSError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | openblas-published | on | 1 | S | S | S | OK |
| copr | openblas-published | on | 2 | S/S | S/S | S/S | OK |
| copr | openblas-published | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | openblas-published | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | openblas-published | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | openblas-published | permissive +hwcaps | 2 | S/S | — | S/S | OSError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | openblas-published | on +hwcaps | 1 | S | S | S | OK |
| copr | openblas-published | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-builder-stock | unset | 1 | S | 0 | 0 | OK |
| copr | msgpack-builder-stock | unset | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| copr | msgpack-builder-stock | off | 1 | 0 | 0 | 0 | OK |
| copr | msgpack-builder-stock | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | msgpack-builder-stock | permissive | 1 | S | 0 | 0 | OK |
| copr | msgpack-builder-stock | permissive | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| copr | msgpack-builder-stock | on | 1 | S | S | S | OK |
| copr | msgpack-builder-stock | on | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-builder-stock | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | msgpack-builder-stock | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | msgpack-builder-stock | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | msgpack-builder-stock | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (_cmsgpack.cpython-314-x86_64-linux-gnu.so) |
| copr | msgpack-builder-stock | on +hwcaps | 1 | S | S | S | OK |
| copr | msgpack-builder-stock | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-cet | unset | 1 | S | S | S | OK |
| copr | msgpack-cet | unset | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-cet | off | 1 | 0 | 0 | 0 | OK |
| copr | msgpack-cet | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | msgpack-cet | permissive | 1 | S | S | S | OK |
| copr | msgpack-cet | permissive | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-cet | on | 1 | S | S | S | OK |
| copr | msgpack-cet | on | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-cet | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | msgpack-cet | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | msgpack-cet | permissive +hwcaps | 1 | S | S | S | OK |
| copr | msgpack-cet | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | msgpack-cet | on +hwcaps | 1 | S | S | S | OK |
| copr | msgpack-cet | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | numpy-firstparty | unset | 1 | S | 0 | 0 | OK |
| copr | numpy-firstparty | unset | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | numpy-firstparty | off | 1 | 0 | 0 | 0 | OK |
| copr | numpy-firstparty | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | numpy-firstparty | permissive | 1 | S | 0 | 0 | OK |
| copr | numpy-firstparty | permissive | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | numpy-firstparty | on | 1 | S | S | S | OK |
| copr | numpy-firstparty | on | 2 | S/S | S/S | S/S | OK |
| copr | numpy-firstparty | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | numpy-firstparty | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | numpy-firstparty | permissive +hwcaps | 1 | S | 0 | 0 | OK |
| copr | numpy-firstparty | permissive +hwcaps | 2 | S/S | — | S/S | ImportError, SHSTK refusal (libscipy_openblas64_-4b78795a.so) |
| copr | numpy-firstparty | on +hwcaps | 1 | S | S | S | OK |
| copr | numpy-firstparty | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | numpy-dependency | unset | 1 | S | S | S | OK |
| copr | numpy-dependency | unset | 2 | S/S | S/S | S/S | OK |
| copr | numpy-dependency | off | 1 | 0 | 0 | 0 | OK |
| copr | numpy-dependency | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | numpy-dependency | permissive | 1 | S | S | S | OK |
| copr | numpy-dependency | permissive | 2 | S/S | S/S | S/S | OK |
| copr | numpy-dependency | on | 1 | S | S | S | OK |
| copr | numpy-dependency | on | 2 | S/S | S/S | S/S | OK |
| copr | numpy-dependency | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | numpy-dependency | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | numpy-dependency | permissive +hwcaps | 1 | S | S | S | OK |
| copr | numpy-dependency | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | numpy-dependency | on +hwcaps | 1 | S | S | S | OK |
| copr | numpy-dependency | on +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | openblas-dependency | unset | 1 | S | S | S | OK |
| copr | openblas-dependency | unset | 2 | S/S | S/S | S/S | OK |
| copr | openblas-dependency | off | 1 | 0 | 0 | 0 | OK |
| copr | openblas-dependency | off | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | openblas-dependency | permissive | 1 | S | S | S | OK |
| copr | openblas-dependency | permissive | 2 | S/S | S/S | S/S | OK |
| copr | openblas-dependency | on | 1 | S | S | S | OK |
| copr | openblas-dependency | on | 2 | S/S | S/S | S/S | OK |
| copr | openblas-dependency | off +hwcaps | 1 | 0 | 0 | 0 | OK |
| copr | openblas-dependency | off +hwcaps | 2 | 0/0 | 0/0 | 0/0 | OK |
| copr | openblas-dependency | permissive +hwcaps | 1 | S | S | S | OK |
| copr | openblas-dependency | permissive +hwcaps | 2 | S/S | S/S | S/S | OK |
| copr | openblas-dependency | on +hwcaps | 1 | S | S | S | OK |
| copr | openblas-dependency | on +hwcaps | 2 | S/S | S/S | S/S | OK |
