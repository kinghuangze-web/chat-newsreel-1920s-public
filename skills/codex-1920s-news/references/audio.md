# 配音、语速和混音

整期固定一个兼容中英混读、自然清楚的模型音色。选择品质达到自然大模型级的音色，口音和性格符合节目。产品名、常用英文科技词与缩写保持原写法，驼峰连写可加空格协助发音。有常见中文名的英文人名用自然念法，画面保留署名；生僻 ID 可以只在画面署名，旁白用角色称呼。重要名字用最终音轨的短窗核对。

## 腾讯云官方 SDK

安装两包：

```sh
python -m pip install tencentcloud-sdk-python-tts tencentcloud-sdk-python-common
```

TTS 产品包的入口 `tencentcloud.tts.v20190823`，公共包提供 `tencentcloud.common.credential` 与客户端配置。使用 `tts.tencentcloudapi.com` 的 `TextToVoice`（2019-08-23），`ModelType=1`，按账户选区域（如 `ap-guangzhou`），`VoiceType` 和采样率按所选音色。每个请求用新 UUID `SessionId`。用 `Codec=mp3` 时严格 Base64 解码 `Audio`，留 `RequestId` 和文件 hash。服务端进程从 `TENCENTCLOUD_SECRET_ID`、`TENCENTCLOUD_SECRET_KEY` 取值；签名接口与 TokenHub 的 Bearer 鉴权分别配置。 [腾讯云 API](https://cloud.tencent.com/document/api/1073/37995)

接口中文上限 150 汉字，按中文和中英混排每请求约 140 字留余量。以完整语义组织合成，告别并入最后一段；过长先改写成完整的两段，再断言顺序和文字齐全。MP3 逐段解码成同采样率、位深、声道的 PCM，检查边缘和接缝后顺序合成，统一编码。避免对发声音节做剪切或用交叉淡化遮问题。

`Speed` 是服务参数，按 API 的值域解释。既然在服务侧调整了速度，通常保持后期 `tempo=1.0`。需要后期变速时，只在未加速旁白阶段保音高处理一次；随之重建统一时钟。 [腾讯云 API](https://cloud.tencent.com/document/api/1073/37995)

## 混音与听审

素材原声默认静音。配乐选已确认的乐句，固定克制电平，长段落平缓进出。浮点预混，测整轨后用静态增益留余量；避免逐音节压低回弹。结束以完整告别为准。单独检查开头、每个请求接缝、段内异常暂停和结尾。长 ASR 漏字时用最终音轨无前文的短窗复核，再判断是否重合成。ASR、解码和峰值只给辅助证据。实际界面提供播放下载时，用真实解码、拖动播放和落盘 hash 验证。
