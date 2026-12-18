from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from math import log1p, sin, cos
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PALETTES = {
    'contribution': ('GitHub', ['e3e7dc','c4d7b5','9cb68c','688a65','3c654c']),
    'submission': ('LeetCode', ['ece5da','e7cfb4','d5ad8a','b27e61','8b5541']),
}


class Calendars(HTMLParser):
    def __init__(self):
        super().__init__()
        self.charts = {}

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        unit = data.get('data-unit')
        if tag != 'svg' or unit not in PALETTES:
            return
        counts = list(map(int, data['data-counts'].split(',')))
        if len(counts) != 365 or min(counts) < 0:
            raise ValueError('Expected 365 nonnegative daily counts')
        start = datetime.fromtimestamp(int(data['data-start'])/1000, timezone.utc)
        self.charts[unit] = (counts, start)


def chart(unit, counts, start):
    name, palette = PALETTES[unit]
    end = start + timedelta(days=364)
    offset = (start.weekday()+1) % 7
    peak = log1p(max(1, max(counts)))
    total = f'{sum(counts):,} {unit}s'
    active = sum(n > 0 for n in counts)
    parts = [f'<title>{name}: {total}, {active} active days</title>',
             '<rect width="450" height="252" rx="13" fill="#fbfaf5" stroke="#dedfd7"/>',
             f'<text x="20" y="30" font-size="19" font-weight="bold">{name}</text>',
             f'<text x="430" y="30" text-anchor="end" font-size="14">{total}</text>']

    # Match the portfolio projection and log scaling so spikes stay comparable.
    def point(x, y, z=0):
        x, y = x-26.5, y-3.5
        return (f'{225+7.8*(x*cos(.33)-y*sin(.33)):.1f},'
                f'{154+7.8*((x*sin(.33)+y*cos(.33))*.54-z*.98):.1f}')

    for i, n in enumerate(counts):
        col, row = divmod(i+offset, 7)
        x, y = col+.1, row+.1
        z = 8*log1p(n)/peak
        shade = sum(n >= limit for limit in (1,2,4,7))
        a,b,c,d = [point(x+dx,y+dy,z) for dx,dy in [(0,0),(.8,0),(.8,.8),(0,.8)]]
        u, w = 15+col*8, 65+row*18
        flat = f'{u},{w} {u+6},{w} {u+6},{w+15} {u},{w+15}'
        date = start + timedelta(days=i)
        parts.append(f'<g data-n="{n}" data-date="{date:%a, %d %b %Y}" data-flat="{flat}">')
        if n:
            base = point(x+.8,y+.8)
            parts.append(f'<polygon fill="#{palette[4]}" points="{b} {c} {base} {point(x+.8,y)}"/>')
            parts.append(f'<polygon fill="#{palette[max(1,shade-1)]}" points="{d} {c} {base} {point(x,y+.8)}"/>')
        parts.append(f'<polygon fill="#{palette[shade]}" points="{a} {b} {c} {d}"/></g>')
    parts.extend([f'<text x="20" y="233">{start:%d %b %Y} – {end:%d %b %Y}</text>',
                  f'<text x="430" y="233" text-anchor="end">{active} active days</text>'])
    return ''.join(parts)


if __name__ == '__main__':
    parser = Calendars()
    with urlopen('https://harimuthuganesh.github.io/Portfolio/', timeout=25) as response:
        parser.feed(response.read().decode())
    # Render both before writing. A missing calendar keeps the last good version.
    cards = [chart(unit, *parser.charts[unit]) for unit in PALETTES]
    pages = []
    for name, card in zip(('github', 'leetcode'), cards):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="452" height="254" viewBox="0 0 452 254" '
               'font-family="Arial,sans-serif" font-size="13" fill="#26342c">'
               f'<g transform="translate(1 1)">{card}</g></svg>')
        (ROOT/f'docs/{name}.svg').write_text(svg, encoding='utf-8')

        label = 'GitHub' if name == 'github' else 'LeetCode'
        link = 'https://github.com/HariMuthuGanesh' if name == 'github' else 'https://leetcode.com/u/Hari_Ganesh_R/'
        pages.append(f"""<article id="{name}">{svg}
<footer><time></time><strong></strong>
<input type="range" aria-label="{label} day" min="0" max="364">
<div><button data-peak>Peak day</button><button data-last>Latest</button></div>
<a href="{link}">{label} ↗</a></footer></article>""")
    template = (ROOT/'scripts/explore.html').read_text(encoding='utf-8-sig')
    (ROOT/'docs/activity.html').write_text(template.replace('CARDS', ''.join(pages)), encoding='utf-8')
