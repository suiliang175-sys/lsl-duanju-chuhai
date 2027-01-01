"""Offline Kokoro speech engine. No text or audio leaves this machine."""
import os,sys,json,time,hashlib
from pathlib import Path
import numpy as np
import soundfile as sf
import onnxruntime as ort
from kokoro_onnx import Kokoro
from scipy.signal import butter,sosfilt
here=Path(__file__).resolve().parent
cache=Path(os.environ.get('DRAMA_SPEECH_CACHE',here/'cache'))
cache.mkdir(exist_ok=True,parents=True)
sr=24000
def engine():
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=5
    opt.inter_op_num_threads=1
    sess=ort.InferenceSession(str(here/'kokoro-int8.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
    return Kokoro.from_session(sess,str(here/'voices-v1.bin'))
def generate(k,text,voice,speed):
    phones=k.tokenizer.phonemize(text,'en-us')
    tokens=k.tokenizer.tokenize(phones)
    if not 1<=len(tokens)<=508:raise ValueError('请将长句拆成更短的语句')
    parts=voice.split('+')
    style=np.mean([k.get_voice_style(v)[len(tokens)] for v in parts],axis=0)
    y=k.sess.run(None,{'tokens':np.array([[0,*tokens,0]],np.int64),'style':style.astype(np.float32),'speed':np.array([speed],np.float32)})[0].flatten()
    y=sosfilt(butter(2,68,fs=sr,btype='highpass',output='sos'),y)
    voiced=np.flatnonzero(np.abs(y)>.008)
    if not len(voiced):raise ValueError('空语音')
    y=y[max(0,voiced[0]-1300):voiced[-1]+2100]
    ramp=np.linspace(0,1,min(220,len(y)//3))
    y[:len(ramp)]*=ramp;y[-len(ramp):]*=ramp[::-1]
    return y*.89/max(np.max(np.abs(y)),.02)
def batch(records):
    k=None
    paths=[]
    for row in records:
        key=hashlib.sha256(json.dumps([row,'int8-v3'],sort_keys=True).encode()).hexdigest()[:32]
        p=cache/(key+'.wav')
        if not p.exists():
            if k is None:k=engine()
            y=generate(k,**row)
            tmp=p.with_suffix('.'+str(os.getpid())+'.wav')
            sf.write(tmp,y,sr,subtype='PCM_16')
            tmp.replace(p)
        paths.append(str(p))
    return paths
if __name__=='__main__':
    print(json.dumps(batch(json.loads(Path(sys.argv[1]).read_text('utf-8-sig')))))
