"""Single-file purchasing reader. No network or workbook dependency."""
from pathlib import Path
from decimal import Decimal
import json


def report(tables):
    names={
        'o': 'Order.csv', 'b': 'Bridge.csv', 's': 'Bench.csv',
        't': 'Totals.csv', 'l':'Leads.csv', 'g':'Gaps.csv', 'x':'Actions.csv'
    }
    data={k:tables[v] for k,v in names.items()}
    data['a']={a['id']:[a[k] for k in ('assembly','ref','description','revision','source','drawing','prototype','common','kit','instrument','spares','unit')]
               for a in tables['Allocation.csv']}
    def serialize(val):
        if isinstance(val,Decimal):return float(val)
        raise TypeError(val)
    text=json.dumps(data,default=serialize,separators=(',',':'),ensure_ascii=False).replace('<',r'\u003c')
    return Path(__file__).with_name('reader.html.in').read_text().replace('@@LEDGER@@',text)
