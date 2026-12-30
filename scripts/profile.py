"""Build both profile layouts from one snapshot of public GitHub data."""
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.error import URLError
import collections
import datetime
import html
import json
import os
import time
import urllib.request as u

OUTPUT = Path(__file__).resolve().parents[1] / "generated"
OUTPUT.mkdir(exist_ok=True)


def graphql(query, **variables):
    body = json.dumps(dict(query=query, variables=variables)).encode()
    headers = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN']}
    req = u.Request('https://api.github.com/graphql', body, headers)
    for retry in range(3):
        try:
            with u.urlopen(req, timeout=45) as response:
                result = json.load(response)
            if result.get('errors'):
                raise RuntimeError(result['errors'])
            return result['data']
        except (URLError, TimeoutError, json.JSONDecodeError):
            if retry == 2:
                raise
            time.sleep(3 * (retry + 1))


data = graphql("""{
  user(login:"ihshamim"){
    createdAt
    pullRequests(first:1){totalCount}
    contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}
    }
  }
}""")['user']

# GitHub limits each collection to a year. Sum disjoint UTC calendar years.
now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
first = int(data['createdAt'][:4])
fields = []
for year in range(first, now.year + 1):
    start = f'{year}-01-01T00:00:00Z'
    end = now.strftime('%Y-%m-%dT%H:%M:%SZ') if year == now.year else f'{year}-12-31T23:59:59Z'
    fields.append(f'y{year}: contributionsCollection(from:"{start}",to:"{end}")' +
                  '{totalCommitContributions}')
annual = graphql('{user(login:"ihshamim"){' + ' '.join(fields) + '}}')['user']
commits = sum(year['totalCommitContributions'] for year in annual.values())

# Traverse every public repository and all of its language pages.
query="""query($cursor:String){
 user(login:"ihshamim"){
  repositories(first:25,after:$cursor,privacy:PUBLIC,ownerAffiliations:OWNER,orderBy:{field:NAME,direction:ASC}){
   totalCount pageInfo{hasNextPage endCursor}
   nodes{id stargazerCount languages(first:100,orderBy:{field:SIZE,direction:DESC}){
    pageInfo{hasNextPage endCursor} edges{size node{name color}}
   }}
  }
 }
}"""
extra="""query($id:ID!,$cursor:String){
 node(id:$id){... on Repository{
  languages(first:100,after:$cursor,orderBy:{field:SIZE,direction:DESC}){
   pageInfo{hasNextPage endCursor} edges{size node{name color}}
  }
 }}
}"""
repos={'nodes':[]}
langs=collections.Counter()
palette={}
cursor=None
while True:
    page=graphql(query,cursor=cursor)['user']['repositories']
    repos['totalCount']=page['totalCount']
    for repo in page['nodes']:
        repos['nodes'].append(repo)
        chunk=repo['languages']
        while True:
            for edge in chunk['edges']:
                name=edge['node']['name']
                langs[name]+=edge['size']
                palette[name]=edge['node']['color'] or '#94bbee'
            if not chunk['pageInfo']['hasNextPage']:
                break
            chunk=graphql(extra,id=repo['id'],cursor=chunk['pageInfo']['endCursor'])['node']['languages']
    if not page['pageInfo']['hasNextPage']:
        break
    cursor=page['pageInfo']['endCursor']
days=[d for w in data['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]
counts=[d['contributionCount'] for d in days]
weeks = data['contributionsCollection']['contributionCalendar']['weeks']
weekly = [sum(d['contributionCount'] for d in week['contributionDays']) for week in weeks]
months = collections.Counter()
current = best = run = 0
for day in days:
    value = day['contributionCount']
    months[day['date'][:7]] += value
    run = run + 1 if value else 0
    best = max(best, run)
    # Give today until midnight before ending an active streak.
    if value or day != days[-1]:
        current = run
monthly = sorted(months.items())[-12:]
stamp = now.astimezone(ZoneInfo("Asia/Dhaka")).strftime("%d %b %Y · %I:%M %p")
stats = [
    ('Public repos', repos['totalCount']),
    ('Stars', sum(r['stargazerCount'] for r in repos['nodes'])),
    ('Total commits', commits),
    ('Pull requests', data['pullRequests']['totalCount']),
    ('Contributions', sum(counts)),
    ('Active days', sum(n > 0 for n in counts)),
    ('Current streak', current),
    ('Best streak', best),
]

STYLE = """<style>
text{font-family:Arial,Helvetica,sans-serif;fill:#eaf2ff}
.muted{fill:#b6c9e0}.accent{fill:#66ead1}.surface{fill:#0d1829;stroke:#2c415a}
.tile{fill:#15253b}.track{fill:#263b55}.line{stroke:#304861}.sky{fill:#8fc6ff}
@media(prefers-color-scheme:light){
 text{fill:#142943}.muted{fill:#3f5770}.accent{fill:#006f61}.sky{fill:#165d9c}
 .surface{fill:#f6f9fd;stroke:#becfdf}.tile{fill:#e7eff8}.track{fill:#cbd9e9}.line{stroke:#bfcedd}
}
@media(prefers-reduced-motion:no-preference){
 .bar,.meter{transform-box:fill-box;transform-origin:left bottom}
 .meter{animation:extend 1.2s cubic-bezier(.18,.72,.24,1) backwards}
 .bar{animation:rise 1s cubic-bezier(.18,.72,.24,1) backwards}
 .pulse{animation:breath 4s ease-in-out infinite}
 @keyframes extend{from{transform:scaleX(.02)}}
 @keyframes rise{from{transform:scaleY(.04)}}
 @keyframes breath{50%{opacity:.42}}
}
</style>
<defs><linearGradient id="ink" x2="0" y2="1">
<stop stop-color="#38ceb8"/><stop offset="1" stop-color="#478ce0"/>
</linearGradient></defs>"""


def label(x, y, value, size=16, cls='muted', weight=400, anchor='start', limit=None):
    text = html.escape(str(value))
    fit = ''
    if limit and len(text) * size * .58 > limit:
        fit = f' textLength="{limit}" lengthAdjust="spacingAndGlyphs"'
    return (f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}" font-weight="{weight}"'
            f' text-anchor="{anchor}"{fit}>{text}</text>')


def rect(x, y, w, h, r, cls, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" class="{cls}" {extra}/>'


def activity(mobile):
    width, pad, cols = (420, 18, 2) if mobile else (960, 26, 4)
    right = width - pad
    span = right - pad
    title = 18 if mobile else 20
    font = 15 if mobile else 17
    out = []
    def heading(y, text):
        out.append(label(pad, y, text, title, '', 700))

    cell = (span + 10) / cols
    for i, (name, value) in enumerate(stats):
        x, y = pad + (i % cols) * cell, pad + (i // cols) * 85
        out.append(rect(x, y, cell - 10, 75, 11, 'tile'))
        out.append(label(x + 15, y + 25, name, font))
        suffix = (' day' if value == 1 else ' days') if i >= 6 else ''
        out.append(label(x + 15, y + 57, f'{value:,}' + suffix, 25 if mobile else 28,
                         'accent' if i % 2 == 0 else 'sky', 700, limit=cell - 36))

    y = pad + (8 // cols) * 85 + 15
    for msg in ('All-time commit contributions and pull requests.',
                'Contributions, days and streaks cover the past year.'):
        out.append(label(pad, y, msg, 14 if mobile else 15))
        y += 19
    y += 20
    heading(y, 'Languages by code size')
    total = sum(langs.values())
    ncols = 1 if mobile else 2
    step = (span + 34) / ncols
    y += 32
    for i, (name, size) in enumerate(langs.most_common()):
        x = pad + i % ncols * step
        top = y + i // ncols * 48
        share = 100 * size / max(1, total)
        pct = '<0.01%' if 0 < share < .01 else f'{share:.2f}%'
        out.append(f'<g><title>{html.escape(name)} · {size:,} bytes</title>')
        out.append(f'<circle cx="{x+5}" cy="{top-5}" r="5" fill="{html.escape(palette[name])}" stroke="#8097af" stroke-opacity=".6"/>')
        out.append(label(x+16, top, name, font, '', 500, limit=step - 142))
        out.append(label(x + step - 34, top, pct, font, 'muted', 400, 'end'))
        out.append(rect(x, top + 10, step - 34, 6, 3, 'track'))
        length = (step - 34) * share / 100
        out.append(rect(x, top + 10, round(length, 4), 6, 3, 'meter',
                        f'fill="{html.escape(palette[name])}" style="animation-delay:{(i%8)*.07:.2f}s"'))
        out.append('</g>')
    y += 48 * ((len(langs) + ncols - 1) // ncols)
    if not langs:
        out.append(label(pad, y, 'No public language data yet.', font))
        y += 40

    def graph(y, series, is_month):
        pitch = span / len(series)
        bar = pitch * (.55 if is_month else .68)
        height = 85 if is_month else 56
        peak = max(1, max(series))
        for j in range(3):
            pos = y - j * height / 2
            out.append(f'<path class="line" d="M{pad} {pos}H{right}" stroke-dasharray="3 5"/>')
        for i, n in enumerate(series):
            mid = pad + (i + .5) * pitch
            h = n / peak * height
            if n:
                out.append(rect(mid - bar/2, y - h, bar, h, min(4, bar/2), 'bar',
                                f'fill="url(#ink)" style="animation-delay:{i*.5/len(series):.3f}s"'))
            if is_month:
                month = datetime.date.fromisoformat(monthly[i][0] + '-01').strftime('%b')
                out.append(label(mid, y + 22, month, 13 if mobile else 16, anchor='middle'))
                out.append(label(mid, y - h - 7, n, 13 if mobile else 15, '', 500, 'middle', pitch - 2))

    heading(y, 'Monthly contributions')
    y += 121
    graph(y, [n for _, n in monthly], True)
    y += 66
    heading(y, 'Weekly activity')
    period = [datetime.date.fromisoformat(d['date']).strftime('%d %b %y') for d in (days[0], days[-1])]
    out.append(label(right, y, ' to '.join(period), font - 1, anchor='end'))
    y += 77
    graph(y, weekly, False)
    y += 28
    out.append(f'<path class="line" d="M{pad} {y}H{right}"/>')
    out.append(f'<circle class="pulse accent" cx="{pad+5}" cy="{y+27}" r="4"/>')
    out.append(label(pad + 18, y + 32, f'Last Updated · {stamp} (UTC+6)', 14 if mobile else 16, 'accent'))
    height = y + 52
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}"><title>Public GitHub activity · {stamp} (UTC+6)</title>'
            + STYLE + rect(1, 1, width-2, height-2, 18, 'surface') + ''.join(out) + '</svg>')


CALENDAR_THEME = """<style>@media(prefers-color-scheme:light){
text{fill:#304960}rect[fill="#0d1117"]{fill:#fff;stroke:#c4d2e1}
.day[fill="#161b22"],rect[fill="#161b22"]{fill:#ebedf0}
rect[fill="#0e4429"]{fill:#9be9a8}rect[fill="#006d32"]{fill:#40c463}
rect[fill="#26a641"]{fill:#30a14e}rect[fill="#39d353"]{fill:#216e39}
.trail{stroke:#11614b}
}</style>"""
# Contribution calendar. Render the same dated cells in both layouts.
def contribution_card(compact):
    weeks = data['contributionsCollection']['contributionCalendar']['weeks']
    levels = ['NONE','FIRST_QUARTILE','SECOND_QUARTILE','THIRD_QUARTILE','FOURTH_QUARTILE']
    greens = ['#161b22','#0e4429','#006d32','#26a641','#39d353']
    rows = 2 if compact else 1
    months = [(i, datetime.date.fromisoformat(d['date'])) for i,w in enumerate(weeks) for d in w['contributionDays'] if d['date'].endswith('-01')][-12:]
    split = months[6][0] if len(months)==12 else (len(weeks)+1)//2
    columns = max(split,len(weeks)-split) if compact else len(weeks)
    W,H = (530,390) if compact else (960,230)
    pitch = (W-86)/columns
    side = pitch*.78
    left = 64
    def txt(x,y,value,size=15,color='#c9d1d9',anchor='start'):
        return f'<text x="{x:.2f}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{html.escape(value)}</text>'
    total=sum(counts)
    title=f"{total:,} contribution{'s' if total!=1 else ''} in the last year"
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><title>{title}</title>',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="#0d1117" stroke="#30363d" stroke-width="1.3"/>',
         '<g font-family="Arial,Helvetica,sans-serif">',
         txt(19,30,title,21 if compact else 19,'#f0f6fc')]
    if not compact:
        out.append(txt(W-22,29,'View calendar ↗',15,'#8b949e','end'))
    for row in range(rows):
        offset=split*row
        segment=weeks[offset:split] if compact and row==0 else weeks[offset:]
        top=71+row*155
        for col,month in months:
            j=col-offset
            if 0<=j<len(segment):
                out.append(txt(min(left+j*pitch,W-44),top-9,month.strftime('%b'),16 if compact else 14))
        route=[]
        for k,v in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
            out.append(txt(17,top+k*pitch+side*.9,v,16 if compact else 14))
        for j,week in enumerate(segment):
            x=left+j*pitch
            for day in week['contributionDays']:
                date=datetime.date.fromisoformat(day['date'])
                y=top+((date.weekday()+1)%7)*pitch
                value=day['contributionCount']
                fill=greens[levels.index(day['contributionLevel'])]
                out.append(f'<rect class="day" x="{x:.2f}" y="{y:.2f}" width="{side:.2f}" height="{side:.2f}" rx="2.5" fill="{fill}"><title>{date} · {value}</title></rect>')
                if value:
                    route.append((j,(date.weekday()+1)%7))
        # A thin travelling outline keeps the actual level visible at all times.
        if route:
            route=[(0,route[0][1])]+route+[(len(segment)-1,route[-1][1])]
            points=[route[0]]
            for x,y in route[1:]:
                a,b=points[-1]
                while (a,b)!=(x,y):
                    if a<x: a+=1
                    else: b+=1 if y>b else -1
                    points.append((a,b))
            steps=[]
            for i,(a,b) in enumerate(points):
                steps.append(f'{8+84*i/max(1,len(points)-1):.3f}%{{transform:translate({left+a*pitch:.2f}px,{top+b*pitch:.2f}px)}}')
            duration=max(11,len(points)*.22)
            out.append(f'<style>@keyframes trace{row}{{'+''.join(steps)+'}</style>')
            for i in reversed(range(5)):
                delay=(row*duration*.47+i*.16)
                out.append(f'<rect class="trail" width="{side:.2f}" height="{side:.2f}" rx="3" fill="none" stroke="#8fffc1" stroke-width="{2.0-i*.17}" stroke-opacity="{.94-i*.17}" style="animation:trace{row} {duration:.2f}s linear {delay:.2f}s infinite,fade {duration:.2f}s linear {delay:.2f}s infinite"/>')
    out.append('<style>.trail{opacity:0}@keyframes fade{0%,8%,92%,100%{opacity:0}13%,87%{opacity:1}}@media(prefers-reduced-motion:reduce){.trail{animation:none!important}}</style>')
    y=H-19
    out.append(txt(19,y,'View calendar ↗' if compact else 'Daily contributions',16 if compact else 14,'#a2adb9'))
    out.append(txt(W-169,y,'Less',15,'#a2adb9'))
    for i,c in enumerate(greens):
        out.append(f'<rect x="{W-131+i*16}" y="{y-12}" width="13" height="13" rx="2.5" fill="{c}"/>')
    out.append(txt(W-46,y,'More',15,'#a2adb9'))
    return ''.join(out) + CALENDAR_THEME+'</g></svg>'


for compact, suffix in [(False, 'desktop'), (True, 'mobile')]:
    for name, renderer in [('activity', activity), ('calendar', contribution_card)]:
        (OUTPUT / f'{name}-{suffix}.svg').write_text(renderer(compact), encoding='utf-8')
