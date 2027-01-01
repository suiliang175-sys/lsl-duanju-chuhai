import json,urllib.request
from catalog import ADDR
try:
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ADDR+'/state',timeout=6) as response:s=json.load(response)
except OSError:
    raise SystemExit('工作台未运行，请双击start.cmd')
tasks=[t for t in s['tasks'] if t['id']!='demo']
m=s['stats']
print(f"任务{len(tasks)} 完成{sum(t['ready'] for t in tasks)}项/{sum(v['ready'] for t in tasks for v in t['versions'])}版 订单{m['orders']} 结算{m['actual']/100:.2f} 成本{m['cost']/100:.2f} 净额{m['net']/100:.2f} 未匹配{ s['unmatched'] }")
for t in tasks[:15]:print(t['id'],t['status'][:75] or ('已登记' if t['post'] else '待审片' if t['ready'] else '、'.join(t['issues']) or '待执行'))
