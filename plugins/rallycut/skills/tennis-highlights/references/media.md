# 本机操作

使用技能目录下的 `scripts/rallycut.py`。命令中的 P 代表该文件绝对路径，运行位置选在用户场次目录。需要 Python 3.9+、FFmpeg、ffprobe 和 HEVC 编码器。先查 PATH、Codex 自带运行时、本机视频环境或 Homebrew。若缺工具，优先使用现成的等效本地工具。确需安装时说明所缺组件和所需权限。不要求用户配置 API key、数据库或 Python 包。

先运行 `python3 "$P" probe "/path/to/movie.mov"`。仅为用户标注时，可用 FFmpeg 按指定时间单帧截取，不需要虚构姓名或提前设 confirmed。比如 `ffmpeg -ss 45 -i "input.mov" -frames:v 1 -q:v 2 ref.jpg`，时间必须在用户允许的范围内。

英语场次加上 `"language":"en"`，中文场次用 `"language":"zh"`。每个文件单独建立 plan.json，秒数来自原片。以下仅为字段示意，开始时 clips 为空。球员名按搭档相邻排序。仅 Pro Set 需要 target。

```json
{
  "src": "input.mov",
  "date": "2026-01-15",
  "players": ["A","B"],
  "format": "Regular Set",
  "sets": 1,
  "rules": "本场确认的规则",
  "ranges": [[30,120]],
  "confirmed": true,
  "clips": [
    {"a":35.4,"b":44.1,"g":1,"point":1,"server":"A","side":"Deuce","serve_contact_time":36.8,"point_end_time":42.6,"evidence":"二跳后收拍","review":false}
  ]
}
```

- a 为 start_time，b 为 end_time，g 为从 1 开始递增的整场局编号。on 缺省为 true。按时间排列，禁止重叠、越界或跨排除时段。多盘时可附 set 和 game 字段。
- `python3 "$P" sheet plan.json 30 60 2` 在 review 下生成每秒两帧的 4×4 图，按页码、从左到右、从上到下。末页黑格忽略。无 drawtext 时按起点加全局零基帧序号除以采样率计算。单次最多 300 帧。细查可用 `python3 "$P" sheet plan.json 34 38 8`。多批次按需加载，每次先记录结论再看下一批。核实精确帧用原片。
- `python3 "$P" check plan.json` 验证剪点，`python3 "$P" export plan.json` 导出到该计划旁的 produced 文件夹。同名追加 _v2 等版本。样片另建子目录并用绝对原片路径。需要软件编码且本机支持 libx265 时可设 RALLYCUT_SOFTWARE=1。导出失败先检查空间、编码器、原片访问和权限。
- 多文件按原片分别处理，用户要一条整片时用 FFmpeg 合并，统一兼容的轨道格式并按累积时长重建章节。输出后再次 probe。导出剪点表 CSV 或 Markdown，保留计划文件以便复用。
