import subprocess as sp, json, wave, tempfile, shutil, textwrap, math, functools, hashlib
from pathlib import Path
from PIL import Image, ImageStat, ImageChops
from catalog import *
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe()
PROBE=shutil.which('ffprobe') or next(iter(Path(os.environ['LOCALAPPDATA']).glob('Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin/ffprobe.exe')),'ffprobe')
def run(cmd,d=ROOT,timeout=360):
    r=sp.run([str(x) for x in cmd],cwd=d,capture_output=True,creationflags=sp.CREATE_NO_WINDOW,timeout=timeout)
    if r.returncode:raise ValueError(r.stderr.decode('utf8','replace')[-800:] or '处理出错，请检查源文件')
    return r.stdout
def ff(args,d=ROOT):
    return run([FF,'-hide_banner','-nostdin','-v','error','-y',*args],d)
@functools.lru_cache()
def gpu():
    if os.environ.get("DRAMA_CPU")=="1":return False
    try:ff(['-f','lavfi','-i','color=s=720x1280','-frames:v','1','-c:v','h264_nvenc','-f','null','-']);return True
    except Exception:return False
def encode(usegpu):
    return ['-c:v','h264_nvenc','-preset','p4','-cq','21','-b:v','0'] if usegpu else ['-c:v','libx264','-preset','veryfast','-crf','20']
def probe(p):
    return json.loads(run([PROBE,'-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,duration','-of','json',p]))
def stamp(v,ass=False):
    n=round(v*(100 if ass else 1000))
    s,n=divmod(n,100 if ass else 1000)
    m,s=divmod(s,60)
    h,m=divmod(m,60)
    return f'{h}:{m:02}:{s:02}.{n:02}' if ass else f'{h:02}:{m:02}:{s:02},{n:03}'
def clean(x):return re.sub(r'[{}\\\r\n]',' ',x).strip()
def voice(t,d):
    lines=[s.strip() for s in t['script'].splitlines() if s.strip()]
    if len(lines)>25 or any(len(s)>220 for s in lines):raise ValueError('请将口播分为最多25行，每行不超过220字符。')
    cta=guidance(t)
    speech=cta
    if t['route']=='口令' and t['code']:speech=cta.replace(t['code'],' '.join(t['code']))
    lines.append(speech)
    (d/'lines.json').write_text(json.dumps(lines,ensure_ascii=False),'utf8')
    run(['powershell.exe','-NoProfile','-NonInteractive','-File',ROOT/'speak.ps1'],d)
    srt=[]; events=[]; blocks=[]
    def event(start,end,style,text):
        events.append(f'Dialogue: 0,{stamp(start,True)},{stamp(end,True)},{style},,0,0,0,,{text}')
    with wave.open(str(d/'voice.wav'),'wb') as w:
        total=0
        for j,line in enumerate(lines):
            with wave.open(str(d/f'{j}.wav'),'rb') as src:
                hz=src.getframerate()
                if j==0:w.setparams(src.getparams())
                frames=src.getnframes()
                w.writeframes(src.readframes(frames))
                pad=int(hz*(1.15 if j==len(lines)-1 else .16))
                w.writeframes(bytes(pad*src.getsampwidth()*src.getnchannels()))
            end=total+(frames+pad)/hz
            blocks.append((total,end))
            last=j==len(lines)-1
            parts=[cta] if last else textwrap.wrap(line,43,break_long_words=False)
            if len(parts)==2:
                words=line.split()
                opts=[(' '.join(words[:k]),' '.join(words[k:])) for k in range(1,len(words))]
                if opts:parts=min(opts,key=lambda x:abs(len(x[0])-len(x[1]))-(6 if x[0].endswith(('.',',','?')) else 0))
            start=total
            for k,part in enumerate(parts):
                fin=end if k==len(parts)-1 else start+(end-total)*len(part)/sum(map(len,parts))
                txt='\n'.join(textwrap.wrap(clean(part),24))
                srt.append(f'{len(srt)+1}\n{stamp(start)} --> {stamp(fin)}\n{txt}\n')
                event(start,fin,'End' if last else 'Line',txt.replace('\n',r'\N'))
                start=fin
            total=end
    if not 6<=total<=175:raise ValueError('解说总时长应在 6 到 175 秒之间')
    label='FICTION   /   LOCAL DEMO' if t['id']=='demo' else 'AD   /   I MAY EARN A COMMISSION'
    event(0,total,'Tag',label)
    event(0,min(4.5,blocks[-1][0]),'Hook',r'\N'.join(textwrap.wrap(clean(t['hook']).upper(),22)))
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Line,Arial,44,&H00FFFFFF,&H00FFFFFF,&H30100F0C,&H80000000,-1,0,0,0,100,100,0,0,3,9,0,2,55,85,264,1
Style: End,Arial,46,&H0052E4FF,&H00FFFFFF,&H15100F0C,&H80000000,-1,0,0,0,100,100,0,0,3,10,0,2,55,85,300,1
Style: Tag,Arial,23,&H00FFFFFF,&H00FFFFFF,&H48000000,&H80000000,-1,0,0,0,100,100,1,0,3,5,0,8,30,30,110,1
Style: Hook,Arial,48,&H0052E4FF,&H00FFFFFF,&H00110E0B,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,8,35,52,165,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    if t.get('framed'):
        header=header.replace('85,264','85,174').replace('85,300','85,180').replace('30,110','30,63').replace('52,165','52,105').replace('Hook,Arial,48','Hook,Arial,41').replace('Line,Arial,44','Line,Arial,41')
    (d/'sub.ass').write_text(header+'\n'.join(events)+'\n','utf-8-sig')
    (d/'captions.srt').write_text('\n'.join(srt),'utf8')
    return total,blocks
def inspect(path):
    info=probe(path)
    secs=float(info['format']['duration'])
    if secs<1:raise ValueError('源文件过短')
    data=ff(['-i',path,'-t','180','-an','-vf','fps=2,scale=64:64,format=gray','-f','rawvideo','-'])
    values=[];prev=None
    for i in range(0,len(data),4096):
        im=Image.frombytes('L',(64,64),data[i:i+4096])
        s=ImageStat.Stat(im)
        change=ImageStat.Stat(ImageChops.difference(im,prev)).mean[0] if prev else 0
        prev=im
        values.append(round(min(change,22)+s.stddev[0]*.45-abs(s.mean[0]-115)*.08-(40 if change>65 else 0),2))
    return (path,min(secs,len(values)/2),values)
def make_plan(paths,total,blocks):
    items=[]
    for p in paths[:12]:
        items.append(inspect(p))
        if sum(i[1] for i in items)>total*4:break
    length=sum(i[1] for i in items)
    if length<total:raise ValueError(f'素材可用 {length:.1f}s，口播需 {total:.1f}s。请补充素材或缩短解说。')
    plan=[];cursor=0
    for a,b in blocks:
        for j in range(math.ceil((b-a)/5.5)):
            dur=(b-a)/math.ceil((b-a)/5.5)
            low=cursor*length/total;high=(cursor+dur)*length/total
            offset=0
            for p,size,values in items:
                left=max(low,offset);right=min(high,offset+size)
                if right-left>.0001:
                    part=(right-left)*total/length
                    l=left-offset;r=right-offset-part
                    opts=[l]+[i/2 for i in range(math.ceil(l*2),math.floor(r*2)+1)]
                    pos=max(opts,key=lambda x:sum(values[int(x*2):int(x*2)+max(1,int(part*2))]))
                    if part>=.025:plan.append((p,pos,part))
                offset+=size
            cursor+=dur
    return plan
def fingerprint(t,paths):
    payload={k:v for k,v in t.items() if k not in ('post','note','enabled')}
    return hashlib.sha256(json.dumps([payload,[(str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in paths[:12]],'livecut1' if t.get('sound')=='original' else 'v3'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]
def produce(t,paths,progress=print):
    if missing(t):raise ValueError('请补齐 '+ '、'.join(missing(t)))
    if not paths:raise ValueError('没有匹配到视频')
    dest=EXPORT/t['id']/fingerprint(t,paths)
    if (dest/'report.json').exists() and (dest/'video.mp4').exists():return dest
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        d=Path(tmp)
        progress('本地配音和字幕')
        modern=t.get('sound') in ('hybrid','neural','original')
        if modern:
            from dialogue import make_audio
            progress('本地神经语音与原声混音')
            total,plan=make_audio(t,d,paths)
        else:total,blocks=voice(t,d)
        progress('检测镜头与时间点')
        if modern:pass
        elif t.get('starts') and len(t['starts'])==len(blocks) and len(paths)==1:
            length=float(probe(paths[0])['format']['duration'])
            plan=[(paths[0],min(start,length-(b-a)-.1),b-a) for start,(a,b) in zip(t['starts'],blocks)]
            if any(pos<0 for _,pos,_ in plan):raise ValueError('镜头长度不够')
        else:plan=make_plan(paths,total,blocks)
        args=[];graph=[]; timeline=0; frames=0
        for i,(p,pos,duration) in enumerate(plan):
            timeline+=duration
            count=max(1,round(timeline*30)-frames);frames+=count
            args+=['-ss',f'{pos:.5f}','-t',f'{duration+.12:.5f}','-i',p]
            layout='scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=0x10151e'
            if t.get('framed'):layout='scale=720:1280:force_original_aspect_ratio=increase,crop=720:844:(iw-720)/2:0,pad=720:1280:0:204:color=0x10151e'
            graph.append(f'[{i}:v]fps=30,{layout},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.3,trim=end_frame={count},setpts=PTS-STARTPTS[v{i}]')
        graph.append(''.join(f'[v{i}]' for i in range(len(plan)))+f'concat=n={len(plan)}:v=1:a=0,ass=sub.ass[out]')
        settings=[*args,'-i','voice.wav','-filter_complex_threads','3','-filter_complex',';'.join(graph),'-map','[out]','-map',f'{len(plan)}:a','-c:a','aac','-b:a','128k','-af','loudnorm=I=-16:TP=-1.5:LRA=8','-movflags','+faststart','-t',f'{total:.4f}']
        use=gpu()
        progress('显卡编码' if use else 'CPU 编码')
        try:ff([*settings,*encode(use),'video.mp4'],d)
        except ValueError:
            if not use:raise
            use=False; progress('改用 CPU 备用编码');ff([*settings,*encode(False),'video.mp4'],d)
        progress('检查音轨、时长与完整解码')
        info=probe(d/'video.mp4')
        streams={s['codec_type']:s for s in info['streams']}
        v=streams['video']
        if (v['width'],v['height'])!=(720,1280) or 'audio' not in streams or any(abs(float(s['duration'])-total)>.25 for s in streams.values()):raise ValueError('音画时长或尺寸检查失败')
        ff(['-xerror','-i','video.mp4','-f','null','-'],d)
        ff(['-ss','1','-i','video.mp4','-frames:v','1','-q:v','2','cover.jpg'],d)
        if fingerprint(t,paths)!=dest.name:raise ValueError('素材有改动，请等待下载完成')
        package=d/'package';package.mkdir()
        for name in ['video.mp4','cover.jpg','captions.srt','voice.wav','narration.wav','dialogue.wav','timeline.json','clip_plan.json','narration.json','original_subtitles.json','commentary.json']:
            if (d/name).exists():(d/name).rename(package/name)
        for channel in t['channels']:
            if t['id']=='demo':txt='仅供本地验收，不发布、不计收益。'
            else:
                tags={'YouTube Shorts':'#Shorts #DramaReview','Facebook Reels':'#Drama #SeriesReview','Instagram Reels':'#Reels #DramaReview'}
                txt=f"{t['hook']}\nAd • I may earn a commission.\n{guidance(t)}\n{tags[channel]} #AIVoice"
                if t.get('sound')=='original':txt=txt.replace(' #AIVoice','')
                if channel=='Facebook Reels' and t.get('link','').startswith('https://abroad.yd126.com/'):txt+='\n'+t['link']
            (package/(channel+'.txt')).write_text(txt,'utf8')
        report=dict(seconds=round(total,2),engine='NVENC' if use else 'CPU',cuts=[(str(p),round(a,3),round(b,3)) for p,a,b in plan],task=t)
        if modern:
            from dialogue import chosen
            report['narrator']=None if t['sound']=='original' else chosen(t)
        (package/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
        if dest.exists():raise ValueError('该版本目录已存在但文件不全，请先移走旧目录')
        package.rename(dest)
    return dest
