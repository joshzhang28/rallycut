<p align="center"><img src="plugins/rallycut/assets/icon.png" width="92" alt="Rallycut tennis ball"></p>
<h1 align="center">Rallycut</h1>
<p align="center">Point-by-point tennis highlights for Codex · 网球逐分集锦剪辑</p>

[中文使用说明](#中文使用说明) · [Editing rules](plugins/rallycut/skills/tennis-highlights/SKILL.md)

Rallycut helps you turn a singles or doubles recording into a chaptered MP4. Start each point as the server finishes bouncing the ball and prepares to toss. Keep second serves and the reactions after each rally. Skip ball retrieval and waiting.

## Install

Use a desktop Codex session that can open local files, inspect images and run commands. On Mac, check for Python 3.9+, FFmpeg and ffprobe. Export needs an HEVC encoder such as VideoToolbox or libx265. The plugin does not bundle these tools.

Paste this into Codex, or run the commands below in Terminal with the Codex CLI.

> Install the Rallycut plugin from https://github.com/joshzhang28/rallycut using its Codex marketplace. Verify it is enabled and check whether my video tools are available.

```sh
codex plugin marketplace add https://github.com/joshzhang28/rallycut.git
codex plugin add rallycut@rallycut-community
codex plugin list -m rallycut-community --json
```

Start a new chat and select Rallycut. Restart the desktop app if needed. Provide a video path and try a short preview first.

> Edit my tennis recording with Rallycut. Use the video from 13:10 to the end. Singles, one Pro Set to 8 games with a 10-point tiebreak at 7–7. Show me the players so I can label them. Export the first game for review.

## Privacy and accuracy

The helper script uses local video tools. The current chat processes sampled images and match details using your account. Only use footage you have permission to share. No separate Rallycut account or API key is needed. Keep match folders outside this repository.

A long recording may take several batches. Ask the assistant to resume from the saved plan. Check close calls, distant players and obscured shots before sharing. The plugin does not determine official scores.

## 中文使用说明

在能看图、访问本机文件并运行命令的 Codex 桌面会话中，复制这句话即可开始安装。

> 请从 https://github.com/joshzhang28/rallycut 安装 Rallycut 插件，确认已启用，并检查本机 Python 3.9 以上版本、FFmpeg、ffprobe 和 HEVC 编码器是否可用。

安装后新开对话，选择 Rallycut。把录像路径和比赛信息换成自己的。

> 用 Rallycut 剪辑「录像路径」。从 13:10 到片尾，单打，一盘 Pro Set，先到 8 局，7 平抢 10。先给我看画面标球员，再剪第一局样片。

确认节奏后，可以直接说「按这个节奏剪完整场，按局加章节」。默认使用本机当天日期命名，支持指定实际比赛日。中断时可凭场次目录中的 plan.json 接着剪。

本机处理视频，抽帧和比赛信息会交给当前会话模型分析，使用个人账号额度。请只使用有权分享的画面。远端球员、遮挡和画外落点可能影响判断，分享前请复核。建议将比赛资料存放在仓库之外。

## Uninstall · 卸载

```sh
codex plugin remove rallycut@rallycut-community
codex plugin marketplace remove rallycut-community
```
