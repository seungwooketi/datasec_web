"""The Dooray token from the macOS keychain and one JSON request. Standard library only.

The token never goes into a file, a log or the text of a problem. It began as a copy from KETI-KB.
"""
from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable

API_BASE = "https://api.dooray.com"
ENV_KEY = "KB_DOORAY_TOKEN"
"""Used before the keychain. The name is the one of KETI-KB, so that a job which sets it goes on working."""
_NOT_FOUND = 44
"""Exit code of `security` for a missing item. Any other failure means a keychain that is locked or not allowed."""


def request(method: str, url: str, headers: dict, payload: dict | None, timeout: float) -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read() or b""
    try:
        body = json.loads(raw or b"{}")
    except ValueError:
        body = {}
    return status, body if isinstance(body, dict) else {"result": body}


def resolve_token(service: str, *, env: dict | None = None, run: Callable = subprocess.run) -> tuple[str, str]:
    """`(token, problem)`. The problem says whether the item is missing or the keychain could not be read."""
    direct = ((os.environ if env is None else env).get(ENV_KEY) or "").strip()
    if direct:
        return direct, ""
    try:
        r = run(["/usr/bin/security", "find-generic-password", "-s", service, "-w"],
                capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError) as e:
        return "", f"키체인을 부르지 못함({type(e).__name__}): 서비스 `{service}`"
    if r.returncode != 0:
        why = "키체인에 항목 없음" if r.returncode == _NOT_FOUND else "키체인을 읽지 못함(잠겨 있을 수 있음)"
        return "", f"{why}: 서비스 `{service}`, rc={r.returncode}"
    token = (r.stdout or "").strip()
    return (token, "") if token else ("", f"키체인 항목이 비어 있음: 서비스 `{service}`")
