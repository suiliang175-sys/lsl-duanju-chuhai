# 环境与排障

## 机器与软件

支持 Windows x64。开发机用 i7-13700K、GeForce RTX 3070 Ti、NVIDIA 591.74，验证过 Python 3.10.8 与 3.10.18。没有 NVIDIA 显卡时走 CPU。模型推理目前固定在 CPU，不依赖 CUDA Toolkit 或 PyTorch。

在仓库根目录执行。需要 ffprobe 时可用以下命令安装 FFmpeg 并重开终端。已有 ffprobe 可跳过安装。

```powershell
winget install --id Gyan.FFmpeg -e
py -3.10 -V
ffprobe -version
.\setup.cmd
.\scripts\.venv\Scripts\python.exe scripts\doctor.py
```

- `setup.cmd` 先找 py 的 Python 3.10，找不到时可由 uv 提供 3.10。依赖安装优先 uv，未安装 uv 时使用 venv 和 pip。首次安装需要联网获取缺失的依赖。安装器不更改系统驱动、端口策略或代理。
- `scripts\.venv` 是工作台环境，依赖在 [requirements.txt](../scripts/requirements.txt)。imageio-ffmpeg 0.6.0 自带 FFmpeg 7.1，系统 ffprobe 负责探测。Pillow 处理图像，openpyxl 和 defusedxml 处理表格。演示需要 Windows 的 Arial、Arial Bold 和 Consolas。
- `scripts\.voice` 只供合成和混音使用。[语音依赖锁定文件](../scripts/voice-requirements.txt) 包含 kokoro-onnx 0.4.9、onnxruntime 1.23.2、NumPy、SciPy、SoundFile 和英文音素转换依赖。若 DLL 加载失败，先核对 Python 位数、两个解释器路径和 Microsoft Visual C++ x64 运行库。
- [安装器](../scripts/setup_desk.py) 从 [Kokoro ONNX 官方发布包](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) 取两个文件，按大小和固定 SHA-256 校验，通过后再替换目标。归档原名和项目本地文件名均可用于 `--models`。

| 发布文件 | scripts/voicekit 内文件 | 字节 |
| --- | --- | ---: |
| kokoro-v1.0.int8.onnx | kokoro-int8.onnx | 92361271 |
| voices-v1.0.bin | voices-v1.bin | 28214398 |

本机有这两个文件时可执行 `.\setup.cmd --models "D:\models\kokoro"` 跳过模型下载。Python 依赖仍需本地缓存或可用的包源。安装器会合成五个音色样本，运行显卡实测，并创建表格模板。

## 数据目录与启动

默认使用 `%LOCALAPPDATA%\DramaDesk\data`。下列设置只影响当前 PowerShell 和它启动的子进程。改路径或端口后从同一个窗口运行脚本。换电脑时复制已核实的源文件及所需私有数据，保留原始备份，重新执行安装程序，不复制虚拟环境。旧路径改变会触发重建。

```powershell
$env:DRAMA_HOME = 'E:\00海外剧'
$env:DRAMA_PORT = '17826'
$env:PYTHONUTF8 = '1'
.\start.cmd
.\scripts\.venv\Scripts\python.exe scripts\brief.py
```

数据目录与仓库分开。使用独立的新目录和其他端口做测试。不要让两份服务同时写同一本账。已有服务时先核对其目录。`start.cmd` 后台启动，会复用同端口的映潮服务。关网页不等于停止服务。需要控制生命周期时用前台命令 `.\scripts\.venv\Scripts\python.exe scripts\desk.py --open`，等队列清空后按 Ctrl+C。日志在 `scripts\service.log` 和数据目录的 `_数据\error.log`。

## GPU 调用链

1. [render.py](../scripts/render.py) 通过 `imageio_ffmpeg.get_ffmpeg_exe()` 找到实际编码器。默认打包的 FFmpeg 与系统 PATH 中的 ffmpeg 可能版本不同。原机器上较新的系统 FFmpeg 与现有驱动组合未通过 NVENC 测试，所以选择经过验证的 7.1。
2. `gpu()` 把一帧 720×1280 测试画面交给 `h264_nvenc`，结果在服务进程内缓存。仅列出编码器不能证明硬件能正常工作。
3. 实际参数为 `-c:v h264_nvenc -preset p4 -cq 21 -b:v 0`。探测或实际硬编失败时改为 `-c:v libx264 -preset veryfast -crf 20`。当前服务一次处理一个任务，各渠道顺序导出。字幕、解码、画面筛选和混音未启用 GPU 加速。
4. 检查每条 `report.json` 的 `engine`，以 NVENC 或 CPU 为准。右上角显示的是探测结果。可运行以下命令验证两条路径。

```powershell
nvidia-smi
$py = '.\scripts\.venv\Scripts\python.exe'
& $py scripts\doctor.py
$env:DRAMA_CPU = '1'
& $py scripts\doctor.py
Remove-Item Env:DRAMA_CPU
```

`DRAMA_CPU=1` 只影响新进程。调整驱动或编码设置后重启服务。已有相同指纹成片会直接复用，用 doctor 检验当前硬件。Kokoro 的 `CPUExecutionProvider` 与视频编码器选择相互独立。

## 回归测试

```powershell
$py = '.\scripts\.venv\Scripts\python.exe'
& $py scripts\demo.py
& $py scripts\test_episodes.py
& $py scripts\test_flow.py
& $py scripts\test_local.py
```

演示程序生成虚构短片 The Last Call。其余测试用临时目录，分别覆盖分集与时间轴、三渠道队列与表格、临时本地服务与双版本审片。`test_flow.py` 需要先生成演示视频。测试可写入本地语音缓存，不登录平台或提交发布。
