"""Optional OpenAI-compatible provider adapter for explicit Story Assistant calls.

No provider is contacted unless an operator configures all required environment
variables and explicitly invokes the Generate action in the local UI.
"""
import json
import os
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import story_assistant

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 45


def configuration(environ=None):
    env = os.environ if environ is None else environ
    key = env.get("DWB_AI_API_KEY", "").strip()
    model = env.get("DWB_AI_MODEL", "").strip()
    endpoint = env.get("DWB_AI_BASE_URL", "https://api.openai.com/v1/chat/completions").strip()
    try:
        parsed = urlsplit(endpoint)
        hostname = parsed.hostname
    except ValueError:
        parsed, hostname = urlsplit(""), None
    local_http = parsed.scheme == "http" and hostname in {"localhost", "127.0.0.1", "::1"}
    safe_https = parsed.scheme == "https" and bool(hostname)
    safe_url = ((safe_https or local_http) and not parsed.username and not parsed.password
                and not parsed.fragment and not parsed.query and len(endpoint) <= 2048)
    safe_key = bool(key) and len(key) <= 4096 and "\r" not in key and "\n" not in key
    safe_model = bool(model) and len(model) <= 160 and "\r" not in model and "\n" not in model
    return {
        "configured": bool(safe_key and safe_model and safe_url),
        "provider": "OpenAI-compatible",
        "model": model if safe_key and safe_model else "",
        "endpoint_host": hostname if safe_url else "",
        "_key": key if safe_key else "",
        "_endpoint": endpoint if safe_url else "",
    }


def public_status(environ=None):
    config = configuration(environ)
    return {key: value for key, value in config.items() if not key.startswith("_")}


def _parse_content(content):
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    if not isinstance(content, str) or not content.strip():
        raise ValueError("AI provider ไม่ได้ส่งเนื้อหาข้อเสนอกลับมา")
    value = content.strip()
    if value.startswith("```"):
        value = value.split("\n", 1)[-1]
        if value.endswith("```"):
            value = value[:-3].strip()
        if value.lower().startswith("json"):
            value = value[4:].strip()
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError("AI provider ต้องส่ง JSON proposal ที่ถูกต้อง") from exc
    if not isinstance(parsed, dict):
        raise ValueError("รูปแบบ AI proposal ต้องเป็น JSON object")
    return parsed


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def _open(request, timeout):
    """Do not forward configured credentials through provider redirects."""
    return build_opener(_NoRedirect()).open(request, timeout=timeout)


def generate(current, target, instructions=""):
    config = configuration()
    if not config["configured"]:
        raise ValueError("ยังไม่ได้ตั้งค่า AI provider: กำหนด DWB_AI_API_KEY และ DWB_AI_MODEL ก่อน")
    if target not in story_assistant.TARGETS:
        raise ValueError("Story target ไม่ได้รับอนุญาต")
    if not isinstance(instructions, str) or len(instructions) > 4000:
        raise ValueError("คำสั่งเพิ่มเติมต้องเป็นข้อความไม่เกิน 4,000 ตัวอักษร")

    story = current["plan"].get("story", {})
    context = {
        "project_title": current["plan"].get("title", ""),
        "target": target,
        "current_value": story_assistant._value(current["plan"], current["script"], target),
        "logline": story.get("logline", ""),
        "synopsis": story.get("synopsis", ""),
        "genre": story.get("genre", ""),
        "target_audience": story.get("target_audience", ""),
        "premise": story.get("premise", ""),
        "central_conflict": story.get("central_conflict", ""),
        "stakes": story.get("stakes", ""),
        "instructions": instructions,
    }
    prompt = (
        "Create one film-story revision proposal for the requested target only. "
        "Preserve established facts and continuity. Do not claim that anything was saved. "
        "Return a JSON object with title, rationale, and patches containing exactly one "
        "object with target and value. The target must exactly match the requested target. "
        "For array targets, value must be a valid JSON array.\n\n" +
        json.dumps(context, ensure_ascii=False, indent=2)
    )
    payload = json.dumps({
        "model": config["model"],
        "messages": [
            {"role": "system", "content": "You are a careful screenplay development assistant. Return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
    }, ensure_ascii=False).encode("utf-8")
    request = Request(config["_endpoint"], data=payload, headers={
        "Authorization": "Bearer " + config["_key"],
        "Content-Type": "application/json",
        "Accept": "application/json",
    }, method="POST")
    try:
        with _open(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except Exception as exc:
        # Never include request headers or credentials in surfaced errors.
        raise ValueError("เชื่อมต่อ AI provider ไม่สำเร็จ: " + type(exc).__name__) from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("คำตอบจาก AI provider มีขนาดเกิน 2 MiB")
    try:
        envelope = json.loads(raw.decode("utf-8"))
        content = envelope["choices"][0]["message"]["content"]
    except (UnicodeDecodeError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError("รูปแบบคำตอบจาก AI provider ไม่ถูกต้อง") from exc
    proposal = _parse_content(content)
    patches = proposal.get("patches")
    if (not isinstance(patches, list) or len(patches) != 1 or not isinstance(patches[0], dict)
            or patches[0].get("target") != target):
        raise ValueError("AI provider ต้องเสนอเฉพาะ target ที่ร้องขอหนึ่งรายการ")
    title = proposal.get("title")
    rationale = proposal.get("rationale")
    if not isinstance(title, str) or not title.strip():
        title = "AI proposal · " + target
    if not isinstance(rationale, str) or not rationale.strip():
        rationale = "ข้อเสนอที่สร้างจาก AI provider ตามคำสั่งผู้ใช้"
    return {"title": title, "rationale": rationale, "source": "external-ai", "patches": patches}
