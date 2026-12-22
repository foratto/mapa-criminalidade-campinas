"""SPDadosCriminais_{ano}.xlsx (SSP-SP) -> site/ocorrencias.csv + site/meta.json, só Campinas.
Uso: etl.py extrai arquivo.xlsx saida.parquet | etl.py junta a.parquet b.parquet ..."""
import sys,json,re,unicodedata,os,datetime as dt
import pandas as pd
from bairros_iguais import MAPA
def sem(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
def lim(s):
    s=re.sub(r'\s+',' ',str(s if s is not None else '')).strip()
    return '' if s.upper() in('','NULL','NAN','NONE','-','.','0','VEDAÇÃO DA DIVULGAÇÃO DOS DADOS RELATIVOS') else s
def extrai(src,dst):
    from python_calamine import CalamineWorkbook
    wb=CalamineWorkbook.from_path(src);out=[];rel={'arquivo':os.path.basename(src),'abas':{}}
    for ab in wb.sheet_names:
        if 'CAMPO' in ab.upper(): continue
        it=(r for r in wb.get_sheet_by_name(ab).iter_rows() if any(x not in ('',None) for x in r))   # linha a linha: gasta bem menos memória
        h=[str(x).strip().upper() for x in next(it)]
        if 'NATUREZA_APURADA' not in h: print('pulei aba',ab,h[:4]);continue
        circ=next((i for i,c in enumerate(h) if re.fullmatch(r'NOME_MUNICIPIO_CIRCUNS?CRICAO',sem(c))),None)   # a SSP grafa de 3 jeitos conforme o ano
        if circ is None: print('AVISO: sem município da circunscrição em',ab)
        reg=next(h.index(c) for c in('NOME_MUNICIPIO','CIDADE') if c in h)
        n=0;k=circ if circ is not None else reg
        for r in it:
            n+=1
            if sem(str(r[k])).upper().strip()=='CAMPINAS' or (circ is not None and not lim(r[circ]) and sem(str(r[reg])).upper().strip()=='CAMPINAS'):
                out.append({c:(v if v is None or isinstance(v,str) else str(v)) for c,v in zip(h,r)})
        rel['abas'][ab]=n
    d=pd.DataFrame(out);d.to_parquet(dst);print(rel,len(d),list(d.columns))
GR={'Patrimônio':['FURTO','ROUBO','LATROC','EXTORS','RECEPT','ESTELIONATO'],'Trânsito':['TRANSITO'],'Drogas e armas':['ENTORPEC','ARMA'],'Crimes sexuais':['ESTUPRO'],'Vida e integridade':['HOMIC','LESAO','FEMINIC','MORTE']}
def grupo(t):
    u=sem(t).upper()
    for g in('Crimes sexuais','Trânsito','Drogas e armas','Patrimônio','Vida e integridade'):
        if any(k in u for k in GR[g]): return g
    return 'Outros'
def categoria(t):
    """Categoria com cor própria no mapa. A privacidade dos crimes sexuais usa grupo(), não esta."""
    u=sem(t).upper()
    if 'ESTUPRO' in u: return 'Crimes sexuais'
    if 'TRANSITO' in u: return 'Trânsito'
    if 'VEICULO' in u: return 'Furto e roubo de veículo'
    if any(k in u for k in('ROUBO','LATROC','EXTORS')): return 'Roubo'
    if 'FURTO' in u: return 'Furto'
    if any(k in u for k in('ENTORPEC','ARMA')): return 'Drogas e armas'
    if any(k in u for k in('HOMIC','LESAO','FEMINIC','MORTE')): return 'Lesão e homicídio'
    return 'Outros'
ABR={'JD':'JARDIM','JD.':'JARDIM','JDIM':'JARDIM','PQ':'PARQUE','PQ.':'PARQUE','PRQ':'PARQUE','VL':'VILA','VL.':'VILA','V.':'VILA','RES':'RESIDENCIAL','RES.':'RESIDENCIAL','RESID':'RESIDENCIAL','CJ':'CONJUNTO','CONJ':'CONJUNTO','CONJ.':'CONJUNTO','HAB':'HABITACIONAL','HAB.':'HABITACIONAL','CH':'CHACARA','CHAC':'CHACARA','STA':'SANTA','STO':'SANTO','DIC':'DIC'}
def nome(s,rua=False):
    s=sem(lim(s)).upper()
    if not s: return ''
    s=re.sub(r'\s*\(.*?\)\s*',' ',s)
    if not rua: s=' '.join(ABR.get(w,w) for w in s.split())
    else:
        s=re.sub(r'^(R|R\.) ','RUA ',s);s=re.sub(r'^(AV|AV\.) ','AVENIDA ',s);s=re.sub(r'^(ROD|ROD\.) ','RODOVIA ',s)
    s=s.strip(' .,-')
    return ' '.join(w.lower() if w in('DE','DA','DO','DAS','DOS','E') else w if re.fullmatch(r'[IVX]+|DIC|SP|[A-Z]?\d+\w*',w) else w.capitalize() for w in s.split())
ALIAS={'ELISIOS':'ELISEOS','ELISIO':'ELISEOS','ELISEO':'ELISEOS','13':'TREZE','JS':'JARDIM','JR':'JARDIM','JARIM':'JARDIM','FAZ':'FAZENDA','SRA':'SENHORA','NSA':'NOSSA SENHORA','SEN':'SENADOR','DR':'DOUTOR','PROF':'PROFESSOR','CEL':'CORONEL','GAL':'GENERAL','GEN':'GENERAL','ENG':'ENGENHEIRO','PREF':'PREFEITO','PE':'PADRE','CON':'CONEGO','BR':'BARAO','WASHIGNTON':'WASHINGTON','ANHAGUERA':'ANHANGUERA','CONTINUACAO':''}
IGUAL={'ITAPURA':'VILA ITAPURA','JARDIM NOVOS CAMPOS ELISEOS':'JARDIM NOVO CAMPOS ELISEOS','CAMPOS ELISEOS':'JARDIM CAMPOS ELISEOS','PARQUE UNIVERSIDADE VIRACOPOS':'PARQUE UNIVERSITARIO DE VIRACOPOS','FAZENDA SANTA CANDIDA':'PARQUE RURAL FAZENDA SANTA CANDIDA'}
def unifica(col,rua):
    """Junta grafias do mesmo lugar: abreviações, letras dobradas, Y/I, Z/S. Fica o nome mais frequente."""
    def limpo(s):
        if rua: s=re.sub(r',.*$|\s+(KM|N|Nº)\s*\d.*$|(?<!SP)(?<!BR)\s+\d{2,}$','',s,flags=re.I)
        w=' '.join(ALIAS.get(x.strip('.'),x.strip('.')) for x in s.upper().split());w=re.sub(r'\s+',' ',w).strip()
        return w if rua else IGUAL.get(w,w)
    def chave(w):
        w=re.sub(r'\b(DOUTOR|DE|DA|DO|DAS|DOS|E)\b',' ',w).replace('Y','I').replace('Z','S').replace('PH','F').replace('TH','T')
        return re.sub(r'([A-Z])\1+',r'\1',re.sub(r'(?<![IVX])[^A-Z0-9]+|[^A-Z0-9]+(?![IVX]+$)','',re.sub(r' ([IVX]+)$',r'#\1',w.strip()).replace('#','9')))
    v=col[col!=''].value_counts();g={};L={k:limpo(k) for k in v.index}
    for k,c in v.items(): g.setdefault(chave(L[k]),{}).setdefault(L[k],0);g[chave(L[k])][L[k]]+=c
    m={k:acento(nome(max(g[chave(L[k])],key=g[chave(L[k])].get),rua)) if L[k] else '' for k in v.index}
    return col.map(m).fillna('')
AC={}
def acento(s): return ' '.join(AC.get(w.upper(),w) for w in s.split())
def carrega_acentos():
    for n,_,_ in json.load(open('site/base.json'))['bairros']:
        for w in n.split():
            if sem(w)!=w and w[0].isupper(): AC.setdefault(sem(w).upper(),w)
    for w in 'Glicério José Júlio João São Barão Antônio Conceição Abolição Sebastião Jaguará Osório Suaçuna Império Cônego Irmã Feijó Álvares Corrêa Cambuí Satélite Íris Elíseos Chapadão Proença Aurélia Lúcia Mônica Valença Joaquim Inácio Universitário Universitária Viracopos Pompéia Itaguaçu Cândida Maracanã Paraíso Fátima Tietê Mário Luís Antônia Estância Fernão Vitória Glória Eulália União América Nóbrega Cipião Otávio Bonifácio Amélia Goiás Pará Ceará Paraná Araújo Magalhães Simão Damião Assunção Consolação Estação Constituição Independência Florência Residência Chácara Chácaras Área'.split(): AC.setdefault(sem(w).upper(),w)
    AC['JAGUARA']='Jaguara'
def junta(fs):
    carrega_acentos()
    d=pd.concat([pd.read_parquet(f) for f in fs],ignore_index=True)
    d.columns=[sem(c) for c in d.columns]
    num=lambda c:pd.to_numeric(d[c].astype(str).str.replace(',','.'),errors='coerce')
    n0=len(d);d['nat']=d.NATUREZA_APURADA.map(lim);d=d[d.nat!='']
    d['ano']=num('ANO_ESTATISTICA');d['mes']=num('MES_ESTATISTICA');d=d.dropna(subset=['ano','mes'])
    bo=d.NUM_BO.astype(str)+'/'+d.ANO_BO.astype(str)+'/'+d.NOME_DELEGACIA.astype(str)
    dup=pd.DataFrame({'bo':bo,'n':d.nat}).duplicated();ndup=int(dup.sum());d=d[~dup];bo=bo[~dup]
    A0=int(d.ano.min());d['m']=((d.ano-A0)*12+d.mes-1).astype(int)
    dia=pd.to_datetime(d.DATA_OCORRENCIA_BO,errors='coerce');d['w']=dia.dt.weekday
    def hora(s):
        s=lim(s);m=re.match(r'^(?:\d{4}-\d\d-\d\d[ T])?(\d{1,2}):(\d\d)',s)
        if m: return int(m[1])
        try: f=float(s);return int(round(f*1440)//60)%24 if 0<=f<1 else None
        except ValueError: return None
    d['h']=d.HORA_OCORRENCIA_BO.map(hora)
    P=['Madrugada','Manhã','Tarde','Noite','Não informado']
    pc='DESC_PERIODO' if 'DESC_PERIODO' in d else 'DESCR_PERIODO'
    def per(h,p):
        if h==h and h is not None: return int(h)//6
        p=sem(lim(p)).upper()
        return 0 if 'MADRUG' in p else 1 if 'MANH' in p else 2 if 'TARDE' in p else 3 if 'NOITE' in p else 4
    d['p']=[per(h,p) for h,p in zip(d.h,d[pc])]
    d['b']=d.BAIRRO.map(nome);d['s']=d.LOGRADOURO.map(lambda s:nome(s,True))
    print('nomes antes',d.b.nunique(),d.s.nunique());d['b']=unifica(d.b,False);nb=d.b[d.b!=''].nunique();mud=int(d.b.isin(MAPA).sum());d['b']=d.b.replace(MAPA);print('bairros iguais juntados:',nb,'->',d.b[d.b!=''].nunique(),'registros com nome trocado',mud);d['s']=unifica(d.s,True);print('nomes depois',d.b.nunique(),d.s.nunique())
    tp,sb=(d[c].map(lambda s:lim(s).capitalize()) for c in('DESCR_TIPOLOCAL','DESCR_SUBTIPOLOCAL'))
    par=pd.DataFrame({'t':tp,'s':sb})[(tp!='')&(sb!='')].groupby('s').t.agg(lambda v:v.mode()[0])   # 2024 só traz o subtipo: deduz o tipo pelos outros anos
    d['l']=tp.where(tp!='',sb.map(par).fillna('')).str.replace('Area','Área')
    la,lo=num('LATITUDE'),num('LONGITUDE');ok=la.between(-23.07,-22.72)&lo.between(-47.25,-46.81)
    sex=d.nat.map(lambda t:grupo(t)=='Crimes sexuais')   # privacidade: sem ponto, sem rua e sem bairro (ver alerta.py)
    ved=d.LOGRADOURO.astype(str).str.contains('VEDA');print('vedados com ponto',int((ved&ok).sum()),'de',int(ved.sum()))
    ok&=~sex&~ved;d.loc[sex,['s','b']]=''
    raro=d.l[sex].value_counts();d.loc[sex&d.l.isin(raro[raro<10].index),'l']='Outros'   # bairro e local raro também poderiam identificar a vítima
    d['x']=((lo+47.3)*1e4).round().where(ok);d['y']=((la+23.1)*1e4).round().where(ok)
    def idx(c):
        v=d[c][d[c]!=''].value_counts();return list(v.index),d[c].map({k:i for i,k in enumerate(v.index)})
    T,d['t']=idx('nat');B,d['bi']=idx('b');S,d['si']=idx('s');L,d['li']=idx('l')
    o=d[['m','w','h','p','t','bi','si','li','x','y']].astype('Int64').sort_values(['m','t','x','y'])
    o.columns=['mes','dia_semana','hora','periodo','tipo','bairro','rua','local','x','y'];o.to_csv('site/ocorrencias.csv',index=False)
    tit=lambda t:(t[:1]+t[1:].lower()) if t.isupper() else t
    meta=dict(ano0=A0,meses=int(d.m.max())+1,tipos=[tit(t) for t in T],grupos=[categoria(t) for t in T],bairros=B,ruas=S,locais=L,periodos=P,linhas=len(o),bos=int(bo.nunique()),duplicadas=ndup,sem_ponto=int((~ok).sum()),sem_hora=int(d.h.isna().sum()),sexuais=int(sex.sum()),vedados=int(ved.sum()),sem_bairro=int(((d.b=='')&~sex).sum()))
    json.dump(meta,open('site/meta.json','w'),ensure_ascii=False,separators=(',',':'))
    print(n0,{k:v for k,v in meta.items() if not isinstance(v,list)});print(d.groupby('nat').size().sort_values(ascending=False).to_string());print('hora 0:',(d.h==0).mean());print(B[:40],S[:15],L[:15]);print(d.groupby('ano').size(),d.groupby(['ano','mes']).size().tail(13))
if __name__=='__main__': extrai(*sys.argv[2:]) if sys.argv[1]=='extrai' else junta(sys.argv[2:])
