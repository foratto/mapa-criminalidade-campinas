"""site/enderecos.json: rua e número -> ponto, para a busca funcionar dentro do aparelho, sem mandar o endereço a ninguém.
Fonte: IBGE, Cadastro Nacional de Endereços para Fins Estatísticos (pelo OpenAddresses e Overture Maps). Uso: enderecos.py ENDERECOS.parquet
Saída: {"nomes":[...],"b":[bairros],"r":[[nome,bairro,n0,x0,y0,dn,dx,dy,...],...]} em unidades do mapa (1e-4 grau; x multiplicado por cos 22,9)."""
import json,math,re,sys,unicodedata
import numpy as np,pandas as pd,pyarrow.parquet as pq,shapely
KX=math.cos(math.radians(22.9));TOL=2.2   # 2,2 unidades = uns 25 m
sa=lambda s:unicodedata.normalize('NFD',s).encode('ascii','ignore').decode().lower()
S='site/';base=json.load(open(S+'base.json'));M=json.load(open(S+'meta.json'));mal=json.load(open(S+'malha.json'))
t=pq.read_table(sys.argv[1],columns=['street','number','geometry']).to_pandas();g=shapely.from_wkb(t.geometry.values)
t['x']=(shapely.get_x(g)+47.3)*1e4*KX;t['y']=(shapely.get_y(g)+23.1)*1e4
P=[]
for l in base['limite']:
    q=np.cumsum(np.array(l).reshape(-1,2),0)*.1;q[:,0]*=KX;P.append(shapely.Polygon(q))
A=shapely.union_all([p.buffer(0) for p in P]);shapely.prepare(A);t=t[shapely.contains_xy(A,t.x,t.y)&t.street.notna()].copy();print(len(t),'endereços na cidade')
t['n']=pd.to_numeric(t.number.fillna('').str.extract(r'^(\d{1,5})\b')[0],errors='coerce')
# nome com acento: o do mapa ou o dos boletins, quando é o mesmo; senão, o do IBGE com iniciais maiúsculas
AC={}
for nm in M['ruas']+mal['nomes']:
    if nm: AC.setdefault(sa(nm),nm)
MIN={'de','da','do','das','dos','e'};TI={'dr':'doutor','dra':'doutora','prof':'professor','profa':'professora','cel':'coronel','cap':'capitao','gal':'general','eng':'engenheiro','pe':'padre'}
def nome(s):
    p=[TI.get(w,w) for w in re.sub(r'[^\w ]',' ',sa(s)).split()];k=' '.join(p)
    return AC.get(k) or AC.get(sa(s)) or ' '.join(w if i and w in MIN else w.capitalize() for i,w in enumerate(p))
u={s:nome(s) for s in t.street.unique()};t['nome']=t.street.map(u);t=t[~t.nome.str.contains(r'^(?:Sem Denominacao|Rua Sem)',regex=True)]
o=pd.read_csv(S+'ocorrencias.csv',usecols=['bairro','rua','x','y']);o=o[(o.x>=0)&(o.bairro>=0)];o['x']*=KX
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
KB=cKDTree(o[['x','y']].values);OB=o.bairro.astype(int).values;PR={M['ruas'][int(k)]:v for k,v in o[o.rua>=0].groupby('rua')}
def bairro(nm,w):   # o bairro mais comum nos boletins dessa rua ali perto; se não houver, o dos 25 registros mais próximos do meio dela
    p=PR.get(nm)
    if p is not None:
        p=p[p.x.between(w.x.min()-15,w.x.max()+15)&p.y.between(w.y.min()-15,w.y.max()+15)]
        if len(p)>=3: return int(p.bairro.mode()[0])
    return int(np.bincount(OB[KB.query([w.x.median(),w.y.median()],25)[1]]).argmax())
def simpl(a):   # pontos (n,x,y) ordenados; guarda só os que a reta entre vizinhos não explica
    fica={0,len(a)-1};pil=[(0,len(a)-1)]
    while pil:
        i,j=pil.pop()
        if j-i<2: continue
        q=(a[i+1:j,0]-a[i,0])/max(1,a[j,0]-a[i,0]);d=np.hypot(a[i+1:j,1]-(a[i,1]+q*(a[j,1]-a[i,1])),a[i+1:j,2]-(a[i,2]+q*(a[j,2]-a[i,2])));k=int(d.argmax())
        if d[k]>TOL: k+=i+1;fica.add(k);pil+=[(i,k),(k,j)]
    return a[sorted(fica)]
R=[];sem=0
for nm,q in t.groupby('nome',sort=True):
    X=q[['x','y']].values;k=np.zeros(len(q),int)
    if np.ptp(X[:,0])+np.ptp(X[:,1])>55: k=connected_components(cKDTree(X).sparse_distance_matrix(cKDTree(X),45,output_type='coo_matrix'),directed=False)[1]   # mesma rua em lugares separados por mais de 500 m
    for z in range(k.max()+1):
        w=q[k==z];v=w[w.n>0]
        if len(w)<2: continue
        cx,cy=w.x.median(),w.y.median();b=bairro(nm,w)
        if len(v)>=2:
            a=v.groupby('n')[['x','y']].median().reset_index().values
            a=a[np.r_[True,np.diff(a[:,0])>0]]
            # número fora da sequência (erro de cadastro): longe dos dois vizinhos, que estão perto entre si
            if len(a)>4:
                m=np.r_[np.hypot(*(a[1:-1,1:]-(a[:-2,1:]+a[2:,1:])/2).T)];viz=np.hypot(*(a[2:,1:]-a[:-2,1:]).T);a=a[np.r_[True,~((m>15)&(viz<15)),True]]
            a=simpl(a)
        else: a=np.array([[0,cx,cy]]);sem+=1
        a=np.rint(a).astype(int);R.append([nm,b,*a[0],*np.diff(a,axis=0).ravel().tolist()])
nomes=sorted({r[0] for r in R});ix={n:i for i,n in enumerate(nomes)}
bs=sorted({r[1] for r in R});jx={b:i for i,b in enumerate(bs)}   # nomes, não índices: a lista de bairros muda todo mês
for r in R:r[0]=ix[r[0]];r[1]=jx[r[1]]
json.dump({'nomes':nomes,'b':[M['bairros'][b] for b in bs],'r':[[int(v) for v in r] for r in R]},open(S+'enderecos.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(nomes),'nomes,',len(R),'ruas,',sem,'sem número,',sum((len(r)-2)//3 for r in R),'pontos')
