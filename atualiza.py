"""Atualização mensal do portal. Trabalha numa cópia em TRAB: nada do que está no ar muda até a etapa "copia".
Uso, nesta ordem (cada etapa imprime o que achou; código de saída 1 = parar e manter a versão no ar):
  atualiza.py baixa     confere se a SSP publicou algo novo; baixa planilhas e linhas de ônibus (pode repetir: retoma)
  atualiza.py gera      refaz todos os arquivos do site na cópia
  atualiza.py confere   compara com a versão no ar; só com "TUDO CERTO" pode seguir
  atualiza.py copia     leva a cópia para a pasta do projeto (depois disso, republicar)
  atualiza.py registra  só depois de republicar: anota quais planilhas já entraram"""
import sys,os,json,re,shutil,subprocess,zipfile,datetime as dt,time,filecmp
from concurrent.futures import ThreadPoolExecutor
PROJ=os.path.dirname(os.path.abspath(__file__));TRAB=os.environ.get('TRAB',os.path.expanduser('~/atualiza'))
COD,DAD,BUS=TRAB+'/portal',TRAB+'/dados',TRAB+'/onibus';SITE=COD+'/site';NOAR=PROJ+'/site'
URL='https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_%d.xlsx'
ANO0=2024;ESTADO=PROJ+'/estado.json';PLANO=TRAB+'/plano.json'
ler=lambda f,p=None:json.load(open(f)) if os.path.exists(f) else p
def grava(f,o): json.dump(o,open(f,'w'),ensure_ascii=False,indent=1)
def roda(*c,cwd=None,t=560):
    r=subprocess.run(c,cwd=cwd,capture_output=True,text=True,timeout=t);return r.returncode,r.stdout+r.stderr
def cabeca(ano):
    for k in range(3):
        _,s=roda('curl','-sI','-m','40',URL%ano);st=re.findall(r'^HTTP/\S+ (\d+)(?! Connection)',s,re.M);st=st[-1] if st else ''
        if st=='404': return None
        if st=='200': g=lambda c:(re.findall(rf'^{c}: *(.*?)\r?$',s,re.M|re.I) or [''])[-1];return dict(etag=g('etag'),tam=int(g('content-length')),data=g('last-modified'))
        time.sleep(4)
    sys.exit(f'PARAR: o site da SSP não respondeu sobre a planilha de {ano} (última resposta: {st or "nenhuma"}).')
def baixa():
    hoje=dt.date.today();os.makedirs(DAD,exist_ok=True);est=ler(ESTADO,{'arquivos':{}})
    arq={a:cabeca(a) for a in range(ANO0,hoje.year+1)}
    falta=[a for a,h in arq.items() if h is None]
    if [a for a in falta if a!=hoje.year]: sys.exit(f'PARAR: a SSP tirou do ar a planilha de {falta}.')
    if falta and (hoje.month,hoje.day)>(3,5): print(f'AVISO: ainda não existe planilha de {hoje.year}.')
    arq={str(a):h for a,h in arq.items() if h};novo=arq!=est['arquivos']
    db=dt.datetime.strptime(ler(NOAR+'/onibus.json')['data'],'%d/%m/%Y').date();obus=(hoje-db).days>=20
    for a,h in arq.items(): print(a,h['data'],'mudou' if h!=est['arquivos'].get(a) else 'igual')
    pl=ler(PLANO,{});pl=dict(novo=novo,arquivos=arq,onibus=obus,onibus_ok=False,dia=str(hoje));grava(PLANO,pl)
    if not novo and not obus: print('NADA NOVO: a SSP ainda não publicou outro mês e as linhas de ônibus são recentes.');return
    def um(a):
        f,p=f'{DAD}/{a}.xlsx',f'{DAD}/{a}.parquet';h=arq[a];m=f'{DAD}/{a}.etag'
        if not(os.path.exists(m) and open(m).read()==h['etag']):
            for x in(f,p): os.path.exists(x) and os.remove(x)
            open(m,'w').write(h['etag'])
        for k in range(5):   # o download costuma vir cortado: retoma
            if os.path.exists(f) and os.path.getsize(f)>=h['tam']: break
            roda('curl','-s','-f','-C','-','-m','400','-o',f,URL%int(a))
        if not os.path.exists(f) or os.path.getsize(f)!=h['tam'] or not zipfile.is_zipfile(f) or zipfile.ZipFile(f).testzip(): os.path.exists(f) and os.remove(f);return f'planilha de {a} veio incompleta'
        if not os.path.exists(p):
            c,s=roda(sys.executable,'etl.py','extrai',f,p+'.tmp',cwd=PROJ)
            if c or 'AVISO' in s: return f'planilha de {a} mudou de formato: '+s[-600:]
            os.rename(p+'.tmp',p);print(a,'extraída:',s.strip()[:220])
    def linhas():
        if not obus: return
        for k in range(2):
            try: c,s=roda(sys.executable,PROJ+'/baixa_onibus.py',BUS,cwd=TRAB,t=530)
            except subprocess.TimeoutExpired: print('ônibus: baixou só uma parte; rode "baixa" de novo para continuar');return
            if not c and 'falhou' not in s: pl['onibus_ok']=True;print('ônibus:',s.strip()[-160:]);return
        print('AVISO: as linhas de ônibus não vieram completas; ficam as que já estão no ar.',s[-300:])
    velho=BUS+'/linhas.json'
    if os.path.exists(velho) and time.time()-os.path.getmtime(velho)>86400: shutil.rmtree(BUS)   # pasta criada por este programa num mês anterior
    with ThreadPoolExecutor(5) as e: b=e.submit(linhas);er=[x for x in(e.map(um,arq) if novo else []) if x];b.result()
    grava(PLANO,pl)
    if er: sys.exit('PARAR: '+' | '.join(er))
    print('BAIXADO')
def gera():
    pl=ler(PLANO);shutil.rmtree(COD,ignore_errors=True);shutil.copytree(PROJ,COD,ignore=shutil.ignore_patterns('__pycache__','sat'));os.makedirs(SITE,exist_ok=True)
    def ok(*c):
        k,s=roda(*c,cwd=COD);open(f'{TRAB}/{os.path.basename(c[1])}.log','w').write(s)
        if k: sys.exit(f'PARAR: {c[1]} falhou: {s[-900:]}')
        return s
    if pl['novo']:
        import pandas as pd
        ps=[f'{DAD}/{a}.parquet' for a in sorted(pl['arquivos'])];vz=[p for p in ps if not len(pd.read_parquet(p))]
        if vz: print('AVISO: planilha ainda sem registros de Campinas:',vz);ps=[p for p in ps if p not in vz]
        ok(sys.executable,'etl.py','junta',*ps)
        with ThreadPoolExecutor(3) as e: [f.result() for f in[e.submit(ok,sys.executable,'trechos.py'),e.submit(ok,'node','comparacao.cjs'),e.submit(ok,sys.executable,'alerta.py',*ps)]]
    if pl['onibus_ok']:
        k,s=roda(sys.executable,'onibus.py',BUS,cwd=COD);a,b=ler(NOAR+'/onibus.json'),None
        try: b=ler(SITE+'/onibus.json')
        except ValueError: pass
        if k or not b or any(abs(len(b[c])/len(a[c])-1)>.12 for c in('rotas','pontos')):
            print('AVISO: as linhas de ônibus vieram muito diferentes; ficam as que já estão no ar.',s[-300:],{c:(len(a[c]),len(b[c]) if b else 0) for c in('rotas','pontos')});shutil.copy2(NOAR+'/onibus.json',SITE)
        else: print('ônibus de',b['data'],{c:(len(a[c]),len(b[c])) for c in('rotas','pontos')})
    print('GERADO')
def tab(d):
    import pandas as pd
    m=ler(d+'/meta.json');o=pd.read_csv(d+'/ocorrencias.csv');o['t']=o.tipo.map(dict(enumerate(m['tipos'])));o['m']=o.mes+(m['ano0']-ANO0)*12;return m,o
def mes_estranho(o,k):
    """O que há de estranho no mês k, comparado com os 12 anteriores."""
    import pandas as pd
    p=[];c=o.groupby('m').size();a=c.reindex(range(k-12,k)).fillna(0);n=int(c.get(k,0));md=a.median()
    if not .55*md<=n<=1.5*md: p.append(f'{n} registros no mês, contra {md:.0f} num mês comum')
    x=pd.crosstab(o.t,o.m)
    for t in x.index:
        q=x.loc[t].reindex(range(k-12,k)).fillna(0).median();v=int(x.loc[t].get(k,0))
        if q>=30 and not .3*q<=v<=2.5*q: p.append(f'{t}: {v} no mês, contra {q:.0f} num mês comum')
    for c,nm in(('hora','sem hora'),('x','sem ponto'),('bairro','sem bairro')):
        f=lambda z:z[c].isna().mean()*100
        u,v=f(o[(o.m>=k-12)&(o.m<k)]),f(o[o.m==k])
        if abs(v-u)>20: p.append(f'{v:.0f}% {nm} no mês, contra {u:.0f}%')
    return p
def confere():
    if os.path.exists(TRAB+'/conferido.json'): os.remove(TRAB+'/conferido.json')   # a aprovação anterior deixa de valer
    pl=ler(PLANO);P=[];A=[];(m0,a),(m1,b)=tab(NOAR),tab(SITE);k0,k1=int(a.m.max()),int(b.m.max());ro=lambda k:f'{k%12+1:02d}/{ANO0+k//12}'
    s=b[b.t.str.contains('stupro')];ruim=int(s[['bairro','rua','x','y']].notna().any(axis=1).sum())
    if ruim: P.append(f'PRIVACIDADE: {ruim} crimes sexuais com lugar')
    if len(b)!=m1['linhas']: P.append('ocorrencias.csv e meta.json não batem')
    if sum(1 for _ in open(SITE+'/vias.csv'))!=sum(1 for _ in open(SITE+'/ocorrencias.csv')): P.append('vias.csv e ocorrencias.csv não batem')
    if m1['ano0']!=m0['ano0'] or m1['meses']!=k1+1: P.append('período mudou de início')
    if pl['novo']:
        if k1<k0: P.append(f'faltam meses: ia até {ro(k0)}, agora até {ro(k1)}')
        if k1>k0+1: A.append(f'entraram {k1-k0} meses de uma vez')
        c0,c1=a.groupby('m').size(),b.groupby('m').size()
        if len(c1)!=k1+1: P.append('há mês sem nenhum registro')
        for k in range(k0+1):
            u,v=int(c0.get(k,0)),int(c1.get(k,0))
            if abs(v-u)>max(60,.05*u): P.append(f'{ro(k)} mudou de {u} para {v}')
        if int(c1[c1.index<=k0].sum())<.99*len(a): P.append('sumiram registros antigos')
        for k in range(k0+1,k1+1): P+=[ro(k)+': '+x for x in mes_estranho(b,k)]
        nt=set(m1['tipos'])-set(m0['tipos']);nt and A.append(f'tipos novos: {sorted(nt)}')
        novos=[x for x in m1['bairros'][:200] if x not in m0['bairros']];novos and A.append(f'bairros novos entre os 200 maiores: {novos}')
        if len(set(m0['bairros'][:30])-set(m1['bairros'][:60])): P.append('bairros grandes mudaram de nome: '+str(set(m0['bairros'][:30])-set(m1['bairros'][:60])))
        g=dict(zip(m1['tipos'],m1['grupos']));l=b[b.t.map(g)=='Lesão e homicídio']
        if l.x.isna().mean()<=.5: A.append('a nota do mapa diz que mais da metade das lesões e homicídios não tem ponto; agora tem. Corrigir o texto #legn')
        al=ler(SITE+'/alerta.json')
        if al['total']!=len(s): A.append(f"alerta com {al['total']} e tabela com {len(s)} estupros")
        if any(r['n'] is None for r in al['regioes']): A.append('região do alerta sem número')
    c,t=roda('node','prova_site.cjs',SITE,TRAB,cwd=COD);print(t.strip())
    if c: P.append('a página não passou no teste')
    print(f'no ar: {len(a)} registros até {ro(k0)} | nova: {len(b)} até {ro(k1)}');print('por mês, últimos 6:',b.groupby('m').size().tail(6).rename(ro).to_dict())
    for x in A: print('AVISO:',x)
    if P: print('\n'.join('PROBLEMA: '+x for x in P));sys.exit('PARAR: manter a versão no ar.')
    grava(TRAB+'/conferido.json',dict(linhas=len(b),plano=pl));print('TUDO CERTO')
def copia():
    c=ler(TRAB+'/conferido.json')
    if not c or c['plano']!=ler(PLANO) or c['linhas']!=ler(SITE+'/meta.json')['linhas']: sys.exit('PARAR: rode "confere" antes.')
    mud=[f for f in sorted(os.listdir(SITE)) if os.path.isfile(f'{SITE}/{f}') and not(os.path.exists(f'{NOAR}/{f}') and filecmp.cmp(f'{SITE}/{f}',f'{NOAR}/{f}',False))]   # sat/ (satelite.py) fica fora: não muda todo mês
    for f in mud: shutil.copyfile(f'{SITE}/{f}',f'{NOAR}/{f}')
    time.sleep(10);r=[f for f in mud if not filecmp.cmp(f'{SITE}/{f}',f'{NOAR}/{f}',False)]
    if r: sys.exit(f'PARAR: não copiou direito: {r}')
    print('COPIADO; republicar estes arquivos de',NOAR,mud)
def registra():
    pl=ler(PLANO);grava(ESTADO,dict(arquivos=pl['arquivos'],atualizado=pl['dia']));print('registrado')
if __name__=='__main__': os.makedirs(TRAB,exist_ok=True);{f.__name__:f for f in(baixa,gera,confere,copia,registra)}[sys.argv[1]]()
