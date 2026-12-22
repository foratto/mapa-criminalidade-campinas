"""Baixa da EMDEC (consulta oficial) o trajeto, os pontos e os horários de cada linha. Uso: baixa_onibus.py PASTA
Pede com calma (2 por vez, com pausa) e retoma de onde parou."""
import sys,os,json,time,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
P=sys.argv[1];B='https://portal.emdec.com.br/';os.makedirs(P,exist_ok=True)
def pede(u,d=None):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(B+u,urllib.parse.urlencode(d).encode() if d else None),timeout=40) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code==404: return b''
            time.sleep(3)
        except OSError: time.sleep(3)
    return None
f=P+'/linhas.json'
if not os.path.exists(f):
    A={}
    for q in '123456789Baeo':
        for x in json.loads(pede('consultalinha/consulta_linha.php',{'term':q}) or b'[]'): t=json.loads(x['text']);A[t['linha']]=t
        time.sleep(.4)
    json.dump(A,open(f,'w'),ensure_ascii=False)
A=json.load(open(f))
def um(l):
    for nome,u,d in((f'L{l}.js',f'itinerarios/js/lin_itinerarios-{l}.js',None),(f'P{l}.js',f'itinerarios/js/pto_itinerarios_pontos-{l}.js',None),(f'H{l}.html','consultalinha/detalhe_linha.php',{'term':A[l]['linhaosletra']})):
        g=f'{P}/{nome}'
        if os.path.exists(g): continue
        r=pede(u,d);time.sleep(.15)
        if r is None: print('falhou',nome);continue
        open(g,'wb').write(r)
with ThreadPoolExecutor(2) as e: list(e.map(um,A))
v=[n for n in os.listdir(P) if os.path.getsize(f'{P}/{n}')==0];print(len(A),'linhas;',len(os.listdir(P)),'arquivos; vazios:',sorted(v))
