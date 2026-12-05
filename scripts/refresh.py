#!/usr/bin/env python3
"""Stream eight Statistics Canada police-service tables into regional extracts."""
import argparse
import csv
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
METADATA_URL = "https://www150.statcan.gc.ca/t1/wds/rest/getCubeMetadata"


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


def source_versions():
    ids = {f"35100{n}": n for n in TABLES}
    body = json.dumps([{"productId": int(pid)} for pid in ids]).encode()
    request = Request(METADATA_URL, data=body, headers={**USER_AGENT, "Content-Type": "application/json"})
    print("Checking eight Statistics Canada tables through the Web Data Service", flush=True)
    with urlopen(request, timeout=45) as response:
        entries = json.load(response)
    versions = {}
    for entry in entries:
        cube = entry.get("object") or {}
        n = ids.get(str(cube.get("productId")))
        if entry.get("status") != "SUCCESS" or cube.get("responseStatusCode") != 0 or n is None or n in versions:
            raise ValueError("Unexpected Statistics Canada table metadata")
        released = datetime.fromisoformat(cube["releaseTime"]).date()
        year = date.fromisoformat(cube["cubeEndDate"]).year
        corrections = [date.fromisoformat(item["correctionDate"]) for item in cube.get("correction") or []]
        versions[n] = released, year, max(corrections, default=date.min)
    if versions.keys() != TABLES.keys():
        raise ValueError("Missing Statistics Canada table metadata")
    return versions


def changes_available(versions, previous):
    editions = {(released, year) for released, year, _ in versions.values()}
    if len(editions) != 1:
        raise ValueError("Wait for a complete common release across all regions")
    released, year = editions.pop()
    old_release = date.fromisoformat(previous["released"])
    if released < old_release or year < previous["through"]:
        raise ValueError("Unexpected older Statistics Canada edition")
    retrieved = date.fromisoformat(previous["retrieved"][:10])
    return released > old_release or year > previous["through"] or any(
        corrected > retrieved for _, _, corrected in versions.values()
    )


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


def parse(n, folder, retrieved, rows_path, released, expected_year=None):
    pid = f"35100{n}"
    with zipfile.ZipFile(folder/f"{n}.zip") as archive:
        metadata = list(csv.reader(io.StringIO(archive.read(pid+"_MetaData.csv").decode("utf-8-sig"))))
        with archive.open(pid+".csv") as raw:
            fields = next(csv.reader([raw.readline().decode("utf-8-sig")]))
    if metadata[1][1] != pid or metadata[1][6] != "Annual":
        raise ValueError("Unexpected table metadata")
    years = list(range(int(metadata[1][7][:4]), int(metadata[1][8][:4])+1))
    if expected_year is not None and years[-1] != expected_year:
        raise ValueError(f"Archive for table {n} does not match the published metadata")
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
        versions = source_versions() if not local else None
        if args.if_changed and not local:
            status_path = target / "status.json"
            previous = json.loads(status_path.read_text())
            if not changes_available(versions, previous):
                replace_file(status_path, status_bytes(previous | {"checked_at": current_timestamp()}))
                print("All eight published table editions are unchanged.")
                return
        retrieved = current_timestamp()
        sheets = []
        for n in TABLES:
            print("Reading",source(n),flush=True)
            archive = folder/f"{n}.zip"
            if local:
                released, year = release_date(folder/f"{n}.html"), None
            else:
                release, year, _ = versions[n]
                released = release.isoformat()
                fetch(archive_source(n), archive)
            rows = Path(tmp)/"rows.csv"
            filter_rows(n,archive,rows)
            sheets.extend(parse(n,folder,retrieved,rows,released,year))
            if not local:
                archive.unlink()
        save(sheets, target)


if __name__=="__main__":
    main()
