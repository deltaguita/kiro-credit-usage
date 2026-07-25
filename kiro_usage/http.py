"""Minimal stdlib-only HTTP helper — no third-party dependencies."""
import json
import urllib.error
import urllib.request

DEFAULT_TIMEOUT_SEC = 15


def post_json(
    url: str,
    payload: dict,
    headers: dict | None = None,
    timeout: int = DEFAULT_TIMEOUT_SEC,
) -> tuple[int, dict]:
    """POST a JSON body and return (status_code, parsed_json_body)."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"raw": body}
    except urllib.error.URLError as e:
        return 0, {"error": str(e)}
