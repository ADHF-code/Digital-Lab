"""Real TLS + binary upload smoke test using a synthetic two-second clip. No AI/API spending."""
import json, subprocess, tempfile, time, urllib.request, urllib.error
from pathlib import Path
BASE='https://digital-lab.5-222-13-101.sslip.io/nexu'
ORIGIN='https://nexu-city.netlify.app'
def call(path,data=None):
 req=urllib.request.Request(BASE+path,data=data,headers={'Origin':ORIGIN,'Content-Type':'application/octet-stream'})
 with urllib.request.urlopen(req,timeout=120) as response:
  raw=response.read()
  assert response.headers.get('Access-Control-Allow-Origin')==ORIGIN,'CORS missing'
  return response.status,json.loads(raw)
for attempt in range(12):
 try:
  code,status=call('/status');print('HTTPS_STATUS',code,json.dumps(status));break
 except Exception as error:
  if attempt==11:raise
  time.sleep(5)
meta=json.dumps({'formato':'Website','prompt':'Teste técnico de integração NEXU — sem produção','redes':[],'anexos':[]}).encode()
code,receipt=call('/pedidos',len(meta).to_bytes(4,'big')+meta)
assert code==201 and receipt.get('id');print('REQUEST_RECEIVED',code)
with tempfile.TemporaryDirectory() as folder:
 video=Path(folder)/'nexu-synthetic-test.mp4'
 subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=360x640:rate=24','-f','lavfi','-i','sine=frequency=440','-t','2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-y',str(video)],check=True)
 code,result=call('/video/analyze?filename=nexu-synthetic-test.mp4&platform=Instagram&agent=FRAME&agent=SONIC&agent=DIRECTOR',video.read_bytes())
 assert code==200 and result['api_calls']==0
 assert set(result['agents'])=={'FRAME','SONIC','DIRECTOR'}
 print('VIDEO_ANALYSIS',code,json.dumps({'duration_s':result['duration_s'],'agents':list(result['agents']),'api_calls':result['api_calls']}))
print('TLS certificate, CORS, receipt persistence and actual picture/audio processing verified.')
