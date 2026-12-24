"""Read national and policing-based metro figures from table 35-10-0177-01."""
import argparse
import csv
from datetime import datetime,timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'metros.json').read_text())
OUTPUT=ROOT/'web/data'
TODAY=datetime.now(timezone.utc).date().isoformat()
STATS=['Actual incidents','Rate per 100,000 population']


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def observation(text,flag,kind):
    if not text:
        require(flag in ['..','...','x','F'],'Unflagged missing estimate')
        return None
    require(not flag,'New source flag')
    n=(int if kind==0 else float)(text)
    require(math.isfinite(n) and n>=0,'Invalid value')
    return n


def locations(meta):
    lines=list(csv.reader(io.StringIO(meta)))
    info=lines[1]
    require(info[1]=='35100177' and info[6]=='Annual','Wrong table')
    places={}
    labels={}
    for item in lines:
        if len(item)!=8:
            continue
        if item[0]=='1' and item[1]!='Canadian Forces Military Police [99001]':
            places[item[3]]={'name':item[1].split(' [')[0],'parent':item[4],
                             'notes':item[6].split(';') if item[6] else []}
        if item[0]=='2':
            labels[item[3]]=item[1]+' '+item[2]
    for code,(expected,_) in CONFIG['measures'].items():
        require(labels.get(code)==expected,'Review offence '+code)
    require(places['1']['name']=='Canada' and 'Toronto' in places['19']['name'],'Review geography IDs')
    return places,int(info[7][:4]),int(info[8][:4])


def extract(archive):
    with zipfile.ZipFile(archive) as z:
        places,first,last=locations(z.read('35100177_MetaData.csv').decode('utf-8-sig'))
        require(z.getinfo('35100177.csv').file_size<3_000_000_000,'Unexpected archive size')
        totals={}
        markers=tuple(('","'+label+'",').encode() for label,_ in CONFIG['measures'].values())
        with z.open('35100177.csv') as stream:
            header=next(csv.reader([next(stream).decode('utf-8-sig')]))
            require(header[9:14]==['VECTOR','COORDINATE','VALUE','STATUS','SYMBOL'],'Review headers')
            for raw in stream:
                if b'"Actual incidents"' not in raw and b'"Rate per 100,000 population"' not in raw:
                    continue
                if not any(mark in raw for mark in markers):
                    continue
                row=next(csv.reader([raw.decode()]))
                code,violation,stat=row[10].split('.')
                if code=='51' and row[1].startswith('Canadian Forces Military Police'):
                    continue
                k=int(stat)-1
                require(0<=k<2 and row[4]==STATS[k] and row[3]==CONFIG['measures'][violation][0]
                        and row[1].split(' [')[0]==places[code]['name'] and row[7]=='units'
                        and not row[13] and not row[14],'Review row labels')
                cell=totals.setdefault(code,{}).setdefault(violation,{}).setdefault(row[0],{})
                require(k not in cell,'Duplicate cell')
                cell[k]=(observation(row[11],row[12],k),row[12])
    require(places.keys()==totals.keys(),'Missing areas')
    data={}
    for code,group in totals.items():
        require(group.keys()==CONFIG['measures'].keys(),'Missing offences')
        series={}
        for key,years in group.items():
            require(str(last) in years and all(len(y)==2 for y in years.values()),'Incomplete time series')
            require(sorted(map(int,years))==list(range(int(min(years)),last+1)),'Year gap')
            series[key]={year:[vals[0][0],vals[1][0],vals[0][1],vals[1][1]] for year,vals in years.items()}
        data[code]={**places[code],'series':series}
    require(min(data['1']['series']['69'])==str(first),'Coverage loss')
    return {'start':first,'through':last,'areas':data,'measures':CONFIG['measures']}


def save(data,digest,output,checked=None):
    index=output/'metros.json'
    old=json.loads(index.read_text()) if index.exists() else {}
    editions=old.get('editions',[])
    require(old.get('through',0)<=data['through'],'Regressed annual release')
    payload=(json.dumps(data,separators=(',',':'),ensure_ascii=False)+'\n').encode()
    filename='metros/'+hashlib.sha256(payload).hexdigest()[:20]+'.json'
    if not editions or editions[-1]['file']!=filename:
        editions.append({'file':filename,'captured':TODAY,'sha256':digest,'download':CONFIG['download'],
                         'start':data['start'],'through':data['through']})
    target=output/filename
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        require(target.read_bytes()==payload,'Archive mismatch')
    else:
        temp=target.with_suffix('.tmp')
        temp.write_bytes(payload)
        temp.replace(target)
    info={**CONFIG,'checked':checked or old.get('checked'),'editions':editions,'through':data['through']}
    temp=index.with_suffix('.tmp')
    temp.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    temp.replace(index)
    print(len(data['areas']),'geographies,',len(editions),'editions through',data['through'])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        src=args.zip or Path(temp)/'report.zip'
        if not args.zip:
            subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','2',
                            '--proto','=https','--connect-timeout','20','--max-time','240','--max-filesize','300000000',
                            CONFIG['download'],'-o',str(src)],check=True)
        with src.open('rb') as stream:
            digest=hashlib.file_digest(stream,'sha256').hexdigest()
        data=extract(src)
        save(data,digest,OUTPUT,TODAY if not args.zip else None)


if __name__=='__main__':
    main()
