import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq, os,time
kw=dict(anonymous=True,region='us-west-2')
if os.environ.get('HTTPS_PROXY'): kw['proxy_options']=os.environ['HTTPS_PROXY']
try: s3=fs.S3FileSystem(tls_ca_file_path=os.path.expanduser('~/.ccr/ca-bundle.crt'),**kw)
except TypeError: s3=fs.S3FileSystem(**kw)
f=pc.field;flt=(f('bbox','xmin')<-46.79)&(f('bbox','xmax')>-47.28)&(f('bbox','ymin')<-22.68)&(f('bbox','ymax')>-23.08)
d=ds.dataset("overturemaps-us-west-2/release/2026-12-16.0/theme=transportation/type=segment",filesystem=s3,format='parquet')
print(d.schema.names);t=time.time()
c=[x for x in ['id','subtype','class','subclass','names','geometry','connectors','access_restrictions'] if x in d.schema.names]
tb=d.to_table(columns=c,filter=flt&(f('subtype')=='road'));pq.write_table(tb,'roads.parquet');print(tb.num_rows,round(time.time()-t))
