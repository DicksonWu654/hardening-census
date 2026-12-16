import os
import runpy
import sys
from pathlib import Path

import lxml
import lxml.html
import lxml.isoschematron

project = Path(sys.argv[1])
os.chdir(project)
for package in (lxml, lxml.html, lxml.isoschematron):
    if "/site-packages/" not in package.__file__:
        raise RuntimeError(f"Expected the installed lxml package, got {package.__file__}")
    package.__path__.append(str(project / "src" / Path(*package.__name__.split("."))))
test_script = project / "test.py"
sys.argv = [str(test_script), "--no-src", "-vv", *sys.argv[2:]]
runpy.run_path(str(test_script), run_name="__main__")
