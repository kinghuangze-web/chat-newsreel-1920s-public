---
name: codex-1920s-news
description: 用群聊、工作记录或社区动态制作和审阅 1920s 黑白有声新闻片。支持原图与实录、胶片放映、配乐混音、字幕和成片检查。
metadata:
  short-description: 把真实记录和素材编排成黑白有声新闻片
  version: "3.0.0"
---

# 1920s 黑白有声新闻片

默认交付一份 1920×1080、24 fps 的 MP4。全片使用居中的圆角片门，银色片名、探照灯和地球开场。光圈打开即见第一条新闻，主持人可在角落短暂挥手。完整告别后收光。

1. **选题与出处**　确认授权范围、时区和窗口，通读纯文本及回复链。先选有变化、实测或趣味的事件，再按原消息编号核实作者、对象、图片和视频。用一句话讲清每条的起因和结果，保留测试、预告、自述等限定。见[取材](references/collection.md)和[编辑](references/editorial.md)。
2. **定稿与配音**　按完整意群写字幕，保护人名、数字单位和产品名。整期使用同一声线，中英自然混读。按实际旁白测时，片头问候归首镜，告别归末镜。按[运行契约](references/runtime.md)生成时钟、预检和 SRT。
3. **画面**　从[放映模板](assets/projection)编排本期镜头。先写观众要看见的动作，再选实录、原图或纸面道具。按当期内容写 scenes.js 和 edition.json，用 [build_projection.py](scripts/build_projection.py) 组装。逐场预览，检查原图裁切、角色动作、字幕和转场。见[画面与字幕](references/production.md)。
4. **混音**　使用获授权的主题曲版本。开头先让观众听见旋律，旁白进入后保持可辨，按乐句缓慢调节。用 [soundtrack.py](scripts/soundtrack.py) 从全长干声和原曲生成混音及分轨。见[声音](references/audio.md)。
5. **交付**　按[运行契约](references/runtime.md)渲染并合入混音。对最终文件完整解码，核实片门、音轨、转场和字幕。按[验收](references/acceptance.md)记录技术、内容、画面与听审结果。随片保留 SRT、可编辑工程、分镜及逐句出处和媒体映射。

原记录和私有工程留在本地。外部服务只接收经授权的必要输入。发送、发布与定时任务按用户授权执行。
