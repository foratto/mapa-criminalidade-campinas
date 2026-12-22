"""Alerta de estupros em locais públicos -> site/alerta.json. Só totais por região ampla (5 grupos de áreas de delegacia).
Nunca grava bairro, rua, ponto, mês ou cruzamento de região com horário. Uso: alerta.py a.parquet b.parquet ..."""
import sys,json,re
import numpy as np,pandas as pd,shapely
from etl import sem,lim
MIN=10   # região com menos registros que isso não mostra número
REG=[('Centro, Cambuí, Castelo e Proença',[1,3,10,13],'Centro'),('Taquaral, Barão Geraldo, Padre Anchieta e Sousas',[4,7,8,12],'Norte e leste'),('Ponte Preta, Nova Europa e Jardim do Lago',[2,5],'Sul'),('Ouro Verde, DICs, Campo Belo e Viracopos',[6,9,14],'Sudoeste'),('Campo Grande, Satélite Íris e Florence',[11],'Noroeste')]
PT={'Via Publica','Terminal/Estacao','Rodovia/Estrada','Area nao Ocupada'}
PS={'Via Publica','Rodoviario','Passarela','Praca','Parque/Bosque/Horto/Reserva','Onibus/Lotacao/Trolebus','Interior de Transporte Coletivo','Transeunte','De Frente a Residencia da Vitima','Terreno Baldio','Estacionamento'}
CT={'Residencia','Condominio Residencial'};CS={'Casa','Casas','Apartamento','Apartamentos','Moradia','Area Comum'}
L=[]
for f in sys.argv[1:]:
    d=pd.read_parquet(f);d.columns=[sem(c).replace('CIRCUNCRICAO','CIRCUNSCRICAO') for c in d.columns];L.append(d)
d=pd.concat(L,ignore_index=True)
def dp(s):
    s=str(s);m=re.match(r'0?(\d+)',s);return 14 if 'AEROP' in s else int(m[1]) if m else 0
d['r']=d.NOME_DELEGACIA_CIRCUNSCRICAO.map(dp).map({k:i for i,(_,v,_) in enumerate(REG) for k in v})
s=d[d.NATUREZA_APURADA.astype(str).str.upper().str.contains('ESTUPRO')]
T,S=(s[c].map(lambda v:sem(lim(v))) for c in('DESCR_TIPOLOCAL','DESCR_SUBTIPOLOCAL'))
pub=T.isin(PT)|S.isin(PS);casa=~pub&(T.isin(CT)|((T=='')&S.isin(CS)))
p=s[pub];per=[0]*5;semh=0
for h,q in zip(p.HORA_OCORRENCIA_BO.map(lim),p.DESC_PERIODO.map(lambda v:sem(lim(v)).upper())):
    m=re.match(r'^(?:\d{4}-\d\d-\d\d[ T])?(\d{1,2}):\d\d',h)
    if m: k=int(m[1])//6
    else: semh+=1;k=0 if 'MADRUG' in q else 1 if 'MANH' in q else 2 if 'TARDE' in q else 3 if 'NOITE' in q else 4
    per[k]+=1
n=p.r.value_counts();cont=[int(n.get(i,0)) for i in range(len(REG))]
# desenho das regiões: cada quadrado de cerca de 300 m fica com a região mais comum entre os registros mais próximos
num=lambda c:pd.to_numeric(d[c].astype(str).str.replace(',','.'),errors='coerce')
la,lo=num('LATITUDE'),num('LONGITUDE');ok=la.between(-23.07,-22.72)&lo.between(-47.25,-46.81)&d.r.notna()
kx=np.cos(np.radians(22.9));u=pd.DataFrame({'x':((lo[ok]+47.3)*1e4*kx).round(),'y':((la[ok]+23.1)*1e4).round(),'r':d.r[ok].astype(int)}).groupby(['x','y']).r.agg(lambda v:v.mode()[0]).reset_index()
P=u[['x','y']].to_numpy();R=u.r.to_numpy()
def dec(l):
    a=np.array(l).reshape(-1,2).cumsum(0);return shapely.Polygon(np.c_[a[:,0]*.1*kx,a[:,1]*.1])
C=max((dec(l).buffer(0) for l in json.load(open('site/base.json'))['limite']),key=lambda g:g.area)
x0,y0,x1,y1=C.bounds;q=27;caixas=[[] for _ in REG]
for x in np.arange(x0,x1,q):
    for y in np.arange(y0,y1,q):
        b=shapely.box(x,y,x+q,y+q)
        if not C.intersects(b): continue
        e=((P-[x+q/2,y+q/2])**2).sum(1);v=R[np.argpartition(e,25)[:25]];caixas[np.bincount(v,minlength=len(REG)).argmax()].append(b)
g=shapely.coverage_simplify([shapely.union_all(c) for c in caixas],60)
def partes(z):
    z=shapely.intersection(z.buffer(1),C);ps=[a for a in shapely.get_parts(z) if a.geom_type=='Polygon' and a.area>30000];return ps
sai=[]
for i,(nm,_,ct) in enumerate(REG):
    ps=partes(g[i]);c=shapely.Point(shapely.maximum_inscribed_circle(max(ps,key=lambda z:z.area),5).coords[0]);sai.append(dict(nome=nm,curto=ct,n=cont[i] if cont[i]>=MIN else None,c=[round(c.x),round(c.y)],p=[[[round(a),round(b)] for a,b in z.exterior.simplify(3).coords] for z in ps]))
o=dict(total=len(s),publicos=int(pub.sum()),casa=int(casa.sum()),outros=int((~pub&~casa).sum()),periodo=per,sem_hora=semh,sem_hora_total=int(s.HORA_OCORRENCIA_BO.map(lim).eq('').sum()),regioes=sai)
json.dump(o,open('site/alerta.json','w'),ensure_ascii=False,separators=(',',':'));print({k:v for k,v in o.items() if k!='regioes'},[(r['nome'],r['n'],len(r['p'])) for r in sai])
