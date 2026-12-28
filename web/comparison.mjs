const byId = id => document.getElementById(id);
const fixed = (number, digits) => number.toLocaleString('en-CA',
  {minimumFractionDigits:digits, maximumFractionDigits:digits});

export function change(a, b) {
  if (![a,b].every(Number.isFinite)) return 'Unavailable';
  if (a === b) return 'No change';
  if (!a) return 'From zero';
  const magnitude = Math.abs(b-a)*100/a;
  return (b>a ? '+' : '−') + (magnitude<0.05 ? '<0.1' : fixed(magnitude,1)) + '%';
}

export function headline([n,r],[m,s]) {
  if (![n,r,m,s].every(Number.isFinite)) return 'Some figures are unavailable';
  const count = m>n ? 'More incidents' : m<n ? 'Fewer incidents' : 'Same count';
  return count + (s>r ? ', higher rate' : s<r ? ', lower rate' : ', same rate');
}

function item(tag, text, href) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (href) el.href = href;
  return el;
}

function measure(label, values, years, urls, digits) {
  const box = document.createElement('section');
  const heading = item('h3',label);
  heading.append(item('strong',change(...values)));
  box.append(heading);
  const max = Math.max(1e-8,...values.filter(Number.isFinite));
  values.forEach((v,i)=>{
    const link = item('a','',urls[i]);
    const track = item('span','');
    track.setAttribute('aria-hidden','true');
    const ink = item('i','');
    ink.style.width = (Number.isFinite(v) ? 100*v/max : 0)+'%';
    track.append(ink);
    link.append(item('u',years[i]),track,item('b',Number.isFinite(v) ? fixed(v,digits) : 'Unavailable'));
    link.title = 'Open '+years[i]+' in the annual chart';
    box.append(link);
  });
  return box;
}

function options(el, list, value) {
  el.replaceChildren(...list.map(([val,name])=>new Option(name,val)));
  el.value = value;
}

export function startComparison(totals, status, config) {
  const area = byId('count-area'), group = byId('count-kind');
  const start = byId('start-year'), end = byId('end-year');
  const examples = config.comparisons;
  const region = code => totals.find(row=>row.code===code);
  const selection = () => [area.value,group.value,+start.value,+end.value];
  options(area,totals.map(t=>[t.code,t.name]),examples[0][0]);

  function draw([code,id,a,b], update=true) {
    const data = region(code);
    const info = status.regions.find(t=>t.code===code);
    const field = data?.groups.find(v=>v.id===id);
    const values = field && data.values[id];
    if (!(a<b && values?.[a] && values?.[b])) return draw(examples[0],false);
    area.value=code;
    options(group,data.groups.map(v=>[v.id,v.name]),id);
    const years = Object.keys(values).map(Number).sort((x,y)=>x-y);
    options(start,years.filter(y=>y<b).map(y=>[y,y]),a);
    options(end,years.filter(y=>y>a).map(y=>[y,y]),b);
    const urls = [a,b].map(year=>'#'+new URLSearchParams({
      region:code, service:data.total, offence:id, year
    }));
    byId('count-title').textContent=headline(values[a],values[b]);
    byId("count-scope").textContent=data.name+" · "+field.name+". ";
    byId('count-grid').replaceChildren(
      measure('Reported incidents',[values[a][0],values[b][0]],[a,b],urls,0),
      measure('Per 100,000 residents',[values[a][1],values[b][1]],[a,b],urls,2)
    );
    const link = '?compare='+[code,id,a,b].join('.')+'#counts';
    byId('pair-link').href=link;
    if (update) history.replaceState(null,'',link);
    byId('count-proof').replaceChildren(
      item('a','Statistics Canada · '+info.table,info.source),
      item('p',data.name+' total · '+field.full+' · Released '+status.released+'.'),
      item('p','Select a year on a bar to see the full series. Each pair starts at zero and has its own scale. Changes are relative to '+a+'. Statistics Canada publishes the rates. An incident count does not tell you how many people were affected or your personal risk.')
    );
  }
  for (const field of [area,group,start,end]) field.onchange=()=>draw(selection());
  byId('next-counts').onclick=()=>{
    const index=examples.findIndex(row=>row.join('.')===selection().join('.'));
    draw(examples[(index+1)%examples.length]);
  };
  byId('count-grid').onclick=e=>{
    if (e.target.closest('a')?.hash===location.hash) byId('finder-title').scrollIntoView();
  };
  const [code,key,from,to] = (new URLSearchParams(location.search).get('compare')||'').split('.');
  draw([code,key,Number(from),Number(to)],false);
  byId('count-tools').hidden=false;
  byId('count-fallback').hidden=true;
}
