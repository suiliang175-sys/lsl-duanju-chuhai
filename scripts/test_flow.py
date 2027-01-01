import os,tempfile,shutil,threading,io
from pathlib import Path
demo_path=Path(os.environ.get('DRAMA_HOME') or Path(os.environ['LOCALAPPDATA'])/'DramaDesk'/'data')/'_演示'/'call.mp4'
if not demo_path.is_file():raise SystemExit('请先运行 demo.py')
with tempfile.TemporaryDirectory() as tmp:
    os.environ['DRAMA_HOME']=tmp
    import desk as d
    import openpyxl
    from catalog import *
    from ledger import *
    from render import *
    d.state['tasks']=[entry('Test'+str(i),('Example '+str(i),'Studio',0,'What just happened?','')) for i in range(2)]
    for t in d.state['tasks'][:2]:
        dest=d.directory(t)
        dest.mkdir()
        shutil.copy2(demo_path,dest/'01.mp4')
        assert not d.enqueue(t)
        t.update(rights='DEMO / isolated test',code='00389',channels=CHANNELS,tracking={c:dict(code='0038'+str(j),url='https://example.com/test') for j,c in enumerate(CHANNELS)},script="This is a test of the local video editing queue.\nWhich part of the story would you like to hear next?")
    t=d.state['tasks'][1];t.update(route='主页链接',url='https://example.com/test')
    threading.Thread(target=d.worker,daemon=True).start()
    print(d.action({'op':'batch'}))
    assert d.action({'op':'batch'}).startswith('新排队 0')
    d.jobs.join()
    items=d.describe()['tasks'][:2]
    print([(t['ready'],t['status'],t['seconds']) for t in items])
    assert all(t['ready'] for t in items)
    for t in items:
        assert len(t['versions'])==3
        for j,v in enumerate(t['versions']):
            dst=EXPORT/t['id']/v['fp']
            assert len(list(dst.glob('*.txt')))==1
            assert (dst/'video.mp4').stat().st_size>20000
            txt=(dst/(CHANNELS[j]+'.txt')).read_text('utf8')
            if t['route']=='口令':assert '0038'+str(j) in txt
            else:assert 'profile' in txt
    assert d.action({'op':'batch'}).startswith('新排队 0')
    title=items[0]['title']
    raw=f'日期,剧名,播放,订单,预估,成本\n2027-01-01,"{title}",100,1,57.6,12.53'
    for i in range(2):print(d.action(dict(op='ledger',text=raw)))
    assert d.describe()['stats']['net']==-1253
    wb=openpyxl.Workbook()
    wb.active.append(['收益日期','剧名','结算收入（元）'])
    wb.active.append(['2027-01-01',title,54.98])
    f=io.BytesIO();wb.save(f)
    print(d.action(dict(op='ledger',xlsx=d.base64.b64encode(f.getvalue()))))
    assert d.describe()['stats']['net']==4245
    assert len(d.state['book'])==1
    print(d.action(dict(op='import',text='分佣比例：57.6%\n英语\nNew Series\nDramarush\n充值分成\n去推广赚钱')))
    assert len(d.state['tasks'])==3
    d.logging.shutdown()
    print('PASS')
