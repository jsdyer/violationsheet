"""Create public area directories and expand the committed regional snapshots."""
import gzip
from compare import first_comparison
from html import escape as h
import json
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

BASE = "https://coolcode.ca/violationsheet/"


def page(stage, route, title, intro, content):
    target = stage/route
    target.mkdir(parents=True,exist_ok=True)
    up = "../"*route.count("/")
    url = BASE+route
    search = (f'<label hidden for="area-filter">Find a police service in this list</label>'
              f'<input hidden id="area-filter" type="search" placeholder="Type a place or service" autocomplete="off">'
              f'<p id="area-matches" role="status"></p><script defer src="{up}area-search.js"></script>') if '#local' in content else ''
    (target/"index.html").write_text(f'''<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Violation Sheet</title><meta name="description" content="{h(intro)}">
<link rel="canonical" href="{url}"><link rel="stylesheet" href="{up}style.css">
<meta property="og:type" content="website"><meta property="og:title" content="{h(title)}">
<meta property="og:description" content="{h(intro)}"><meta property="og:url" content="{url}">
<meta property="og:image" content="https://coolcode.ca/assets/coolcode-share.png"></head>
<body class="area-page"><header><a href="{up}">← Violation Sheet</a><a href="{up}areas/">All provinces and territories</a></header>
<main><p class="eyebrow">Statistics Canada · Police-reported incidents</p><h1>{h(title)}</h1>
<p class="intro">{h(intro)}</p>{search}{content}</main><footer><a href="https://coolcode.ca/">CoolCode.ca</a></footer></body></html>''',encoding="utf-8")


def link(sheet, key, offence="64"):
    return "../../#"+h(urlencode(dict(region=sheet["region"],service=key,offence=offence)))


def rate(value):
    return f"{value:,.2f}" if value is not None else "Unavailable"


def directories(stage):
    data = stage/"data"
    status = json.loads((data/"status.json").read_text())
    config = json.loads((stage/"config.json").read_text())
    routes = ["","areas/","metros/"]
    archive = json.loads((data/"metros.json").read_text())
    for saved in archive["editions"]:
        if not (data/saved["file"]).is_file():
            raise ValueError("Missing metro edition")
    src = archive["source"]
    edition = archive["editions"][-1]
    meta = {"@context":"https://schema.org","@type":"Dataset","name":"Incident-based crime statistics by detailed violations",
            "url":src,"identifier":"35-10-0177-01","description":"Police-reported incident counts and rates by geography.",
            "creator":{"@type":"Organization","name":"Statistics Canada"},"spatialCoverage":"Canada",
            "temporalCoverage":str(edition["start"])+"/"+str(edition["through"])}
    page_path = stage/"metros/index.html"
    script = '<script type="application/ld+json">'+json.dumps(meta).replace("<","\\u003c")+'</script>'
    page_path.write_text(page_path.read_text().replace("</head>",script+"</head>"))
    for region,service in archive["municipal"].values():
        sheet = json.loads(gzip.decompress((data/(region+".json.gz")).read_bytes()))
        if "69" not in sheet["cells"].get(service,{}):
            raise ValueError("Review local vehicle theft link")

    entries = []
    totals = []
    pending = {(code,key,v) for _,code,key,v in config["trips"]}
    for region in status["regions"]:
        code = region["code"]
        packed = data/(code+".json.gz")
        raw = gzip.decompress(packed.read_bytes())
        sheet = json.loads(raw)
        packed.unlink()
        # Keep the original public BC extract path.
        (data/("sheet.json" if code=="BC" else code+".json")).write_bytes(raw)
        name = sheet["name"]
        total = sheet["total"]
        totals.append(dict(code=code, name=name, total=total, groups=sheet["violations"], values=sheet["cells"][total]))
        services = [s for s in sheet["services"] if s["id"]!=total]
        if (len(services)!=region["count"] or sheet["region"]!=code or sheet["retrieved"]!=status["retrieved"]
                or sheet["years"][-1]!=status["through"] or sheet["released"]!=status["released"]):
            raise ValueError(f"Inconsistent snapshot for {code}")
        pending = {trip for trip in pending if trip[0]!=code or trip[2] not in sheet["cells"].get(trip[1],{})}
        if any(k not in sheet["cells"] for k in config["examples"].get(code,[])):
            raise ValueError(f"Update the example IDs for {code}")
        start, end = sheet["years"][0], sheet["years"][-1]
        route = "areas/"+code.lower()+"/"
        routes.append(route)
        entries.append(f'<li><a href="{code.lower()}/">{h(name)}</a> · {len(services)} local entries</li>')
        rows = []
        for offence in sheet["violations"]:
            v = offence["id"]
            values = sheet["cells"][total][v]
            year = max(values)
            count, value = values[year]
            rows.append(f'<tr><td><a href="{link(sheet,total,v)}">{h(offence["name"])}</a></td>'
                        f'<td>{year}</td><td>{format(count,",") if count is not None else "Unavailable"}</td><td>{rate(value)}</td></tr>')
        items = []
        for service in services:
            key = service["id"]
            years = sheet["cells"][key].get("64",{})
            last = f'Last property crime entry in {max(years)}' if years else 'No property crime figures'
            items.append(f'<li><a href="{link(sheet,key)}">{h(service["name"])}</a><small>{last}</small></li>')
        page(stage, route, f"Police-reported crime in {name}",
             f"{len(services)} local entries · {start}–{end}. Choose a service or an offence to open its trend.",
             f'''<a href="#local" id="area-jump">Jump to police services ↓</a> · <a href="{h(sheet['source'])}">{h(sheet['table'])}</a>
<section><h2>{h(name)} totals</h2><p>Groups can overlap. Each rate gives reported incidents per 100,000 residents.</p>
<div class="table-wrap"><table><thead><tr><th>Offence</th><th>Year</th><th>Incidents</th><th>Rate</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div></section>
<h2 id="local">Police services and reporting areas</h2>
<p>Each link opens property crime. Change the offence there to explore other measures. Earlier entries can cover former services. Boundaries and reporting practices can change.</p>
<ul class="places">{"".join(items)}</ul>
<p><a href="{h(sheet["source"])}">Statistics Canada table {sheet["table"]}</a> · Released {sheet["released"]} · Saved {sheet["retrieved"][:10]}</p>''')
    if pending or config["region"] not in {t["code"] for t in totals} or config["matchLimit"]<1:
        raise ValueError("Check configured examples, region and match limit")
    page(stage,"areas/","Canadian police-reported crime by province and territory",
         f'Choose a region to explore {status["services"]:,} local police reporting entries through {status["through"]}, including historical services. Compare annual incident counts and rates per 100,000.',
         f'<ul class="places">{"".join(entries)}</ul><p>Source · Statistics Canada police service tables, released {status["released"]}. Some services cover only part of the period.</p>')
    labels = {v["id"]:v["name"] for v in sheet["violations"]}
    home = stage/"index.html"
    static = first_comparison(totals, labels, status, config["comparisons"])
    home.write_text(home.read_text().replace('<!-- first counts -->', static))
    (data/"totals.json").write_text(json.dumps(totals,separators=(",",":")),encoding="utf-8")
    root = ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in routes:
        ET.SubElement(ET.SubElement(root,"url"),"loc").text = BASE+route
    ET.indent(root)
    ET.ElementTree(root).write(stage/"sitemap.xml",encoding="utf-8",xml_declaration=True)
