# wechat_mp：公众号排版、配图与推草稿箱

一个给 AI Agent 用的微信公众号 skill：把 Markdown / Word / 纯文本成稿排成公众号内联样式 HTML，生成带复制按钮的预览页，并通过微信官方 API 把文章推到公众号草稿箱。

写作、润色、去 AI 味不在本 skill 范围内，建议配合单独的写作 skill 使用。

## 功能

- 4 套排版主题：极简黑白、青绿、深蓝、暖纸
- Markdown 转公众号 HTML 片段（内联样式、无 `<style>`、无 class），外链自动转文末编号引用
- 带「复制排版内容」按钮的预览页，可直接粘贴进公众号编辑器
- HTML 校验：拦截 style/script/class 等公众号会过滤的内容
- .docx / .txt / .md 文本提取
- 官方 API 推草稿箱：上传封面与正文图片、建草稿、中文错误提示
- 只建草稿，不正式发布；最后发表由账号运营者到后台手动确认

## 快速开始

排版（不需要任何密钥）：

```bash
python3 scripts/md_to_wechat.py article.md --theme green -o article.html --preview preview.html
python3 scripts/validate_html.py article.html
```

推草稿箱（需要公众号 AppID / AppSecret，并把调用方出口 IP 加入微信开发者平台的 API IP 白名单）：

```bash
export WECHAT_MP_APPID="你的 AppID"
export WECHAT_MP_APPSECRET="你的 AppSecret"
python3 scripts/publish_draft.py check
python3 scripts/publish_draft.py draft -c config.json --dry-run
python3 scripts/publish_draft.py draft -c config.json
```

`config.json` 与正文 HTML、封面图放在同一目录，不要把密钥写进配置文件：

```json
{
  "title": "文章标题",
  "author": "作者名",
  "digest": "120 字以内的摘要",
  "cover": "cover.jpg",
  "content_html": "article.html",
  "need_open_comment": 1,
  "only_fans_can_comment": 0
}
```

## 说明

- 全部脚本只用 Python 标准库，Python 3.9+ 即可。
- 个人未认证账号通常只能通过 API 建草稿，不能 API 正式发布。
- 封面图建议 900×383（2.35:1）。
- Agent 使用说明见 `SKILL.md`。

## License

MIT
