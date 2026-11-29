# 短串场纪实快报 · Brief Cameo

本目录提供可复用的 Canvas 2D 小角落角色组件。完整制作规范见[主 Skill](../../SKILL.md)及[画面与字幕](../../references/production.md)。

`cameo-layer.mjs` 在原分辨率离屏绘制，局部形变后整层缩放、淡入。调用者提供素材和实际动作范围。虚构的 `demo.html` 不加载外部资源，可以用静态服务预览。

```sh
python -m http.server 8765 --directory skills/codex-1920s-news/styles/brief-cameo
```

浏览器访问 `http://localhost:8765/demo.html`。有 Lemo/Chromium 时，可用 `node check.mjs <lemo-root> <scratch-directory>` 检查时间窗、边界和重复渲染。组件校验与实际成片验收分别记录。
