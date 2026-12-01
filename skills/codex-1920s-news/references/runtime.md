# 运行与数据契约

每期在独立本地工程制作。提供授权的输入、选定音色、字体、角色、配乐、Python 3.10+、FFmpeg/FFprobe，以及 [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) Node/Chromium 渲染环境。可选腾讯合成依赖见[配音](audio.md)。

## 真实时间线

- `episode.json` 保存 `lines`（`id, scene, text, say, source_ids`）、每句的 `subtitle_parts` 和跨屏不能切开的 `protected_terms`。
- `editorial.json` 保存故事、事件、来源和桥接关系，见[编辑](editorial.md)。
- `timing.json` 保存解码旁白的 `voice_duration`、画面时钟上的 `voice_start`，以及相对旁白母带的逐屏 `cues`（`id, line, text, t0, t1`）。有可信语音时间戳时从实际波形和字词对齐得到；若 ASR 吃掉首语，用无前文短窗口回核音频，修正 cue 后继续。
- 跨请求切镜可在 `joins` 提供 `next_cue, before_end, after_start`，均来自实际母带，脚本取两端之间的中点同步两屏。没有实测的接缝留空；不能把暂停修到发声中。真实工程写 `basis: measured_voice`。示例写 `fictional_fixture`，使用模拟时刻检验契约。
- 最终 `timeline.json` 为统一节目时钟。旁白、镜头、字幕、角色、配乐和结束点共享这套时间。Canvas 和 SRT 都使用同一份 `cues`；素材换图但时钟未改时，重新绑定成片 hash。
- 检查导出音轨时，以最终文件为输入。只换画面时可分别对新旧视频运行以下命令，配合核对音轨起点、时长、字幕和时钟是否一致：

```sh
ffmpeg -v error -xerror -i <delivery.mp4> -map 0:a:0 -c:a pcm_s32le -f hash -hash sha256 -
ffprobe -v error -select_streams a:0 -show_entries stream=start_time,duration,sample_rate,channel_layout -of json <delivery.mp4>
```

在 Skill 目录执行这组命令可验证虚构样本：

```sh
python scripts/schedule.py --episode assets/episode.example.json --timing assets/timing.example.json --editorial assets/editorial.example.json --out validation/timeline.json
python scripts/preflight.py --episode assets/episode.example.json --timeline validation/timeline.json --editorial assets/editorial.example.json --report validation/preflight.json
python scripts/write_subtitles.py --episode assets/episode.example.json --timeline validation/timeline.json --editorial assets/editorial.example.json --out validation/subtitles.srt
```

## 渲染和技术校验

工程给 Lemo 提供 `index.html`、`window.READY`、`window.DUR`、确定性的 `window.render(t)`。按事件设计画面。原始截图和片段由调用者提供，`assets/guards.mjs` 提供光圈和文字边界辅助。预览阶段核对构图和所有子拍。

```sh
node <lemo-root>/core/render/video.mjs <project> --workers 3 --fps 24 --size 1920x1080 --out <project>/out/picture.mp4
```

输出单份 H.264/yuv420p、AAC 双声道 MP4。来源色彩按实际素材和渲染器确认，应用正确的范围转换、移除 ICC 侧数据及设置帧级标记。若输入确认为 full-range，转换示例为：

```text
sidedata=mode=delete:type=ICC_PROFILE,scale=1920:1080:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709
```

limited-range 输入用相符的输入范围；转换像素与标记颜色分开处理。MP4 加 `-movflags +faststart`。按本期选择目标响度，日常混音可从 −20 LUFS 起调，真峰值上限 −1 dBTP。技术检查只读：

```sh
python scripts/inspect_video.py <delivery.mp4> --timeline <project>/timeline.json --frames <scratch>/frames --out <scratch>/technical.json
```

检查默认 1920×1080、24 fps 和 −20 LUFS。不同明确交付规格用 `--width`、`--height`、`--fps`、`--target-lufs` 指定。带 `--frames` 时提取实际成片的每秒样本、场景边界、登记的 `hits`、角色峰值序列和末帧。内容、字幕语义、画面与声音状态由人工或对应证据另做验收。
