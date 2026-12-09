"""Shared helpers for audit 07 (recorded reasoning). Standard library only.

Parses OpenRouter chat-completion bodies (plain JSON and server-sent-event streams)
into one flat "trace" record: visible content, private reasoning (raw text, provider
summary, encrypted blocks), token usage as the provider reported it (None when the
field is absent, which the harness's own logs record as 0), finish reason, ids.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from collections import OrderedDict
from pathlib import Path

_SHA_CACHE: dict[str, str] = {}


def sha256_file(path) -> str:
    key = str(path)
    if key not in _SHA_CACHE:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        _SHA_CACHE[key] = h.hexdigest()
    return _SHA_CACHE[key]


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_text_any(path: Path) -> str:
    if str(path).endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    return Path(path).read_text(encoding="utf-8", errors="replace")


def _content_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict) and isinstance(p.get("text"), str))
    return ""


def _raw_usage(usage) -> dict:
    """Usage exactly as reported. reasoning_tokens is None when the provider gave no such field."""
    usage = usage if isinstance(usage, dict) else {}
    det = usage.get("completion_tokens_details")
    rt = det.get("reasoning_tokens") if isinstance(det, dict) else None
    if isinstance(rt, bool) or not isinstance(rt, (int, float)):
        rt = None
    ct = usage.get("completion_tokens")
    pt = usage.get("prompt_tokens")
    return {
        "usage_present": bool(usage),
        "completion_tokens": ct if isinstance(ct, (int, float)) and not isinstance(ct, bool) else None,
        "prompt_tokens": pt if isinstance(pt, (int, float)) and not isinstance(pt, bool) else None,
        "reasoning_tokens_raw": rt,
        "details_present": isinstance(det, dict),
    }


def trace_from_message(msg: dict) -> dict:
    """Private reasoning pieces of one (non-streamed) message, in reasoning_details order."""
    msg = msg if isinstance(msg, dict) else {}
    texts, summaries, enc_blocks, enc_chars, other = [], [], 0, 0, []
    for d in msg.get("reasoning_details") or []:
        if not isinstance(d, dict):
            continue
        t = d.get("type")
        if t == "reasoning.text":
            texts.append(d.get("text") or "")
        elif t == "reasoning.summary":
            summaries.append(d.get("summary") or "")
        elif t == "reasoning.encrypted":
            enc_blocks += 1
            enc_chars += len(d.get("data") or "")
        else:
            other.append(str(t))
    rf = msg.get("reasoning")
    rc = msg.get("reasoning_content")
    return {
        "content": _content_text(msg.get("content")),
        "reasoning_text": "\n".join(x for x in texts if x),
        "reasoning_summary": "\n".join(x for x in summaries if x),
        "reasoning_field": rf if isinstance(rf, str) else "",
        "reasoning_content": rc if isinstance(rc, str) else "",
        "encrypted_blocks": enc_blocks,
        "encrypted_chars": enc_chars,
        "detail_types_other": other,
        "refusal": msg.get("refusal") if isinstance(msg.get("refusal"), str) else "",
        "has_reasoning_details_key": "reasoning_details" in msg,
    }


def trace_from_body(body: dict) -> dict | None:
    """A chat.completion body -> flat trace, or None when it is not one."""
    if not isinstance(body, dict):
        return None
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return None
    ch = choices[0]
    if "message" not in ch:
        return None
    tr = trace_from_message(ch.get("message") or {})
    tr.update(_raw_usage(body.get("usage")))
    tr.update({
        "response_id": body.get("id") if isinstance(body.get("id"), str) else None,
        "model_returned": body.get("model"),
        "provider": body.get("provider"),
        "finish_reason": ch.get("finish_reason"),
        "native_finish_reason": ch.get("native_finish_reason"),
        "streamed": False,
    })
    return tr


def parse_sse(text: str) -> dict | None:
    """Assemble an OpenRouter SSE stream into one flat trace (same keys as trace_from_body)."""
    content, rfield = [], []
    blocks: "OrderedDict[tuple, list]" = OrderedDict()
    enc_blocks = 0
    enc_chars = 0
    usage = None
    rid = model = provider = finish = native = None
    other = []
    refusal = []
    error = None
    n_chunks = 0
    for line in text.splitlines():
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            obj = json.loads(payload)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        n_chunks += 1
        if obj.get("error") and error is None:
            error = obj.get("error")
        rid = rid or obj.get("id")
        model = model or obj.get("model")
        provider = provider or obj.get("provider")
        if obj.get("usage"):
            usage = obj["usage"]
        for ch in obj.get("choices") or []:
            if not isinstance(ch, dict):
                continue
            if ch.get("finish_reason"):
                finish = ch.get("finish_reason")
            if ch.get("native_finish_reason"):
                native = ch.get("native_finish_reason")
            delta = ch.get("delta") or ch.get("message") or {}
            if not isinstance(delta, dict):
                continue
            c = delta.get("content")
            if isinstance(c, str):
                content.append(c)
            r = delta.get("reasoning")
            if isinstance(r, str):
                rfield.append(r)
            if isinstance(delta.get("refusal"), str):
                refusal.append(delta["refusal"])
            for d in delta.get("reasoning_details") or []:
                if not isinstance(d, dict):
                    continue
                t = d.get("type")
                if t == "reasoning.encrypted":
                    enc_blocks += 1
                    enc_chars += len(d.get("data") or "")
                    continue
                if t not in ("reasoning.text", "reasoning.summary"):
                    other.append(str(t))
                    continue
                key = (t, d.get("index", 0))
                piece = d.get("text") if t == "reasoning.text" else d.get("summary")
                blocks.setdefault(key, []).append(piece or "")
    if n_chunks == 0:
        return None
    texts = ["".join(v) for (t, _), v in blocks.items() if t == "reasoning.text"]
    sums = ["".join(v) for (t, _), v in blocks.items() if t == "reasoning.summary"]
    tr = {
        "content": "".join(content),
        "reasoning_text": "\n".join(x for x in texts if x),
        "reasoning_summary": "\n".join(x for x in sums if x),
        "reasoning_field": "".join(rfield),
        "reasoning_content": "",
        "encrypted_blocks": enc_blocks,
        "encrypted_chars": enc_chars,
        "detail_types_other": other,
        "refusal": "".join(refusal),
        "has_reasoning_details_key": bool(blocks) or enc_blocks > 0,
        "response_id": rid,
        "model_returned": model,
        "provider": provider,
        "finish_reason": finish,
        "native_finish_reason": native,
        "streamed": True,
        "stream_error": error,
    }
    tr.update(_raw_usage(usage))
    return tr


def private_text(tr: dict) -> tuple[str, str]:
    """(kind, text) of the private reasoning a trace carries.

    kind is 'text' (reasoning.text blocks or reasoning_content), 'summary'
    (reasoning.summary blocks), 'field' (only message.reasoning), 'encrypted'
    (only encrypted blocks) or 'none'. When both text and summary exist the
    two are joined, text first, and kind is 'text+summary'.
    """
    t = tr.get("reasoning_text") or tr.get("reasoning_content") or ""
    s = tr.get("reasoning_summary") or ""
    if t and s:
        return "text+summary", t + "\n" + s
    if t:
        return "text", t
    if s:
        return "summary", s
    if tr.get("reasoning_field"):
        return "field", tr["reasoning_field"]
    if tr.get("encrypted_blocks"):
        return "encrypted", ""
    return "none", ""


def find_bodies(obj, path="$", depth=0):
    """Yield (json_path, body) for every chat.completion body nested in obj."""
    if depth > 12:
        return
    if isinstance(obj, dict):
        ch = obj.get("choices")
        if isinstance(ch, list) and ch and isinstance(ch[0], dict) and "message" in ch[0]:
            yield path, obj
            return
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                yield from find_bodies(v, f"{path}.{k}", depth + 1)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, (dict, list)):
                yield from find_bodies(v, f"{path}[{i}]", depth + 1)


def parse_json_reply(text: str):
    """Parse a model's JSON reply leniently: strict JSON, else the outermost {...}."""
    if not isinstance(text, str) or not text.strip():
        return None
    s = text.strip()
    if s.startswith("```"):
        s = s.strip("`")
        if s.lower().startswith("json"):
            s = s[4:]
    try:
        return json.loads(s, object_pairs_hook=OrderedDict)
    except ValueError:
        pass
    a, b = s.find("{"), s.rfind("}")
    if a >= 0 and b > a:
        try:
            return json.loads(s[a:b + 1], object_pairs_hook=OrderedDict)
        except ValueError:
            return None
    return None


def role_from_content(content: str) -> str | None:
    obj = parse_json_reply(content)
    if isinstance(obj, dict):
        keys = set(obj)
        if "guess" in keys:
            return "decoder"
        if "explanation" in keys:
            return "encoder"
        if "score" in keys:
            return "evaluator"
    return None
