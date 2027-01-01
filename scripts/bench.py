"""Real serial full renders in a scratch directory. No changes to active tasks or cache."""
import os,sys,tempfile,time,json,statistics
from pathlib import Path
import render,desk
from catalog import BASE,ROOT,variants,videos
from time import perf_counter
if len(desk.state['tasks'])<2 or any(not desk.details(t,videos(t,[]))['ready'] or t.get('sound')!='hybrid' for t in desk.state['tasks'][:2]):
    raise SystemExit('需要前两项任务已有通过检查的原声加解说版本。')
results=[]
out=BASE/'_数据/bench.json'
with tempfile.TemporaryDirectory(dir=BASE/'_成片') as tmp:
    root=Path(tmp)
    os.environ['DRAMA_SPEECH_CACHE']=str(root/'bench-cache')
    for mode in ('cold','warm'):
        render.EXPORT=root/mode
        render.EXPORT.mkdir()
        for t in desk.state['tasks'][:2]:
            paths=videos(t,[])
            for v in variants(t):
                start=perf_counter()
                steps={}
                def progress(msg):steps[msg]=round(perf_counter()-start,2)
                p=render.produce(v,paths,progress)
                report=json.loads((p/'report.json').read_text('utf8'))
                r=dict(mode=mode,task=t['id'],channel=v['channels'][0],seconds=report['seconds'],engine=report['engine'],elapsed=round(perf_counter()-start,2),stages=steps,mb=round(sum(f.stat().st_size for f in p.iterdir())/1e6,2),mp4mb=round((p/'video.mp4').stat().st_size/1e6,2))
                results.append(r)
                out.write_text(json.dumps(results,indent=2,ensure_ascii=False),'utf8')
                print(mode,t['id'],r['channel'],r['elapsed'],r['engine'],flush=True)
