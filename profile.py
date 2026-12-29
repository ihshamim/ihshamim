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

s='<svg xmlns="http://www.w3.org/2000/svg" width="960" height="680" viewBox="0 0 960 680"><rect width="960" height="680" rx="24" fill="#0b1226"/><g font-family="Arial,sans-serif" fill="white">'
def label(x,y,v,z=35,c='#99b9df'):
 return f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}">{html.escape(str(v))}</text>'
for i,(k,v) in enumerate(zip(['Public repos','Stars','Contributions','Best streak'],[repos['totalCount'],sum(r['stargazerCount'] for r in repos['nodes']),sum(counts),str(best)+' days'])):
 x,y=42+460*(i%2),54+127*(i//2)
 s+=label(x,y,k)+label(x,y+60,v,55,'#70efdf')
s+=label(42,306,'Top languages by code size')
names=[k for k,v in langs.most_common(5)]
for i,row in enumerate([names[:3],names[3:]]):
 v='  ·  '.join(row)
 s+=label(42,349+i*42,v,min(36,1350//max(1,len(v))),'white')
s+=label(42,453,'Weekly activity  /  '+days[0]['date']+' to '+days[-1]['date'],31)
weeks=[sum(counts[i:i+7]) for i in range(0,len(counts),7)]
for i,n in enumerate(weeks):
 h=3+105*n/max(1,max(weeks))
 s+=f'<rect x="{42+i*16.5}" y="{580-h}" width="11" height="{h}" rx="4" fill="#66cfff"/>'
from zoneinfo import ZoneInfo
stamp = datetime.datetime.now(ZoneInfo("Asia/Dhaka")).strftime("%d %b %Y · %I:%M %p")
s += '<path d="M42 604H918" stroke="#284059" stroke-width="2"/>'
s += label(42,651,'Last Updated · '+stamp+' (UTC+6)',30,'#70efdf')
open('activity.svg','w').write(s+'</g></svg>')

