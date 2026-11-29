#!/usr/bin/env python3
"""Connect NEXU public request intake to the installed private Digital Lab services.
Does not expose history or paid AI endpoints. No credentials are included here.
"""
import os, json, secrets, shutil, subprocess, socket, urllib.request, time
from pathlib import Path
HOST='digital-lab.5-222-13-101.sslip.io'
ORIGINS='https://nexu-city.netlify.app,https://nexu-city-preview-011.boonabil.chatgpt.site'
GATEWAY_SOURCE = '"""Ponte de receção NEXU; o proxy HTTPS autentica e injeta o token privado."""\nimport hmac\nimport json\nimport os\nimport threading\nimport agents\nfrom http.server import ThreadingHTTPServer, BaseHTTPRequestHandler\nfrom urllib.parse import urlsplit\nimport pedidos\n\nclass Handler(BaseHTTPRequestHandler):\n    def log_message(self, *_):\n        pass\n\n    def origin_allowed(self):\n        origin = self.headers.get(\'Origin\')\n        return origin if origin in self.server.allowed_origins else None\n\n    def common_headers(self, code):\n        self.send_response(code)\n        self.send_header(\'Cache-Control\', \'no-store\')\n        self.send_header(\'X-Content-Type-Options\', \'nosniff\')\n        self.send_header(\'Vary\', \'Origin\')\n        origin = self.origin_allowed()\n        if origin:\n            self.send_header(\'Access-Control-Allow-Origin\', origin)\n            self.send_header(\'Access-Control-Allow-Credentials\', \'true\')\n\n    def reply(self, code, payload, content_type=\'application/json; charset=utf-8\'):\n        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()\n        self.common_headers(code)\n        self.send_header(\'Content-Type\', content_type)\n        self.send_header(\'Content-Length\', str(len(body)))\n        self.end_headers()\n        self.wfile.write(body)\n\n    def authorized(self):\n        value = self.headers.get(\'X-Digital-Lab-Gateway\', \'\')\n        return hmac.compare_digest(value.encode(), self.server.gateway_token.encode())\n\n    def do_OPTIONS(self):\n        if not self.origin_allowed():\n            return self.reply(403, {\'error\': \'Origem recusada.\'})\n        self.common_headers(204)\n        self.send_header(\'Access-Control-Allow-Methods\', \'GET, POST, OPTIONS\')\n        self.send_header(\'Access-Control-Allow-Headers\', \'Content-Type\')\n        self.send_header(\'Content-Length\', \'0\')\n        self.end_headers()\n\n    def do_GET(self):\n        if not self.authorized():\n            return self.reply(401, {\'error\': \'Sessão de acesso necessária.\'})\n        if self.path == \'/status\':\n            return self.reply(200, {\'service\': \'digital-lab-nexu\', \'version\': \'0.10\', \'requests\': True, \'technicalVideo\': True, \'editor\': True, \'paidAI\': False})\n        self.reply(404, {\'error\': \'Não encontrado.\'})\n\n    def do_POST(self):\n        if not self.authorized():\n            return self.reply(401, {\'error\': \'Sessão de acesso necessária.\'})\n        if not self.origin_allowed():\n            return self.reply(403, {\'error\': \'Origem recusada.\'})\n        route = urlsplit(self.path)\n        if route.path in (\'/video/analyze\', \'/video/montage\'):\n            if not self.server.video_slots.acquire(blocking=False):\n                return self.reply(429, {\'error\': \'O estúdio está a processar outro vídeo. Tenta novamente dentro de alguns minutos.\'})\n            try:\n                return agents.Handler.process_upload(self, route.query, montage=route.path.endswith(\'/montage\'))\n            except (ValueError, UnicodeError):\n                return self.reply(400, {\'error\': \'Vídeo ou parâmetros inválidos. Limite: 64 MiB e 120 segundos.\'})\n            except TimeoutError:\n                return self.reply(408, {\'error\': \'O processamento excedeu o tempo de espera.\'})\n            except OSError:\n                return self.reply(503, {\'error\': \'Não foi possível processar o vídeo.\'})\n            finally:\n                self.server.video_slots.release()\n        if self.path != \'/pedidos\':\n            return self.reply(404, {\'error\': \'Não encontrado.\'})\n        if self.headers.get(\'Content-Type\') != \'application/octet-stream\':\n            return self.reply(415, {\'error\': \'Formato inválido.\'})\n        try:\n            size = int(self.headers.get(\'Content-Length\', \'0\'))\n            if not 4 < size <= pedidos.MAX_BODY:\n                return self.reply(413, {\'error\': \'Limite de 128 MiB por pedido.\'})\n            self.connection.settimeout(60)\n            record = pedidos.receive(self.rfile, size)\n            self.reply(201, {\'id\': record[\'id\'], \'estado\': record[\'estado\'], \'recebido\': record[\'recebido\']})\n        except (ValueError, UnicodeError):\n            self.reply(400, {\'error\': \'Pedido ou anexos inválidos.\'})\n        except TimeoutError:\n            self.reply(408, {\'error\': \'O envio excedeu o tempo de espera.\'})\n        except OSError:\n            self.reply(503, {\'error\': \'Não foi possível guardar o pedido.\'})\n\n\ndef create_server(address, origins, token):\n    if len(token) < 32:\n        raise ValueError(\'Configura um token privado com pelo menos 32 caracteres no proxy e no serviço.\')\n    if not origins or any(urlsplit(x).scheme != \'https\' or urlsplit(x).netloc == \'\' or urlsplit(x).path for x in origins):\n        raise ValueError(\'Configura as origens HTTPS exatas da cidade, sem caminhos ou barras finais.\')\n    server = ThreadingHTTPServer(address, Handler)\n    server.allowed_origins = set(origins)\n    server.gateway_token = token\n    server.video_slots = threading.BoundedSemaphore(1)\n    return server\n\nif __name__ == \'__main__\':\n    origins = [x.strip() for x in os.environ.get(\'DIGITAL_LAB_CITY_ORIGINS\', \'\').split(\',\') if x.strip()]\n    server = create_server((\'127.0.0.1\', int(os.environ.get(\'DIGITAL_LAB_NEXU_PORT\', \'8767\'))), origins, os.environ.get(\'DIGITAL_LAB_GATEWAY_TOKEN\', \'\'))\n    server.serve_forever()\n'
if os.geteuid()!=0:raise SystemExit('Run as root on the intended Hetzner server.')
if socket.gethostbyname(HOST)!='5.222.13.101':raise SystemExit('DNS address mismatch; no configuration changed.')
base=Path('/usr/lib/adhfi-digital-lab')
if not (base/'pedidos.py').exists():raise SystemExit('Install the v0.10 package first.')
(base/'nexu_gateway.py').write_text(GATEWAY_SOURCE)
(base/'nexu_gateway.py').chmod(0o644)
env=Path('/etc/adhfi-digital-lab/nexu.env')
values={}
if env.exists():
 for line in env.read_text().splitlines():
  if '=' in line:
   key,value=line.split('=',1);values[key]=value
secret=values.get('DIGITAL_LAB_GATEWAY_TOKEN') or secrets.token_hex(32)
env.write_text('DIGITAL_LAB_GATEWAY_TOKEN='+secret+'\nDIGITAL_LAB_CITY_ORIGINS='+ORIGINS+'\nDIGITAL_LAB_INBOX=/var/lib/adhfi-digital-lab-painel\n')
env.chmod(0o600)
unit=Path('/etc/systemd/system/adhfi-digital-lab-nexu.service')
unit.write_text("""[Unit]
Description=Digital Lab NEXU request and technical video gateway
After=network.target
[Service]
Type=simple
DynamicUser=yes
User=adhfi-dl-painel
StateDirectory=adhfi-digital-lab-painel
StateDirectoryMode=0700
WorkingDirectory=/usr/lib/adhfi-digital-lab
Environment=PYTHONDONTWRITEBYTECODE=1
EnvironmentFile=/etc/adhfi-digital-lab/nexu.env
ExecStart=/usr/bin/python3 /usr/lib/adhfi-digital-lab/nexu_gateway.py
Restart=on-failure
RestartSec=5
PrivateTmp=yes
PrivateDevices=yes
ProtectHome=yes
ProtectSystem=strict
NoNewPrivileges=yes
MemoryMax=1G
CPUQuota=100%
TasksMax=64
UMask=0077
[Install]
WantedBy=multi-user.target
""")
config=Path('/etc/caddy/Caddyfile')
backup=config.with_name('Caddyfile.before-nexu')
if config.exists() and not backup.exists():shutil.copy2(config,backup)
caddy="""%s {
    encode gzip
    handle_path /nexu/* {
        request_body {
            max_size 128MB
        }
        reverse_proxy 127.0.0.1:8767 {
            header_up X-Digital-Lab-Gateway %s
        }
    }
    handle {
        respond "Digital Lab service" 404
    }
}
"""%(HOST,secret)
candidate=config.with_name('Caddyfile.nexu-candidate')
candidate.write_text(caddy)
subprocess.run(['caddy','validate','--config',str(candidate),'--adapter','caddyfile'],check=True,capture_output=True)
shutil.copy2(candidate,config)
shutil.chown(config,user='root',group='caddy');config.chmod(0o640)
subprocess.run(['systemctl','daemon-reload'],check=True)
subprocess.run(['systemctl','enable','--now','adhfi-digital-lab-nexu'],check=True)
subprocess.run(['systemctl','reload','caddy'],check=True)
for _ in range(15):
 try:
  req=urllib.request.Request('http://127.0.0.1:8767/status',headers={'X-Digital-Lab-Gateway':secret})
  with urllib.request.urlopen(req,timeout=3) as r:status=json.load(r)
  print(json.dumps({'local_gateway':status,'https_endpoint':'https://'+HOST+'/nexu'},ensure_ascii=False))
  break
 except Exception:time.sleep(1)
else:raise SystemExit('Gateway did not start; inspect systemd service status.')
