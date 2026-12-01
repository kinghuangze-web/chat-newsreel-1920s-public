# 1920s 群聊新闻片

把有授权的群聊、工作记录或社区动态做成一条有来源的 1920 年代风格新闻片。默认交付一份 1080p MP4，以及字幕、可编辑工程、分镜、出处映射和分项验收。

## 使用

1. 准备经授权的聊天导出和可读取的素材，明确采集时区与窗口。
2. 让 Agent 读取[制作 Skill](skills/codex-1920s-news/SKILL.md)，按本期事实安排选题、配音、画面和验收。
3. 按[开工与交付指南](docs/TUTORIAL.md)核对原话、关键画面和最终听感。

Codex 可安装整个 `skills/codex-1920s-news/` 目录并调用 `$codex-1920s-news`。Claude Code、WorkBuddy 和其他支持 Skill 的 Agent 读取同一份[制作规范](skills/codex-1920s-news/SKILL.md)。渲染使用 [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar)，字体、配音、配乐和素材由制作人提供。

配音接入见[腾讯云官方 Python SDK 两包与音频处理](skills/codex-1920s-news/references/audio.md)。已有真实照片时，用它支持对应镜头，再从实际 1080p 成片核对画面。只换图可以保留原音轨和字幕时钟，复核方式见[验收](skills/codex-1920s-news/references/acceptance.md)。

## 自检

```sh
python -m unittest discover -s tests -v
```

仓库包含通用脚本、虚构 JSON 和可运行的 Canvas 组件示例。[验证记录](docs/VALIDATION.md)列出本版通过的检查。[运行契约](skills/codex-1920s-news/references/runtime.md)说明如何生成检查报告与 SRT，[发布范围](docs/PUBLIC_RELEASE.md)说明脱敏边界。[MIT 许可证](LICENSE)及 [Lemo 许可](skills/codex-1920s-news/licenses/LEMO-MIT.txt)保留原署名。
