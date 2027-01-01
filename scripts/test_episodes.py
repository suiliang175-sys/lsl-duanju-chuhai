import os,tempfile,shutil
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    os.environ['DRAMA_HOME']=tmp
    import desk as d
    from dialogue import chosen,POOL
    from recap_bridge import _validate_output_timeline_bounds
    d.state['tasks']=[]
    folder=Path(tmp)/'Drama'
    folder.mkdir()
    lines=['剧名,剧场,集号,标题,授权范围,声音模式,音色,YouTube口令,Facebook口令,Instagram口令,解说']
    for i in range(1,7):
        (folder/f'{i:02}.mp4').write_bytes(b'test')
        lines.append(f'Drama,Test,{i},Look again,test,原声加解说,轮换,0001,0002,0003,[2.1-5.0] Hi|@9.1 Look at her reaction.')
    for _ in (0,1):d.action(dict(op='import',text='\n'.join(lines)))
    ts=d.state['tasks']
    assert len(ts)==6
    voices=[]
    for i,t in enumerate(ts,1):
        assert d.videos(t,ts)==[folder/f'{i:02}.mp4']
        assert len(d.variants(t))==3 and not d.missing(t)
        assert {chosen(v) for v in d.variants(t)}=={chosen(t)}
        voices.append(chosen(t))
    assert set(voices[:3])==set(voices[3:])==set(POOL)
    assert len({r['fp'] for r in d.describe()['tasks'][:6]})==6
    print('6 episodes, 18 outputs mapped:',voices)
    for _ in (0,1):d.action(dict(op='ledger',text='剧名,剧场,日期,结算\nDrama,Test,2026-12-08,12'))
    assert len(d.state['book'])==1
    assert d.describe()['stats']['net']==1200
    print('ledger aggregation OK')
    (folder/'第2集.mp4').write_bytes(b'other')
    assert '同集素材重名，请区分目录' in d.details(ts[1],d.videos(ts[1],ts))['issues']
    assert not d.enqueue(ts[1])
    try:_validate_output_timeline_bounds([dict(start=2,end=9)],5)
    except ValueError:pass
    else:raise AssertionError
    print('duplicate source and recap timeline check OK')
    d.logging.shutdown()
