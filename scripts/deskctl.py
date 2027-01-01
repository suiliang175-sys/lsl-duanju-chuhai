"""Automation client for the loopback server. Never print codes or raw task data."""
import argparse
import base64
import json
import urllib.error
import urllib.request
from pathlib import Path
from catalog import ADDR, BASE

def call(body=None):
    if body is None:
        req = urllib.request.Request(ADDR+"/state")
    else:
        req = urllib.request.Request(ADDR+"/act", data=json.dumps(body).encode(),
              headers={"Origin":ADDR, "Content-Type":"application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=45) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code==400:
            raise SystemExit(json.load(e).get('error','Invalid input'))
        raise SystemExit(f"HTTP {e.code}")
    except urllib.error.URLError:
        raise SystemExit("无法连接本地工作台。检查端口并运行 start.cmd")

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['list','import','ledger','render','batch','pause','resume','review'])
    p.add_argument('target',nargs='?',help='Local table or task ID')
    args=p.parse_args()
    state=call()
    if Path(state['path']).resolve()!=BASE:
        raise SystemExit('当前端口对应另一数据目录，请检查 DRAMA_HOME 和 DRAMA_PORT')
    tasks=[t for t in state['tasks'] if t['id']!='demo']
    if args.action=='list':
        print(f"{len(tasks)} 项，自动入队{'开启' if state['auto'] else '暂停'}")
        for t in tasks:
            status=t['status'] or ('已登记' if t['post'] else '待审片' if t['ready'] else '、'.join(t['issues']) or '可制作')
            print(t['id'],t['title'],t.get('episode','-'),t['voiceLabel'],status)
        return
    if args.action in ('review','render'):
        item=next((t for t in tasks if t['id']==args.target),None)
        if not item: p.error('未找到任务 ID，请先运行 list')
        if args.action=='review':
            for v in item['versions']:
                for label,x in [('当前',v),('对比',v.get('alternate'))]:
                    if x and x['ready']:
                        print(label,x['channels'][0],x['engine'],x['seconds'],f"{ADDR}/file/{item['id']}/{x['fp']}/video.mp4")
            if not item['ready']:print(item['status'] or '、'.join(item['issues']) or '尚未完成')
            return
        if item['post']:p.error('已登记发布的任务请在界面手动复核')
        body=dict(op='render',id=item['id'])
    elif args.action in ('import','ledger'):
        if not args.target:p.error('需要表格路径')
        path=Path(args.target)
        if path.stat().st_size>11000000:p.error('最大文件为 11 MB')
        body=dict(op=args.action)
        if path.suffix.lower()=='.xlsx':
            body['xlsx']=base64.b64encode(path.read_bytes()).decode('ascii')
        elif path.suffix.lower() in ('.tsv','.csv','.txt'):
            body['text']=path.read_text('utf-8-sig')
        else:p.error('请使用 UTF-8 CSV、TSV、TXT 或 XLSX')
    elif args.action in ('pause','resume'):
        body=dict(op='auto',active=args.action=='resume')
    else:
        body=dict(op='batch')
    print(call(body)['msg'])

if __name__=='__main__':main()
