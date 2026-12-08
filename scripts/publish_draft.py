#!/usr/bin/env python3
"""Push an article to the WeChat Official Account draft box via official API.

Standard library only. Credentials come from environment variables
WECHAT_MP_APPID / WECHAT_MP_APPSECRET and are never printed or stored.
This script only creates drafts; it never formally publishes.
"""
import argparse
import json
import mimetypes
import os
import re
import sys
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

API = "https://api.weixin.qq.com/cgi-bin"

ERROR_HINTS = {
    40001: "access_token 无效或 AppSecret 不对，检查密钥后重试",
    40013: "AppID 不合法",
    40164: "调用方 IP 不在白名单，把报错里的 IP 加进微信开发者平台的 API IP 白名单",
    45009: "接口调用次数已达上限，明天再试",
    48001: "账号类型没有这个接口权限（个人号不能 API 正式发布，只能建草稿）",
    53500: "草稿创建失败，检查标题、封面和正文是否完整",
}


class WeChatError(Exception):
    def __init__(self, code, message):
        hint = ERROR_HINTS.get(code, "")
        super().__init__(f"微信接口错误 {code}：{message}" + (f"。{hint}" if hint else ""))
        self.code = code


def _request(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if isinstance(payload, dict) and payload.get("errcode"):
        raise WeChatError(payload["errcode"], payload.get("errmsg", ""))
    return payload


def get_token(appid, secret):
    query = urllib.parse.urlencode(
        {"grant_type": "client_credential", "appid": appid, "secret": secret})
    return _request(f"{API}/token?{query}")["access_token"]


def upload_image(token, endpoint, image_path):
    path = Path(image_path)
    boundary = uuid.uuid4().hex
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="media"; filename="{path.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    ).encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    sep = "&" if "?" in endpoint else "?"
    return _request(f"{API}/{endpoint}{sep}access_token={token}", data=body,
                    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})


def replace_local_images(token, content, base_dir):
    def repl(match):
        src = match.group(1)
        if src.startswith(("http://", "https://")):
            return match.group(0)
        local = Path(base_dir) / src
        if not local.exists():
            raise FileNotFoundError(f"正文图片不存在：{local}")
        url = upload_image(token, "media/uploadimg", local)["url"]
        return match.group(0).replace(src, url)
    return re.sub(r'<img[^>]+src="([^"]+)"', repl, content)


def load_config(path):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("title", "cover", "content_html"):
        if not config.get(key):
            raise ValueError(f"配置缺少必填项：{key}")
    if len(config["title"]) > 64:
        raise ValueError("标题超过 64 字")
    if len(config.get("digest", "")) > 120:
        raise ValueError("摘要超过 120 字")
    return config


def credentials():
    appid = os.environ.get("WECHAT_MP_APPID", "")
    secret = os.environ.get("WECHAT_MP_APPSECRET", "")
    if not appid or not secret:
        raise ValueError("缺少环境变量 WECHAT_MP_APPID / WECHAT_MP_APPSECRET，"
                         "请通过安全方式配置，不要写进文件或发在聊天里")
    return appid, secret


def main(argv=None):
    p = argparse.ArgumentParser(description="公众号草稿箱工具（只建草稿，不正式发布）")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="只验证 AppID/AppSecret 与 IP 白名单，不发任何内容")
    draft = sub.add_parser("draft", help="把文章推到草稿箱")
    draft.add_argument("-c", "--config", required=True,
                       help="JSON 配置：title/cover/content_html 必填，author/digest 可选")
    draft.add_argument("--dry-run", action="store_true",
                       help="只校验配置与文件，不联网、不需要密钥")
    args = p.parse_args(argv)

    try:
        if args.command == "check":
            get_token(*credentials())
            print("凭证与 IP 白名单校验通过")
            return 0
        config = load_config(args.config)
        base = Path(args.config).resolve().parent
        content = (base / config["content_html"]).read_text(encoding="utf-8")
        cover = base / config["cover"]
        if not cover.exists():
            raise FileNotFoundError(f"封面图不存在：{cover}")
        if args.dry_run:
            print(f"dry-run 通过：标题「{config['title']}」，正文 {len(content)} 字符，封面 {cover.name}")
            return 0
        token = get_token(*credentials())
        content = replace_local_images(token, content, base)
        thumb_id = upload_image(token, "material/add_material?type=image", cover)["media_id"]
        article = {
            "title": config["title"],
            "author": config.get("author", ""),
            "digest": config.get("digest", ""),
            "content": content,
            "thumb_media_id": thumb_id,
            "need_open_comment": int(config.get("need_open_comment", 1)),
            "only_fans_can_comment": int(config.get("only_fans_can_comment", 0)),
        }
        if config.get("content_source_url"):
            article["content_source_url"] = config["content_source_url"]
        result = _request(f"{API}/draft/add?access_token={token}",
                          data=json.dumps({"articles": [article]}, ensure_ascii=False).encode(),
                          headers={"Content-Type": "application/json; charset=utf-8"})
        print(f"草稿已创建，media_id：{result.get('media_id', '')}")
        print("请到公众号后台草稿箱预览，确认后手动点发表")
        return 0
    except (ValueError, FileNotFoundError, WeChatError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
