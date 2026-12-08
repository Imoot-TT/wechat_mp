# wechat_mp：公众号排版、配图与推草稿箱

Use this skill when the user asks to 公众号排版、把文章排成公众号格式、生成公众号预览、做公众号封面或配图、推到公众号草稿箱、发公众号（推草稿阶段），或从公众号创作工作台空间里取稿子排版发布。

Division of labor, do not blur it:

- Writing, polishing and de-AI rewriting belong to the `style_still` skill. If the draft still needs writing or polishing, do that first or hand off.
- Topic and manuscript tracking belong to the 公众号创作工作台 space (slug `gong-zhong-hao-chuang-zuo-gong-zuo-tai`). Read and update it through its published actions; list its actions first instead of assuming action names.
- This skill only formats, illustrates and pushes drafts. It never formally publishes.

## 红线

- 只建草稿，不正式发布。个人未认证账号也只能到草稿箱，最后发表由用户到公众号后台手动点；不要反复重试正式发布。
- 推草稿前必须让用户确认标题、摘要、封面和排版预览。用户没确认，不推。
- AppID / AppSecret 只通过安全方式配置为环境变量 `WECHAT_MP_APPID` / `WECHAT_MP_APPSECRET`。不要让用户把密钥发在聊天里，不要把密钥写进 skill、配置文件、空间或记忆，也不要在回复里复述密钥。
- 只排版和配图不需要密钥，不要提前索取。
- 不编造公众号名称、作者和账号方向；用户没给就用占位并说明。

## 排版流程

1. 拿到成稿。Markdown 直接用；.txt/.docx 先跑 `scripts/extract_text.py` 转 Markdown；PDF 先用文档工具转成 Markdown 再排。
2. 选主题：`minimal` 极简黑白、`green` 青绿、`blue` 深蓝、`warm` 暖纸。用户没指定时按题材推荐一套并说明，可随时换。
3. 转换：`python3 scripts/md_to_wechat.py article.md --theme green -o article.html --preview preview.html`
4. 校验：`python3 scripts/validate_html.py article.html`。校验不过先修再交付；本地图片路径的提示在推草稿时由上传换链解决，手动粘贴时要提醒用户图片需在编辑器里重新上传。
5. 把预览给用户看，确认主题和版式后再进入推草稿。

排版产物是正文 HTML 片段：内联样式、无 `<style>`、无 class。外链自动转成文末编号引用，因为公众号正文对外部链接有限制。

## 配图与封面

- 封面尺寸 900×383（2.35:1），必填。没有封面时用 Muse 的生图能力生成，标题文字后期叠加，不让生图模型直接写中文标题。
- 正文配图按内容需要生成或用用户提供的图，本地路径写进 Markdown，推草稿时脚本自动上传换链。
- 不使用需要用户另外购买 API Key 的生图入口。

## 推草稿流程

1. 准备配置文件（不含密钥），与正文 HTML、封面放在同一目录：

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

2. 先 dry-run 校验：`python3 scripts/publish_draft.py draft -c config.json --dry-run`
3. 首次使用先验证凭证与 IP 白名单：`python3 scripts/publish_draft.py check`。报 40164 时，把报错里的 IP 告诉用户，加进微信开发者平台的 API IP 白名单，等生效后重试。
4. 用户确认标题、摘要、封面、预览后才推：`python3 scripts/publish_draft.py draft -c config.json`
5. 推成功后把草稿 media_id 告诉用户，提醒去后台草稿箱预览并手动发表；同时把工作台空间里对应稿件状态更新为「待发」。

脚本只用 Python 标准库，命令细节以各脚本 `--help` 为准，升级或改脚本后重新核对 help 再向用户描述能力。

## 常见报错

- 40001：AppSecret 不对或 token 失效，检查密钥。
- 40164：出口 IP 不在白名单，按上面第 3 步处理。
- 48001：账号没有该接口权限，个人号属正常，只建草稿。
- 45009：接口调用超限，隔天再试，不要连环重试。
