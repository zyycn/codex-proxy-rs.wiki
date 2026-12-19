# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0", "httpx==0.29.0"]
# ///
"""在本地用 stdio 为 Codex 提供 CPR 视频工具。"""

import argparse
import logging
import os
import time
import tomllib
from pathlib import Path
from typing import Literal
from urllib.parse import quote, urlsplit

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult

# HTTP 客户端的 INFO 日志含临时签名地址。
logging.getLogger("httpx").setLevel(logging.WARNING)
mcp = FastMCP("cpr_video", log_level="WARNING")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", required=True, type=Path, help="允许上传视频的目录")
parser.add_argument("--config", type=Path, help="使用 CPR 静态密钥的 Codex config.toml")
parser.add_argument("--model", help="覆盖上传时声明的模型")
parser.add_argument("--check", action="store_true", help="检查网关工具，不上传视频")
args = parser.parse_args()
root = args.root.expanduser().resolve()
if not root.is_dir():
    parser.error("--root 必须指向已有的视频目录")

if args.config:
    with args.config.expanduser().open("rb") as f:
        cfg = tomllib.load(f)
    provider = cfg.get("model_providers", {}).get(cfg.get("model_provider"), {})
    base = provider.get("base_url", "")
    key = provider.get("experimental_bearer_token")
    model = args.model or cfg.get("model")
else:
    base = os.getenv("CPR_BASE_URL", "")
    key = os.getenv("CPR_API_KEY")
    model = args.model or os.getenv("CPR_MODEL")

url = urlsplit(base)
if not (
    url.hostname
    and url.path.rstrip("/").endswith("/v1")
    and not (url.username or url.password or url.query or url.fragment)
    and (
        url.scheme == "https"
        or (url.scheme == "http" and url.hostname in {"127.0.0.1", "localhost", "::1"})
    )
):
    parser.error("请检查 CPR 地址，使用以 /v1 结尾的 HTTPS 地址或本机回环地址")
if not key or not model:
    parser.error("请检查 CPR 静态密钥与模型，或使用环境变量配置")
api = base.rstrip("/") + "/openai/backend-api"
cache = {}


def request(step, method, target, **kwargs):
    try:
        response = httpx.request(method, target, timeout=300, follow_redirects=False, **kwargs)
        if not response.is_success:
            code = None
            try:
                value = response.json()["error"]["code"]
                if value in (
                    "video_file_unavailable",
                    "invalid_video_request",
                    "request_too_large",
                ):
                    code = value
            except (ValueError, KeyError, TypeError):
                pass
            if code == "video_file_unavailable":
                cache.clear()
            detail = f" {code}" if code else ""
            raise RuntimeError(f"{step} 返回 HTTP {response.status_code}{detail}")
        if method == "POST":
            return response.json()
    except (httpx.HTTPError, httpx.InvalidURL, ValueError, OSError) as exc:
        raise RuntimeError(f"{step} 失败，错误类型为 {type(exc).__name__}") from None


def post(path, payload):
    return request(
        "网关 " + path.rsplit("/", 1)[-1],
        "POST",
        api + path,
        headers={"Authorization": "Bearer " + key},
        json=payload,
    )


def rpc(method, params):
    reply = post("/ps/mcp", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    result = reply.get("result")
    if "error" in reply or not isinstance(result, dict) or result.get("isError"):
        raise RuntimeError(f"{params.get('name', method)} 失败，请检查工具权限和参数")
    return result


def call(name, arguments):
    result = rpc("tools/call", {"name": "video_understanding." + name, "arguments": arguments})
    # 只交付有序的 MCP 内容块，避免 structuredContent 遮住图片和音频。
    try:
        return CallToolResult(content=result["content"])
    except (KeyError, ValueError, TypeError):
        raise RuntimeError("视频工具未返回有效的 MCP 内容块") from None


def upload(video, size):
    created = post(
        "/files",
        {
            "file_name": video.name,
            "file_size": size,
            "use_case": "codex",
            "codex_model": model,
            "codex_connector_id": "connector_openai_video_tool",
            "codex_action_name": "get_metadata",
        },
    )
    dest = created["upload_url"]
    if urlsplit(dest).scheme != "https":
        raise RuntimeError("视频直传需要 HTTPS 上传地址")
    # 存储服务独立鉴权，不能沿用发给 CPR 的请求头。
    headers = httpx.Headers(created.get("upload_headers") or {})
    headers["x-ms-blob-type"] = "BlockBlob"
    headers["Content-Length"] = str(size)
    with video.open("rb") as stream:
        request("视频直传", "PUT", dest, headers=headers, content=stream)
    file_id = created["file_id"]
    for _ in range(30):
        ack = post("/files/" + quote(file_id, safe="") + "/uploaded", {})
        if ack["status"] == "success":
            return {"file_id": file_id, "download_url": ack["download_url"]}
        if ack["status"] != "retry":
            raise RuntimeError("上传确认失败")
        time.sleep(1)
    raise RuntimeError("等待上传确认超时")


@mcp.tool(structured_output=False)
def get_metadata(path: str) -> CallToolResult:
    """上传指定目录内的本地视频，返回时长、尺寸、音轨和 source_ref。可用相对路径。"""
    video = (root / path).resolve()
    if not video.is_relative_to(root) or not video.is_file():
        raise ValueError("请选择允许目录内已有的视频文件")
    stat = video.stat()
    stamp = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
    cached = cache.get(video)
    if cached and cached[0] == stamp:
        return cached[1]
    ref = upload(video, stat.st_size)
    result = call("get_metadata", {"path": ref})
    cache[video] = (stamp, result)
    return result


@mcp.tool(structured_output=False)
def video_view(
    source_ref: str,
    start: float,
    end: float,
    fps: float = 1,
    modalities: list[Literal["frames", "audio"]] | None = None,
    cursor: str | None = None,
) -> CallToolResult:
    """用 get_metadata 返回的 source_ref 分段读取视频。起止时间单位为秒，fps 为每秒帧数。
    默认只取画面 frames，声音用 audio，可同时选择。保持时间提示、图片和音频的顺序。
    """
    if not 0 <= start < end or not 0 < fps <= 60:
        raise ValueError("需要 0 ≤ start < end 且 0 < fps ≤ 60")
    if modalities is None:
        modalities = ["frames"]
    params = {
        "source_ref": source_ref,
        "start": start,
        "end": end,
        "fps": fps,
        "modalities": modalities,
    }
    if cursor:
        params["cursor"] = cursor
    return call("video_view", params)


if __name__ == "__main__":
    if args.check:
        names = {t["name"] for t in rpc("tools/list", {})["tools"]}
        for name in ("video_understanding.get_metadata", "video_understanding.video_view"):
            if name not in names:
                raise SystemExit("当前网关未提供 " + name)
        print("OK: get_metadata, video_view")
    else:
        mcp.run(transport="stdio")
