import json,re,math,wave,textwrap
from pathlib import Path
from catalog import ROOT,guidance
PY=ROOT/'.voice/Scripts/python.exe'
KIT=ROOT/'voicekit'
VOICES={'af_heart+af_bella':'柔和女声','am_michael+am_fenrir':'沉稳男声','af_heart':'明亮女声','am_michael':'叙事男声','af_sarah':'清晰女声'}
POOL=('af_heart+af_bella','am_michael+am_fenrir','af_sarah')
def chosen(t):
    import hashlib,random
    if t.get('speaker')!='auto':return t.get('speaker')
    # A stable shuffle per group of three, independent of tracking codes and channels.
    group,slot=divmod(max(1,int(t.get('episode') or 1))-1,len(POOL))
    seed=json.dumps([t['app'],t['title'],group],ensure_ascii=False).casefold()
    return random.Random(hashlib.sha256(seed.encode()).digest()).sample(POOL,len(POOL))[slot]
def cues(t):
    parts=[]
    original=t["sound"]=="original"
    for line in t['script'].splitlines():
        line=line.strip()
        if not line:continue
        if original and not line.startswith("["):continue
        match=re.fullmatch(r'\[(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\]\s*(.+)',line)
        manual=re.fullmatch(r'@(\d+(?:\.\d+)?)\s+(.+)',line)
        if match:
            start,end=float(match[1]),float(match[2])
            if not .3<=end-start<=25:raise ValueError('原声区间应在 0.3 至 25 秒内')
            parts.append(dict(start=start,end=end,text=match[3],live=t['sound']!='neural'))
        elif manual:
            parts.append(dict(start=float(manual[1]),text=manual[2],live=False))
        elif line[0] in '[@':raise ValueError('时间格式示例：[30.04-32.91] 台词 或 @42.6 解说')
        else:parts.append(dict(start=None,text=line,live=False))
    if not 1<=len(parts)<=32 or any(len(p['text'])>220 for p in parts):raise ValueError('请用 1 到 32 行脚本，每行最多 220 字符')
    if t['sound']=='original' and not any(p['live'] for p in parts):
        raise ValueError('无旁白模式至少需要一段 [起秒-止秒] 原剧台词')
    return parts
def balanced(text,limit):
    words=text.split()
    if len(text)<=limit:return [text]
    if len(words)<2:return textwrap.wrap(text,limit)
    choices=[]
    for j in range(1,len(words)):
        a=' '.join(words[:j]);b=' '.join(words[j:])
        score=abs(len(a)-len(b))-(6 if a[-1] in '?!.,' else 0)+10*(max(len(a),len(b))>limit and len(text)<=limit*2+1)
        choices.append((score,a,b))
    _,a,b=min(choices)
    return balanced(a,limit)+balanced(b,limit)
def make_audio(t,d,paths):
    from render import run,ff,stamp,clean,probe,make_plan
    parts=cues(t)
    silent=t['sound']=='original'
    req=[dict(text=b['text'],voice=chosen(t),speed=float(t['pace'])) for b in parts if not b['live'] and not silent]
    f=d/'lines.json';f.write_text(json.dumps(req),'utf8')
    files=iter(json.loads(run([PY,KIT/'synth.py',f],timeout=720)) if req else [])
    total=0;blocks=[]
    for i,b in enumerate(parts):
        if b['live']:n=round((b['end']-b['start'])*30)
        else:
            b['voice']=next(files)
            with wave.open(b['voice'],'rb') as w:dur=w.getnframes()/w.getframerate()
            n=math.ceil((dur+(.65 if i==len(parts)-1 else .24))*30)
        b['n']=n*800
        blocks.append((total/30,(total+n)/30))
        total+=n
    total/=30
    if not 5<=total<=175:raise ValueError('请将片长控制在 5 到 175 秒之间')
    if all(b['start'] is None for b in parts):
        plan=make_plan(paths,total,blocks)
        pos=0
        for b in parts:
            b['media']=[]
            remain=b['n']/24000
            while pos<len(plan) and remain>.02:
                p,a,n=plan[pos]
                b['media'].append((p,a,n))
                remain-=n;pos+=1
    else:
        first=paths[0];meta=probe(first)
        length=float(meta['format']['duration'])
        cursor=0;plan=[]
        for b in parts:
            start=b['start'] if b['start'] is not None else cursor
            dur=b['n']/24000
            if start+dur>length+.05:raise ValueError('指定时间点超出第一集素材范围，请调整时间或缩短解说')
            b['start']=start;b['media']=[(first,start,dur)];plan+=b['media']
            cursor=start+dur
    if len(plan)>70:raise ValueError('单条视频镜头过多，请拆分脚本')
    srt=[];events=[]
    def event(a,z,style,txt):
        events.append(f'Dialogue: 0,{stamp(a,True)},{stamp(z,True)},{style},,0,0,0,,{txt}')
    def link(i):
        if not 0<i<len(parts):return False
        a,b=parts[i-1],parts[i]
        return a['live'] and b['live'] and abs(a['end']-b['start'])<.012
    meta={}
    for i,(b,(a,z)) in enumerate(zip(parts,blocks)):
        b.update(join=link(i),next=link(i+1),source='')
        if b['live'] or (t['sound']!='neural' and t['bed']):
            chunks=[]
            for p,at,dur in b['media']:
                if p not in meta:meta[p]=any(s['codec_type']=='audio' for s in probe(p)['streams'])
                if meta[p]:chunks.append(ff(['-ss',str(at),'-t',str(dur),'-i',p,'-vn','-ar','24000','-ac','2','-f','s16le','-']))
                elif b['live']:raise ValueError('指定的素材没有原声音轨')
                else:chunks.append(bytes(round(dur*24000)*4))
            b['source']=str(d/f'src_{i}.wav')
            with wave.open(b['source'],'wb') as w:
                w.setparams((2,2,24000,0,'NONE','not compressed'))
                w.writeframes(b''.join(chunks))
        phrases=balanced(clean(b['text']),44)
        reads=sum(len(x) for x in phrases)
        start=a
        for j,words in enumerate(phrases):
            end=z if j==len(phrases)-1 else start+(z-a)*len(words)/reads
            text='\n'.join(balanced(words,25))
            srt.append(f'{len(srt)+1}\n{stamp(start)} --> {stamp(end)}\n{text}\n')
            event(start,end,'Live' if b['live'] else 'Line',text.replace('\n',r'\N'))
            start=end
    event(0,total,'Tag','FICTION   /   LOCAL DEMO' if t['id']=='demo' else 'AD   /   I MAY EARN A COMMISSION')
    comment=next((l.strip()[1:].strip() for l in t['script'].splitlines() if l.strip().startswith('!')), '') if silent else ''
    if len(comment)>65:raise ValueError('屏幕短评请控制在 65 个字符内')
    if comment and total<8:raise ValueError('请增加原声片段，带短评的精剪至少 8 秒')
    first_stop=min(3.7,total*(.26 if comment else .4))
    last_begin=max(total*(.69 if comment else .5),total-4.8)
    if comment:event(first_stop,last_begin,'Hook',r'\N'.join(balanced(clean(comment),26)))
    event(0,first_stop,'Hook',r'\N'.join(balanced(clean(t['hook']).upper(),24)))
    event(last_begin,total,'Code',r'\N'.join(balanced(clean(guidance(t)),25)))
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Line,Arial,43,&H00FFFFFF,&H00FFFFFF,&H15120E0C,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,52,75,164,1
Style: Live,Arial,43,&H00DDF5FF,&H00FFFFFF,&H15120E0C,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,52,75,164,1
Style: Tag,Arial,22,&H00EDEBE6,&H00FFFFFF,&H48000000,&H80000000,-1,0,0,0,100,100,1,0,1,2,0,8,30,30,57,1
Style: Hook,Arial,40,&H0052E4FF,&H00FFFFFF,&H00110E0B,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,8,35,52,99,1
Style: Code,Arial,42,&H0052E4FF,&H00FFFFFF,&H15100F0C,&H80000000,-1,0,0,0,100,100,0,0,3,5,0,8,35,52,99,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    (d/'sub.ass').write_text(header+'\n'.join(events)+'\n','utf-8-sig')
    (d/'captions.srt').write_text('\n'.join(srt),'utf8')
    cfg=d/'mix.json'
    cfg.write_text(json.dumps(dict(bed=t['bed'] if t['sound']!='neural' else 0,lines=parts),default=str),'utf8')
    run([PY,KIT/'mix.py',cfg])
    manifest=[dict(begin=round(a,4),end=round(z,4),kind='dialogue' if b['live'] else 'comment' if silent else 'narration',text=b['text'],source=b['media']) for b,(a,z) in zip(parts,blocks)]
    from recap_bridge import write_recap
    write_recap(d,manifest,total)
    (d/'timeline.json').write_text(json.dumps(manifest,indent=2,default=str,ensure_ascii=False),'utf8')
    return total,plan
