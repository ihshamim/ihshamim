import os,json,urllib.request as u,collections,html,datetime
query="""{user(login:"ihshamim"){repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER){totalCount nodes{stargazerCount languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}} contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
req=u.Request('https://api.github.com/graphql',json.dumps(dict(query=query)).encode(),{'Authorization':'Bearer '+os.environ['GH_TOKEN']})
data=json.load(u.urlopen(req))['data']['user']
repos=data['repositories']
langs=collections.Counter()
for r in repos['nodes']:
 for e in r['languages']['edges']:langs[e['node']['name']]+=e['size']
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
<style>.bar{transform-origin:0 733px}@keyframes grow{from{transform:scaleY(.01)}to{transform:scaleY(1)}}.bar{animation:grow .85s cubic-bezier(.2,.75,.3,1) backwards,glint 14s ease-in-out infinite}@keyframes glint{0%,20%,100%{opacity:1}10%{opacity:.84}}.ring{animation:pulse 3s ease-in-out infinite}@keyframes pulse{50%{opacity:.15}}@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>
<rect width="960" height="826" rx="32" fill="url(#bg)"/><g font-family="Arial,sans-serif">"""
icons=['M3 2H20V22H3ZM7 2V22M11 7H16','M12 1L15 8L23 9L17 15L19 23L12 19L5 23L7 15L1 9L9 8Z','M1 13H6L10 3L14 21L18 11H23','M14 1L4 14H11L10 23L21 9H14Z']
header=s
for i,(title,value) in enumerate(zip(['Public repos','Stars','Contributions','Best streak'],[repos['totalCount'],sum(r['stargazerCount'] for r in repos['nodes']),sum(counts),str(best)+(' day' if best==1 else ' days')])):
 x,y=30+460*(i%2),28+154*(i//2)
 c=colors[i]
 s+=f'<rect x="{x}" y="{y}" width="440" height="136" rx="22" fill="#101c32" stroke="#2a405e"/><circle cx="{x+62}" cy="{y+68}" r="39" fill="{c}" opacity=".10"/><path d="{icons[i]}" transform="translate({x+39} {y+45}) scale(1.9)" stroke="{c}" fill="none" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"/>'
 s+=label(x+122,y+48,title,34)+label(x+122,y+108,value,55,c,700)
s+=label(42,378,'Top languages by code size',33,'white',600)
for i,(name,size) in enumerate(langs.most_common(5)):
 x,y=60+(i%3)*295,429+(i//3)*48
 s+=f'<circle cx="{x}" cy="{y-10}" r="9" fill="{colors[i]}"/>'+label(x+21,y,name,min(34,405//len(name)))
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
open('activity.svg','w').write(s+'</g></svg>')

# Wide layout for desktop
s=header.replace("826","410").replace("733px","343px").replace('rx="32"','rx="20"')
metrics=[repos['totalCount'],sum(r['stargazerCount'] for r in repos['nodes']),sum(counts),str(best)+(' day' if best==1 else ' days')]
for i,(title,value) in enumerate(zip(['Public repos','Stars','Contributions','Best streak'],metrics)):
 x=24+231*i
 c=colors[i]
 s+=f'<rect x="{x}" y="22" width="219" height="88" rx="13" fill="#101c32" stroke="#263e59"/><circle cx="{x+36}" cy="66" r="20" fill="{c}" opacity=".1"/><path d="{icons[i]}" transform="translate({x+25} 55) scale(.9)" stroke="{c}" fill="none" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"/>'
 s+=label(x+69,56,title,17)+label(x+69,88,value,29,c,700)
s+=label(30,149,'Top languages by code size',19,'white',600)
for i,(name,size) in enumerate(langs.most_common(5)):
 x=36+183*i
 s+=f'<circle cx="{x}" cy="179" r="5" fill="{colors[i]}"/>'+label(x+14,185,name,min(17,240//len(name)))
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
open('activity-wide.svg','w').write(s+'</g></svg>')
