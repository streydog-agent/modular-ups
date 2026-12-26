"""Offline comparison of one returned packet. A commercial screen can never authorize an order."""
import argparse
import csv
import datetime as dt
from decimal import Decimal as D
from pathlib import Path
import re
from build import HERE,pack,price,SCENARIOS


def require(ok,tag):
    if not ok:raise ValueError(tag)


def number(value,whole=False):
    pattern=r'[0-9]{1,12}' if whole else r'[0-9]{1,12}(?:\.[0-9]{1,9})?'
    require(isinstance(value,str) and re.fullmatch(pattern,value),'Invalid or missing number')
    return D(value)


def screen(master,reply,variant,day):
    """Strict one-for-one response. Compare only requested quantities, flag engineering deviations separately."""
    require(variant in SCENARIOS,'Unknown variant')
    require(master and len(master)==len(reply),'Missing or extra lines')
    offered={r['line']:r for r in reply}
    require(len(offered)==len(master) and set(offered)=={x['line'] for x in master},'Duplicate or unknown lines')
    total=D(0)
    count=0
    for expected in master:
        key=expected['line']
        row=offered[key]
        require(list(row)==list(expected) and all(v is not None for v in row.values()),key+' changed fields')
        for field,value in expected.items():
            if value or field in ('candidate','study_only','spec','follow_up'):
                require(row[field]==value,key+' changed '+field)
        require(row['release_qty']=='0' and row['status']=='HOLD' and row['requested_currency']=='USD',key+' unsafe or unsupported terms')
        qty=number(expected[variant+'_required'])
        if qty==0:continue
        for k in ('supplier','offered_code','quote_id','evidence'):
            require(row[k].strip() and row[k].strip().upper() not in ('N/A','TBD','UNKNOWN','OPEN','-'),key+' missing '+k)
        if expected['candidate']:
            require(row['offered_code']==expected['candidate'],key+' changed part requires engineering review')
        require(row['deviation']=='NONE',key+' deviation requires engineering review')
        require(dt.date.fromisoformat(row['quote_date'])<=day<=dt.date.fromisoformat(row['valid_until']),key+' expired or future offer')
        moq,step,stock,days=[number(row[k],True) for k in ('MOQ','multiple','availability','lead_days')]
        rate=number(row['unit_price'])
        require(moq and step and rate,key+' zero MOQ, multiple or rate')
        gross=pack(qty,moq,step)
        require(stock>=gross,key+' stock short after pack rounding')
        total+=price(gross*rate)
        count+=1
    require(count,'No demand for this variant')
    return count,total


def read(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=csv.DictReader(f,strict=True)
        require(rows.fieldnames and len(rows.fieldnames)==len(set(rows.fieldnames)),'Missing or duplicate headings')
        return list(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    folder=HERE/'Packets'
    parser.add_argument('packet',choices=sorted(p.stem for p in folder.glob('*.csv')))
    parser.add_argument('reply',type=Path)
    parser.add_argument('--on',type=dt.date.fromisoformat,required=True)
    parser.add_argument('--variant',choices=SCENARIOS,default='kit')
    args=parser.parse_args()
    try:
        count,amount=screen(read(folder/(args.packet+'.csv')),read(args.reply),args.variant,args.on)
    except (ValueError,KeyError,csv.Error,OSError) as err:
        raise SystemExit('HOLD. Response cannot be compared. '+str(err)) from err
    print(f'HOLD. {count} submitted lines at USD {amount}. Commercial comparison only. Zero authorized.')


if __name__=='__main__':
    main()
