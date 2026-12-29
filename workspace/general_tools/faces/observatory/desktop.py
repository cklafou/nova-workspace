# Last updated: 2026-12-29 10:38:17
# @nova: Serve Observatory, current project source, Orient guides and explicit local controller actions.
import json,os,secrets,subprocess,sys,threading,time,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.client import HTTPConnection
from hashlib import sha256
from urllib.parse import parse_qs,urlsplit

def workspace_id(root):
    return sha256(str(root).encode()).hexdigest()[:16]

HERE=Path(__file__).resolve().parent
WS=HERE.parents[2]
sys.path.insert(0,str(WS))
try:
    from general_tools.faces.nova_chat.chat_access import socket_protocol
    from general_tools.faces.observatory.live_files import LiveFiles,Unavailable
    from general_tools.faces.observatory.atlas_graph import Atlas,worker_events
finally:
    sys.path.pop(0)
PORT=8767
HOST='127.0.0.1'
DOCS={'architecture':'ARCHITECTURE.md','operations':'OPERATIONS.md','start':'README.md'}
HTML=HERE/'Temp/Observatory.html'
def launcher_transition(port=8799):
    # The launcher survives while it restarts the chat worker. Only trust a pending transition.
    conn=HTTPConnection(HOST,port,timeout=.65)
    try:
        conn.request('GET','/api/nova/status')
        response=conn.getresponse()
        obj=json.loads(response.read(8192))
        if response.status==200 and obj.get('pending') is True and isinstance(obj.get('chat_only'),bool):
            return {('starting','on'):'powering',('stopping','off'):'stopping'}.get((obj.get('state'),obj.get('target')))
    except Exception:pass
    finally:conn.close()

def speakers():
    conn=HTTPConnection(HOST,8765,timeout=2)
    try:
        conn.request('GET','/api/users')
        response=conn.getresponse()
        data=json.loads(response.read(32768))
        if response.status==200 and isinstance(data.get('users'),list):
            names=[v for v in data['users'] if isinstance(v,str) and 0<len(v)<=32]
            if data.get('active') in names:return {'users':names,'active':data['active']}
    except Exception:pass
    finally:conn.close()

def controller(port=8765, *, probe=False):
    # A closed Windows loopback port can take just over two seconds to refuse.
    # Keep a timeout distinct from refusal so we never launch over a slow listener.
    conn=HTTPConnection(HOST,port,timeout=3.5)
    try:
        conn.request('GET','/api/version',headers={'X-Nova-Atlas-Probe':'1'} if probe else {})
        response=conn.getresponse()
        obj=json.loads(response.read(131072))
        if response.status==200 and isinstance(obj.get('chat_only'),bool) and 'loaded_at_boot' in obj:
            return 'controller' if obj['chat_only'] else 'available'
        return 'busy'
    except ConnectionRefusedError:return 'offline'
    except Exception:return 'busy'
    finally:conn.close()

def power_on():
    """Use NovaChat's normal lifecycle checks. Never start the model via the chat-only button."""
    conn=HTTPConnection(HOST,8765,timeout=6)
    try:
        conn.request('POST','/api/nova/start',body=b'{}',headers={'Content-Type':'application/json'})
        response=conn.getresponse()
        data=json.loads(response.read(16384))
        if response.status in (200,202) and data.get('ok') is True:
            if data.get('state')=='on':return 'available'
            if data.get('state')=='starting' or data.get('pending'):return 'powering'
    except (OSError,ValueError,AttributeError):pass
    finally:conn.close()
    return 'power-error'

def launch_chat(ws):
    entry=ws/'nova_start.py'
    if not entry.is_file():raise FileNotFoundError('Missing Nova launcher')
    child=Path(sys.executable).with_name('pythonw.exe')
    return subprocess.Popen([str(child if child.is_file() else sys.executable),'-B',str(entry),'--chat-only'],
        env={**os.environ,'NOVA_CHAT_ONLY':'1'},cwd=ws,stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

class LocalDesk(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,port=PORT,workspace=WS,page=HTML,check=controller,start=launch_chat,transition=launcher_transition,people=speakers,power=power_on,atlas_source=None):
        super().__init__((HOST,port),DeskHandler)
        self.origin='http://'+HOST+':'+str(self.server_port)
        self.token=secrets.token_urlsafe(32)
        self.workspace=workspace
        self.files=LiveFiles(workspace)
        self.atlas=Atlas(self.files, atlas_source)
        self.page=page
        self.seen=time.monotonic()
        self.opened=0
        self.check=check
        self.transition=transition
        self.people=people
        self.power=power
        self.start=start
        self.lock=threading.Lock()
    def status(self,launch=False):
        # Windows probes can take seconds. Do not block a click behind a background probe.
        progress=self.transition()
        if progress:return progress
        state=self.check()
        with self.lock:
            if state=='offline' and launch:
                progress=self.transition()
                if progress:return progress
            if state=='offline' and self.opened and time.monotonic()-self.opened<50:return 'starting'
            if state=='offline' and launch:
                try:self.start(self.workspace)
                except OSError:return 'error'
                self.opened=time.monotonic()
                return 'starting'
            if state in ('available','controller'):self.opened=0
            return state

    def start_nova(self):
        with self.lock:
            progress=self.transition()
            if progress:return progress
            state=self.check()
            return self.power() if state=='controller' else state

class DeskHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,value,status=200,kind='application/json'):
        if not isinstance(value,bytes):value=json.dumps(value,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Length',str(len(value)))
        self.end_headers()
        self.wfile.write(value)
    def valid(self):
        return (self.headers.get_all('Host',[])==[self.server.origin[7:]] and
                self.headers.get_all('Origin',[]) in ([],[self.server.origin]) and
                self.headers.get_all('Sec-Fetch-Site',[]) in ([],['same-origin'],['none']) and
                not any(h.lower() in ('forwarded','x-real-ip') or h.lower().startswith('x-forwarded-')
                        for h in self.headers))
    def authorized(self):
        tokens=self.headers.get_all('X-Observatory',[])
        return (self.valid() and len(tokens)==1 and tokens[0].isascii()
                and secrets.compare_digest(tokens[0],self.server.token))
    def do_GET(self):
        if not self.valid():return self.send({},403)
        if self.path=='/ready':return self.send({'app':'observatory-desk-1','root':workspace_id(self.server.workspace)})
        if self.path=='/':
            self.server.seen=time.monotonic()
            return self.send(self.server.page.read_bytes().replace(b'__OBS_DESKTOP_KEY__',self.server.token.encode(),1),kind='text/html')
        if not self.authorized():return self.send({},403)
        self.server.seen=time.monotonic()
        if self.path=='/ping':return self.send({'ok':True})
        if self.path=='/chat':return self.send({'state':self.server.status()})
        if self.path=='/chat-ticket':
            try:return self.send({'protocol':socket_protocol()})
            except (OSError,ValueError,AttributeError):return self.send({},503)
        try:route=urlsplit(self.path)
        except ValueError:return self.send({},400)
        if route.path=='/atlas':
            if self.path!='/atlas':return self.send({},400)
            try:return self.send(self.server.atlas.topology(self.headers.get('X-Revision','')))
            except (OSError,Unavailable):return self.send({},503)
        if route.path=='/atlas/events':
            try:
                query=parse_qs(route.query,keep_blank_values=True,strict_parsing=True,max_num_fields=3)
                if set(query)!={'after','epoch','desk'} or any(len(v)!=1 for v in query.values()):
                    raise ValueError
                after,epoch,since=(query[k][0] for k in ('after','epoch','desk'))
                if not (after.isdecimal() and (since=='-1' or since.isdecimal()) and
                        len(after)<=18 and len(since)<=18 and len(epoch)<=32 and
                        (not epoch or epoch.isascii() and epoch.isalnum())):raise ValueError
            except (TypeError,ValueError,KeyError):return self.send({},400)
            try:return self.send(self.server.atlas.events(int(after),epoch,int(since)))
            except (RuntimeError,TypeError,ValueError,AttributeError,KeyError):return self.send({},503)
        if self.path=='/atlas/probe':
            state=controller(probe=True) if self.server.check is controller else self.server.check()
            if state not in ('controller','available'):return self.send({},503)
            self.server.atlas.observed('probe')
            return self.send({'state':state})
        if route.path in ('/files','/source'):
            try:query=parse_qs(route.query,keep_blank_values=True,strict_parsing=True,max_num_fields=1,errors="strict")
            except ValueError:return self.send({},400)
            if list(query)!=(['path'] if route.path=='/source' else []) or any(len(v)!=1 for v in query.values()):return self.send({},400)
            revision=self.headers.get('X-Revision','')
            try:result=self.server.files.read(query['path'][0],revision) if query else self.server.files.listing(revision)
            except (OSError,Unavailable):return self.send({},503)
            if result and not result.get('same'):self.server.atlas.observed(route.path[1:])
            return self.send(result or {},200 if result else 403)
        if self.path=='/speakers':
            result=self.server.people()
            return self.send(result or {},200 if result else 503)
        if self.path.startswith('/docs/') and self.path[6:] in DOCS:
            file=self.server.workspace/'Orient'/DOCS[self.path[6:]]
            try:
                if file.resolve()!=file or file.stat().st_size>600000:return self.send({},403)
                with file.open('rb') as f:
                    stat=os.fstat(f.fileno())
                    stamp=str(stat.st_mtime_ns)+'-'+str(stat.st_size)
                    if self.headers.get('X-Revision')==stamp:return self.send({'same':True})
                    text=f.read().decode('utf-8-sig')
                    self.server.atlas.observed('docs')
                    return self.send({'rev':stamp,'text':text,'mtime':stat.st_mtime})
            except (OSError,UnicodeError):return self.send({},503)
        return self.send({},404)
    def do_POST(self):
        if self.path not in ('/open-chat','/power-on') or self.headers.get('Origin')!=self.server.origin or not self.authorized():
            return self.send({},403)
        self.server.seen=time.monotonic()
        self.send({'state':self.server.start_nova() if self.path=='/power-on' else self.server.status(True)})

def already_running():
    conn=HTTPConnection(HOST,PORT,timeout=1)
    try:
        conn.request('GET','/ready')
        return json.loads(conn.getresponse().read(2048))=={'app':'observatory-desk-1','root':workspace_id(WS)}
    except Exception:return False
    finally:conn.close()

def open_desk():
    if not already_running():
        subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--serve'],cwd=HERE,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(20):
            time.sleep(.15)
            if already_running():break
        else:
            print('Local workspace unavailable. Opening the self-contained copy.')
            return webbrowser.open(HTML.as_uri())
    return webbrowser.open('http://'+HOST+':'+str(PORT)+'/')

if __name__=='__main__':
    if sys.argv[1:]==['--serve']:
        with LocalDesk(atlas_source=worker_events) as desk:
            desk.timeout=3
            while time.monotonic()-desk.seen<600:desk.handle_request()
    else:
        if not open_desk():raise SystemExit('Open Observatory.html in the Temp folder.')
