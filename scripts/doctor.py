"""Check the exact media pipeline used by DramaDesk, without opening any tasks."""
from pathlib import Path
import shutil, subprocess, tempfile
from render import FF, PROBE, ff, probe, gpu, encode
from catalog import ROOT, BASE, ADDR
from setup_desk import models

def main():
    models(check=True)
    if not shutil.which(PROBE):
        raise SystemExit("ffprobe not found. Install Gyan.FFmpeg via winget and open a fresh terminal.")
    print('Data', BASE, 'URL', ADDR)
    print('FFmpeg', FF, ff(['-version']).decode().splitlines()[0])
    print('ffprobe', PROBE)
    assert b' ass ' in ff(['-filters']), 'libass filter missing'
    subprocess.run([ROOT/'.voice/Scripts/python.exe','-c',
                    'from synth import engine; import soundfile, scipy; print("Kokoro",engine().sess.get_providers())'],
                   cwd=ROOT/'voicekit',check=True)
    with tempfile.TemporaryDirectory() as tmp:
        use_gpu=gpu()
        ff(['-f','lavfi','-i','color=size=720x1280:rate=30','-frames:v','15',*encode(use_gpu),'test.mp4'],tmp)
        assert probe(Path(tmp)/'test.mp4')['streams'][0]['codec_name']=='h264'
        print('Encoder', 'h264_nvenc' if use_gpu else 'libx264')
    print('OK')

if __name__=='__main__':main()
