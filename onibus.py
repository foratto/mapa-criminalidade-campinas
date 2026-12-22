"""Pasta de baixa_onibus.py -> site/onibus.json: pontos, caminho entre pontos e partidas por hora de cada linha e sentido.
O trajeto da EMDEC vem em pedaços fora de ordem: a ordem sai da sequência dos pontos, pelo caminho mais curto sobre o próprio trajeto."""
import sys,os,json,re,html,math,heapq,collections
import numpy as np
D=sys.argv[1]+'/';KX=math.cos(math.radians(22.9));MET=1.112   # unidade daqui: 1e-5 grau
def g(f):
    t=open(f,encoding='utf-8',errors='replace').read();return json.loads(t[t.index('{'):t.rindex('}')+1])['features']
AB={'R':'Rua','AV':'Avenida','ROD':'Rodovia','PCA':'Praça','PC':'Praça','AL':'Alameda','EST':'Estrada','ESTR':'Estrada','VD':'Viaduto','VIA':'Via','DR':'Dr.','PROF':'Prof.','PROFA':'Profa.','PST':'Pastor','CB':'Cabo','TEN':'Tenente','CEL':'Coronel','GAL':'General','ENG':'Engenheiro','PRES':'Presidente','SEN':'Senador','DEP':'Deputado','VER':'Vereador','PE':'Padre','STA':'Santa','STO':'Santo','JD':'Jardim','PQ':'Parque','VL':'Vila','CID':'Cidade','TERM':'Terminal','RES':'Residencial','ESTACAO':'Estação','BARAO':'Barão','SAO':'São','JOAO':'João','JOSE':'José','CORACAO':'Coração','UNIVERSITARIO':'Universitário','AMERICA':'América'}
def nome(s):
    s=re.sub(r'\s+(BXC|CXB)$','',re.sub(r'\s+',' ',str(s or '')).strip(' .').upper());o=[]
    for i,w in enumerate(s.split()):
        k=w.strip('.');o.append(AB[k] if k in AB else k if k in('BRT','SP','DIC','EMDEC','PUC','UNICAMP','CDHU') or re.fullmatch(r'[IVX]+',k) else w.lower() if i and w in('DE','DA','DO','DAS','DOS','E') else re.sub(r"[^\W\d_]+",lambda m:m[0].capitalize(),w))
    return ' '.join(o)
def xy(p): return ((p[0]+47.3)*1e5*KX,(p[1]+23.1)*1e5)
def caminho(partes,pts):
    """Caminho por dentro do trajeto passando pelos pontos em ordem: vértices com metros acumulados e a posição de cada ponto."""
    S=[];dono=[]
    for k,p in enumerate(partes): e=[(a,b) for a,b in zip(p,p[1:]) if a!=b];S+=e;dono+=[k]*len(e)
    dono=np.array(dono)
    A=np.array([s[0] for s in S]);B=np.array([s[1] for s in S]);v=B-A;q=(v*v).sum(1);cor=collections.defaultdict(list);pj=[];longe=0
    for p in pts:
        t=np.clip(((np.array(p)-A)*v).sum(1)/q,0,1);c=A+v*t[:,None];e=((c-p)**2).sum(1);i=int(e.argmin());longe=max(longe,e[i]**.5*MET);n=tuple(np.round(c[i],1));cor[i].append((t[i],n));pj.append(n)
    liga2=[]   # pontas soltas: emenda com o pedaço vizinho mais perto (até 40 m)
    for k,p in enumerate(partes):
        for a in(p[0],p[-1]):
            t=np.clip(((np.array(a)-A)*v).sum(1)/q,0,1);c=A+v*t[:,None];e=((c-a)**2).sum(1);e[dono==k]=1e18;i=int(e.argmin())
            if e[i]**.5*MET<40: n=tuple(np.round(c[i],1));cor[i].append((t[i],n));liga2.append((a,n))
    ch=lambda a:(round(a[0],0),round(a[1],0));V=collections.defaultdict(list);P={}
    def liga(a,b):
        k,l=ch(a),ch(b);P.setdefault(k,a);P.setdefault(l,b)
        if k!=l: w=math.dist(P[k],P[l])*MET;V[k].append((l,w));V[l].append((k,w))
    for i,(a,b) in enumerate(S):
        z=[a]+[n for _,n in sorted(cor.get(i,[]))]+[b]
        for m,n in zip(z,z[1:]): liga(m,n)
    for a,n in liga2: liga(a,n)
    def menor(a,b):
        d={a:0};pai={};h=[(0,a)]
        while h:
            c,k=heapq.heappop(h)
            if k==b: break
            if c>d[k]: continue
            for l,w in V[k]:
                if c+w<d.get(l,1e18): d[l]=c+w;pai[l]=k;heapq.heappush(h,(c+w,l))
        if b not in d: return None
        r=[b]
        while r[-1]!=a: r.append(pai[r[-1]])
        return r[::-1]
    sai=[P[ch(pj[0])]];pos=[0];m=0;quebra=0;solto=[0]
    for a,b in zip(pj,pj[1:]):
        r=menor(ch(a),ch(b))
        if r is None: quebra+=1;r=[ch(a),ch(b)]
        for k in r[1:]: m+=math.dist(sai[-1],P[k])*MET;sai.append(P[k])
        pos.append(m)
    return sai,pos,m,quebra,longe
def afina(pts,fixos,tol=4):
    """Douglas-Peucker em metros, sem perder os vértices onde há ponto."""
    keep=set(fixos)|{0,len(pts)-1};L=sorted(keep);X=np.array(pts)*MET
    pil=list(zip(L,L[1:]))
    while pil:
        a,b=pil.pop()
        if b-a<2: continue
        u=X[b]-X[a];w=X[a+1:b]-X[a];n=(u*u).sum();t=np.clip((w@u)/n,0,1) if n else np.zeros(len(w));e=((w-t[:,None]*u)**2).sum(1);i=int(e.argmax())
        if e[i]>tol*tol: keep.add(a+1+i);pil+=[(a,a+1+i),(a+1+i,b)]
    return sorted(keep)
def horas(l):
    t=open(D+f'H{l}.html',encoding='utf-8',errors='replace').read();t=re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',t)));t=re.split(r' Itinerário Sentido',t)[0]
    at=re.search(r'Atualizado em (\S+?),',re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',open(D+f'H{l}.html',encoding='utf-8',errors='replace').read()))))
    o=[]
    for s in t.split('Horários de partida de ')[1:]:
        H=[[0]*24 for _ in range(3)];k=None
        for w in re.findall(r'Dias úteis|Sábados|Domingos/Feriados|\d\d:\d\d',s):
            if w[0] in 'DS': k={'Di':0,'Sá':1,'Do':2}[w[:2]]
            elif k is not None: H[k][int(w[:2])%24]+=1
        o.append(H)
    return o,at and at[1]
A=json.load(open(D+'linhas.json'));PT={};pl=[];R=[];datas=collections.Counter();rel=[];semp=[];fora=[];ruim=[]
for l,inf in A.items():
    H,at=horas(l);datas[at]+=1;Pt=g(D+f'P{l}.js')
    for f in sorted(g(D+f'L{l}.js'),key=lambda f:f['properties']['sentido']):
        s=f['properties']['sentido'];ps=[p for p in Pt if p['properties']['sentido']==s];ps.sort(key=lambda p:p['properties']['ptseqlinha'])
        if len(ps)<2: semp.append(l);continue
        ps=list(ps);c=f['geometry']['coordinates'];c=c if f['geometry']['type']=='MultiLineString' else [c]
        # Alguns pontos vêm fora de lugar na sequência (número repetido ou trocado). Sai o grupo de até 3 cuja ida e volta os vizinhos não pedem.
        ds=lambda a,b:math.dist(a,b)*MET;T=[[xy(q) for q in p] for p in c];tira=0
        VT=np.array([q for p in T for q in p]);ps=[p for p in ps if ((VT-xy(p['geometry']['coordinates']))**2).sum(1).min()**.5*MET<600]   # ponto que nem fica no trajeto
        while True:
            z=[xy(p['geometry']['coordinates']) for p in ps];pts,pos,m,qb,lg=caminho(T,z);rz=m/f['properties']['extensao_m'];n=len(z);best=(0,)
            for w in(1,2,3):
                for i in range(n-w+1):
                    j=i+w;d=(ds(z[i-1],z[i]) if i else 0)+(ds(z[j-1],z[j]) if j<n else 0)-(ds(z[i-1],z[j]) if i and j<n else 0)
                    best=max(best,(d-300*w,i,w))
            if n<6 or tira>=8 or best[0]<(1200 if rz<=1.2 else 700) or (rz<=1.2 and (best[1]==0 or best[1]+best[2]==n)): break
            del ps[best[1]:best[1]+best[2]];tira+=best[2]
        fora.append((l,s,tira))
        if not .75<rz<1.3 or qb>1: ruim.append((l,s,round(rz,2),qb));continue   # os dados não fecham: não sugere
        rel.append((l,s,round(m/f['properties']['extensao_m'],2),qb,round(lg)))
        # vértices: junta os iguais e guarda a posição de cada ponto
        acc=[0]
        for a,b in zip(pts,pts[1:]): acc.append(acc[-1]+math.dist(a,b)*MET)
        fx=[];j=0
        for q in pos:
            while j<len(acc)-1 and acc[j]<q-1e-6: j+=1
            fx.append(j)
        k=afina(pts,fx);ix={v:i for i,v in enumerate(k)};G=[];a=b=0
        for v in k: X,Y=round(pts[v][0]),round(pts[v][1]);G+=[X-a,Y-b];a,b=X,Y
        P=[]
        for p,v in zip(ps,fx):
            q=p['properties'];i=q['ponto_id']
            if i not in PT: x,y=xy(p['geometry']['coordinates']);PT[i]=len(pl);n=q['ende_numero'];pl.append([round(x),round(y),nome(q['ende_logradouro'])+(', '+str(n) if n and str(n).strip() not in('0','','SN','S/N') else '')])
            P+=[PT[i],ix[v],1 if q['tipo_uso']=='Desembarque' else 0]
        h=H[s-1] if len(H)>=s else H[0]
        R.append(dict(l=l,n=nome(inf['nome']),s=s,p=P,g=G,h=[''.join(chr(48+min(v,70)) for v in d) for d in h]))
json.dump(dict(data=max(datas,key=datas.get),linhas=len({r['l'] for r in R}),pontos=pl,rotas=R),open('site/onibus.json','w'),ensure_ascii=False,separators=(',',':'))
print('pontos fora de lugar:',sum(x[2] for x in fora),[x for x in fora if x[2]>3]);print('sentidos não sugeridos:',len(ruim),ruim);print(datas,len(R),'rotas',len(pl),'pontos; sem pontos:',semp,os.path.getsize('site/onibus.json')//1024,'KB')
r=sorted(x[2] for x in rel);print('comprimento/oficial',r[0],r[len(r)//20],r[len(r)//2],r[-len(r)//20],r[-1],'quebras',sum(x[3] for x in rel),'ponto mais longe do trajeto (m)',sorted(x[4] for x in rel)[-6:]);print([x for x in rel if x[2]>1.3 or x[2]<.7 or x[3]])
