# 实现说明

## 实际使用的组件

| 模块 | 用途 | 必需性 |
| --- | --- | --- |
| Codex 与本仓库 SKILL.md | 读取需求、分析剧情、写解说、组织任务、判断审片结果 | 自动协作时使用，网页可独立运行 |
| 详细读取视频素材 / detailed-video-material-reading | 现有工作流使用它记录来源、镜头、对白、剪辑计划和质检 | 可选。未打包其他用户 Skill，缺少时按制作手册抽帧、听原声并记录 |
| 浏览器或 Computer Use | 核对任务页、教程和渠道后台，查看本地页面 | 需要操作网页时使用，工作台本身无账号接口 |
| Git / GitHub | 分发和版本管理 | 解压后运行不依赖 GitHub 插件 |
| 本地 Python、FFmpeg、ffprobe、Kokoro | 任务、成片与音频生产 | 安装细节见 [运行环境](runtime.md) |
| NVIDIA NVENC | H.264 硬件编码 | 可选，失败回退 libx264 |
| Video Recap Skills Plus | 使用时间界限校验逻辑，导出相似的时间轴文件 | 已包含本地子集，未调用其 MiMo API |

Editroom、剪映、IndexTTS、Faster-Whisper、PySceneDetect、视觉大模型、自动发布插件均未接入。这套代码不会自动识别人物关系或转录整集。只通过画面变化取样不等于理解剧情。广告归因条件与收入数据来自操作者核对的实际平台记录。

## 代码地图

- `setup.cmd → scripts/setup_desk.py → doctor.py` 安装两个环境、校验权重、生成试听并实测音视频依赖。
- `start.cmd → launch.py → desk.py` 启动本机 HTTP 服务。`index.html` 为无前端构建依赖的中文界面。`brief.py` 和 `deskctl.py` 提供精简命令行操作。
- `catalog.py` 选素材、拆渠道任务、检查缺项和生成引导。`ledger.py` 解析表格和任务文本，按日汇总真实收益，内部金额存整数分。`bundle.py` 生成模板及按渠道命名的审片副本。
- `inspect_source.py` 在私有目录生成带时间的联系表、素材信息和审听片段。`dialogue.py` 解析剪辑点、分配旁白、生成 ASS/SRT 及配音清单。`voicekit/synth.py` 只在句子未命中缓存时载入模型。`voicekit/mix.py` 处理音量、淡入淡出与双声道混音。
- `render.py` 用 FFmpeg 裁剪、拼接、烧录字幕、编码、生成封面并完整解码。`speak.ps1` 仅供旧式无声音模式字段的历史任务使用，需要 Windows PowerShell 和 Microsoft Zira Desktop。当前演示和新任务都采用 Kokoro 或无旁白路径。
- `recap_bridge.py` 校验输出时间范围。`clip_plan.json` 的切点以源片为基准，`narration.json` 与 `original_subtitles.json` 使用成片时间，`timeline.json` 记录对应关系。没有运行上游整套剪辑器或云端审稿。
- `test_episodes.py`、`test_flow.py`、`test_local.py` 提供回归测试。`bench.py` 仅对已有两项合格混剪任务执行本地测速。用隔离的临时渲染目录，不替换现有成片，测量写入 `_数据\bench.json`。

## 配音与渲染

按剧场、剧名和连续三集的组号生成稳定的音色排列。同一集不同渠道保持一致，没填集号按第一集处理。固定选择音色时不参与轮换。

| 界面 | Kokoro 声线 |
| --- | --- |
| 柔和女声 | af_heart 与 af_bella 等权混合 |
| 沉稳男声 | am_michael 与 am_fenrir 等权混合 |
| 清晰女声 | af_sarah |
| 明亮女声 | af_heart |
| 叙事男声 | am_michael |

前三种参与轮换。按文本、语速、音色与缓存版本键复用单句 WAV。语速范围 0.85 到 1.18。默认缓存位于 `scripts/voicekit/cache`，可通过 `DRAMA_SPEECH_CACHE` 指定独立缓存。合成采样率 24 kHz，ONNX Runtime 采用 CPU，算子内 5 线程，算子间 1 线程。

原声段保持视频同步。解说段可保留低电平的左右声道差异，降低中置原剧对白。它不能分离所有人声，单声道可能无环境音，串音时在配置中关闭环境音。输出 720×1280、30 fps、H.264、AAC 128 kbps，目标响度 −16 LUFS、真峰值目标 −1.5 dBTP。原片比例以适应画布为主，沿用历史任务时可保留已有构图设置。

自动取景最多扫描前 12 个文件各前 180 秒，以每秒两帧的小尺寸灰度图评估活动程度。显式时间点从匹配的第一个文件读取。任务内容与输入文件的路径、大小和修改时间参与版本计算。替换同大小同时间戳的媒体可能未被识别。服务按版本复用结果，改动渲染算法后需同步更新版本键以重建。

## 本地实测范围

开发机单任务串行运行，每组 6 条。下表只计算脚本和镜头已确定后的制作与技术校验。复用组强制重新渲染视频，正常完全重复的版本会被跳过。

| 输入 | 成片时长 | 平均耗时 |
| --- | --- | --- |
| 全新英文配音 | 24.9–28.0 秒 | 16.21 秒 |
| 同一批配音缓存命中 | 24.9–28.0 秒 | 5.03 秒 |
| 原声精剪 | 11.8–20.7 秒 | 3.20 秒 |

未测全天持续负载。耗时不含下载、人工判断、撰稿、审核、上传、归因等待。不同片长不能直接横向比较。原项目的私人实测素材和脚本未随仓库发布。

## 第三方来源

- [video-recap-skills-plus](https://github.com/ops120/video-recap-skills-plus) 的 [validate.py](https://github.com/ops120/video-recap-skills-plus/blob/main/skills/video-script/scripts/validate.py) 提供时间界限校验逻辑，已改为抛出本地异常。[MIT 声明](../credits/video-recap-skills-plus.LICENSE) 随代码保留。
- [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) 提供本地合成接口及模型发布文件。模型、音色、FFmpeg 二进制和第三方 Python 依赖由安装器或系统提供，不在仓库中重新分发。分别核对所用版本许可和素材授权。
