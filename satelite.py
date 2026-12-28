"""Imagem de satélite do mapa: baixa do acervo aberto do CBERS-4A na AWS, colore, alinha às ruas e corta em quadros.
Uso: python satelite.py PASTA_DE_TRABALHO   (gera site/sat/; não faz parte da atualização mensal)
Precisa de: pip install rasterio numpy scipy pillow

Imagens: CBERS-4A, câmera WPM, 2 m por ponto. INPE/CRESDA, acervo https://registry.opendata.aws/cbers/, licença CC BY-SA 3.0.
Os quadros gerados são obra derivada e seguem a mesma licença. O site mostra o crédito em cima da imagem.

Cada quadro tem 1024 x 1024 pontos, no sistema do mapa (1 unidade = 1e-4 grau de latitude; x já vezes KX).
No nível 0 cada ponto tem 0,2 unidade (2,2 m); cada nível acima dobra. Arquivo: NIVEL-COLUNA-LINHA.webp, com a linha contada de baixo para cima."""
import sys,os,json,math,glob
import numpy as np,rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.enums import Resampling
from scipy.ndimage import uniform_filter,gaussian_filter
from PIL import Image,ImageDraw
X0,Y0,LAT=-47.3,-23.1,22.9
DATA,QUALIDADE,PERTO='ago/2025',78,30   # quando a imagem foi feita; qualidade dos quadros; folga em volta dos registros, em unidades do mapa
# cenas em ordem de preferência. C e b0: desvio medido contra o Sentinel-2 (metros a leste e a norte = c0 + c1*(lon-b0) + c2*(lat-b0)); pan: desvio da banda de 2 m
CENAS=[
 {'cena': 'CBERS_4A_WPM_20250801_203_142_L4', 'b0': [-47.24, -23.06], 'C': [[8.21, -7.95, -5.61], [9.75, -42.22, -43.36]], 'pan': [-0.4, -0.2]}]
BALDE='/vsicurl/https://brazil-eosats.s3.us-west-2.amazonaws.com/CBERS4A/WPM/'
KX=math.cos(math.radians(LAT));T=1024;PX=.2;U=T*PX;NIVEIS=5;BORDA=16
AQUI=os.path.dirname(os.path.abspath(__file__));SITE=AQUI+'/site';TRAB=sys.argv[1]
def traco(l): return np.array(l).reshape(-1,2).cumsum(0)*.1*[KX,1]
LIMITE=[traco(l) for l in json.load(open(SITE+'/base.json'))['limite']]
def abre(cena,b):
    p,r=cena.split('_')[4:6];return rasterio.open(f'{BALDE}{p}/{r}/{cena}/{cena}_BAND{b}.tif')
def desvio(c,lon,lat):   # metros a leste e a norte em que a cena está fora do lugar
    return [k[0]+k[1]*(lon-c['b0'][0])+k[2]*(lat-c['b0'][1]) for k in c['C']]
def le(c,b,x0,y1,n,px,modo=Resampling.cubic):
    """Lê n x n pontos a partir do canto (x0,y1), em unidades do mapa, já com a correção de posição."""
    lon,lat=X0+x0/KX*1e-4,Y0+y1*1e-4;e,m=desvio(c,lon+n*px/2e4/KX,lat-n*px/2e4)
    if b==0: e+=c['pan'][0];m+=c['pan'][1]
    t=from_origin(lon+e/111200/KX,lat+m/111200,px*1e-4/KX,px*1e-4)
    with abre(c['cena'],b) as s,WarpedVRT(s,crs='EPSG:4326',transform=t,width=n,height=n,resampling=modo,nodata=0) as v: return v.read(1).astype('f4')
def dentro(x0,y1,n,px,folga=6):
    m=Image.new('L',(n,n));d=ImageDraw.Draw(m)
    for l in LIMITE:
        q=[((x-x0)/px,(y1-y)/px) for x,y in l];d.polygon(q,fill=1);d.line(q+q[:1],fill=1,width=folga)
    return np.array(m)>0
def tons(c):
    """Pontos claro e escuro de cada cor, medidos na cena inteira dentro do limite, para todos os quadros saírem iguais."""
    a=np.vstack(LIMITE);x0,y1=a[:,0].min(),a[:,1].max();n=1200;px=max(np.ptp(a[:,0]),np.ptp(a[:,1]))/n;m=dentro(x0,y1,n,px)
    o=[]
    for b in(3,2,1): v=le(c,b,x0,y1,n,px,Resampling.nearest);v=v[m&(v>0)];o.append([float(q) for q in np.percentile(v,[.5,99.3])])
    return o
def nitida(I,s=.8,n=5):   # desfaz parte do borrão da câmera (Richardson-Lucy)
    o=I.copy()
    for _ in range(n): o*=gaussian_filter(I/np.maximum(gaussian_filter(o,s),1),s)
    return o
TETO=2.4;curva=lambda v:(1-np.exp(-1.35*np.maximum(0,v)**.85))/(1-np.exp(-1.35*TETO**.85))   # comprime os claros, para os telhados não virarem manchas brancas
def quadro(i,j):
    f=f'{TRAB}/0-{i}-{j}.png'
    if os.path.exists(f): return
    x0,y1=i*U,(j+1)*U;m=dentro(x0,y1,T,PX)
    if not m.any(): return
    n=T+2*BORDA;o=np.zeros((T,T,3),'u1');falta=m.copy()
    for c in CENAS:
        if not falta.any(): break
        P,R,G,B=(le(c,b,x0-BORDA*PX,y1+BORDA*PX,n,PX) for b in(0,3,2,1));ok=(P>0)&(R>0)&(G>0)&(B>0)
        if not ok.any(): continue
        ganho=np.clip(nitida(P)/np.maximum(1,uniform_filter(P,5)),.4,2.4)   # o detalhe vem da banda de 2 m; a cor, das de 8 m
        I=np.dstack([np.minimum(curva((x*ganho-lo)/(hi-lo)),1)*255 for x,(lo,hi) in zip((R,G,B),c['tons'])])[BORDA:-BORDA,BORDA:-BORDA]
        k=falta&ok[BORDA:-BORDA,BORDA:-BORDA];o[k]=I[k].astype('u1');falta&=~k
    if falta.sum()>50: print('sem imagem em',i,j,int(falta.sum()),flush=True)
    Image.fromarray(o).save(f,compress_level=1)
def grava():
    """Níveis reduzidos e lista dos quadros. O nível 0 só fica onde há registros por perto; no resto vale o nível 1."""
    os.makedirs(SITE+'/sat',exist_ok=True)
    for f in glob.glob(SITE+'/sat/*-*-*.webp'): os.remove(f)
    L=[l.split(',') for l in open(SITE+'/ocorrencias.csv').read().split('\n')];h=[c.strip() for c in L[0]];a,b=h.index('x'),h.index('y')
    perto={(math.floor((int(l[a])*KX+u)/U),math.floor((int(l[b])+v)/U)) for l in L[1:] if len(l)>b and l[a].strip() not in('','-1') for u in(-PERTO,PERTO) for v in(-PERTO,PERTO)}
    ha={tuple(map(int,os.path.basename(f)[:-4].split('-')[1:])) for f in glob.glob(TRAB+'/0-*.png')};lista=[]
    def salva(z,i,j,im): im.save(f'{SITE}/sat/{z}-{i}-{j}.webp',quality=QUALIDADE,method=4)
    im0=lambda i,j:Image.open(f'{TRAB}/0-{i}-{j}.png')
    with ThreadPoolExecutor(4) as t: list(t.map(lambda q:q in perto and salva(0,*q,im0(*q)),ha))
    lista.append(sorted(ha&perto));pega=im0
    for z in range(1,NIVEIS):
        acima={(i//2,j//2) for i,j in ha};novo={}
        def une(q):
            o=Image.new('RGB',(T,T))
            for u in(0,1):
                for v in(0,1):
                    k=(q[0]*2+u,q[1]*2+v)
                    if k in ha: o.paste(pega(*k).resize((T//2,T//2),Image.BOX),(u*T//2,(1-v)*T//2))
            novo[q]=o;salva(z,*q,o)
        with ThreadPoolExecutor(4) as t: list(t.map(une,acima))
        ha=acima;lista.append(sorted(ha));pega=(lambda d:lambda i,j:d[i,j])(novo)
    json.dump({'px':PX,'t':T,'data':DATA,'q':[[f'{i}-{j}' for i,j in l] for l in lista]},open(SITE+'/sat/quadros.json','w'),separators=(',',':'))
    print([len(l) for l in lista],round(sum(os.path.getsize(f) for f in glob.glob(SITE+'/sat/*'))/1e6,1),'MB')
if __name__=='__main__':
    os.makedirs(TRAB,exist_ok=True)
    with ThreadPoolExecutor(4) as t:
        dia=lambda c:c['cena'].split('_')[3];um={dia(c):c for c in CENAS[::-1]}   # cenas do mesmo dia usam os mesmos tons, para não haver emenda
        for d,q in zip(um,t.map(tons,um.values())): um[d]['tons']=q
        for c in CENAS: c['tons']=q=um[dia(c)]['tons'];print(c['cena'],[[round(v) for v in p] for p in q],flush=True)
    a=np.vstack(LIMITE);F=[(i,j) for i in range(int(a[:,0].min()//U),int(a[:,0].max()//U)+1) for j in range(int(a[:,1].min()//U),int(a[:,1].max()//U)+1)]
    with ThreadPoolExecutor(14) as t: list(t.map(lambda q:quadro(*q),F))
    grava()
