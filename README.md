# 1920s 群聊新闻片

**把一天的群聊做成一条有配音、有字幕的复古黑白新闻视频。**

把聊天记录、群里的照片和视频交给 AI，它会挑出当天值得讲的几件事，写成新闻稿，再配上对应的原图和视频。没空翻几百条消息的群友，看完就知道今天群里聊了什么。

比如，群友晒了自己做的纸模小车，还拍了试跑视频。新闻里讲到这辆车时，就会播放他拍的那一段。

![黑白新闻片画面示例，依次为片头、工具试用和纸模小车](docs/preview.jpg)

## 怎么做一期

这是给 Codex、Claude Code、WorkBuddy 等 AI 助手使用的 Skill。下载仓库后，让助手打开项目文件夹，读取[制作说明](skills/codex-1920s-news/SKILL.md)。也可以把 [codex-1920s-news](skills/codex-1920s-news) 整个文件夹放进助手的 Skills 目录。

准备好有权使用的聊天记录和原始图片、视频，告诉助手要做哪一天。下面这段话可以直接发给助手。

> 帮我把昨天的群聊做成一期 1920 年代黑白新闻。重点讲群友展示的新作品和有意思的讨论。讲到谁的作品，就放谁发的原图或视频。用我提供的《渔舟唱晚》做背景音乐，别盖住旁白。

**你会拿到**一条 1080p 的 MP4 视频、一份字幕文件和可继续修改的工程。

正式制作还需要准备旁白录音或配音服务、背景音乐和字体。制作环境需要 Python 3.11 或更新版本、NumPy、FFmpeg 和 [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar)。具体步骤见[制作环境与命令](skills/codex-1920s-news/references/runtime.md)。

## 只想先看看效果

不用提供聊天记录。安装 Python 3.11 或更新版本后，在仓库根目录运行下面的命令，或让 AI 助手代为运行。

```sh
python skills/codex-1920s-news/scripts/build_projection.py --demo validation/reel
```

用浏览器打开 `validation/reel/index.html`，就能看到一段约 13 秒的无声动画。示例内容为虚构，正式成片可加入配音和音乐。

[画面与字幕](skills/codex-1920s-news/references/production.md) · [配音与混音](skills/codex-1920s-news/references/audio.md) · [成片检查](skills/codex-1920s-news/references/acceptance.md) · [MIT](LICENSE) · [Lemo-Opuscar 许可](skills/codex-1920s-news/licenses/LEMO-MIT.txt)
