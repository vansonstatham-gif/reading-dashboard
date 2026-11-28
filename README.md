# 涤生 · 阅读档案看板

个人微信读书数据可视化看板，由人生复盘导师「涤生」维护。

## 网址

https://vansonstatham-gif.github.io/reading-dashboard/

## 数据来源

微信读书 Agent API（`i.weread.qq.com/api/agent/gateway`），需环境变量 `WEREAD_API_KEY`。

## 本地重建

```bash
WEREAD_API_KEY=wrk-xxx python build.py
```

拉取微信读书数据（累计统计 / 本月统计 / 书架），渲染 `template.html` → `index.html`。

## 文件

- `build.py` — 拉数据 + 计算指标 + 渲染
- `template.html` — 页面模板（`__DATA_JSON__` 占位符）
- `index.html` — 生成产物（GitHub Pages 入口）
- `data.json` — 数据快照（不提交，`.gitignore` 忽略）

## 自动更新

定期执行 `build.py` → commit → push，GitHub Pages 自动刷新。
