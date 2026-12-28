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
s='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="380" viewBox="0 0 1200 380"><rect width="1200" height="380" rx="24" fill="#0b1226"/><g font-family="Arial,sans-serif" fill="white">'
def label(x,y,v,z=22,c='#99b9df'):
 return f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}">{html.escape(str(v))}</text>'
for i,(k,v) in enumerate(zip(['Public repos','Stars','Contributions','Best streak'],[repos['totalCount'],sum(r['stargazerCount'] for r in repos['nodes']),sum(counts),str(best)+' days'])):
 s+=label(45+290*i,48,k)+label(45+290*i,102,v,45,'#70efdf')
s+=label(45,156,'Top languages by code size   /   '+'   ·   '.join(k for k,v in langs.most_common(5)),24,'white')
s+=label(45,211,'Weekly contributions   /   '+days[0]['date']+' to '+days[-1]['date'])
weeks=[sum(counts[i:i+7]) for i in range(0,len(counts),7)]
for i,n in enumerate(weeks):
 h=3+110*n/max(1,max(weeks))
 s+=f'<rect x="{45+i*21}" y="{345-h}" width="14" height="{h}" rx="5" fill="#66cfff"/>'
open('activity.svg','w').write(s+'</g></svg>')
