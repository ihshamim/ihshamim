import os,json,urllib.request as u,collections,html,datetime
def graphql(query, **variables):
    body=json.dumps(dict(query=query,variables=variables)).encode()
    req=u.Request('https://api.github.com/graphql',body,{'Authorization':'Bearer '+os.environ['GH_TOKEN']})
    result=json.load(u.urlopen(req,timeout=45))
    if result.get('errors'):
        raise RuntimeError(result['errors'])
    return result['data']

data=graphql("""{user(login:"ihshamim"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""")['user']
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
run=best=0
for n in counts:
 run=run+1 if n else 0
 best=max(best,run)


from zoneinfo import ZoneInfo

stamp = datetime.datetime.now(ZoneInfo("Asia/Dhaka")).strftime("%d %b %Y · %I:%M %p")
colors = ['#59e6cf','#8bbaff','#c5a2ff','#ffba85','#f781ab']
def label(x,y,v,z=29,c='#c1d1e7',weight=400):
 return f'<text x="{x}" y="{y}" font-size="{z}" font-weight="{weight}" fill="{c}">{html.escape(str(v))}</text>'
s="""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="826" viewBox="0 0 960 826">
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#122643"/><stop offset="1" stop-color="#090f20"/></linearGradient>
<linearGradient id="bar" x2="0" y2="1"><stop stop-color="#5df6d9"/><stop offset="1" stop-color="#5898ff"/></linearGradient></defs>
<style>.usage{transform-box:fill-box;transform-origin:left center;animation:reveal 1.1s cubic-bezier(.22,.7,.25,1) backwards}@keyframes reveal{from{transform:scaleX(0)}to{transform:scaleX(1)}}.bar{transform-origin:0 733px}@keyframes grow{from{transform:scaleY(.01)}to{transform:scaleY(1)}}.bar{animation:grow .85s cubic-bezier(.2,.75,.3,1) backwards,glint 14s ease-in-out infinite}@keyframes glint{0%,20%,100%{opacity:1}10%{opacity:.84}}.ring{animation:pulse 3s ease-in-out infinite}@keyframes pulse{50%{opacity:.15}}@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>
<rect width="960" height="826" rx="32" fill="url(#bg)"/><g font-family="Arial,sans-serif">"""
icons=['M3 2H20V22H3ZM7 2V22M11 7H16','M12 1L15 8L23 9L17 15L19 23L12 19L5 23L7 15L1 9L9 8Z','M1 13H6L10 3L14 21L18 11H23','M14 1L4 14H11L10 23L21 9H14Z']
header=s

def language_panel(svg,wide):
    items=sorted(langs.items(),key=lambda item:(-item[1],item[0].casefold()))
    total=sum(langs.values())
    cols=2 if wide else 1
    spacing=56 if wide else 86
    y0=185 if wide else 441
    rows=max(1,(len(items)+cols-1)//cols)
    shift=(rows-1)*spacing
    height=(410 if wide else 826)+shift
    base=410 if wide else 826
    svg=svg.replace(f'height="{base}"',f'height="{height}"').replace(f'960 {base}"',f'960 {height}"')
    svg+=label(30 if wide else 42,149 if wide else 378,'Languages by code size',19 if wide else 34,'white',600)
    if not items:
        svg+=label(30 if wide else 42,y0,'No language data yet',17 if wide else 32)
    for i,(name,size) in enumerate(items):
        x=30+(i%2)*466 if wide else 42
        y=y0+(i//cols)*spacing
        width=434 if wide else 876
        col=palette[name]
        pct=100*size/total if total else 0
        percent='&lt;0.1%' if 0<pct<.1 else f'{pct:.1f}%'
        z=17 if wide else 34
        h=7 if wide else 13
        cy=y+(12 if wide else 19)
        svg+=label(x,y,name,min(z,(width-6*z)//len(name)),'#dbe8fa',500)
        svg+=f'<text x="{x+width}" y="{y}" font-size="{z}" fill="#b6cce4" text-anchor="end">{percent}</text>'
        svg+=f'<rect x="{x}" y="{cy}" width="{width}" height="{h}" rx="{h/2}" fill="#253a54"/>'
        bar=width*pct/100
        svg+=f'<rect class="usage" x="{x}" y="{cy}" width="{bar:.5f}" height="{h}" rx="{h/2}" fill="{col}" style="animation-delay:{min(i,14)*.055:.3f}s"><title>{html.escape(name)} · {size:,} bytes</title></rect>'
        svg+=f'<circle cx="{x+width-5*z}" cy="{y-z*.34}" r="{z*.24}" fill="{col}" stroke="#acbfd6" stroke-width=".6"/>'
    return svg+f'<g transform="translate(0 {shift})">'

for i,(title,value) in enumerate(zip(['Public repos','Stars','Contributions','Best streak'],[repos['totalCount'],sum(r['stargazerCount'] for r in repos['nodes']),sum(counts),str(best)+(' day' if best==1 else ' days')])):
 x,y=30+460*(i%2),28+154*(i//2)
 c=colors[i]
 s+=f'<rect x="{x}" y="{y}" width="440" height="136" rx="22" fill="#101c32" stroke="#2a405e"/><circle cx="{x+62}" cy="{y+68}" r="39" fill="{c}" opacity=".10"/><path d="{icons[i]}" transform="translate({x+39} {y+45}) scale(1.9)" stroke="{c}" fill="none" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"/>'
 s+=label(x+122,y+48,title,34)+label(x+122,y+108,value,55,c,700)
s=language_panel(s,False)
s+=label(42,553,'Weekly activity',33,'white',600)+label(439,553,days[0]['date']+'  /  '+days[-1]['date'],32)
weeks=[sum(d['contributionCount'] for d in w['contributionDays']) for w in data['contributionsCollection']['contributionCalendar']['weeks']]
for y in (590,660,733):
 s+=f'<path d="M42 {y}H918" stroke="#2a405e" stroke-dasharray="5 7"/>'
for i,n in enumerate(weeks):
 h=max(6,140*n/max(1,max(weeks))) if n else 3
 x=42+i*876/len(weeks)
 fill='url(#bar)' if n else '#405774'
 s+=f'<rect class="bar" x="{x:.2f}" y="{733-h}" width="11" height="{h}" rx="4" style="animation-delay:{i*.014:.3f}s" fill="{fill}"><title>{n} contributions</title></rect>'
s+='<circle class="ring" cx="55" cy="784" r="15" fill="#297576"/><circle cx="55" cy="784" r="7" fill="#59e6cf"/>'
s+=label(85,794,'Last Updated · '+stamp+' (UTC+6)',34,'#8cebdc')
open('activity.svg','w').write(s+'</g></g></svg>')

# Wide layout for desktop
s=header.replace("826","410").replace("733px","343px").replace('rx="32"','rx="20"')
metrics=[repos['totalCount'],sum(r['stargazerCount'] for r in repos['nodes']),sum(counts),str(best)+(' day' if best==1 else ' days')]
for i,(title,value) in enumerate(zip(['Public repos','Stars','Contributions','Best streak'],metrics)):
 x=24+231*i
 c=colors[i]
 s+=f'<rect x="{x}" y="22" width="219" height="88" rx="13" fill="#101c32" stroke="#263e59"/><circle cx="{x+36}" cy="66" r="20" fill="{c}" opacity=".1"/><path d="{icons[i]}" transform="translate({x+25} 55) scale(.9)" stroke="{c}" fill="none" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"/>'
 s+=label(x+69,56,title,17)+label(x+69,88,value,29,c,700)
s=language_panel(s,True)
s+='<path d="M30 207H930M30 363H930" stroke="#263c54"/>'
s+=label(30,242,'Weekly activity',19,'white',600)
s+=f'<text x="930" y="242" text-anchor="end" font-size="16" fill="#afc2dc">{days[0]["date"]}  /  {days[-1]["date"]}</text>'
for y in [260,301,343]:
 s+=f'<path d="M30 {y}H930" stroke="#314359" stroke-dasharray="3 6"/>'
for i,n in enumerate(weeks):
 h=max(4,82*n/max(1,max(weeks))) if n else 2
 x=31+i*900/len(weeks)
 fill='url(#bar)' if n else '#435976'
 s+=f'<rect class="bar" x="{x:.2f}" y="{343-h}" width="10" height="{h}" rx="3" style="animation-delay:{i*.019:.3f}s" fill="{fill}"><title>{n} contributions</title></rect>'
s+='<circle class="ring" cx="36" cy="385" r="8" fill="#22615d"/><circle cx="36" cy="385" r="4" fill="#64e7d4"/>'
s+=label(54,391,'Last Updated · '+stamp+' (UTC+6)',16,'#9edbd8')
open('activity-wide.svg','w').write(s+'</g></g></svg>')

