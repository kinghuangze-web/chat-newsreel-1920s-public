# 配音、语速和混音

整期固定一个兼容中英混读、自然清楚的模型音色。选超自然大模型 2.0 或达到同等自然度的音色，由项目决定具体 `VoiceType`。产品名、常用英文科技词与缩写保持原写法，复合词可加空格协助发音。常用译名用于口播，画面保留原署名，生僻 ID 可在画面署名、旁白用角色称呼。用最终音轨的短窗核对重要名字。

## 腾讯云官方 SDK

用运行合成脚本的同一个 Python 解释器安装两包：

```sh
python -m pip install tencentcloud-sdk-python-tts tencentcloud-sdk-python-common
```

产品包 `tencentcloud-sdk-python-tts` 提供 `tencentcloud.tts.v20190823.tts_client` 和 `models`。公共包 `tencentcloud-sdk-python-common` 提供 `tencentcloud.common.credential` 及客户端配置。使用 `TtsClient.TextToVoice`，端点 `tts.tencentcloudapi.com`，版本 `2019-08-23`，`ModelType=1`。区域按实际接入选择（如 `ap-guangzhou`），`VoiceType` 和采样率按所选音色。每个请求用新 UUID 作 `SessionId`。用 `Codec=mp3` 时严格 Base64 解码 `Audio`，在本地保留 `RequestId` 和文件 SHA-256。服务端进程从 `TENCENTCLOUD_SECRET_ID` 和 `TENCENTCLOUD_SECRET_KEY` 取值。鉴权、额度或音色权限有问题时保留草稿与错误状态，等原声线恢复后继续。 [腾讯云 API](https://cloud.tencent.com/document/api/1073/37995) · [官方 Python SDK](https://github.com/TencentCloud/tencentcloud-sdk-python)

接口中文上限 150 字（含全角标点），中文与中英混排稿可按每请求约 140 字留余量。优先用一个完整故事作为一段，短开场随首条新闻，告别并入最后一段。过长先改写成两个能独立听懂的语义段，再核对顺序和文字。MP3 逐段解码为同采样率、位深和声道的 PCM，仅处理确认的边缘静音或明显过长的间隔，保住字头、字尾和自然停顿，再顺序合成、统一编码。间隔与增益依据实际声音判断。把段内问题和接缝问题分别处理。

`Speed` 是服务参数，按 API 的值域解释。既然在服务侧调整了速度，通常保持后期 `tempo=1.0`。需要后期变速时，只在未加速旁白阶段保音高处理一次；随之重建统一时钟。 [腾讯云 API](https://cloud.tencent.com/document/api/1073/37995)

## 混音与听审

素材原声默认静音。配乐选已确认的乐句，固定克制电平，长段落平缓进出。浮点预混，测整轨后用静态增益留余量；避免逐音节压低回弹。结束以完整告别为准。单独检查开头、每个请求接缝、段内异常暂停和结尾。长 ASR 漏字时用最终音轨无前文的短窗复核，再判断是否重合成。ASR、解码和峰值只给辅助证据。实际界面提供播放下载时，用真实解码、拖动播放和落盘 hash 验证。
