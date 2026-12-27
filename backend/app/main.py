import json, logging, os, time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL=os.getenv('DATABASE_URL','postgresql+asyncpg://geonusa:geonusa@localhost:5432/geonusa')
API_KEY=os.getenv('API_KEY','')
MARTIN_URL=os.getenv('MARTIN_URL','http://tiles:3000').rstrip('/')
engine=create_async_engine(DATABASE_URL,pool_size=10,max_overflow=20,pool_pre_ping=True,connect_args={'server_settings':{'application_name':'geonusa-api'}})
REQS=Counter('geonusa_http_requests_total','HTTP requests',['method','path','status'])
LATENCY=Histogram('geonusa_http_request_seconds','Request duration',['method','path'])
logging.basicConfig(level=os.getenv('LOG_LEVEL','INFO'),format='%(message)s')
log=logging.getLogger('geonusa')

@asynccontextmanager
async def lifespan(app:FastAPI):
 yield
 await engine.dispose()
app=FastAPI(title='GeoNusantara API',version='1.0.0',description='Geospatial API for Indonesia: health, metadata and vector tile catalog.',openapi_url='/api/v1/openapi.json',docs_url='/api/v1/docs',redoc_url=None,lifespan=lifespan)
@app.middleware('http')
async def telemetry(request:Request,call_next):
 start=time.perf_counter(); status=500
 try:
  response=await call_next(request);status=response.status_code;return response
 finally:
  path=request.url.path
  if path!='/metrics':
   elapsed=time.perf_counter()-start
   LATENCY.labels(request.method,path).observe(elapsed);REQS.labels(request.method,path,str(status)).inc()
   log.info(json.dumps({'ts':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'level':'INFO' if status<500 else 'ERROR','event':'http_request','method':request.method,'path':path,'status':status,'duration_ms':round(elapsed*1000,2)}))
def require_key(x_api_key:str|None):
 if not API_KEY: raise HTTPException(503,'API_KEY belum dikonfigurasi; set secret sebelum menggunakan API.')
 if x_api_key!=API_KEY: raise HTTPException(401,'API key tidak valid atau tidak tersedia.')
@app.get('/healthz',tags=['system'])
async def health():return {'status':'ok','service':'geonusa-api','version':'1.0.0'}
@app.get('/readyz',tags=['system'])
async def ready():
 try:
  async with engine.connect() as conn: await conn.execute(text('SELECT 1'))
  return {'status':'ready','checks':{'database':'ok'}}
 except Exception as exc:
  log.error(json.dumps({'event':'readiness_failed','component':'database','error_type':type(exc).__name__}))
  raise HTTPException(503,{'status':'not_ready','checks':{'database':'failed'}})
@app.get('/api/v1/metrics/summary',tags=['operations'])
async def summary(x_api_key:str|None=Header(default=None)):
 require_key(x_api_key)
 try:
  async with engine.connect() as conn:
   r=await conn.execute(text('SELECT current_database() db, postgis_version() postgis')); row=r.mappings().one()
   t=await conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name LIKE 'osm_%'")); count=t.scalar_one()
  return {'database':row['db'],'postgis':row['postgis'].split(' ')[0],'osm_tables':count,'api_version':'1.0.0','tile_server':MARTIN_URL,'status':'operational'}
 except Exception as exc:raise HTTPException(503,'Database belum siap atau extension PostGIS belum aktif.') from exc
@app.get('/api/v1/tiles',tags=['tiles'])
async def tiles(x_api_key:str|None=Header(default=None)):
 require_key(x_api_key)
 import httpx
 try:
  async with httpx.AsyncClient(timeout=4) as client:
   r=await client.get(f'{MARTIN_URL}/catalog');r.raise_for_status();catalog=r.json()
  return {'tilejson':'2.2.0','server':'Martin','tiles_base':'/tiles','sources':catalog,'tile_template':'/tiles/{source}/{z}/{x}/{y}','attribution':'© OpenStreetMap contributors'}
 except Exception as exc:raise HTTPException(503,'Martin belum siap; periksa layanan tiles dan PostGIS.') from exc
@app.get('/api/v1/tiles/{source}/tilejson.json',tags=['tiles'])
async def tilejson(source:str,x_api_key:str|None=Header(default=None)):
 require_key(x_api_key)
 if not source.replace('_','').isalnum():raise HTTPException(400,'Nama source tidak valid.')
 import httpx
 try:
  async with httpx.AsyncClient(timeout=4) as client:
   r=await client.get(f'{MARTIN_URL}/{source}');r.raise_for_status();return r.json()
 except Exception as exc:raise HTTPException(404,'Tile source tidak ditemukan.') from exc
@app.get('/metrics',include_in_schema=False)
def prometheus_metrics():return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
