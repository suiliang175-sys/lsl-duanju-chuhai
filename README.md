# 映潮 · 海外短剧工作台

Windows 本地英文短剧二创工具，也是一个可直接安装的 Codex Skill。用时间码选择原剧对白、穿插英文影评、生成原声精剪和分渠道审片包。适配 YouTube Shorts、Facebook Reels、Instagram Reels。

## 快速启动

在 Windows 64 位环境准备 Git、Python 3.10 x64（含 py 启动器，或使用 uv）和可执行的 ffprobe。以下命令将整个仓库安装到个人 Skill 目录。已有同名目录时在原目录更新，不要覆盖本地数据。

```powershell
$skillHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skill = Join-Path $skillHome 'skills\lsl-duanju-chuhai'
git clone https://github.com/suiliang175-sys/lsl-duanju-chuhai.git $skill
Set-Location -LiteralPath $skill
.\setup.cmd
.\scripts\.venv\Scripts\python.exe scripts\demo.py
.\start.cmd
```

打开 [本地工作台](http://127.0.0.1:17826/)，选择「查看本机样片」。初始生产队列为空。使用 Codex 时重新打开会话即可调用 `$lsl-duanju-chuhai`。单独运行工作台无需安装 Codex。已有本地副本时也可以直接从仓库根目录执行安装和启动命令。

> 示例请求：用 $lsl-duanju-chuhai 看一下第 2 集，挑一段能体现人物反差的对白，给我原声加解说和无旁白两种英文剪法，先留在本地审片。

## 使用文档

| 入口 | 解决的问题 |
| --- | --- |
| [Skill 指令](SKILL.md) | 触发方式、决策和交付边界 |
| [配置与显卡](references/runtime.md) | 安装、离线模型、NVENC、CPU 回退、迁移与测试 |
| [完整制作流程](references/workflow.md) | 领取任务、素材检查、分集表、选段、配音、审片、发布记录和结算 |
| [代码与工具](references/architecture.md) | 依赖、Skill、插件、缓存、性能和适配范围 |

素材、账本、推广链接和生成文件保存在本地数据目录。默认位置为 `%LOCALAPPDATA%\DramaDesk\data`，可用 `DRAMA_HOME` 修改。不要将包含口令的工作目录同步到公开仓库。

安装时下载 Python 依赖和 Kokoro 权重。日常混音、剪辑、编码及账本均在本地完成。剧情判断和写稿由操作者或所选助手完成，可能使用模型额度。工作台没有自动登录、发布、刷量或提现功能。使用者须核对素材与原声的使用范围、渠道及推广条件。

第三方代码与模型来源见 [来源说明](references/architecture.md#第三方来源)。项目不附带真实短剧素材、真实账号、模型权重或收益记录。
