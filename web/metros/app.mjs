import {drawChart} from '../chart.mjs';
import {observation,range,number,change,download} from './model.mjs';

const $=id=>document.getElementById(id);
const params=new URLSearchParams(location.hash.slice(1));
const node=(tag,text)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;return e};
const fieldNames=['one','two','offence','end','window','edition'];
function menu(id,options,value){
  $(id).replaceChildren(...options.map(([v,title])=>new Option(title,v)));
  $(id).value=options.some(([v])=>String(v)===value)?value:options[0][0];
}
function render(index,edition,data){
  const {areas,measures}=data;
  const entries=Object.entries(areas).sort((a,b)=>a[1].name.localeCompare(b[1].name));
  const options=entries.map(([code,r])=>[code,r.name]);
  menu('one',options,$('one').value||params.get('one')||index.default_area);
  menu('two',options,$('two').value||params.get('two')||'1');
  menu('offence',Object.entries(measures).map(([code,v])=>[code,v[1]]),
       $('offence').value||params.get('offence')||index.default_violation);
  menu('end',range(data.start,data.through,0).reverse().map(y=>[y,y]),$('end').value||params.get('end'));
  if(['5','10','0'].includes(params.get('window')))$('window').value=params.get('window');
  $('asof').textContent='Data through '+data.through+'. Source checked '+(index.checked||'offline')+'.';
  let series,years,position,move,code;
  const draw=()=>{move=drawChart($('chart'),series,inspect);move(position)};
  function inspect(i){
    position=i;
    const year=years[i],chosen=[$('one').value,$('two').value];
    if(move)move(i);
    $('selected').textContent='Selected year · '+year;
    $('cursor').value=i;$('cursor').setAttribute('aria-valuetext',year);
    $('back').disabled=i===0;$('forward').disabled=i===years.length-1;
    $('stats').replaceChildren(...series.map(r=>{
      const card=node('div'),p=r.points[i];
      card.append(node('b',r.label),node('strong',number(p.rate,2)),
        node('span',number(p.count)+' incidents'),node('span',change(p.delta)+' vs. '+(year-1)));
      return card;
    }));
    $('compare').textContent=series[0].label+' · '+year;
    $('snapshots').replaceChildren(...Object.entries(measures).map(([k,v])=>{
      const btn=node('button'),p=observation(areas[chosen[0]].series[k],year);
      btn.setAttribute('aria-pressed',k===code);
      btn.append(node('b',v[1]),node('strong',number(p.rate,2)),node('span',number(p.count)+' incidents'),
          node('span',change(p.delta)+' vs. '+(year-1)));
      btn.onclick=()=>{$('offence').value=k;rebuild(year);$('metric').scrollIntoView();$('cursor').focus({preventScroll:true})};
      return btn;
    }));
    $('local').replaceChildren();
    for(const id of new Set(chosen)){
      const pair=index.municipal[id];
      if(!pair)continue;
      const a=node('a',areas[id].name.split(',')[0]+' · Local vehicle theft series ↗');
      a.href='../#'+new URLSearchParams({region:pair[0],service:pair[1],offence:'69',year});
      $('local').append(a);
    }
    if($('local').childElementCount)$('local').append(node('span','These local police histories can cover different boundaries.'));
    else{const link=node('a','Find a local police service');link.href='../areas/';$('local').append(link)}
    for(const row of $('rows').children){
      if(row.dataset.year===String(year))row.setAttribute('aria-current','true');
      else row.removeAttribute('aria-current');
    }
    const state=new URLSearchParams(fieldNames.map(id=>[id,$(id).value]));state.set('year',year);
    history.replaceState(null,'','#'+state);$('share').href=location.href;
  }
  function rebuild(year){
    code=$('offence').value;
    const chosen=[$('one').value,$('two').value];
    years=range(data.start,+$('end').value,+$('window').value);
    position=years.includes(year)?years.indexOf(year):years.length-1;
    series=chosen.map((id,i)=>({
      label:areas[id].name,regional:i===1,points:years.map(y=>observation(areas[id].series[code],y))
    }));
    $('metric').textContent=measures[code][1];
    $('legend').replaceChildren(...series.map((r,i)=>node('span',(i?'Dashed · ':'Solid · ')+r.label)));
    $('cursor').max=years.length-1;
    const warnings=[];
    if(['75','79'].includes(code)){
      if(years[0]<=2008)warnings.push('Separate shoplifting classification began partway through 2008. Interpret earlier cells with caution.');
      if(years.includes(2022))warnings.push('Online reporting may have contributed to rising shoplifting reports in 2022.');
      if(chosen.includes('6')&&code==='79'&&years.some(y=>y===2021||y===2022))
        warnings.push('Halifax began classifying some retail thefts as shoplifting in mid-2021, affecting the 2021 and 2022 counts.');
    }
    if(code==='69'&&years.at(-1)>=2024)
      warnings.push('The motor vehicle theft total excludes the new violent theft category introduced in 2024.');
    if(chosen.includes('8')&&years.some(y=>y===2024||y===2025))
      warnings.push('Saint John’s reporting system transition may have caused undercounts in 2024 and 2025.');
    if(chosen.some(id=>['15','17','18'].includes(id)))warnings.push('Ottawa–Gatineau includes both provincial parts. These areas overlap.');
    if(series.some(s=>s.points.some(p=>p.rate==null)))warnings.push('Some years have no reported rate. Missing observations are excluded from changes.');
    $('coverage').textContent=warnings.join(' ');$('coverage').hidden=!warnings.length;
    $('rows').replaceChildren(...years.flatMap((year,i)=>series.map(r=>{
      const row=node('tr'),p=r.points[i];
      row.dataset.year=year;
      row.append(...[year,r.label,number(p.count),number(p.rate,2),change(p.delta)].map(s=>node('td',s)));
      return row;
    })));
    draw();inspect(position);
  }
  for(const id of ['one','two','offence','window'])$(id).onchange=()=>rebuild(years[position]);
  $('end').onchange=()=>rebuild();
  $('cursor').oninput=()=>inspect(+$('cursor').value);
  $('back').onclick=()=>inspect(position-1);$('forward').onclick=()=>inspect(position+1);
  $('csv').onclick=()=>{
    const a=node('a');
    const file=download(series,measures[code][0],index.source,edition.captured);
    a.download='crime-trends-'+code+'-'+years.at(-1)+'.csv';
    a.href=URL.createObjectURL(new Blob(['\uFEFF',file],{type:'text/csv;charset=utf-8'}));a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  window.onresize=draw;
  $('tool').hidden=false;$('message').hidden=true;
  rebuild(+params.get('year'));
}
async function read(name){
  const response=await fetch('../data/'+name);
  if(!response.ok)throw Error(response.status);
  return response.json();
}
function fail(e){
  $('message').hidden=false;$('message').textContent='The selected edition could not load. Try another or visit Statistics Canada below.';console.error(e);
}
read('metros.json').then(index=>{
  menu('edition',index.editions.map((ed,i)=>[i,ed.captured+' · '+(i+1)]).reverse(),params.get('edition'));
  async function open(){
    $('edition').disabled=true;
    try{
      const ed=index.editions[+$('edition').value];
      render(index,ed,await read(ed.file));
    }catch(e){fail(e)}finally{$('edition').disabled=false}
  }
  $('edition').onchange=open;return open();
}).catch(fail);
