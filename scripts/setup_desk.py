"""Bootstrap the local Windows workspace. No access to production task data."""
import argparse, hashlib, json, os, shutil, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "voicekit"
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
ASSETS = [
    ("kokoro-v1.0.int8.onnx", "kokoro-int8.onnx", 92361271, "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"),
    ("voices-v1.0.bin", "voices-v1.bin", 28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
]

def valid(path, size, expected):
    if not path.is_file() or path.stat().st_size != size:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest() == expected

def models(source=None, check=False):
    for remote, local, size, expected in ASSETS:
        dest = KIT / local
        if valid(dest, size, expected):
            print("OK", local)
            continue
        if check:
            raise SystemExit(f"Missing or invalid {local}. Run setup.cmd again.")
        part = dest.with_suffix(dest.suffix+".part")
        if source:
            src = source / local
            shutil.copyfile(src if src.exists() else source / remote, part)
        else:
            print("Downloading", remote, flush=True)
            with urllib.request.urlopen(RELEASE+remote, timeout=120) as response, part.open("wb") as out:
                shutil.copyfileobj(response, out)
        if not valid(part, size, expected):
            raise SystemExit(f"Hash or size mismatch for {local}. Use setup.cmd --models DIR with verified release files.")
        part.replace(dest)

def install(env, lock):
    path = ROOT / env
    exe = path / "Scripts/python.exe"
    uv = shutil.which("uv")
    if not exe.exists():
        if uv:
            subprocess.run([uv, "venv", "--python", sys.executable, path], check=True)
        else:
            subprocess.run([sys.executable, "-m", "venv", path], check=True)
    cmd = [uv, "pip", "install", "--python", exe] if uv else [exe, "-m", "pip", "install"]
    subprocess.run([*cmd, "-r", ROOT / lock], check=True)
    return exe

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", type=Path, help="Use local Kokoro v1 INT8 and voice pack")
    args = parser.parse_args()
    if sys.platform != "win32" or sys.version_info[:2] != (3, 10) or sys.maxsize <= 2**32:
        raise SystemExit("Windows and Python 3.10 x64 required.")
    os.environ["PYTHONUTF8"] = "1"
    main_py = install(".venv", "requirements.txt")
    voice_py = install(".voice", "voice-requirements.txt")
    models(args.models)
    paths = json.loads(subprocess.check_output([voice_py, KIT/"synth.py", KIT/"samples.json"]))
    if len(paths) != 5:
        raise RuntimeError("Expected five voice previews")
    for i, path in enumerate(paths):
        shutil.copyfile(path, KIT / f"voice{i}.wav")
    subprocess.run([main_py, ROOT/"doctor.py"], check=True)
    subprocess.run([main_py, ROOT/"bundle.py"], check=True)
    print("Ready. Run start.cmd")

if __name__ == "__main__":
    main()
