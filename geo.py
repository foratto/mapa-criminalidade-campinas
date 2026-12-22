import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq, os,time,sys
kw=dict(anonymous=True,region='us-west-2')
if os.environ.get('HTTPS_PROXY'): kw['proxy_options']=os.environ['HTTPS_PROXY']
ca=os.path.expanduser('~/.ccr/ca-bundle.crt')
try: s3=fs.S3FileSystem(tls_ca_file_path=ca,**kw)
except TypeError:
  s3=fs.S3FileSystem(**kw)
f=pc.field
flt=(f('bbox','xmin')<-46.79)&(f('bbox','xmax')>-47.28)&(f('bbox','ymin')<-22.68)&(f('bbox','ymax')>-23.08)
R="overturemaps-us-west-2/release/2026-12-16.0/"
for n,t,cols in [("area","theme=divisions/type=division_area",['id','subtype','class','names','geometry']),
 ("div","theme=divisions/type=division",['id','subtype','names','geometry']),
 ("water","theme=base/type=water",['id','subtype','class','names','geometry']),
 ("roads","theme=transportation/type=segment",['id','subtype','class','names','geometry'])]:
  t0=time.time()
  try:
    d=ds.dataset(R+t,filesystem=s3,format='parquet')
    tb=d.to_table(columns=cols,filter=flt)
    pq.write_table(tb,f'/home/user/geo/{n}.parquet'); print(n,tb.num_rows,round(time.time()-t0),flush=True)
  except Exception as e: print(n,repr(e)[:600],flush=True); sys.exit()
