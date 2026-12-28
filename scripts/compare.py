"""Static fallback for the two measures in the regional comparison."""
from html import escape
from urllib.parse import urlencode


def first_comparison(totals, labels, status, examples):
    if not examples:
        raise ValueError('Set at least one regional comparison')
    regions = {r['code']:r for r in totals}
    for code, group, a, b in examples:
        cells = regions.get(code,{}).get('values',{}).get(group,{})
        if a >= b or group not in labels or not all(str(y) in cells for y in (a,b)):
            raise ValueError('Unavailable regional comparison')
    code, group, a, b = examples[0]
    area = regions[code]
    meta = next(row for row in status['regions'] if row['code']==code)
    rows = []
    for y in (a,b):
        n,r = area['values'][group][str(y)]
        if n is None or r is None:
            raise ValueError('Choose a complete opening comparison')
        query = urlencode(dict(region=code, service=area['total'], offence=group, year=y))
        rows.append(f'<p><a href="#{escape(query)}">{y}</a> · {n:,} incidents · {r:,.2f} per 100,000 residents</p>')
    return (f'<h2>{escape(area["name"])} · {escape(labels[group])}</h2>' + ''.join(rows) +
            f'<a href="{escape(meta["source"])}">Statistics Canada · {escape(meta["table"])}</a>')
