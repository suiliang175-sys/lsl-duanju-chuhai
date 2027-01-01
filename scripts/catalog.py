from pathlib import Path
import os,re
ROOT=Path(__file__).resolve().parent
BASE=Path(os.environ.get("DRAMA_HOME") or Path(os.environ["LOCALAPPDATA"])/"DramaDesk"/"data").expanduser().resolve()
PORT=int(os.environ.get("DRAMA_PORT","17826"))
if not 1024<=PORT<=65535:raise ValueError("DRAMA_PORT 必须在 1024 到 65535 之间")
ADDR=f"http://127.0.0.1:{PORT}"
EXPORT=BASE/'_成片'
DEMO=BASE/'_演示'
CHANNELS=['YouTube Shorts','Facebook Reels','Instagram Reels']
PRESETS=[]
SAMPLE=("The Last Call","Studio",0,"A call from tomorrow", """At midnight, my old phone rang.
It had been in a drawer for six years.
The screen showed my own number.
I answered and heard my voice say, don't take the elevator.
I laughed. I live on the ground floor.
Then I heard a bell in the hallway.
Across from my apartment, where there used to be a wall, two silver doors slid open.
My phone lit up again.
This time it was a photo of me, already inside.""")
def folder(s):
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',s).strip(' .')[:85]
def norm(s):
    return re.sub(r'[\W_]+','',s.casefold())
def entry(i,p):
    title,app,rate,hook,script=p
    settings=dict(sound='neural',speaker='af_heart+af_bella',pace=1.01,bed=0) if i=='demo' else dict(sound='hybrid',speaker='auto',pace=1.01,bed=1)
    return dict(id=i,title=title,app=app,rate=rate,hook=hook,script=script,code='',url='',route='口令',channels=CHANNELS[:1],rights='',source='',note='',post='',enabled=i!='demo',**settings)
def guidance(t):
    if t['id']=='demo':return 'Original demo. Not for promotion.'
    return ('Search '+t['code']+' in '+t['app']+'.' if t['route']=='口令' else 'Use the '+t['app']+' link on my profile.')
def variants(t):
    if t['id']=='demo' or not t.get('tracking'):return [t]
    result=[]
    for ch in t['channels']:
        item={k:v for k,v in t.items() if k!='tracking'}
        item['channels']=[ch]
        info=t['tracking'].get(ch,{})
        item.update(code=info.get('code',''),url=info.get('url',''),link=info.get('link',''),framed=t.get('framed',False))
        if info.get('hook'):item['hook']=info['hook']
        if info.get('script'):
            item['script']=info['script']
            item['hook']=info.get('hook') or t['hook']
        if info.get('editScript')==item['script'] and t['source']==info.get('editFolder') and info.get('starts'):
            item['starts']=info['starts']
        if t.get('sound')=='original' and info.get('original_script'):
            item['script']=info['original_script']
        result.append(item)
    return result or [t]
def missing(t):
    if t['id']=='demo':return []
    if t.get('tracking') and t['channels']:
        return list(dict.fromkeys(v['channels'][0].split()[0]+' · '+s for v in variants(t) for s in missing(v)))
    errors=[]
    if len(t['channels'])>1:errors.append('分渠道配置')
    if not t['rights'].strip():errors.append('授权范围')
    if not t['channels']:errors.append('渠道')
    if not t['script'].strip() or not t['hook'].strip():errors.append('解说稿')
    elif t.get('sound') in ('original','neural','hybrid'):
        from dialogue import cues
        try:cues(t)
        except ValueError as e:errors.append(str(e))
    if t['route']=='口令':
        if not re.fullmatch(r'[\w -]{2,32}',t['code']):errors.append('专属口令')
        if norm(t['title']) in norm(t['hook']+t['script']):errors.append('去掉剧名')
    elif not re.fullmatch(r'https://[A-Za-z0-9.-]+\.[a-zA-Z]{2,}(/\S*)?',t['url']):errors.append('专属链接')
    return errors
def videos(t,ts,allfiles=None):
    if t['id']=='demo':return sorted(DEMO.glob('*.mp4'))
    def matches(p):
        rel=p.relative_to(BASE)
        if rel.parts[0].startswith('_'):return False
        if t.get('episode'):
            m=re.search(r'(?:^|[\s_.-]|第|ep(?:isode)?\s*)(\d+)\s*集?$',p.stem,re.I)
            if not m or int(m[1])!=t['episode']:return False
        if t['source']:
            return norm(rel.parts[0])==norm(t['source'])
        stem=re.sub(r'[-_ ]*第\s*\d+\s*集(?:\s*\(\d+\))?$','',p.stem)
        return norm(rel.parts[0])==norm(t['title']) or (len(rel.parts)==1 and norm(stem)==norm(t['title']))
    paths=sorted((p for p in (sources() if allfiles is None else allfiles) if matches(p)),key=lambda p:[(0,int(x)) if x.isdigit() else (1,x) for x in re.split(r'(\d+)',str(p))])
    return paths
def sources():
    for path,dirs,files in os.walk(BASE,followlinks=False):
        dirs[:]=[d for d in dirs if not d.startswith(('_','.')) and not (Path(path)/d).is_symlink()]
        for name in files:
            p=Path(path)/name
            if p.suffix.lower() in ('.mp4','.m4v','.mkv','.mov','.webm','.avi') and not p.is_symlink() and p.stat().st_size>0:yield p
