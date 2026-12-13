# 1920s 群聊新闻片

让 Agent 把一段群聊做成黑白有声新闻片。探照灯扫过旋转地球，光圈一开，第一条新闻就上场。原图、视频和纸面动画随旁白切换，片尾在告别声中收光。

![新闻片示例，依次为片头、工作台盖章和纸模小车](docs/preview.jpg)

## 先看效果

在仓库根目录运行，使用 Python 3.11 或更新版本。

```sh
python skills/codex-1920s-news/scripts/build_projection.py --demo validation/reel
```

用浏览器打开 `validation/reel/index.html`，即可循环播放约 13 秒的无声示例。要更换标题和镜头，把示例目录的三个源文件 `timeline.json`、`edition.json`、`scenes.js` 复制到新目录，修改后按[组装画面](skills/codex-1920s-news/references/runtime.md#组装画面)生成新页面。

## 让 Agent 做一期

把 [codex-1920s-news](skills/codex-1920s-news) 整个目录放进 Agent 的 Skills 目录。也可以让 Claude Code、WorkBuddy 或其他 Agent 直接读[制作规范](skills/codex-1920s-news/SKILL.md)。

> 用 $codex-1920s-news 把附件里的周末群聊做成一期黑白新闻片。先通读记录选题，按原消息编号找出对应照片和视频。保留作者的原意和作品细节。用我提供的《渔舟唱晚》做配乐，片头听得清旋律，旁白开始后轻一些。交付一份 1080p MP4、字幕和可编辑工程。

正式制作请提供有权使用的记录、原素材、旁白或配音服务、音乐和字体。角色可选。混音使用 NumPy 和 FFmpeg，视频渲染使用 [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar)。配乐录音、人物形象和语音服务需自行准备。

[工程与命令](skills/codex-1920s-news/references/runtime.md) · [画面](skills/codex-1920s-news/references/production.md) · [配音与混音](skills/codex-1920s-news/references/audio.md) · [成片检查](skills/codex-1920s-news/references/acceptance.md)

[MIT](LICENSE) · [Lemo-Opuscar 许可](skills/codex-1920s-news/licenses/LEMO-MIT.txt)
