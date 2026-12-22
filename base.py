# Gera site/base.json (limite, vias principais, água, bairros) e site/ruas.json (ruas locais)
import pyarrow.parquet as pq, shapely, json, os
from shapely.ops import linemerge
G='/home/user/geo/'
wk=lambda t: shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))
a=pq.read_table(G+'area.parquet').to_pylist()
C=max((shapely.from_wkb(r['geometry']) for r in a if (r['names'] or {}).get('primary')=='Campinas' and r['subtype']=='locality'),key=lambda g:g.area)
shapely.prepare(C)
def enc(ls):   # delta em 1e-5 grau, origem -47.3,-23.1
    out=[];px=py=0
    for x,y in ls.coords:
        X=round((x+47.3)*1e5);Y=round((y+23.1)*1e5);out+=[X-px,Y-py];px,py=X,Y
    return out
def lines(g,tol):
    ps=[p for p in shapely.get_parts(shapely.multilinestrings(g)) ] if len(g) else []
    m=linemerge(ps); ps=list(m.geoms) if m.geom_type=='MultiLineString' else [m]
    return [enc(l.simplify(tol)) for l in ps if l.length>0]
r=pq.read_table(G+'roads.parquet');g=wk(r);cl=r['class'].to_pylist();nm=r['names'].to_pylist();inn=shapely.intersects(C,g)
def pick(cs,inside=True): return [x for x,c,i in zip(g,cl,inn) if c in cs and (i or not inside) and x.geom_type=='LineString']
polys=lambda P:[enc(q.exterior) for q in (P.geoms if P.geom_type=='MultiPolygon' else [P])]
w=pq.read_table(G+'water.parquet');gw=wk(w);iw=shapely.intersects(C,gw)
lake=[enc(z.simplify(5e-5).exterior) for z,s,i in zip(gw,w['class'].to_pylist(),iw) if i and z.geom_type=='Polygon' and s!='swimming_pool' and z.area>8e-7]
river=[z for z,s,i in zip(gw,w['class'].to_pylist(),iw) if i and s=='river' and z.geom_type=='LineString']
d=pq.read_table(G+'div.parquet').to_pylist();lab=[]
for x in d:
    p=shapely.from_wkb(x['geometry'])
    if x['subtype'] in('macrohood','neighborhood') and C.contains(p): lab.append([x['names']['primary'],round((p.x+47.3)*1e5),round((p.y+23.1)*1e5)])
# nomes das rodovias
hw={}
for x,c,n in zip(g,cl,nm):
    if c in('motorway','trunk') and n and n.get('primary'): hw.setdefault(n['primary'],0); hw[n['primary']]+=x.length
base=dict(limite=polys(C.simplify(1e-4)),rodovias=lines(pick({'motorway','trunk'},False),8e-5),avenidas=lines(pick({'primary','secondary'}),5e-5),vias=lines(pick({'tertiary'}),4e-5),rios=lines(river,8e-5),lagos=lake,bairros=lab)
json.dump(base,open('site/base.json','w'),separators=(',',':'),ensure_ascii=False)
json.dump(lines(pick({'residential','unclassified','living_street'}),3e-5),open('site/ruas.json','w'),separators=(',',':'))
print({k:len(v) for k,v in base.items()},[os.path.getsize('site/'+f)//1024 for f in('base.json','ruas.json')]);print(sorted(hw,key=hw.get)[-8:])
