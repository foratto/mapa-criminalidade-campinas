"""Liga cada registro a um trecho de rua (cerca de 400 m) da malha: site/trechos.json e site/vias.csv.
Uso: trechos.py   (depois de etl.py junta e malha.py; vias.csv segue a ordem das linhas de ocorrencias.csv)"""
import json,math,re,collections,numpy as np,pandas as pd,shapely
from etl import sem
KX=math.cos(math.radians(22.9));MET=11.12;ALVO=400
J=json.load(open('site/malha.json'));M=json.load(open('site/meta.json'));o=pd.read_csv('site/ocorrencias.csv')
no=np.cumsum(np.array(J['nos']).reshape(-1,2),0)
L=[]
for a in J['arestas']:
    d=np.array(a[4:]).reshape(-1,2);u=no[a[0]];p=np.vstack([u,u+np.cumsum(d,0) if len(d) else np.empty((0,2)),no[a[1]]])*.1;p[:,0]*=KX;L.append(shapely.LineString(p))
L=np.array(L);nome=np.array([a[3] for a in J['arestas']])
# rua = trechos de mesmo nome a menos de 60 m um do outro (separa ruas homônimas); sem nome: cada pedaço é uma
rua=np.full(len(L),-1);ruas=[];tre=np.full(len(L),-1);trechos=[]
g=collections.defaultdict(list)
for i,n in enumerate(nome): g[n].append(i)
def fecha(ix,n):
    ix=np.array(ix);r=len(ruas);ruas.append(int(n));rua[ix]=r
    c=np.array([l.interpolate(.5,normalized=True).coords[0] for l in L[ix]]);p=np.vstack([shapely.get_coordinates(l) for l in L[ix]]);m=p.mean(0)
    v=np.linalg.svd(p-m,full_matrices=False)[2][0] if len(p)>1 else np.array([1,0]);t=(p-m)@v;q=max(1,round((t.max()-t.min())*MET/ALVO))
    b=np.minimum(q-1,((((c-m)@v)-t.min())/max(1e-9,t.max()-t.min())*q).astype(int))
    for k in sorted(set(b)): tre[ix[b==k]]=len(trechos);trechos.append(r)
for n,ix in g.items():
    if n==0:
        for i in ix: fecha([i],0)
        continue
    u=shapely.union_all(shapely.buffer(L[ix],30/MET));ps=list(u.geoms) if u.geom_type=='MultiPolygon' else [u]
    if len(ps)==1: fecha(ix,n);continue
    w=shapely.STRtree(ps).nearest(L[ix])
    for k in range(len(ps)):
        s=[i for i,z in zip(ix,w) if z==k]
        if s: fecha(s,n)
VAZIO={'RUA','AVENIDA','RODOVIA','ESTRADA','PRACA','TRAVESSA','ALAMEDA','VIELA','DOUTOR','DOUTORA','PROFESSOR','PROFESSORA','SENADOR','PREFEITO','CORONEL','GENERAL','ENGENHEIRO','PADRE','BARAO','DONA','DE','DA','DO','DAS','DOS','E','VEREADOR','DEPUTADO','MARECHAL','CAPITAO','MAJOR','TENENTE','COMENDADOR','JORNALISTA','GOVERNADOR','PRESIDENTE','CONEGO','MONSENHOR','DOM','KM','SP'}
ALI={'STA':'SANTA','STO':'SANTO','REG':'REGENTE','7':'SETE','9':'NOVE','11':'ONSE','13':'TRESE','14':'QUATORSE','15':'QUINSE','20':'VINTE','24':'VINTEQUATRO','31':'TRINTAEUM','1':'PRIMEIRO'}
def chave(s):
    s=re.sub(r'[^A-Z0-9 ]',' ',sem(s).upper()).replace('Y','I').replace('Z','S').replace('PH','F').replace('TH','T').replace('W','V');s=re.sub(r'([A-Z])\1+',r'\1',s)
    t=[ALI.get(w,w) for w in s.split()];v={re.sub('[^A-Z]','',x) for x in VAZIO};q=frozenset(w for w in t if w not in v);return q or frozenset(t)
KM=[chave(n) for n in J['nomes']];KR=[chave(n) for n in M['ruas']]
def igual(a,b):
    c=len(a&b);return c>0 and (c==min(len(a),len(b)) or c/len(a|b)>=.5)
ok=np.where(o.x.notna())[0];P=shapely.points(o.x.values[ok]*KX,o.y.values[ok]);T=shapely.STRtree(L)
qi,li=T.query(P,predicate='dwithin',distance=200/MET);d=shapely.distance(P[qi],L[li])*MET
via=np.full(len(o),-1);r=o.rua.fillna(-1).astype(int).values[ok];st=collections.Counter()
ord_=np.lexsort((d,qi));qi,li,d=qi[ord_],li[ord_],d[ord_];ini=np.searchsorted(qi,np.arange(len(ok)+1));memo={}
def bate(a,b):
    k=(a,b)
    if k not in memo: memo[k]=igual(KR[a],KM[b])
    return memo[k]
for i in range(len(ok)):
    s,e=ini[i],ini[i+1];w=-1
    if r[i]>=0:
        for j in range(s,e):
            if nome[li[j]] and bate(r[i],nome[li[j]]): w=j;st['nome confere']+=1;break
    if w<0:
        # sem nome igual por perto: rua mais próxima, até 60 m
        if s<e and d[s]<=60: w=s;st['só a mais próxima' if r[i]>=0 else 'registro sem rua']+=1
        else: st['sem rua por perto']+=1
    if w>=0: via[ok[i]]=tre[li[w]]
print(dict(st),'com ponto',len(ok));print('ruas',len(ruas),'trechos',len(trechos),'usados',len(set(via))-1)
cr=collections.defaultdict(collections.Counter)   # via sem nome no mapa: usa o nome mais citado nos boletins
for i in range(len(ok)):
    if via[ok[i]]>=0 and r[i]>=0 and not ruas[trechos[via[ok[i]]]]: cr[trechos[via[ok[i]]]][M['ruas'][r[i]]]+=1
nr=list(ruas)
for k,c in cr.items():
    n,q=c.most_common(1)[0]
    if q>=3 and q/sum(c.values())>=.5: nr[k]=n
print('sem nome batizadas',sum(isinstance(x,str) for x in nr))
json.dump(dict(ruas=nr,trechos=trechos,arestas=tre.tolist()),open('site/trechos.json','w'),separators=(',',':'),ensure_ascii=False)
open('site/vias.csv','w').write('trecho\n'+'\n'.join('' if v<0 else str(v) for v in via)+'\n')
x=collections.Counter((M['ruas'][r[i]],J['nomes'][ruas[trechos[via[ok[i]]]]]) for i in range(len(ok)) if r[i]>=0 and via[ok[i]]>=0 and not bate(r[i],ruas[trechos[via[ok[i]]]]))
print('divergentes',x.most_common(25))
t=collections.Counter((J['nomes'][ruas[trechos[v]]],ruas and trechos[v]) for v in via if v>=0);print(t.most_common(12))
