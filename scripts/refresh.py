#!/usr/bin/env python3
"""Stream eight Statistics Canada police-service tables into regional extracts."""
import argparse
import csv
from email.utils import parsedate_to_datetime
import gzip
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone, date
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    178: {"10":"NL", "11":"PE", "12":"NS", "13":"NB"},
    179: {"24":"QC"}, 180: {"35":"ON"}, 181: {"46":"MB"},
    182: {"47":"SK"}, 183: {"48":"AB"}, 184: {"59":"BC"},
    185: {"60":"YT", "61":"NT", "62":"NU"},
}
STATS = ["Actual incidents", "Rate per 100,000 population"]
VIOLATIONS = {
    "1": "All violations",
    "4": "Violent crime",
    "26": "Other assaults",
    "34": "Robbery",
    "64": "Property crime",
    "65": "Break and enter",
    "69": "Vehicle theft",
    "76": "Theft under $5,000 (excluding vehicles)",
    "81": "Mischief",
    "148": "Criminal Code traffic",
    "149": "Impaired driving",
    "231": "Drug violations",
}
FULL = {
    "1": "Total, all violations",
    "4": "Total violent Criminal Code violations",
    "26": "Total other assaults",
    "34": "Total robbery",
    "64": "Total property crime violations",
    "65": "Total breaking and entering",
    "69": "Total theft of motor vehicle",
    "76": "Total theft under $5,000 (non-motor vehicle)",
    "81": "Total mischief",
    "148": "Total Criminal Code traffic violations",
    "149": "Total impaired driving",
    "231": "Total Drug violations",
}
USER_AGENT = {"User-Agent": "CoolCode Violation Sheet (+https://coolcode.ca/violationsheet/)"}


def source(n):
    return f"https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=35100{n}01"


def archive_source(n):
    return f"https://www150.statcan.gc.ca/n1/tbl/csv/35100{n}-eng.zip"


def fetch(url, path):
    request = Request(url, headers=USER_AGENT)
    with urlopen(request, timeout=180) as response, path.open("wb") as out:
        shutil.copyfileobj(response, out)


def release_date(path):
    published = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d\d-\d\d)"', path.read_text())
    if published is None:
        raise ValueError(f"No Statistics Canada release date in {path.name}")
    return date.fromisoformat(published[1]).isoformat()


def archive_modified(n):
    request = Request(archive_source(n), headers=USER_AGENT, method="HEAD")
    with urlopen(request, timeout=45) as response:
        modified = response.headers.get("Last-Modified")
        if response.headers.get_content_type() != "application/zip" or not modified:
            raise ValueError(f"Could not verify the ZIP timestamp for table {n}")
        result = parsedate_to_datetime(modified)
        if result.tzinfo is None or result > datetime.now(timezone.utc):
            raise ValueError(f"Invalid ZIP timestamp for table {n}")
        return result


def changes_available(folder, previous):
    releases = set()
    modified = []
    for n in TABLES:
        print("Checking", source(n), flush=True)
        page = folder / f"{n}.html"
        fetch(source(n), page)
        releases.add(release_date(page))
        modified.append(archive_modified(n))
    if len(releases) != 1 or min(releases) < previous["released"]:
        raise ValueError("Wait for a complete common release across all regions")
    retrieved = datetime.fromisoformat(previous["retrieved"].replace("Z", "+00:00"))
    return max(releases) > previous["released"] or max(modified) > retrieved


def current_timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def status_bytes(status):
    return (json.dumps(status, indent=2, ensure_ascii=False) + "\n").encode()


def replace_file(path, content):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(content)
    tmp.replace(path)


def filter_rows(n, archive, dest):
    # Tens of GB uncompressed. Preselect quoted coordinate suffixes before
    # parsing the retained CSV rows and verifying every dimension below.
    patterns = [f'.{v}.{stat}","' for v in VIOLATIONS for stat in (1, 2)]
    with dest.open("wb") as out, subprocess.Popen(
        ["unzip", "-p", str(archive), f"35100{n}.csv"], stdout=subprocess.PIPE
    ) as unzip:
        result = subprocess.run(["grep", "-F", "\n".join(patterns)], stdin=unzip.stdout,
                                stdout=out, env={**os.environ, "LC_ALL":"C"})
        unzip.stdout.close()
        result.check_returncode()
        if unzip.wait():
            raise ValueError(f"Archive failed validation for {n}")


def parse(n, folder, retrieved, rows_path):
    pid = f"35100{n}"
    released = release_date(folder/f"{n}.html")
    with zipfile.ZipFile(folder/f"{n}.zip") as archive:
        metadata = list(csv.reader(io.StringIO(archive.read(pid+"_MetaData.csv").decode("utf-8-sig"))))
        with archive.open(pid+".csv") as raw:
            fields = next(csv.reader([raw.readline().decode("utf-8-sig")]))
    if metadata[1][1] != pid or metadata[1][6] != "Annual":
        raise ValueError("Unexpected table metadata")
    years = list(range(int(metadata[1][7][:4]), int(metadata[1][8][:4])+1))
    geos = {r[3]:r for r in metadata if len(r)>=8 and r[0]=="1" and r[3].isdigit()}
    roots = {k:TABLES[n][r[2].strip("[]")] for k,r in geos.items() if not r[4]}
    if set(roots.values()) != set(TABLES[n].values()):
        raise ValueError("Incomplete geography")
    sheets = {code:dict(region=code, name=geos[k][1].rsplit(" [",1)[0], total=k,
                       table=f"35-10-0{n}-01", source=source(n), released=released, retrieved=retrieved,
                       years=years, violations=[dict(id=v,name=name,full=FULL[v]) for v,name in VIOLATIONS.items()],
                       cells={}) for k,code in roots.items()}
    regions = {}
    for k in geos:
        parent = k
        while parent not in roots:
            parent = geos[parent][4]
        regions[k] = roots[parent]
    with rows_path.open(encoding="utf-8", newline="") as stream:
        for r in csv.DictReader(stream, fieldnames=fields):
            key, v, stat = r["COORDINATE"].split(".")
            if v not in VIOLATIONS or stat not in ("1", "2"):
                continue
            index = int(stat)-1
            if (r["Violations"].rsplit(" [",1)[0] != FULL[v] or r["Statistics"] != STATS[index]
                    or r["GEO"] != geos[key][1] or r["SCALAR_FACTOR"] != "units"):
                raise ValueError(f"Unexpected dimensions in table {n}: {r}")
            if not r["VALUE"].strip():
                continue
            year, val = r["REF_DATE"], float(r["VALUE"])
            if int(year) not in years or not math.isfinite(val) or val < 0 or (index == 0 and not val.is_integer()):
                raise ValueError(f"Unexpected value in table {n}: {r}")
            area = sheets[regions[key]]["cells"].setdefault(key, {})
            pair = area.setdefault(v, {}).setdefault(year, [None,None])
            if pair[index] is not None:
                raise ValueError("Duplicate observation")
            pair[index] = round(val,2) if index else int(val)
    for sheet in sheets.values():
        cells = sheet["cells"]
        totals = cells[sheet["total"]]
        if len(cells)<2 or set(totals)!=set(VIOLATIONS) or any(
                None in totals[v][str(years[-1])] for v in VIOLATIONS):
            raise ValueError(f"Incomplete table for {sheet['name']}")
        sheet["services"] = [dict(id=k, name=geos[k][1]) for k in sorted(cells,key=lambda k:geos[k][1].casefold())]
    return list(sheets.values())


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()


def save(sheets, target):
    dates = {(s["retrieved"],s["released"],s["years"][-1]) for s in sheets}
    if len(dates)!=1 or {s["region"] for s in sheets}!={c for group in TABLES.values() for c in group.values()}:
        raise ValueError("Wait for a complete common release across all regions")
    retrieved,released,through = dates.pop()
    previous = json.loads((target/"status.json").read_text())
    count = sum(len(s["services"])-1 for s in sheets)
    if through < previous["through"] or released < previous["released"] or count < previous["services"]*.95:
        raise ValueError("Unexpected reduction in coverage")
    status = dict(retrieved=retrieved,released=released,through=through,services=count,
                  regions=[dict(code=s["region"],name=s["name"],count=len(s["services"])-1,
                                source=s["source"],table=s["table"]) for s in sheets])
    files = {s["region"]+".json.gz":gzip.compress(encode(s),mtime=0) for s in sheets}
    files["status.json"] = status_bytes(status | {"checked_at": current_timestamp()})
    for name,content in files.items():
        replace_file(target / name, content)
    print(f"Saved {count} local reporting areas through {through}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--if-changed", action="store_true", help="Check source metadata before downloading the ZIPs")
    args = parser.parse_args()
    target = ROOT / "web/data"
    with tempfile.TemporaryDirectory() as tmp:
        local = os.environ.get("STATCAN_DIR")
        folder = Path(local or tmp)
        if args.if_changed and not local:
            status_path = target / "status.json"
            previous = json.loads(status_path.read_text())
            if not changes_available(folder, previous):
                replace_file(status_path, status_bytes(previous | {"checked_at": current_timestamp()}))
                print("All eight source editions and archive timestamps are unchanged.")
                return
        retrieved = current_timestamp()
        sheets = []
        for n in TABLES:
            print("Reading",source(n),flush=True)
            archive = folder/f"{n}.zip"
            if not local:
                page = folder/f"{n}.html"
                if not page.exists():
                    fetch(source(n), page)
                fetch(archive_source(n), archive)
            rows = Path(tmp)/"rows.csv"
            filter_rows(n,archive,rows)
            sheets.extend(parse(n,folder,retrieved,rows))
            if not local:
                archive.unlink()
        save(sheets, target)


if __name__=="__main__":
    main()
