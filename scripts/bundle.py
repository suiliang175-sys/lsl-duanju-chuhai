import shutil, csv
from pathlib import Path
from catalog import *
from render import fingerprint
def bundle(t):
    paths=videos(t,[])
    root=BASE/'_待审片'/folder(t['title'])/fingerprint(t,paths)
    root.mkdir(exist_ok=True,parents=True)
    for v in variants(t):
        src=EXPORT/t['id']/fingerprint(v,paths)
        name=v['channels'][0]
        if not (src/'video.mp4').is_file():raise ValueError('请先完成全部渠道的制作')
        dest=root/name
        dest.mkdir(exist_ok=True)
        for fn in ('video.mp4','captions.srt','cover.jpg',name+'.txt'):
            target=dest/(name+Path(fn).suffix)
            if not target.exists():shutil.copyfile(src/fn,target)
    memo=root/'审片说明.txt'
    if not memo.exists():
        voice_note='无合成旁白，含原片声音和字幕短评。' if t.get('sound')=='original' else '使用合成英文语音，按平台规则标明合成内容。'
        memo.write_text('未发布。请逐一核对渠道、口令、剧情、地区及剧场白名单。仅上传对应文件夹中的视频，字幕已内嵌。文案在同名 txt 中。不要共享本地工作记录。按平台规则标明商业推广。'+voice_note+'\n','utf8')
    return root
def templates():
    target=BASE/'_模板';target.mkdir(exist_ok=True,parents=True)
    for name,cols in [('分集任务','剧名 剧场 集号 声音模式 音色 比例 渠道 方式 口令 链接 授权范围 目录 标题 解说 YouTube口令 YouTube链接 YouTube直达 YouTube标题 YouTube解说 YouTube原声稿 Facebook口令 Facebook链接 Facebook直达 Facebook标题 Facebook解说 Facebook原声稿 Instagram口令 Instagram链接 Instagram直达 Instagram标题 Instagram解说 Instagram原声稿'),('收益','日期 剧名 剧场 播放 点击 订单 预估 结算 成本')]:
        p=target/(name+'导入.csv')
        if not p.exists():
            with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerow(cols.split())

if __name__=='__main__':templates()
