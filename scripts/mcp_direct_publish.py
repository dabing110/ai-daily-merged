#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""兜底建稿通道：用 curl 直连宿主注入的 MCP 配置，把日报推到公众号草稿箱。

背景：无头会话里宿主有时不会把言序 MCP 工具注册进当前会话（ToolSearch 搜不到
`mcp__yanxu__*`），此时不要 sleep 重试；如果环境变量 `CODEBUDDY_MCP_CONFIG` 里有
平台托管凭据（含 url + headers），可以用本脚本走 streamable-http 直接完成
initialize → notifications/initialized → tools/call，**不经本机 OAuth token 刷新端点**。
与已退役的 yanxu_publish.py / yanxu_mcp.py 的区别：不读本机 token、不依赖任何本机 OAuth 刷新端点。

用法（先跑 build_article.py 生成 article JSON）：
    python scripts/mcp_direct_publish.py \
        --article article_YYYY-MM-DD.json \
        --cover <封面PNG> \
        --account-id <公众号ID> --theme-id neon \
        --pending 待建稿_YYYY-MM-DD.json \
        --archive article_YYYY-MM-DD.json

    --probe    只握手 + 列账号/主题，不建稿（探活）
    --dry-run  只上传封面 + 准备 payload，不建稿不发布
    --cover-url  已有公网直链可替代 --cover（此时跳过上传）

退出码：0 成功/已跳过；1 业务失败；2 参数错误；3 无可用 MCP 配置（交给上层降级）。

红线：本脚本只调用 create_article 与 publish_article 推**草稿箱**，
      绝不调用任何群发/发送给粉丝的能力。言序无草稿删除接口，务必先做幂等检查。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROTOCOL_VERSION = "2024-11-05"
HTTP_HEADERS = ["-H", "Content-Type: application/json",
                "-H", "Accept: application/json, text/event-stream"]


def load_server(server_key: str):
    """从宿主注入的 MCP 配置里取 url + headers；凭据仅在内存中使用，不落盘。"""
    raw = os.environ.get("CODEBUDDY_MCP_CONFIG")
    if not raw:
        raise RuntimeError("环境变量 CODEBUDDY_MCP_CONFIG 不存在，无法直连 MCP")
    try:
        cfg = json.loads(raw)["mcpServers"][server_key]
        return cfg["url"], dict(cfg.get("headers") or {})
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"CODEBUDDY_MCP_CONFIG 里找不到 {server_key} server: {exc}") from exc


class McpClient:
    """最小 MCP streamable-http 客户端，用 curl 发起 POST（Windows 需 --ssl-no-revoke）。"""

    def __init__(self, server_key: str = "yanxu"):
        self.url, self.headers = load_server(server_key)
        self.session_id = None
        self._req_id = 0

    def _post(self, payload: dict, with_session: bool = True):
        self._req_id += 1
        headers = list(HTTP_HEADERS)
        for key, value in self.headers.items():
            headers += ["-H", f"{key}: {value}"]
        if with_session and self.session_id:
            headers += ["-H", f"Mcp-Session-Id: {self.session_id}"]
        with tempfile.TemporaryDirectory() as tmp:
            body = Path(tmp) / "body.json"
            hdr = Path(tmp) / "headers.txt"
            body.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            cmd = ["curl", "-sS", "-X", "POST", self.url]
            if os.name == "nt":
                cmd.append("--ssl-no-revoke")
            if self.url.startswith(("http://127.0.0.1", "http://localhost")):
                cmd += ["--noproxy", "127.0.0.1,localhost"]
            cmd += [*headers, "-D", str(hdr), "--data-binary", f"@{body}",
                    "--connect-timeout", "15", "--max-time", "90"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=100)
            if proc.returncode != 0:
                raise RuntimeError(f"curl 失败 rc={proc.returncode}: {proc.stderr[:200]}")
            resp_hdr = hdr.read_text(encoding="utf-8", errors="replace") if hdr.exists() else ""
            out = proc.stdout.strip()
        status_line = resp_hdr.splitlines()[0] if resp_hdr else ""
        if "401" in status_line or "403" in status_line:
            raise RuntimeError(f"MCP 授权失效（HTTP {status_line.strip()}）")
        for line in resp_hdr.splitlines():
            if line.lower().startswith("mcp-session-id:"):
                self.session_id = line.split(":", 1)[1].strip()
        return self._parse(out)

    @staticmethod
    def _parse(out: str):
        if not out:
            raise RuntimeError("MCP 返回空响应")
        if out.startswith("{"):
            return json.loads(out)
        data_lines = [line[6:] for line in out.splitlines() if line.startswith("data: ")]
        for chunk in reversed(data_lines):
            chunk = chunk.strip()
            if not chunk or chunk == "[DONE]":
                continue
            try:
                obj = json.loads(chunk)
            except ValueError:
                continue
            if "result" in obj or "error" in obj:
                return obj
        raise RuntimeError(f"无法解析 SSE 响应: {out[:200]}")

    def initialize(self):
        resp = self._post({
            "jsonrpc": "2.0", "id": self._req_id + 1, "method": "initialize",
            "params": {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                       "clientInfo": {"name": "ai-daily-merged-direct", "version": "1.0"}},
        }, with_session=False)
        if "error" in resp:
            raise RuntimeError(f"initialize 失败: {resp['error']}")
        try:
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except RuntimeError:
            pass
        return resp

    def call(self, name: str, arguments: dict):
        resp = self._post({
            "jsonrpc": "2.0", "id": self._req_id + 1, "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        })
        if "error" in resp:
            raise RuntimeError(f"tools/call {name} 错误: {resp['error']}")
        result = resp.get("result", {})
        if result.get("isError"):
            raise RuntimeError(f"tools/call {name} 业务失败: {str(result)[:400]}")
        texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
        joined = "\n".join(texts).strip()
        if not joined:
            return result
        try:
            return json.loads(joined)
        except ValueError:
            return {"raw": joined}


def find_value(obj, keys):
    """递归找第一个命中 key 的值（兼容工具返回包 data 层级）。"""
    if isinstance(obj, dict):
        for key in keys:
            if obj.get(key):
                return obj[key]
        for value in obj.values():
            found = find_value(value, keys)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = find_value(item, keys)
            if found:
                return found
    return None


def extract_info_id(res) -> str | None:
    value = find_value(res, ("info_id", "infoId", "article_id", "id"))
    if value and str(value).startswith("yx"):
        return str(value)
    return None


def unwrap_upload(res):
    """get_upload_channel 可能返回 upload_url 或 ticket + upload_url 的组合。"""
    upload_url = find_value(res, ("upload_url", "uploadUrl", "url"))
    if not upload_url:
        raise RuntimeError(f"上传通道里没有 upload_url: {str(res)[:300]}")
    return str(upload_url)


def upload_cover(client: McpClient, cover: Path) -> str:
    channel = client.call("get_upload_channel", {"scene": "cover"})
    upload_url = unwrap_upload(channel)
    cmd = ["curl", "-sS", "--ssl-no-revoke", "-X", "POST", upload_url,
           "-F", f"file=@{cover};type=image/png", "--connect-timeout", "15", "--max-time", "90"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=100)
    if proc.returncode != 0:
        raise RuntimeError(f"封面上传失败 rc={proc.returncode}: {proc.stderr[:200]}")
    try:
        result = json.loads(proc.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"封面上传返回非 JSON: {proc.stdout[:200]}") from exc
    cover_url = find_value(result, ("url", "cover_url"))
    if not cover_url or not str(cover_url).startswith("https://"):
        raise RuntimeError(f"封面上传未拿到公网直链: {str(result)[:300]}")
    return str(cover_url)


def resolve_account(client: McpClient, wanted: str | None) -> str:
    accounts = client.call("list_wechat_accounts", {})
    items = find_value(accounts, ("accounts", "list", "data"))
    if isinstance(items, dict):
        items = find_value(items, ("accounts", "list")) or list(items.values())
    if not isinstance(items, list):
        items = accounts if isinstance(accounts, list) else []
    if not items:
        raise RuntimeError("未绑定公众号，停止建稿")
    if wanted:
        return wanted
    ids = [str(find_value(a, ("account_id", "accountId", "id"))) for a in items]
    ids = [i for i in ids if i and i != "None"]
    if len(ids) != 1:
        raise RuntimeError(f"检测到 {len(ids)} 个公众号，请用 --account-id 明确指定：{ids}")
    return ids[0]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--article", help="build_article.py 生成的 article JSON")
    ap.add_argument("--cover", help="封面 PNG 路径（会上传取公网直链）")
    ap.add_argument("--cover-url", help="已有封面公网直链，与 --cover 二选一")
    ap.add_argument("--account-id", help="公众号 ID；缺省时仅在唯一绑定号下自动选择")
    ap.add_argument("--theme-id", default="neon")
    ap.add_argument("--server", default="yanxu", help="CODEBUDDY_MCP_CONFIG 里的 server key")
    ap.add_argument("--pending", help="待建稿 JSON；status=done 则跳过（幂等）")
    ap.add_argument("--archive", help="成功后写留档 JSON")
    ap.add_argument("--title", help="覆盖 article JSON 里的 title（≤30 字）")
    ap.add_argument("--abstract", help="覆盖 article JSON 里的 abstract（≤100 字）")
    ap.add_argument("--probe", action="store_true", help="只握手 + 列账号/主题")
    ap.add_argument("--dry-run", action="store_true", help="只上传封面 + 准备 payload")
    args = ap.parse_args()

    if not args.probe and not args.article:
        ap.error("建稿模式必须传 --article")

    # 幂等：done 直接跳过，言序无删除接口，绝不重建
    if args.pending and Path(args.pending).exists():
        state = read_json(Path(args.pending))
        if state.get("status") == "done":
            print(json.dumps({"skipped": True, "reason": "pending status=done",
                              "info_id": state.get("info_id")}, ensure_ascii=False))
            return 0

    try:
        client = McpClient(args.server)
        with_retry(client.initialize, "initialize")
        accounts = with_retry(lambda: client.call("list_wechat_accounts", {}), "list_wechat_accounts")
        account_id = resolve_account(client, args.account_id) if not args.probe else None
        themes = with_retry(lambda: client.call("list_theme_styles", {}), "list_theme_styles") if args.probe else None
        print(f"[mcp] 握手成功 session={'有' if client.session_id else '无状态'}", flush=True)

        if args.probe:
            print(json.dumps({"accounts": accounts, "themes": themes}, ensure_ascii=False)[:2000])
            return 0

        payload = read_json(Path(args.article))
        for key in ("title", "abstract", "intro", "chapters"):
            if not payload.get(key):
                raise RuntimeError(f"article JSON 缺少必填字段 {key}")
        if args.title:
            payload["title"] = args.title
        if args.abstract:
            payload["abstract"] = args.abstract
        if len(payload["title"]) > 30 or len(payload["abstract"]) > 100:
            raise RuntimeError(f"title/abstract 超限：{len(payload['title'])}/{len(payload['abstract'])}")

        if args.cover_url:
            cover_url = args.cover_url
        elif args.cover:
            cover_url = with_retry(lambda: upload_cover(client, Path(args.cover)), "upload_cover")
        else:
            cover_url = payload.get("cover_img") or ""
        if not (cover_url.startswith("https://") and "/static/cover/" in cover_url):
            raise RuntimeError(f"封面不是公网直链，禁止建稿：{cover_url[:120]}")
        payload["cover_img"] = cover_url

        if args.dry_run:
            print(json.dumps({"dry_run": True, "cover_url": cover_url,
                              "title": payload["title"], "chapters": len(payload["chapters"])},
                             ensure_ascii=False))
            return 0

        created = with_retry(lambda: client.call("create_article", payload), "create_article")
        info_id = extract_info_id(created)
        if not info_id:
            raise RuntimeError(f"建稿返回里找不到 info_id: {str(created)[:400]}")
        print(f"[create] info_id={info_id}", flush=True)

        published = with_retry(lambda: client.call("publish_article", {
            "info_id": info_id, "account_id": account_id, "theme_id": args.theme_id,
        }), "publish_article")
        result = {"info_id": info_id, "account_id": account_id, "theme_id": args.theme_id,
                  "cover_url": cover_url, "publish": published,
                  "media_id": find_value(published, ("media_id", "mediaId"))}
        if args.pending:
            state = read_json(Path(args.pending)) if Path(args.pending).exists() else {}
            state.update(status="done", note="curl 直连 MCP 兜底建稿成功，仅入草稿箱未群发",
                         info_id=info_id, media_id=result["media_id"], cover_url=cover_url,
                         account_id=account_id, theme_id=args.theme_id)
            write_json(Path(args.pending), state)
        if args.archive:
            archive = dict(payload)
            archive.update(info_id=info_id, media_id=result["media_id"], cover_url=cover_url)
            write_json(Path(args.archive), archive)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except RuntimeError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 3 if "CODEBUDDY_MCP_CONFIG" in str(exc) else 1


def with_retry(fn, label: str):
    """网络类失败重试 1 次（2s 退避）；授权/业务错误不重试。"""
    for attempt in (1, 2):
        try:
            return fn()
        except RuntimeError as exc:
            msg = str(exc)
            fatal = ("401" in msg or "403" in msg or "授权失效" in msg
                     or "业务失败" in msg or "错误:" in msg or "CODEBUDDY_MCP_CONFIG" in msg)
            if attempt == 2 or fatal:
                raise
            print(f"  {label} 第 {attempt} 次失败（{msg[:120]}），2s 后重试", flush=True)
            time.sleep(2)


if __name__ == "__main__":
    raise SystemExit(main())
