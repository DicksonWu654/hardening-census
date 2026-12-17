import json
import subprocess
import sys
from pathlib import Path

for binary in json.loads(Path(sys.argv[1]).read_text()):
    if binary["kind"] != "binary":
        continue
    name = binary["package"]
    query = subprocess.run(["dpkg-query", "-W", "-f=${Status}", name], text=True, capture_output=True)
    if query.stdout == "install ok installed":
        print(name)
