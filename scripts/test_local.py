"""Exercise the HTTP API, CLI and both edit styles on generated material only."""
import os, socket, sys, tempfile, threading, subprocess
from pathlib import Path

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        os.environ['DRAMA_HOME']=td
        os.environ['PYTHONUTF8']='1'
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            os.environ['DRAMA_PORT']=str(s.getsockname()[1])
        import desk as d
        from deskctl import call
        from dialogue import KIT
        from render import ff
        root=Path(td)
        src=root/'Example'
        src.mkdir()
        ff(['-f','lavfi','-i','color=blue:size=360x640:rate=30:duration=16','-stream_loop','-1','-i',KIT/'voice0.wav','-t','16','-c:v','libx264','-c:a','aac',src/'01.mp4'])
        def cli(*argv):
            res=subprocess.check_output([sys.executable, d.ROOT/'deskctl.py', *argv],text=True,encoding='utf8')
            print(res.strip())
            return res
        with d.ThreadingHTTPServer(('127.0.0.1',d.PORT),d.Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            threading.Thread(target=d.worker,daemon=True).start()
            try:
                assert '0 项' in cli('list')
                cli('pause')
                task_file=root/'tasks.csv'
                for mode in ['原声加解说','无旁白']:
                    task_file.write_text('剧名,剧场,集号,标题,授权范围,声音模式,音色,口令,解说\nExample,Studio,1,Listen carefully,local test,'+mode+',轮换,0001,[0-4.8] Listen.|@2 Why did she ask that question?|[5-10] One question.','utf8')
                    cli('import',str(task_file))
                    i=call()['tasks'][0]['id']
                    cli('render',i)
                    d.jobs.join()
                    t=call()['tasks'][0]
                    assert t['ready'],t['status']
                    assert 'video.mp4' in cli('review',i)
                    assert '新排队 0' in cli('batch')
                assert t['versions'][0]['alternate']['ready']
                ledger=root/'ledger.csv'
                ledger.write_text('剧名,剧场,日期,结算,成本\nExample,Studio,2026-06-01,12,5','utf8')
                cli('ledger',str(ledger))
                assert call()['stats']['net']==700
                cli('resume')
                assert call()['auto']
                print('PASS')
            finally:
                server.shutdown()
                d.logging.shutdown()
