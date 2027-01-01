from pathlib import Path
import subprocess,sys,time,urllib.request,webbrowser,ctypes,json
root=Path(__file__).resolve().parent
from catalog import ADDR,BASE
url=ADDR+'/'
def running():
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url+'state',timeout=3) as r:
            active=Path(json.load(r)['path']).resolve()
            if active!=BASE:
                if '--silent' not in sys.argv:
                    ctypes.windll.user32.MessageBoxW(0,'该端口正用于另一数据目录，请设置 DRAMA_PORT 后重试。','映潮',16)
                sys.exit(2)
            return True
    except Exception:return False
if not running():
    with (root/'service.log').open('ab') as log:
        process=subprocess.Popen([str(root/'.venv/Scripts/pythonw.exe'),str(root/'desk.py')],cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
    for j in range(40):
        time.sleep(.25)
        if running() or process.poll()!=None:break
if running():
    if '--silent' not in sys.argv:webbrowser.open(url)
else:
    if '--silent' not in sys.argv:ctypes.windll.user32.MessageBoxW(0,'启动失败，请检查端口设置 和 service.log。','映潮',16)
    sys.exit(1)
