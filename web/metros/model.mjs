export function observation(records,year){
  const [count=null,rate=null,countFlag='',rateFlag='']=records[year]??[];
  const previous=records[year-1]?.[1];
  const delta=rate===null||!previous?null:100*(rate-previous)/previous;
  return {year,count,rate,countFlag,rateFlag,delta};
}
export function range(start,end,window){
  const from=window?Math.max(start,end-window+1):start;
  return Array.from({length:end-from+1},(_,i)=>from+i);
}
export const number=(n,precision=0)=>n==null?'—':n.toLocaleString('en-CA',{minimumFractionDigits:precision,maximumFractionDigits:precision});
export const change=n=>n==null?'—':(n>0?'+':'')+number(n,1)+'%';
export function download(series,code,source,edition){
  const quote=cell=>{
    let s=String(cell??'');
    if(typeof cell==='string'&&/^\s*[-=+@]/.test(s))s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  return [['area','year','violation','incidents','count_status','rate_per_100000','rate_status','rate_change_percent','source','edition'],
    ...series.flatMap(s=>s.points.map(r=>[s.label,r.year,code,r.count,r.countFlag,r.rate,r.rateFlag,r.delta==null?null:+r.delta.toFixed(3),source,edition]))]
    .map(row=>row.map(quote).join(',')).join('\r\n');
}
