# Violation Sheet

[Compare Canadian police-reported crime](https://coolcode.ca/violationsheet/) or [browse services by province and territory](https://coolcode.ca/violationsheet/areas/). All ten provinces and three territories have coverage. The July 22, 2026 edition spans 1998–2025 with 1,945 local entries, including former services. Individual histories can be shorter.

<!-- coolcode:guide -->
Start with Alberta. From 2000 to 2025 police reported more property crime incidents, yet the rate per 100,000 fell. Change the region, offence or years and select a bar to see its annual series. Try Halifax or Toronto below. The solid line follows your selection and the dashed line shows its province or territory. Open the annual table for exact counts. Compare all 13 regions for any year further down. Open Metro crime trends to compare vehicle theft, shoplifting and extortion across police-defined metropolitan areas. Gaps mean a rate was unavailable.
<!-- /coolcode:guide -->

## Incidents and population

[Alberta property crime](https://coolcode.ca/violationsheet/?compare=AB.64.2000.2025#counts) rose from 175,103 incidents in 2000 to 221,298 in 2025. For every 100,000 residents, Statistics Canada recorded 5,827.17 and 4,400.13 respectively. Select **Another example** to compare [vehicle theft in British Columbia](https://coolcode.ca/violationsheet/?compare=BC.69.2000.2025#counts). Filter the regional directories by place or service to follow a local series.

The comparison reads both measures directly from the provincial and territorial totals. Bars start at zero and scale separately within each measure. Changes divide the difference by the earlier value. A missing observation stays missing and a rise from zero has no percentage. Service boundaries and reporting practices can change. These figures cannot measure personal risk. Edit `comparisons` in `web/config.json` to change the presets. The build checks each one and writes the opening figures into the HTML.

## Metro crime trends

[Compare metro histories](https://coolcode.ca/violationsheet/metros/) or [open Toronto and Canada in 2025](https://coolcode.ca/violationsheet/metros/#one=19&two=1&offence=69&end=2025&year=2025&edition=0). The separate metro explorer uses [Statistics Canada table 35-10-0177-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510017701) under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence). The first saved edition covers 1998–2025 with 40 metropolitan areas, two provincial parts of Ottawa–Gatineau, Canada and all 13 provinces and territories. A specific area may have shorter coverage. The military police row is outside this comparison.

- The five-year chart uses the published rate per 100,000. Select a year to see counts, rates and annual changes. The longer windows keep earlier gaps. Changes divide the difference in rates by the previous year’s published rate, giving no result when either rate is missing or the prior rate was zero. The table and CSV cover both selected areas. Blank figures in the CSV carry the source status when one was supplied.
- Motor vehicle theft is category 220. New violent theft code 1435 is excluded. Shoplifting of $5,000 or under (2143) matches the [2025 headline](https://www150.statcan.gc.ca/n1/daily-quotidien/260722/dq260722a-eng.htm). Over $5,000 (2133) is a separate series. Extortion is code 1620. Distinct shoplifting coding began partway through 2008. Halifax’s 2021 retail theft reclassification and Saint John’s 2024–25 records transition deserve particular care.
- Metro boundaries reflect policing coverage. The links to selected local vehicle theft histories never substitute those figures for a metro total. Ottawa–Gatineau and its provincial parts overlap. Police reports, insurance claims and recoveries are different measures.
- Editions are selectable. Each [archive entry](https://coolcode.ca/violationsheet/data/metros.json) identifies the source URL, SHA-256 digest, coverage and capture date. The browser requests the selected edition. Calculations and exports stay local. Shared URLs identify the comparison and edition.

## Follow a year

[Open Halifax property crime in 2007](https://coolcode.ca/violationsheet/#region=NS&service=94&offence=64&year=2007). Move forward one year and read the coverage note. The change reflects a switch in reporting entries. Use the chart, year slider or arrow buttons to inspect the published count and rate alongside the rate for the same province or territory.

The table shortcut opens and highlights that year's row, with a link to the corresponding Statistics Canada table. The regional comparison shortcut carries the year and offence into the list of 13 regions. Selecting a region opens its trend with that year selected. A shared comparison can include an optional `year` in the URL fragment. Links without a year still start at the most recent published observation.

## Reading the figures

[Halifax Metropolitan Area, municipal](https://coolcode.ca/violationsheet/#region=NS&service=94&offence=64) recorded 20,256 property crime incidents in 2025. Its published rate of 3,917.12 per 100,000 compares with 3,564.71 for Nova Scotia. The metropolitan entry contains zeros through 2007. The separate Halifax municipal and Halifax County RCMP entries both recorded property crime in 2007 and switched to zero in 2008. Treat this as a coverage break. The explorer links the three series and preserves each published value. Check the service and last year before comparing places.

The summary uses the latest year with a count or rate, then compares the rate with the last earlier published rate when possible. A missing rate leaves a gap. A published zero stays zero. The comparison uses the province or territory total supplied by Statistics Canada, including the selected service where applicable. The national bars use each region’s published rate for the same offence and year. Select a bar to open the full regional trend. Small populations, boundary changes, reporting practices and changes in police coverage can all affect these comparisons. They describe recorded incidents. Unreported events are outside their scope. Overlapping offence groups cannot be added together.

## Sources

Statistics Canada, incident-based police service tables, under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence). CoolCode selects twelve offence groups and two statistics, actual incidents and the rate per 100,000 population. Each area page links to the original table with definitions, footnotes and additional measures. The extract omits individual cell flags. Check the official notes before interpreting a change.

| Coverage | Table |
| --- | --- |
| Atlantic provinces | [35-10-0178](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510017801) |
| Quebec | [35-10-0179](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510017901) |
| Ontario | [35-10-0180](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510018001) |
| Manitoba | [35-10-0181](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510018101) |
| Saskatchewan | [35-10-0182](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510018201) |
| Alberta | [35-10-0183](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510018301) |
| British Columbia | [35-10-0184](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510018401) |
| Territories | [35-10-0185](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3510018501) |

## Expand or customize

For the metro view, edit [metros.json](metros.json). Set default_area to the geography coordinate and default_violation to the offence coordinate from the archive. For example, use area 6 and offence 79 for Halifax shoplifting of $5,000 or under. All published areas in the extract work without presets. Add another coordinate to measures with its exact source label including the code in brackets and a short display name. Municipal shortcuts map a metro coordinate to a regional code and a service identifier. Check the underlying police service name before adding a link.

Run `python3 scripts/metros.py` from the repository root with Python 3.12 and curl. To replay a local source without advancing the latest online check, pass `--zip PATH` pointing to 35100177-eng.zip. The collector streams the bulk CSV, verifies offence codes, years, labels, units and missing values, and retains previous files in web/data/metros/. Include that directory and web/data/metros.json in the existing weekly workflow’s data commit. Monitor its checked date separately. Run the test and publish steps below and verify both the /metros/ route and its sitemap entry. For Jeffrey Dyer verify both Git email fields as 911357+jsdyer@users.noreply.github.com.


Edit [web/config.json](web/config.json) for the initial region and offence, regional examples, cross-country shortcuts and search result limit. Use the region code, service ID and offence ID in the built region JSON. Copy a working selection from the page link. For example, add `"10"` to BC examples to include Abbotsford municipal. Service IDs are table-specific. Keep each with its region. Earlier published data remains in Git history.

For another offence, add its coordinate and labels to `VIOLATIONS` and `FULL` in `scripts/refresh.py`. Check definitions in all eight tables. Run the collector on Linux with Python 3.12, unzip and GNU grep. It downloads about 2.6 GB in total, reads each archive as a stream, checks coordinate labels and groups local rows by their metadata parent. Only a complete common release replaces the saved snapshots. If a table fails, retry once the full release is available.

```sh
python3 scripts/refresh.py
# Alternatively, save the eight ZIPs as 178.zip through 185.zip
# and their table landing pages as 178.html through 185.html.
STATCAN_DIR=/path/to/saved/files python3 scripts/refresh.py
```

The source publishes annually. The **Refresh crime extract** workflow checks release metadata and published corrections for all eight tables through the [Statistics Canada Web Data Service](https://www.statcan.gc.ca/en/developers/wds) every Wednesday at 15:17 UTC. It downloads the archives when that metadata identifies a new common edition or a more recent correction. When all eight editions are unchanged, only `checked_at` advances. The original `retrieved` timestamp and reporting year stay with the saved edition. A partial release or failed source request keeps the last validated extract and appears as a failed run. The separate schedule guard covers both workflows.

Run **Refresh crime extract** from the Actions tab to check on demand. Select **Download and validate all eight source archives even if unchanged** to repeat the full download. Changes to the collector or refresh workflow on main also trigger a check. If a push already bundles a complete import, the workflow tests and builds those files and saves the duplicate download. The local equivalent is `python3 scripts/refresh.py --if-changed`. No API key is needed. Keep only the compressed regional extracts and status under `web/data/`. The offline build expands them to ordinary JSON, preserves the original BC endpoint `data/sheet.json`, and generates regional directories, a national comparison file and `sitemap.xml`. The browser loads the selected region on demand. Place text stays local. The last selection is saved in browser storage. A shared URL identifies the region, service and offence.

## Test and publish

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
python3 -m http.server 8000 --directory dist
```

Enable **Settings → Pages → GitHub Actions** and push the reviewed changes to main. Check the deployed root, area pages and sitemap. Keep the listing and probe in [the CoolCode hub](https://github.com/jsdyer/jsdyer.github.io) aligned with `tool.json`, register `areas/` as the result directory, and run `scripts/sync_guides.py --tool violationsheet` before regenerating the hub README.
