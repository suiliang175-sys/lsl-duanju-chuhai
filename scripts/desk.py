import threading,queue,webbrowser,urllib.parse as url,base64,time,copy,traceback,sys,logging
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from render import *
from ledger import *
from bundle import bundle,templates
from dialogue import VOICES,chosen
HOST='127.0.0.1:'+str(PORT)
ADDR='http://'+HOST
DB=BASE/'_数据'/'desk.json'
DB.parent.mkdir(exist_ok=True,parents=True)
logging.basicConfig(handlers=[logging.FileHandler(DB.with_name('error.log'),encoding='utf8',delay=True)],level=logging.WARNING)
demo=entry('demo',SAMPLE);demo['channels']=CHANNELS
state=json.loads(DB.read_text('utf8')) if DB.exists() else dict(tasks=[entry('WP0'+str(i),p) for i,p in enumerate(PRESETS,1)],book={},auto=True)
lock=threading.RLock()
jobs=queue.Queue(); status={};failed={};stable={}
def save(data):
    tmp=DB.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
    if DB.exists():shutil.copyfile(DB,DB.with_suffix('.bak'))
    tmp.replace(DB)
    state.update(data)
def tasks():return state['tasks']+[demo]
def task(i):return next(t for t in tasks() if t['id']==i)
def directory(t):
    if t['id']=='demo':return DEMO
    src=t['source'] or folder(t['title'])
    if not src or src.startswith(('_','.')) or src!=folder(src) or Path(src).is_reserved():raise ValueError('请填写素材入口下的一级文件夹名')
    p=BASE/src
    if p.resolve().parent!=BASE.resolve():raise ValueError('目录不属于素材入口')
    return p
def output(t,paths):
    fp=fingerprint(t,paths)
    out=EXPORT/t['id']/fp
    ready=(out/'video.mp4').is_file() and (out/'report.json').is_file()
    report=json.loads((out/'report.json').read_text('utf8')) if ready else {}
    return dict(id=t['id'],channels=t['channels'],fp=fp,ready=ready,seconds=report.get('seconds'),engine=report.get('engine'))
def details(t,paths):
    issues=missing(t)
    if not paths:issues.insert(0,'素材')
    if t.get('episode') and len(paths)>1:issues.insert(0,'同集素材重名，请区分目录')
    outs=[output(v,paths) for v in variants(t)]
    if t.get('sound') in ('hybrid','original') and paths:
        for v,info in zip(variants(dict(t,sound='original' if t['sound']=='hybrid' else 'hybrid')),outs):
            other=output(v,paths)
            if other['ready']:info['alternate']=other
    extra={'autoIndex':list(VOICES).index(chosen(dict(t,speaker='auto'))),'voiceLabel':'无旁白' if t.get('sound')=='original' else VOICES.get(chosen(t),'默认')}
    return {**t,**extra,'issues':issues,'fp':fingerprint(t,paths),'versions':outs,'count':len(paths),'ready':all(v['ready'] for v in outs),'seconds':outs[0]['seconds'],'engine':outs[0]['engine'],'status':status.get(t['id'],''),'profit':totals([r for r in state['book'].values() if r['id']==t['id']])}
def describe():
    allfiles=list(sources())
    mapped=set();data=[]
    for t in tasks():
        files=videos(t,tasks(),allfiles)
        mapped.update(files)
        data.append(details(t,files))
    rows=sorted(state['book'].values(),key=lambda r:r['day'],reverse=True)
    return dict(tasks=data,stats=totals(rows),rows=rows[:120],auto=state['auto'],path=str(BASE),gpu=gpu(),folders=sorted(set(p.relative_to(BASE).parts[0] for p in allfiles)),unmatched=len(set(allfiles)-mapped),today=str(dt.date.today()))
def enqueue(t,manual=True):
    i=t['id'];paths=videos(t,tasks())
    item=details(t,paths)
    if item['issues'] or item['ready'] or status.get(i,'').startswith('⏳'):return False
    if not manual and (not t['enabled'] or t['post'] or failed.get(i)==item['fp']):return False
    if not manual:
        if stable.get(i)!=item['fp']:
            stable[i]=item['fp'];return False
    if not manual and any(time.time()-p.stat().st_mtime<45 for p in paths):return False
    status[i]='⏳ 已排队';jobs.put((copy.deepcopy(t),paths,item['fp']));return True
def worker():
    while True:
        t,paths,fp=jobs.get();i=t['id']
        try:
            if fp!=fingerprint(t,paths):raise ValueError('素材已变化，请重新生成')
            for v in variants(t):
                produce(v,paths,lambda x:status.update({i:'⏳ '+v['channels'][0].split()[0]+' · '+x}))
            if i!='demo':bundle(t)
            status[i]=''
        except Exception as e:
            logging.exception('render %s',i);status[i]='失败 · '+str(e)[:350];failed[i]=fp
        finally:jobs.task_done()
def watcher():
    while True:
        time.sleep(25)
        try:
            with lock:
                if state['auto']:
                    for t in state['tasks']:enqueue(t,False)
        except Exception:logging.exception('watch')
def action(b):
    op=b['op'];i=b.get('id','')
    if op=='batch':
        count=sum(enqueue(t) for t in state['tasks'] if t['enabled'] and not t['post'])
        return f'新排队 {count} 条，缺资料、已发布或已生成的版本自动跳过'
    if op=='render':return '已排队' if enqueue(task(i)) else '未重复排队，请检查缺项和当前版本'
    if op=='open':
        if b['kind']=='base':d=BASE
        elif b['kind']=='output':d=EXPORT
        elif b['kind']=='review':d=bundle(task(i))
        elif b['kind']=='source':d=directory(task(i))
        else:
            t=task(i);d=EXPORT/i
            if b.get('fp') in [z['fp'] for v in details(t,videos(t,tasks()))['versions'] for z in (v,v.get('alternate',v))]:d=d/b['fp']
            if not d.is_dir():raise ValueError('暂无该版本')
        d.mkdir(parents=True,exist_ok=True)
        os.startfile(str(d));return '已打开文件夹'
    if any(v.startswith('⏳') for v in status.values()) and op in ('import','edit') and (op=='import' or status.get(i,'').startswith('⏳')):raise ValueError('正在制作，请完成后再修改任务')
    data=copy.deepcopy(state);ts=data['tasks'];msg='已保存'
    if op=='edit':
        t=next(t for t in ts if t['id']==i)
        for k in ['code','url','script','hook','rights','source','post','note','route']:
            t[k]=b[k].strip()
        if not set(b['channels'])<=set(CHANNELS) or t['route'] not in ('口令','主页链接'):raise ValueError('请检查渠道或推广方式')
        t['channels']=b['channels'];t['enabled']=bool(b['enabled'])
        if 'sound' in b:
            if b['sound'] not in ('hybrid','neural','original') or b.get('speaker') not in (*VOICES,'auto'):raise ValueError('请选择声音模式与音色')
            pace=float(b.get('pace') or 1.01)
            if not .85<=pace<=1.18 or str(b.get('bed')) not in ('0','1','2'):raise ValueError('语速应为 0.85 到 1.18，环境音请选择预设')
            t.update(sound=b['sound'],speaker=b['speaker'],pace=pace,bed=int(b['bed']))
        if b.get('tracking'):
            t.setdefault('tracking',{})
            for channel,info in b['tracking'].items():
                if channel not in CHANNELS:raise ValueError('未知渠道')
                old=t['tracking'].setdefault(channel,{})
                for k in ['url','link','code','script','hook','original_script']:
                    if k in info:old[k]=str(info[k]).strip()
        if len(t['hook'])>65:raise ValueError('标题请压缩至65字符内')
        if t['source'] and t['source'] not in [p.relative_to(BASE).parts[0] for p in sources()]:directory(t)
        status.pop(i,None);failed.pop(i,None)
    elif op=='auto':data['auto']=bool(b['active'])
    elif op in ('import','ledger'):
        raw=base64.b64decode(b['xlsx']) if b.get('xlsx') else b.get('text','')
        if op=='import':msg=f'已匹配 {task_import(ts,raw)} 项任务'
        else:msg=reconcile(ts,data['book'],b.get('rows') or parse_rows(raw))
    else:raise ValueError('请求无效')
    save(data);return msg
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def valid(self):
        return self.headers.get('Host')==HOST and self.headers.get('Origin',ADDR)==ADDR and self.headers.get('Sec-Fetch-Site','none') in ('same-origin','none')
    def reply(self,data,mime='application/json; charset=utf-8',code=200):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.valid():return self.send_error(403)
        try:
            if self.path=='/':return self.reply((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
            if re.fullmatch('/voice[0-4][.]wav',self.path):
                return self.reply((ROOT/'voicekit'/self.path[1:]).read_bytes(),'audio/wav')
            if self.path=='/state':
                with lock:obj=describe()
                return self.reply(obj)
            if self.path=='/export':
                buf=io.StringIO();w=csv.writer(buf)
                w.writerow('日期 剧名 剧场 播放 点击 订单 预估 结算 成本'.split())
                def safe(s):return "'"+s if s.startswith(('=','+','-','@')) else s
                with lock:
                    for r in state['book'].values():
                        t=task(r['id']);w.writerow([r['day'],safe(t['title']),safe(t['app']),r['views'],r['clicks'],r['orders'],r['est']/100,'' if r['actual']==None else r['actual']/100,r['cost']/100])
                return self.reply(buf.getvalue().encode('utf-8-sig'),'text/csv; charset=utf-8')
            m=re.fullmatch(r'/file/([a-zA-Z0-9]+)/([a-f0-9]{12})/(video[.]mp4|captions[.]srt|cover[.]jpg|(?:voice|dialogue|narration)[.]wav|(?:report|timeline)[.]json|[012][.]txt)',self.path)
            if m:
                i,fp,name=m.groups()
                if name.endswith('.txt'):name=CHANNELS[int(name[0])]+'.txt'
                p=EXPORT/i/fp/name
                if not p.is_file() or EXPORT.resolve() not in p.resolve().parents:return self.send_error(404)
                mime={'.jpg':'image/jpeg','.mp4':'video/mp4','.wav':'audio/wav','.txt':'text/plain; charset=utf-8','.srt':'text/plain; charset=utf-8','.json':'application/json'}[p.suffix]
                size=p.stat().st_size
                span=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
                a,b=(int(span[1]),min(size-1,int(span[2] or size-1))) if span else (0,size-1)
                if a>b:return self.send_error(416)
                self.send_response(206 if span else 200);self.send_header('Accept-Ranges','bytes')
                if span:self.send_header('Content-Range',f'bytes {a}-{b}/{size}')
                self.send_header('Content-Length',str(b-a+1));self.send_header('Content-Type',mime);self.end_headers()
                with p.open('rb') as f:
                    f.seek(a)
                    while a<=b:
                        chunk=f.read(min(b-a+1,262144))
                        if not chunk:break
                        self.wfile.write(chunk);a+=len(chunk)
                return
            self.send_error(404)
        except (ConnectionResetError,ConnectionAbortedError,BrokenPipeError):pass
        except Exception as e:self.reply(dict(error=str(e)),code=500)
    def do_POST(self):
        if not self.valid() or self.path!='/act' or self.headers.get('Content-Type')!='application/json' or self.headers.get('Origin')!=ADDR:return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=16000000:raise ValueError('内容过大')
            b=json.loads(self.rfile.read(n))
            with lock:msg=action(b)
            self.reply(dict(msg=msg))
        except Exception as e:self.reply(dict(error=str(e) or '请检查任务及格式'),code=400)
if __name__=='__main__':
    templates()
    if not DB.exists():save(state)
    for t in state['tasks']:
        if not t['source'] and not directory(t).exists():directory(t).mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    for f in [worker,watcher]:threading.Thread(target=f,daemon=True).start()
    if '--open' in sys.argv:webbrowser.open(ADDR)
    server.serve_forever()
