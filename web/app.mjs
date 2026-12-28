import {describe, matches, nationalRates, pointsFor, publishedEnds, shortService, yearPosition} from "./model.mjs?v=annual";
import {drawChart} from "./chart.mjs?v=annual";

const $ = id => document.getElementById(id);
const memory = "coolcode:violationsheet:";
const fmt = n => n == null ? "Unavailable" : n.toLocaleString("en-CA");
const snapshots = new Map();
let status, config, totals, sheet, selected, series=[], serial=0;
function recall(key) {
  try { return localStorage.getItem(memory+key); } catch { return null; }
}
function remember(key,value) {
  try { localStorage.setItem(memory+key,value); } catch { /* private browsing */ }
}
function element(tag,text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}
function anchor(text,href) {
  const node = element("a",text);
  node.href = href;
  return node;
}
function link(region,service,offence) {
  return "#"+new URLSearchParams({region,service,offence});
}
async function load(path) {
  const response = await fetch(new URL(path,import.meta.url));
  if (!response.ok) throw new Error("Missing extract");
  return response.json();
}
function label(service) {
  return service.id===sheet.total ? sheet.name+" total" :
    shortService(service.name).replace(", "+sheet.name+",",",").replace("Royal Canadian Mounted Police","RCMP");
}
function choices(target, services) {
  $(target).replaceChildren();
  for (const service of services) {
    const button = element("button",label(service));
    button.dataset.id=service.id;
    button.onclick=()=>select(service);
    $(target).append(button);
  }
}
function select(service,requested,keepLocation=false) {
  $("service").value=service.name;
  $("matches").textContent="";
  $("options").replaceChildren();
  render(service,requested,keepLocation);
}
function search() {
  if (!sheet) return;
  const results=matches(sheet.services,$("service").value);
  const visible=results.slice(0,config.matchLimit);
  $("matches").textContent = results.length ? `${results.length} matching entries. `+
    (results.length>visible.length ? `Showing the first ${visible.length}. Narrow the search to see others.` : "Choose a matching area below.") : "No matching area. Try a shorter name or a different region.";
  choices("options",visible);
  // Never silently pick a different historical service for an ambiguous place name.
  render(results.find(s=>s.name===$("service").value) || (results.length===1 ? results[0] : null));
}
let moveCursor;
function redraw() {
  if (!series.length || $("result").hidden) return;
  moveCursor = drawChart($("chart"), series, inspectYear);
  moveCursor(Number($("cursor").value));
}
function inspectYear(index, save=true, keepLocation=false) {
  if (!series.length || !selected) return;
  const points = series.at(-1).points;
  const point = points[index];
  if (!point) return;
  const {year, incidents, rate} = point;
  const local = series.length > 1;
  $("cursor").value = String(index);
  const peer = local ? ", " + sheet.name + " rate " + fmt(series[0].points[index].rate) : "";
  $("cursor").setAttribute("aria-valuetext",
    year + ", incidents " + fmt(incidents) + ", rate " + fmt(rate) + peer + " per 100,000");
  $("cursor-year").textContent = year;
  $("cursor-count").textContent = fmt(incidents);
  $("cursor-rate").textContent = fmt(rate);
  $("regional-cell").hidden = !local;
  $("rate-title").textContent = local ? "Service rate" : "Region rate";
  $("zone-title").textContent = sheet.name + " rate";
  $("cursor-zone").textContent = local ? fmt(series[0].points[index].rate) : "";
  $("earlier").disabled = index === 0;
  $("later").disabled = index === points.length-1;
  $("see-row").textContent = "See " + year + " in table ↓";
  $("across").textContent = "Compare regions in " + year + " ↓";
  const rows = $("rows");
  rows.querySelector("[aria-current]")?.removeAttribute("aria-current");
  rows.children[points.length-1-index].setAttribute("aria-current","true");
  moveCursor(index);
  const hash = link(sheet.region,selected.id,$("offence").value)+(save ? "&year="+year : "");
  $("permalink").href = hash;
  if (!keepLocation) history.replaceState(null,"",hash);
}
$("cursor").oninput = event => inspectYear(Number(event.currentTarget.value));
$("earlier").onclick = () => inspectYear(Number($("cursor").value)-1);
$("later").onclick = () => inspectYear(Number($("cursor").value)+1);
$("view-trend").onclick = () => {
  $("area-name").focus({preventScroll:true});
  $("area-name").scrollIntoView({block:"start"});
};
$("see-row").onclick = () => {
  $("annual").open = true;
  const row = $("rows").querySelector("[aria-current]");
  row.focus({preventScroll:true});
  row.scrollIntoView({block:"center"});
};
$("across").onclick = () => {
  $("year").value = $("cursor-year").textContent;
  $("national-offence").value = $("offence").value;
  compare();
  $("canada").focus({preventScroll:true});
  $("canada").scrollIntoView({block:"start"});
};
function render(service,requested,keepLocation=false) {
  selected=service;
  $("result").hidden=!service;
  for (const b of document.querySelectorAll("#presets button,#options button"))
    b.setAttribute("aria-pressed",String(b.dataset.id===service?.id));
  if (!service) {
    $("finding").textContent=$("options").children.length ? "Select one entry to see its trend." :
      "No matching entry here. Try a shorter place name, another region or the full directory.";
    $("rows").replaceChildren();
    $("chart").replaceChildren();
    series=[];
    history.replaceState(null,"",location.pathname+location.search);
    return;
  }
  const v=$("offence").value;
  const offence=sheet.violations.find(o=>o.id===v);
  const points=pointsFor(sheet,service.id,v);
  const comparison=pointsFor(sheet,sheet.total,v);
  const local=service.id!==sheet.total;
  const {latest,previous}=publishedEnds(points);
  const regionRate=comparison.find(p=>p.year===latest?.year)?.rate;
  $("finding").textContent=describe(service.name,offence.name,latest,previous,regionRate,local?sheet.name:null)
    +(latest && latest.year<status.through ? ` This entry ends before ${status.through}. Check for another service covering this place.` : "");
  $("area-name").textContent=label(service);
  const note=$("coverage");
  note.hidden=!local || !points.some(p=>p.rate===0);
  note.textContent="A published zero applies to this reporting entry. A service change can move incidents to another entry, so zero alone cannot tell you that the community had no incidents.";
  if (sheet.region==="NS" && ["94","78","66"].includes(service.id) && v==="64") {
    note.hidden=false;
    note.replaceChildren("Halifax changes entries around 2008. The metropolitan series shows zero through 2007. In 2007 the separate ",
      anchor("Halifax municipal",link("NS","78",v)), " and ",anchor("Halifax County RCMP",link("NS","66",v)),
      " entries both recorded property crime. In 2008 both show zero and the ",
      anchor("metropolitan entry",link("NS","94",v)),
      " records incidents. Treat this as a break in coverage. The chart preserves the published zeros.");
  }
  series=local ? [{points:comparison,label:sheet.name,regional:true}] : [];
  series.push({points,label:label(service)});
  $("measure").textContent=offence.name+" · incidents per 100,000 residents";
  $("legend").replaceChildren(element("span","● Solid line · "+label(service)));
  if (local) $("legend").append(element("span","■ Dashed line · "+sheet.name));
  $("cursor").max=points.length-1;
  $("table-caption").textContent=label(service)+" · "+offence.full+" · annual rates per 100,000";
  $("table-caption").append(" · ",anchor("Statistics Canada table "+sheet.table,sheet.source));
  $("regional").hidden=!local;
  $("regional").textContent=sheet.name+" rate";
  $("rows").replaceChildren();
  for (let i=points.length-1;i>=0;i--) {
    const p=points[i], tr=document.createElement("tr");
    tr.tabIndex=-1;
    const values=[String(p.year),fmt(p.incidents),fmt(p.rate)];
    if (local) values.push(fmt(comparison[i].rate));
    for (const value of values) tr.append(element("td",value));
    $("rows").append(tr);
  }
  const index = yearPosition(points,requested);
  $("cursor").value = String(index);
  redraw();
  inspectYear(index, String(points[index].year) === requested, keepLocation);
  $("directory").href="./areas/"+sheet.region.toLowerCase()+"/";
  remember("region",sheet.region);
  remember("service",service.name);
  remember("offence",v);
}
function compare() {
  const v=$("national-offence").value;
  const rates=nationalRates(totals,v,$("year").value);
  const max=Math.max(1,...rates.map(r=>r.rate || 0));
  $("ranking").replaceChildren();
  for (const row of rates) {
    const item=anchor("",link(row.code,row.total,v)+"&year="+$("year").value);
    const bar=element("span","");
    bar.className="track";
    const fill=element("span","");
    fill.style.width=(100*(row.rate || 0)/max)+"%";
    bar.append(fill);
    item.append(element("span",row.name),bar,element("span",fmt(row.rate)));
    $("ranking").append(item);
  }
}
async function openRegion(code,key,v,storedName,requested,keepLocation=false) {
  const ticket=++serial;
  sheet=null;
  selected=null;
  series=[];
  $("result").hidden=true;
  $("source").replaceChildren();
  $("matches").textContent="";
  $("options").replaceChildren();
  $("presets").replaceChildren();
  $("service").value="";
  $("service").disabled=$("offence").disabled=true;
  $("finding").textContent="Loading the regional extract…";
  $("region").value=code;
  if (!$("region").value) {
    $("finding").textContent="Unknown region. Choose a province or territory.";
    return;
  }
  try {
    const data=snapshots.get(code) || await load("./data/"+(code==="BC"?"sheet":code)+".json?v="+encodeURIComponent(status.retrieved));
    if (ticket!==serial) return;
    if (data.region!==code || data.retrieved!==status.retrieved) throw new Error("Mixed snapshots");
    snapshots.set(code,data);
    sheet=data;
    const byId=id=>sheet.services.find(s=>s.id===id);
    const examples=(config.examples[code]||[]).map(byId).filter(Boolean);
    choices("presets",[...examples,byId(sheet.total)]);
    $("offence").replaceChildren(...sheet.violations.map(o=>new Option(o.name,o.id)));
    $("offence").value=v || config.violation;
    $("source").replaceChildren(anchor("Statistics Canada table "+sheet.table,sheet.source),
      ` · ${sheet.years[0]}–${sheet.years.at(-1)} · Released ${sheet.released} · Saved ${sheet.retrieved.slice(0,10)}`);
    if (status.checked_at) $("source").append(` · Checked ${status.checked_at.slice(0,10)}`);
    $("service").disabled=$("offence").disabled=false;
    if (!$("national-offence").options.length) {
      $("national-offence").replaceChildren(...sheet.violations.map(o=>new Option(o.name,o.id)));
      $("year").replaceChildren(...[...sheet.years].reverse().map(y=>new Option(y,y)));
    }
    const service=key ? byId(key) : (sheet.services.find(s=>s.name===storedName) || examples[0] || byId(sheet.total));
    const invalid=!service || !$("offence").value;
    if (!$("offence").value) $("offence").value=config.violation;
    $("national-offence").value=$("offence").value;
    if (sheet.years.some(y=>String(y)===requested)) $("year").value=requested;
    compare();
    if (invalid) {
      selected=null;
      $("finding").textContent="That selection is unavailable in this edition. Choose a local example.";
    } else select(service,requested,keepLocation);
  } catch {
    if (ticket===serial) $("finding").textContent="This regional extract could not load. Reload the page or use the directory above.";
  }
}
function follow(initial=false) {
  const params=new URLSearchParams(location.hash.slice(1));
  if (!params.has("region") && !initial) return;
  const saved=!params.has("region");
  const start=location.hash;
  openRegion(params.get("region") || recall("region") || config.region,params.get("service"),
    params.get("offence") || (saved && recall("offence")),saved && recall("service"),params.get("year"),saved).then(()=>{
      if (start==="#canada") $("canada").scrollIntoView();
      else if (!initial || params.has("region")) $("finder-title").scrollIntoView();
    });
}
async function main() {
  [config,status,totals]=await Promise.all([load("./config.json"),load("./data/status.json"),load("./data/totals.json")]);
  $("region").replaceChildren(...status.regions.map(r=>new Option(r.name,r.code)));
  for (const [name,code,id,v] of config.trips) $("trips").append(anchor(name,link(code,id,v)));
  $("region").onchange=()=>openRegion($("region").value,null,$("offence").value);
  $("service").oninput=search;
  $("offence").onchange=()=>{
    if (sheet && selected) render(selected,new URLSearchParams(location.hash.slice(1)).get("year"));
    $("national-offence").value=$("offence").value;
    compare();
  };
  $("national-offence").onchange=$("year").onchange=compare;
  new ResizeObserver(redraw).observe($("chart"));
  addEventListener("hashchange",()=>follow());
  $("trips").onclick=$("ranking").onclick=e=>{
    const a=e.target.closest("a");
    if (a && a.hash===location.hash) $("finder-title").scrollIntoView();
  };
  follow(true);
  import("./comparison.mjs").then(({startComparison})=>startComparison(totals,status,config))
    .catch(()=>{ $("count-fallback").hidden=false; $("count-tools").hidden=true; });
}
main().catch(()=>{$("finding").textContent="The saved tables could not load. Try the regional directory above.";});
