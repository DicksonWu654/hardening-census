import csv
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

def query(package):
    key = "packageid:" + package
    args = urllib.parse.urlencode({"q": key, "take": 1, "semVerLevel": "2.0.0"})
    url = "https://azuresearch-usnc.nuget.org/query?" + args
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)["data"]
    row = next((row for row in data if row["id"].lower() == package.lower()), {})
    return [package, row.get("version"), row.get("totalDownloads"), url]

writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
writer.writerow(["observed_utc", "package", "stable_version", "total_downloads", "source"])
date = datetime.now(timezone.utc).isoformat()
with ThreadPoolExecutor(max_workers=6) as pool:
    for result in pool.map(query, sys.argv[1:]):
        writer.writerow([date, *result])
