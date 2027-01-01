"""Generate named, timestamped review sheets and mono audio for one local source."""
import argparse, json, math, uuid
from pathlib import Path
from PIL import Image, ImageDraw
from catalog import BASE, sources
from render import probe, ff

def inspect(p,start,length,step):
    if p not in {item.resolve() for item in sources()} or not p.is_relative_to(BASE):
        raise ValueError("只处理素材目录内可识别的源视频")
    info=probe(p)
    end=min(float(info['format']['duration']),start+length)
    if not (0<=start<end and .25<=step<=10 and 0<length<=300):
        raise ValueError('每次检查不超过 300 秒，间隔 0.25 至 10 秒')
    dst=BASE/'_数据'/'material_read'/(p.stem[:32]+'-'+uuid.uuid4().hex[:8])
    dst.mkdir(parents=True)
    args=['-ss',str(start),'-t',str(end-start),'-i',p]
    width,height=144,236
    raw=ff([*args,'-an','-vf',f'fps=1/{step}:round=up,scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2','-pix_fmt','rgb24','-f','rawvideo','-'])
    frame_bytes=width*height*3
    count=min(math.ceil((end-start)/step),len(raw)//frame_bytes)
    if not count: raise ValueError('未取得画面')
    for i in range(count):
        pos=i%24
        if pos==0:
            sheet=Image.new('RGB',(width*6,(height+20)*4),'#10151e')
            draw=ImageDraw.Draw(sheet)
        x,y=pos%6*width,pos//6*(height+20)
        sheet.paste(Image.frombytes('RGB',(width,height),raw[i*frame_bytes:(i+1)*frame_bytes]),(x,y))
        draw.text((x+6,y+height+3),f'{start+i*step:.2f} s',fill='white')
        if pos==23 or i==count-1:sheet.save(dst/f'{i//24:03}.jpg',quality=91)
    if any(s['codec_type']=='audio' for s in info['streams']):
        ff([*args,'-vn','-ac','1','-ar','24000',dst/'listen.wav'])
    info.update(source=str(p),start=start,end=end,interval=step,frames=count)
    (dst/'asset_inventory.json').write_text(json.dumps(info,ensure_ascii=False,indent=1),'utf8')
    return dst

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('file',type=Path)
    parser.add_argument('--start',type=float,default=0)
    parser.add_argument('--length',type=float,default=90)
    parser.add_argument('--step',type=float,default=1)
    args=parser.parse_args()
    print(inspect(args.file.resolve(),args.start,args.length,args.step))
