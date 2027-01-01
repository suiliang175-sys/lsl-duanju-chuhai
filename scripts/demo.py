from render import *
from PIL import ImageDraw,ImageFont
def make():
    DEMO.mkdir(exist_ok=True,parents=True)
    p=DEMO/'call.mp4'
    if not p.exists():
        proc=sp.Popen([FF,'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','360x640','-r','12','-i','-','-pix_fmt','yuv420p',*encode(False),str(p)],stdin=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
        fonts=[ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',s) for font,s in [('arialbd',12),('arialbd',26),('consola',13),('arialbd',88)]]
        bg=Image.new('RGB',(360,640),'#101522')
        paint=ImageDraw.Draw(bg)
        for j in range(300,0,-2):
            k=1-j/300
            paint.ellipse((180-j,302-j,180+j,302+j),(int(16+15*k),int(21+47*k),int(34+60*k)))
        for i in range(12*65):
            t=i/12;im=bg.copy();a=ImageDraw.Draw(im)
            def label(y,s,f=0,col='#c7faf0'):
                a.text((180,y),s,font=fonts[f],fill=col,anchor='mm')
            green='#72ffce';white='#f2f5f9'
            label(575,'01    /    THE LAST CALL',2)
            label(597,'N I G H T   A R C H I V E',0,green)
            if t<33:
                for j in range(4):
                    r=90+(t*21+j*23)%92
                    a.ellipse((180-r,310-r,180+r,310+r),outline='#396375')
                a.rounded_rectangle((41,213,319,398),18,'#0b1220',outline='#5c899b')
                label(239,'00:00    /    INCOMING CALL',2)
                label(282,'MY NUMBER',1,white)
                for j in range(45):
                    h=3+abs(24*math.sin(j*.23+t*3)*math.sin(j*6.1-t*7))
                    a.line((70+j*5,331-h,70+j*5,331+h),green,2)
                label(374,'0:'+str(int(t)).zfill(2)+'    /    ENCRYPTED',2)
            elif t<53:
                a.rectangle((56,170,304,465),fill='#091120',outline='#96b1c5',width=2)
                label(199,'LIFT    /    GROUND FLOOR',2)
                k=int(max(0,1+math.sin(t))*30)
                a.rectangle((67,225,179-k,450),'#557887')
                a.rectangle((181+k,225,293,450),'#436177')
                label(322,'0',3,white)
            else:
                label(220,'01 NEW ATTACHMENT',2,green)
                a.rounded_rectangle((64,245,296,375),16,'#0b1220',outline=green)
                label(290,'PHOTO_001',1,white)
                label(328,'TIMESTAMP    /    TOMORROW',2)
                a.line((90,350,90+(t-53)*15,350),green,3)
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('演示素材生成失败')
    t=entry('demo',SAMPLE);t['channels']=CHANNELS
    print(produce(t,[p]))
if __name__=='__main__':make()
