"""Overture (ruas) -> site/malha.json, a rede usada em "Meu trajeto".
Uso: malha.py roads.parquet   (roads: type=segment com connectors e access_restrictions; ver geo.py para a área)"""
import sys,json,collections,numpy as np,pyarrow.parquet as pq,shapely,os
from shapely.ops import substring
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
CL=['motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street','pedestrian']   # pedestrian: calçadões, só a pé
base=json.load(open('site/base.json'))
def dec(l):
    x=y=0;o=[]
    for i in range(0,len(l),2): x+=l[i];y+=l[i+1];o.append((x/1e5-47.3,y/1e5-23.1))
    return o
area=shapely.unary_union([shapely.make_valid(shapely.Polygon(dec(l))) for l in base['limite']]).buffer(.012);shapely.prepare(area)
t=pq.read_table(sys.argv[1]);cl=t['class'].to_pylist();g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))
inn=shapely.intersects(area,g);nm=t['names'].to_pylist();con=t['connectors'].to_pylist();ar=t['access_restrictions'].to_pylist();sub=t['subclass'].to_pylist()
def mao(rs):   # 0 = dois sentidos, 1 = só no sentido do traçado, 2 = só contra; None = fechada para carros
    f=b=True
    for r in rs or []:
        w=r.get('when') or {}
        if r['access_type']!='denied' or r.get('between') or w.get('during') or w.get('using') or w.get('vehicle') or w.get('recognized'): continue
        if w.get('mode') and not set(w['mode'])&{'vehicle','motor_vehicle','car'}: continue
        h=w.get('heading')
        if h=='backward': b=False
        elif h=='forward': f=False
        else: f=b=False
    return None if not(f or b) else 0 if f and b else 1 if f else 2
E=[];pos={}
for c,x,i,n,k,a,s in zip(cl,g,inn,nm,con,ar,sub):
    if not i or c not in CL or x.geom_type!='LineString' or not k: continue
    m=0 if c=='pedestrian' else mao(a)
    if m is None or c=='pedestrian' and not (n or {}).get('primary'): continue
    k=sorted(k,key=lambda q:q['at']);nome=(n or {}).get('primary') or ''
    for p,q in zip(k,k[1:]):
        if q['at']<=p['at']: continue
        z=substring(x,p['at'],q['at'],normalized=True)
        if z.geom_type!='LineString' or z.length==0: continue
        co=list(z.coords);pos[p['connector_id']]=co[0];pos[q['connector_id']]=co[-1];E.append([p['connector_id'],q['connector_id'],CL.index(c),m,nome,co])
print('arestas',len(E),'mão única',sum(e[3]>0 for e in E))
def inv(e): return [e[1],e[0],e[2],{0:0,1:2,2:1}[e[3]],e[4],e[5][::-1]]
def maior(E):   # só o maior pedaço em que se vai e volta de carro
    ids={k:i for i,k in enumerate({k for e in E for k in e[:2]})};r=[];c=[]
    for u,v,_,m,*_ in E:
        if m!=2: r.append(ids[u]);c.append(ids[v])
        if m!=1: r.append(ids[v]);c.append(ids[u])
    _,l=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(ids),)*2).tocsr(),connection='strong');b=np.bincount(l).argmax()
    print('nós',len(ids),'no maior pedaço',int((l==b).sum()));return [e for e in E if l[ids[e[0]]]==b and l[ids[e[1]]]==b]
PED=[e for e in E if e[2]==8];E=maior([e for e in E if e[2]!=8])
S={k for e in E for k in e[:2]}
while True:   # calçadões ligados à rede
    a=[e for e in PED if e[0] in S or e[1] in S]
    if not a: break
    PED=[e for e in PED if not(e[0] in S or e[1] in S)];E+=a;S|={k for e in a for k in e[:2]}
print('calçadões',sum(e[2]==8 for e in E))
inc=collections.defaultdict(set)
for i,e in enumerate(E): inc[e[0]].add(i);inc[e[1]].add(i)
for v in list(inc):   # junta trechos seguidos da mesma rua
    s=inc[v]
    if len(s)!=2: continue
    a,b=(E[i] for i in s);ia,ib=s
    if a[2]!=b[2] or a[4]!=b[4] or a[0]==a[1] or b[0]==b[1]: continue
    if a[1]!=v: a=inv(a)
    if b[0]!=v: b=inv(b)
    if a[3]!=b[3] or a[0]==b[1]: continue
    E[ia]=[a[0],b[1],a[2],a[3],a[4],a[5]+b[5][1:]];E[ib]=None;inc[b[1]].discard(ib);inc[b[1]].add(ia);del inc[v]
E=[e for e in E if e]
no={k:i for i,k in enumerate(sorted({k for e in E for k in e[:2]},key=lambda k:pos[k]))};q=lambda p:(round((p[0]+47.3)*1e5),round((p[1]+23.1)*1e5))
P=[0]*(2*len(no));px=py=0
for k,i in no.items(): x,y=q(pos[k]);P[2*i]=x-px;P[2*i+1]=y-py;px,py=x,y
N=['']+[n for n,_ in collections.Counter(e[4] for e in E if e[4]).most_common()];ni={n:i for i,n in enumerate(N)}
A=[]
for u,v,c,m,n,co in E:
    d=shapely.LineString(co).simplify(2e-5).coords;p=[q(z) for z in d];o=[no[u],no[v],c*3+m,ni[n]]
    for a,b in zip(p,p[1:-1]): o+=[b[0]-a[0],b[1]-a[1]]
    A.append(o)
json.dump(dict(classes=CL,nos=P,nomes=N,arestas=A),open('site/malha.json','w'),ensure_ascii=False,separators=(',',':'))
print('final',len(no),'nós',len(A),'arestas',len(N),'nomes',os.path.getsize('site/malha.json')//1024,'KB')
