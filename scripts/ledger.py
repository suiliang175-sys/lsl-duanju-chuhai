import csv,io,datetime as dt,zipfile,decimal,uuid
from catalog import *
def amount(x):
    n=decimal.Decimal(str(x or 0).replace('￥','').replace('¥','').replace(',','').strip())
    if not n.is_finite() or abs(n)>100000000:raise ValueError('金额超出范围')
    return int((n*100).quantize(decimal.Decimal('1'),rounding=decimal.ROUND_HALF_UP))
def parse_rows(raw):
    if isinstance(raw,str):
        raw=raw.lstrip('\ufeff').strip()
        if not raw:raise ValueError('内容为空')
        rows=list(csv.reader(io.StringIO(raw),delimiter='\t' if '\t' in raw else ','))
    else:
        with zipfile.ZipFile(io.BytesIO(raw)) as f:
            if sum(i.file_size for i in f.infolist())>60000000:raise ValueError('表格解压后超过 60MB')
        import openpyxl
        book=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True,keep_links=False)
        rows=[]
        try:
            for i,row in enumerate(book.active.iter_rows(values_only=True)):
                if i>=20001 or len(row)>100:raise ValueError('单次最多两万行、100列')
                rows.append([str(v if v!=None else '') for v in row])
        finally:book.close()
    if len(rows)<2:raise ValueError('请带上表头和数据行')
    keys=[re.sub(r'[\s（(]元[）)]|\s','',x) for x in rows[0]]
    if len(set(k for k in keys if k))!=len([k for k in keys if k]):raise ValueError('表头重复')
    result=[]
    for i,row in enumerate(rows[1:],2):
        if not any(x.strip() for x in row):continue
        if len(row)>len(keys):raise ValueError(f'第{i}行列数过多，请用表格粘贴')
        result.append({k:v.strip() for k,v in zip(keys,row) if k})
    if not result:raise ValueError('没有数据行')
    return result
def get(r,*keys):return next((r[k] for k in keys if r.get(k)),'')
def task_import(ts,raw):
    if isinstance(raw,str) and '去推广赚钱' in raw and '分佣比例' in raw:
        rows=[]
        for part in raw.replace('\ufffc','').split('去推广赚钱'):
            m=re.search(r'分佣比例\s*[:：]?\s*([\d.]+)\s*%\s*英语\s+([^\n]+)\s+([^\n]+)\s+充值分成',part)
            if m:
                title=m[2].strip()
                if title.endswith('…'):
                    for j in range(len(title)//2,len(title)-6):
                        if title.startswith(title[j:-1]):
                            title=title[:j].strip();break
                if not title.endswith('…'):rows.append(dict(剧名=title,剧场=m[3].strip(),比例=m[1]))
        if not rows:raise ValueError('未识别到英语充值分成卡片，请使用表头模板。')
    else:rows=parse_rows(raw)
    changed=set()
    for i,r in enumerate(rows,2):
        name=get(r,'剧名','剧名/书名','名称','短剧名称')
        app=get(r,'剧场','平台')
        if not 1<=len(name)<=160 or not 1<=len(app)<=40 or not norm(name):raise ValueError(f'第{i}行缺有效剧名或剧场')
        rate=get(r,'比例','分佣比例','比例%','分佣比例%')
        ep=get(r,'集号','集数')
        if ep and (not re.fullmatch(r'[0-9]{1,5}',ep) or not int(ep)):raise ValueError(f'第{i}行集号应为正整数')
        ep=int(ep or 0)
        existing=next((t for t in ts if norm(t['title'])==norm(name) and norm(t['app'])==norm(app) and t.get('episode',0)==ep),None)
        if not existing:
            existing=entry(uuid.uuid4().hex[:10],(name,app,0,'',''))
            if ep:existing['episode']=ep
            ts.append(existing)
        for key,col,opts in [('sound','声音模式',{'原声加解说':'hybrid','纯解说':'neural','无旁白':'original'}),('speaker','音色',{'轮换':'auto','柔和女声':'af_heart+af_bella','沉稳男声':'am_michael+am_fenrir','清晰女声':'af_sarah','明亮女声':'af_heart','叙事男声':'am_michael'})]:
            val=get(r,col)
            if val:
                if val not in opts:raise ValueError(f'第{i}行{col}可选 '+ '、'.join(opts))
                existing[key]=opts[val]
        if rate:
            rate=float(rate.replace('%',''))
            if not 0<=rate<=100:raise ValueError('比例按百分数填写，例如 57.6')
            existing['rate']=rate
        for k,cn in [('hook','标题'),('script','解说'),('code','口令'),('url','链接'),('rights','授权范围'),('source','目录'),('route','方式')]:
            if get(r,cn):existing[k]=r[cn].replace('|','\n') if k=='script' else r[cn]
        if get(r,'链接') and not get(r,'口令','方式'):existing['route']='主页链接'
        if get(r,'渠道'):
            existing['channels']=[c for c in CHANNELS if c.split()[0].lower() in r['渠道'].lower()]
            if not existing['channels']:raise ValueError(f'第{i}行渠道不正确')
        if any(get(r,c.split()[0]+'口令',c.split()[0]+'链接') for c in CHANNELS):
            groups=existing.setdefault('tracking',{})
            for c in CHANNELS:
                prefix=c.split()[0]
                for key,col in [('code','口令'),('url','链接'),('link','直达'),('hook','标题'),('script','解说'),('original_script','原声稿')]:
                    val=get(r,prefix+col)
                    if val:groups.setdefault(c,{})[key]=val.replace('|','\n') if key in ('script','original_script') else val
            if not get(r,'渠道'):existing['channels']=list(groups)
        elif existing.get('tracking') and len(existing['channels'])==1:
            info=existing['tracking'].setdefault(existing['channels'][0],{})
            if get(r,'口令'):info['code']=existing['code']
            if get(r,'链接'):info['url']=existing['url']
        if existing['route'] not in ('口令','主页链接'):raise ValueError('方式为口令或主页链接')
        changed.add(existing['id'])
    return len(changed)
def reconcile(ts,book,rows):
    added=changed=0;seen=set()
    for i,r in enumerate(rows,2):
        day=dt.date.fromisoformat(get(r,'日期','收益日期').split(' ')[0].replace('/','-')).isoformat()
        name=get(r,'剧名','剧名/书名','短剧名称')
        app=get(r,'剧场')
        matches=[t for t in ts if norm(t['title'])==norm(name) and (not app or norm(t['app'])==norm(app))]
        if len({norm(t['app']) for t in matches})!=1:raise ValueError(f'第{i}行剧名未匹配或重名，请先导入任务并填写剧场')
        # Affiliate statements remain per show and day. Use the first registered task as ledger owner.
        tid=matches[0]['id'];key=day+'_'+tid
        if key in seen:raise ValueError(f'第{i}行重复，请先汇总为每剧场每剧每日一行。')
        seen.add(key)
        val=dict(book.get(key,dict(id=tid,day=day,views=0,clicks=0,orders=0,est=0,actual=None,cost=0)))
        found=False
        for k,keys in [('views',['播放','播放量']),('clicks',['点击','点击量']),('orders',['订单','订单数']),('est',['预估','预估收入','预估佣金']),('actual',['结算','结算收入','结算佣金','已结算']),('cost',['成本','总成本'])]:
            x=get(r,*keys)
            if not x:continue
            found=True
            if k in ('views','clicks','orders'):
                v=int(x.replace(',',''))
                if v<0:raise ValueError('次数不能小于零')
            else:v=amount(x)
            if k=='cost' and v<0:raise ValueError('成本不能小于零')
            val[k]=v
        if not found:raise ValueError('未识别数值列。收益信息、充值金额不能当作已结算佣金。')
        if key not in book:added+=1
        elif val!=book[key]:changed+=1
        book[key]=val
    return f'新增 {added} 条，更新 {changed} 条，未变化 {len(rows)-added-changed} 条'
def totals(rows):
    a={k:sum(r[k] for r in rows) for k in ['views','clicks','orders','est','cost']}
    a['actual']=sum(r['actual'] or 0 for r in rows)
    a['open']=sum(r['actual']==None for r in rows)
    a['net']=a['actual']-a['cost']
    return a
