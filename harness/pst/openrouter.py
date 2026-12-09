"""Calls to OpenRouter, and a fake client for dry runs.

What OpenRouter's documentation says, and the few places where this module
follows the documentation instead of the spec, are in docs/openrouter_notes.md.

A result holds what the reply said (text, finish reason, tokens, cost) and what
is needed to reconstruct the call later: the request body with the prompt named
by its sha256, one entry per HTTP request made, and the whole reply body.

The key is never printed, logged, put in an exception message or written
anywhere. Every string that leaves this module, in a result or in a log line,
first goes through a scrubber that removes the key, in case a server or a
library echoes it back. No header is ever part of a result.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
GAMES_DIR = PROJECT_ROOT / "games"

API_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_NAME = "OPENROUTER_API_KEY"

# Retrying: up to 4 tries, waiting 2, 6 and 18 seconds between them.
MAX_TRIES = 4
WAITS_S = (2, 6, 18)
# The spec's list is 408, 429, 500, 502, 503, 504. OpenRouter's reference for
# this call also lists 524 (timed out at the edge) and 529 (provider overloaded).
RETRY_STATUSES = frozenset({408, 429, 500, 502, 503, 504, 524, 529})
# A server may ask for a longer wait in Retry-After. Past this many seconds the
# call gives up instead, so a worker is never parked for an hour.
MAX_RETRY_AFTER_S = 120
# The one 402 that OpenRouter says to wait out; it comes with Retry-After.
IN_FLIGHT_BUDGET = "openrouter_in_flight_budget"

# The values OpenRouter accepts for reasoning.effort.
EFFORTS = ("max", "xhigh", "high", "medium", "low", "minimal", "none")

# After an HTTP 400 that mentions one of these body fields, the call is tried
# once more without it. response_format comes first: leaving it out changes
# nothing about the player, while leaving out reasoning changes the effort.
DROPPABLE_FIELDS = ("response_format", "reasoning")

# The keys of a result, in the order a result holds them. The first ten are
# what the reply said and how the call went; the rest are the call's provenance.
RESULT_KEYS = (
    "text", "finish_reason", "usage", "model_returned", "id",
    "latency_s", "http_status", "attempts", "downgrades", "error",
    "prompt_sha256", "request", "tries",
    "provider", "native_finish_reason", "created", "system_fingerprint", "refusal",
    "raw", "earlier_replies",
)
# The keys of one entry of a result's `tries`.
TRY_KEYS = ("n", "status", "error", "latency_s", "waited_s", "dropped", "response_id")

# A reply body that is not a JSON object is kept as text, cut to this length.
MAX_RAW_TEXT_CHARS = 20_000
# A real reply body is some eight levels of lists and objects deep. One nested
# deeper than this is not read as JSON: it is kept as text, like any other body
# that cannot be read, so that nothing which walks a body can run out of stack.
MAX_BODY_DEPTH = 64

MIN_KEY_LENGTH = 8
HIDDEN = "[key hidden]"
_KEY_SHAPE = re.compile(r"sk-or-v1-[A-Za-z0-9_\-]+")
_MAX_ERROR_CHARS = 500


# ---------------------------------------------------------------- the key

class MissingKeyError(RuntimeError):
    """No OpenRouter key in the environment or in .env."""


def load_key() -> str:
    """The OpenRouter key: the environment variable, else the line in PROJECT_ROOT/.env."""
    key = os.environ.get(KEY_NAME, "").strip()
    if not key:
        key = _key_from_env_file(ENV_FILE)
    if not key:
        raise MissingKeyError(
            f"No OpenRouter key found. Set the environment variable {KEY_NAME}, "
            f"or put a line {KEY_NAME}=... in the file .env in the project folder "
            "(bash tools/set_key.sh does that)."
        )
    return key


def _key_from_env_file(path: Path) -> str:
    """The value of the OPENROUTER_API_KEY=... line, or "" when there is none."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        name, equals, value = line.partition("=")
        if not equals or name.strip() != KEY_NAME:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
        if value:
            return value
    return ""


def _checked_key(key) -> str:
    """The key, stripped. Raises, without showing the key, when it cannot be one."""
    if not isinstance(key, str) or not key.strip():
        raise ValueError("the OpenRouter key is empty")
    key = key.strip()
    if len(key) < MIN_KEY_LENGTH:
        raise ValueError("the OpenRouter key is too short to be a key")
    if not all(33 <= ord(ch) <= 126 for ch in key):
        raise ValueError(
            "the OpenRouter key holds a character that cannot go in an HTTP header "
            "(a space, a line break, or a character outside ASCII)"
        )
    return key


def _scrubber(key: str):
    """A function that removes the key from any string, or from the strings inside a dict or list.

    Inside a dict the names are scrubbed as well as the values: a whole reply
    body is kept in a result, and a server chooses its names.
    """
    def scrub(value):
        if isinstance(value, str):
            return _KEY_SHAPE.sub(HIDDEN, value.replace(key, HIDDEN))
        if isinstance(value, dict):
            return {scrub(name): scrub(item) for name, item in value.items()}
        if isinstance(value, list):
            return [scrub(item) for item in value]
        return value
    return scrub


# ---------------------------------------------------------------- the models config

def load_models_config(path=None) -> dict:
    """configs/models_v0.json, or the file given, as a dict."""
    path = Path(path) if path is not None else PROJECT_ROOT / "configs" / "models_v0.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _models_by_id(models_config) -> dict[str, dict]:
    """The config's model entries by id. Takes the parsed config or the path of its file."""
    if isinstance(models_config, (str, os.PathLike)):
        models_config = load_models_config(models_config)
    return {entry["id"]: entry for entry in models_config["models"]}


def _check_call(models: dict[str, dict], model, effort, max_tokens) -> dict:
    """The model's config entry. Raises ValueError for a call that must not be sent."""
    if model not in models:
        raise ValueError(f"model {model!r} is not in the models config")
    if effort is not None and effort not in EFFORTS:
        raise ValueError(f"effort {effort!r} is not one of {', '.join(EFFORTS)}, or None")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens < 1:
        raise ValueError(f"max_tokens must be a whole number of 1 or more, got {max_tokens!r}")
    return models[model]


def _prompt_sha256(prompt) -> str:
    """sha256 of the prompt text as utf-8, in hex. Raises ValueError for a prompt that is not text."""
    if not isinstance(prompt, str):
        raise ValueError(f"the prompt must be text, got {type(prompt).__name__}")
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def build_body(entry: dict, model: str, prompt: str, effort, max_tokens: int, json_mode: bool) -> dict:
    """The JSON body of one chat completions request."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
    }
    if effort is not None:
        body["reasoning"] = {"effort": effort}
    if entry.get("provider"):
        body["provider"] = dict(entry["provider"])
    if json_mode and entry.get("json_mode"):
        body["response_format"] = {"type": "json_object"}
    return body


def _request_record(body: dict, prompt_sha256: str) -> dict:
    """The request body as a result keeps it: all of it, with the prompt named by its sha256."""
    return {**body, "messages": [{"role": "user", "content_sha256": prompt_sha256}]}


# ---------------------------------------------------------------- results

def _empty_usage() -> dict:
    return {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
            "cost": 0.0, "cost_estimated": True}


def _result(**fields) -> dict:
    """A result with every key of the interface, in RESULT_KEYS order; the keys not given keep their empty value."""
    result = {
        "text": "", "finish_reason": None, "usage": _empty_usage(),
        "model_returned": None, "id": None, "latency_s": 0.0,
        "http_status": None, "attempts": 0, "downgrades": [], "error": None,
        "prompt_sha256": None, "request": None, "tries": [],
        "provider": None, "native_finish_reason": None, "created": None,
        "system_fingerprint": None, "refusal": None,
        "raw": None, "earlier_replies": [],
    }
    unknown = set(fields) - set(result)
    if unknown:
        raise KeyError(f"not a result key: {sorted(unknown)}")
    result.update(fields)
    return result


def _try(n: int, status, error, latency_s: float, waited_s: float, dropped, response_id) -> dict:
    """One entry of a result's `tries`: what one HTTP request brought back, and what came before it."""
    return {"n": n, "status": status, "error": error, "latency_s": latency_s,
            "waited_s": waited_s, "dropped": dropped, "response_id": response_id}


def _whole_number(value) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    if not math.isfinite(value) or value < 0:
        return 0
    return int(value)


def _usage(raw, entry: dict) -> dict:
    """Token counts and cost from a reply's `usage`, whatever shape it has.

    A reply may have no usage, or "usage": null (seen with finish reason
    content_filter): the counts are then zero and the cost is marked estimated.
    """
    raw = raw if isinstance(raw, dict) else {}
    prompt_tokens = _whole_number(raw.get("prompt_tokens"))
    completion_tokens = _whole_number(raw.get("completion_tokens"))
    details = raw.get("completion_tokens_details")
    reasoning_tokens = _whole_number(details.get("reasoning_tokens")) if isinstance(details, dict) else 0

    cost = raw.get("cost")
    stated = isinstance(cost, (int, float)) and not isinstance(cost, bool) and math.isfinite(cost)
    if not stated:
        # Reasoning tokens are already inside completion_tokens, and are billed as output.
        cost = (prompt_tokens * entry["usd_per_m_in"] + completion_tokens * entry["usd_per_m_out"]) / 1_000_000
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "reasoning_tokens": reasoning_tokens,
        "cost": float(cost),
        "cost_estimated": not stated,
    }


def _content_text(content) -> str:
    """Message content as text. It is a string, a list of parts, or null."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part["text"] for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
    return ""


def _first_choice(data) -> dict:
    choices = data.get("choices") if isinstance(data, dict) else None
    if isinstance(choices, list) and choices and isinstance(choices[0], dict):
        return choices[0]
    return {}


def _string_or_none(value):
    return value if isinstance(value, str) else None


def _number_or_none(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return value


# ---------------------------------------------------------------- one exchange

@dataclass
class _Exchange:
    """What one HTTP request brought back."""
    latency_s: float
    status: int | None = None        # None when no HTTP reply arrived
    body_text: str = ""
    data: object = None              # the parsed JSON body, or None
    retry_after_s: float | None = None
    failure: str | None = None       # set when no HTTP reply arrived
    is_network_error: bool = False


# httpx errors that mean "the network or the server let us down; try again".
_NETWORK_ERRORS = (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError, httpx.ProxyError)


def _retry_after_s(header_value) -> float | None:
    """Seconds asked for by a Retry-After header: a number, or an HTTP date. None when unusable."""
    if not header_value:
        return None
    try:
        seconds = float(header_value.strip())
    except ValueError:
        try:
            when = parsedate_to_datetime(header_value)
        except (TypeError, ValueError):
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        seconds = (when - datetime.now(timezone.utc)).total_seconds()
    return seconds if math.isfinite(seconds) and seconds > 0 else None


def _one_line(text: str) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= _MAX_ERROR_CHARS else text[:_MAX_ERROR_CHARS] + "..."


def _error_parts(error) -> tuple[str, int | None, dict]:
    """(message, code, metadata) of an `error` value from a reply body."""
    if not isinstance(error, dict):
        return _one_line(error), None, {}
    code = error.get("code")
    code = code if isinstance(code, int) and not isinstance(code, bool) else None
    metadata = error.get("metadata") if isinstance(error.get("metadata"), dict) else {}
    message = error.get("message")
    return _one_line(message if isinstance(message, str) and message else "no message"), code, metadata


def _failure(exchange: _Exchange) -> tuple[str | None, int | None, dict]:
    """(message, code, metadata) when the exchange failed; (None, None, {}) when it brought an answer.

    `code` is the HTTP status, or, for an error reported inside a 200 reply,
    the code in the body. OpenRouter sends the 200 as soon as a provider accepts
    the request, so a later failure can only be reported inside the body.

    A reply that ended with finish reason content_filter or length is an answer
    here, though its text may be empty: calling again does not change it, and
    the caller decides what such a reply is worth. That holds too when the
    provider also hangs an error on the choice (seen from Google: finish reason
    content_filter, native finish reason SAFETY, and an error 403 "SAFETY" in
    the choice): it is the same block said twice, not a call that failed.
    """
    if exchange.failure is not None:
        return exchange.failure, None, {}

    data = exchange.data
    top_error = data.get("error") if isinstance(data, dict) else None
    choice = _first_choice(data)
    choice_error = choice.get("error")

    if not 200 <= exchange.status <= 299:
        if top_error:
            message, _code, metadata = _error_parts(top_error)
        else:
            message, metadata = _one_line(exchange.body_text) or "no body", {}
        return f"HTTP {exchange.status}: {message}", exchange.status, metadata

    if choice.get("finish_reason") == "content_filter" and not top_error:
        choice_error = None          # the provider's block, said a second time
    if top_error or choice_error or choice.get("finish_reason") == "error":
        message, code, metadata = _error_parts(top_error or choice_error or "the reply ended with finish_reason error")
        shown = code if code is not None else "with no code"
        return f"error {shown} inside an HTTP {exchange.status} reply: {message}", code, metadata

    if not isinstance(data, dict):
        return f"HTTP {exchange.status}, but the reply is not a JSON object: {_one_line(exchange.body_text)}", None, {}
    if not choice:
        return f"HTTP {exchange.status}, but the reply has no choices: {_one_line(exchange.body_text)}", None, {}
    return None, None, {}


def _field_to_drop(code, exchange: _Exchange, body: dict) -> str | None:
    """Only a parameter-validation error can trigger a parameter fallback."""
    if code != 400:
        return None
    if isinstance(exchange.data, dict):
        error = exchange.data.get("error") or _first_choice(exchange.data).get("error")
        message, _, metadata = _error_parts(error)
        detail = metadata.get("raw", "")
        if isinstance(detail, str):
            try:
                detail = json.loads(detail)
            except (ValueError, RecursionError):
                pass
        if isinstance(detail, dict):
            detail = detail.get("error", detail)
        if isinstance(detail, dict):
            detail = " ".join(str(detail.get(k, "")) for k in ("message", "param", "code"))
        parameter = error.get("param", "") if isinstance(error, dict) else ""
        said = f"{message} {parameter} {detail}"
    else:
        said = exchange.body_text
    # A moderation error can link to /guides/reasoning. Its URL and the empty
    # reasoning fields in the response envelope say nothing about parameter support.
    said = re.sub(r"https?://[^\s\"'<>]+", "", said).lower()
    if not re.search(r"unsupported|not supported|does not support|not available|cannot be combined|"
                     r"(?:unknown|unrecognized|invalid)[ _](?:parameter|field|argument|value)", said):
        return None
    for name in DROPPABLE_FIELDS:
        if name in body and re.search(r"\b" + name + r"(?:_effort)?\b", said):
            return name
    return None


def _is_temporary(exchange: _Exchange, code, metadata: dict) -> bool:
    if exchange.failure is not None:
        return exchange.is_network_error
    if code in RETRY_STATUSES:
        return True
    # OpenRouter's Limits page: a 402 for the in-flight spending budget clears
    # by itself and carries Retry-After. No other 402 is worth waiting for.
    return (
        code == 402
        and exchange.retry_after_s is not None
        and metadata.get("limit_source") == IN_FLIGHT_BUDGET
    )


def _response_id(exchange: _Exchange):
    """The reply's `id` (OpenRouter's generation id) when the body states one, else None."""
    return _string_or_none(exchange.data.get("id")) if isinstance(exchange.data, dict) else None


def _deeper_than(value, limit: int) -> bool:
    """True when lists and objects are nested more than `limit` deep. Walks the value without recursion."""
    waiting = [(value, 1)]
    while waiting:
        item, depth = waiting.pop()
        if isinstance(item, (dict, list)):
            if depth > limit:
                return True
            waiting.extend((child, depth + 1) for child in (item.values() if isinstance(item, dict) else item))
    return False


def _raw_body(exchange: _Exchange) -> dict | None:
    """The reply body to keep whole: always a dict, or None when no reply arrived.

    A JSON object is kept as it was parsed. Anything else is kept as
    {"text": the body}, cut to MAX_RAW_TEXT_CHARS: text that is not JSON, JSON
    that is not an object or is nested deeper than MAX_BODY_DEPTH, and an
    object holding NaN or Infinity, which Python reads but which is not JSON
    and would spoil a line of a JSONL file.
    The key was scrubbed before this point, in _post.
    """
    if exchange.status is None:
        return None
    if isinstance(exchange.data, dict):
        try:
            json.dumps(exchange.data, allow_nan=False)
            return exchange.data
        except ValueError:
            pass
    return {"text": exchange.body_text[:MAX_RAW_TEXT_CHARS]}


# ---------------------------------------------------------------- the client

class OpenRouterClient:
    """Sends prompts to OpenRouter's chat completions address.

    `models_config` is configs/models_v0.json as a dict (or the path of the file).
    `transport` is an httpx transport; tests pass httpx.MockTransport.
    One client may be shared by several threads.
    """

    def __init__(self, key, models_config, transport=None):
        self._key = _checked_key(key)
        self._scrub = _scrubber(self._key)
        self._models = _models_by_id(models_config)
        # No cap on connections: the runner decides how many calls are in flight
        # (httpx's own default would hold everything past 100 in a queue).
        self._http = httpx.Client(
            transport=transport,
            limits=httpx.Limits(max_connections=None, max_keepalive_connections=100),
        )
        self._sleep = time.sleep  # tests replace this to skip the waits

    def __repr__(self) -> str:
        return f"OpenRouterClient({len(self._models)} models, key hidden)"

    def close(self) -> None:
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def chat(self, model, prompt, effort, max_tokens, json_mode=True, timeout_s=300) -> dict:
        """One prompt, one reply. Returns a dict with the keys in RESULT_KEYS.

        What the reply said, read from the last reply:
          text, finish_reason, usage, model_returned, id, http_status, and
          latency_s (the seconds the last request took).
        How the call went:
          attempts    how many HTTP requests were made
          downgrades  the body fields dropped after a 400, in order
          error       None, or why the call failed
          tries       one entry per HTTP request, in order: n (from 1), status
                      (None when no reply arrived), error (None for an answer),
                      latency_s, waited_s (the wait before this try), dropped
                      (the body field removed before this try, else None) and
                      response_id (the id in that reply, else None)
        What is needed to reconstruct the call:
          prompt_sha256  sha256 of the prompt text (utf-8)
          request        the JSON body of the last request sent, after any
                         downgrade, with the prompt replaced: `messages` is
                         [{"role": "user", "content_sha256": prompt_sha256}].
                         No header and no key.
          provider, native_finish_reason, created, system_fingerprint, refusal
                         from the last reply when it has them, else None
                         (refusal is the text of message.refusal)
          raw            the whole body of the reply to the last request, as
                         parsed (reasoning, reasoning_details and refusal
                         included), scrubbed of the key. {"text": ...}, at most
                         20,000 characters, when the body is not a JSON object.
                         None when that request got no reply.
          earlier_replies  the bodies of the replies to the requests before the
                         last one (errors the call was tried again after), in
                         order: [{"n": the try, "response_id", "body": kept as
                         raw is}]. Empty when the first request was the last.

        A reply that ends with finish reason content_filter (a provider's
        policy block) or length (the budget went on reasoning) is not an error:
        `error` is None, `text` is empty, and nothing is retried. A
        content_filter reply is that also when its choice carries an error.

        Never raises for an HTTP or network failure: the result then has `error`
        set. Raises ValueError, before anything is sent, for a model that is not
        in the config, an unknown effort level, a bad max_tokens, or a prompt
        that is not text.
        """
        entry = _check_call(self._models, model, effort, max_tokens)
        prompt_sha256 = _prompt_sha256(prompt)
        body = build_body(entry, model, prompt, effort, max_tokens, json_mode)
        strict_parameters = bool(body.get("provider", {}).get("require_parameters"))

        downgrades: list[str] = []
        tries: list[dict] = []
        earlier: list[dict] = []        # the replies that came before the last one, whole
        temporary_failures = 0
        waited_s, dropped = 0.0, None   # what came before the next request
        exchange = None

        while True:
            if exchange is not None and exchange.status is not None:
                # Another request follows: keep the reply this one got, so that no body that arrived is lost.
                earlier.append({"n": len(tries), "response_id": _response_id(exchange), "body": _raw_body(exchange)})
            exchange = self._post(body, timeout_s)
            error, code, metadata = _failure(exchange)
            tries.append(_try(len(tries) + 1, exchange.status, error, exchange.latency_s,
                              waited_s, dropped, _response_id(exchange)))
            waited_s, dropped = 0.0, None
            if error is None:
                break

            # A 400 about a field we can do without: once per field, at once.
            dropped = None if strict_parameters else _field_to_drop(code, exchange, body)
            if dropped:
                del body[dropped]
                downgrades.append(dropped)
                self._log(logging.INFO, f"{model}: {error}; trying once more without {dropped}")
                continue

            # A failure that may pass: wait, then try again, up to MAX_TRIES tries.
            if _is_temporary(exchange, code, metadata):
                temporary_failures += 1
                if temporary_failures < MAX_TRIES:
                    wait_s = exchange.retry_after_s or WAITS_S[temporary_failures - 1]
                    if wait_s <= MAX_RETRY_AFTER_S:
                        self._log(
                            logging.INFO,
                            f"{model}: {error}; try {temporary_failures} of {MAX_TRIES} failed, "
                            f"waiting {wait_s:g} s",
                        )
                        self._sleep(wait_s)
                        waited_s = float(wait_s)
                        continue

            self._log(logging.WARNING, f"{model}: gave up after {len(tries)} request(s): {error}")
            break

        # `body` is the body of the last request sent: a field is only dropped right before another request.
        return self._result_from(exchange, entry, error, downgrades, tries, _request_record(body, prompt_sha256),
                                 earlier)

    def _result_from(self, exchange: _Exchange, entry: dict, error, downgrades: list[str],
                     tries: list[dict], request: dict, earlier: list[dict]) -> dict:
        """The result of the last exchange, read from whatever the reply holds, with the key scrubbed."""
        data = exchange.data if isinstance(exchange.data, dict) else {}
        choice = _first_choice(data)
        message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
        return self._scrub(_result(
            text=_content_text(message.get("content")),
            finish_reason=_string_or_none(choice.get("finish_reason")),
            usage=_usage(data.get("usage"), entry),
            model_returned=_string_or_none(data.get("model")),
            id=_string_or_none(data.get("id")),
            latency_s=exchange.latency_s,
            http_status=exchange.status,
            attempts=len(tries),
            downgrades=downgrades,
            error=error,
            prompt_sha256=request["messages"][0]["content_sha256"],
            request=request,
            tries=tries,
            provider=_string_or_none(data.get("provider")),
            native_finish_reason=_string_or_none(choice.get("native_finish_reason")),
            created=_number_or_none(data.get("created")),
            system_fingerprint=_string_or_none(data.get("system_fingerprint")),
            refusal=_string_or_none(message.get("refusal")),
            raw=_raw_body(exchange),
            earlier_replies=earlier,
        ))

    def _post(self, body: dict, timeout_s) -> _Exchange:
        """One HTTP request. Never raises; a failure to get any reply is described in `failure`.

        The key is scrubbed from the reply and from any exception text here, at
        the door, before anything is cut to length or looked at: from the body
        text, and again from the parsed body, where a key written with JSON
        escapes would otherwise come back to life. A body that is not JSON, or
        is nested deeper than MAX_BODY_DEPTH, has `data` None and is kept as text.
        """
        started = time.monotonic()
        try:
            response = self._http.post(
                API_URL,
                content=json.dumps(body).encode("utf-8"),
                headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
                timeout=timeout_s,
            )
            body_text = self._scrub(response.text)
        except _NETWORK_ERRORS as exc:
            return _Exchange(
                latency_s=_elapsed(started),
                failure=_one_line(self._scrub(f"network error: {type(exc).__name__}: {exc}")),
                is_network_error=True,
            )
        except Exception as exc:  # whatever went wrong, its text is scrubbed and returned, not raised
            return _Exchange(
                latency_s=_elapsed(started),
                failure=_one_line(self._scrub(f"the request could not be made: {type(exc).__name__}: {exc}")),
            )

        try:
            data = json.loads(body_text)
        except (ValueError, RecursionError):      # not JSON, or nested too deep for the parser
            data = None
        data = None if _deeper_than(data, MAX_BODY_DEPTH) else self._scrub(data)
        return _Exchange(
            latency_s=_elapsed(started),
            status=response.status_code,
            body_text=body_text,
            data=data,
            retry_after_s=_retry_after_s(response.headers.get("Retry-After")),
        )

    def _log(self, level: int, message: str) -> None:
        log.log(level, "%s", self._scrub(message))


def _elapsed(started: float) -> float:
    return round(time.monotonic() - started, 3)


# ---------------------------------------------------------------- the fake client

FAKE_SCORES = (0, 0.5, 1, 1.5, 2, 2.5, 3)
FAKE_PROVIDER = "fake"
# The `created` of every fake reply: 2026-11-16 00:00:00 UTC. A fixed number,
# not the clock, so that the same call always gives the same result.
FAKE_CREATED = 1794787200
# What a script may set in a fake reply (see FakeClient).
SCRIPT_KEYS = frozenset({"text", "finish_reason", "refusal", "error", "http_status", "cost"})
# The provider's own word for a finish reason, where the sample showed it differs.
_FAKE_NATIVE_FINISH = {"content_filter": "refusal"}
_FAKE_EXPLANATION_WORDS = 24
_FAKE_SENTENCE_WORDS = 6
# Up to eight chunks of the explanation in a row, none of them holding a quotation mark.
_QUOTABLE = re.compile(r'[^\s"“”]+(?: [^\s"“”]+){0,7}')


class FakeClient:
    """Stands in for OpenRouterClient in dry runs: no network, no cost, the same reply every time.

    It works out which of the three prompts it was given and answers with the
    JSON object that prompt asks for. The result has the keys of a real one;
    `id` is "fake-" and 12 hex characters, `provider` is "fake", and `raw` is a
    body shaped like OpenRouter's. It makes one request per call, so
    `earlier_replies` is always empty. `calls` counts the calls made.

    `script`, for tests, is a function (model, prompt, effort) -> None or a
    dict. None means the normal reply. A dict changes it, with any of:
      text           the reply's text
      finish_reason  e.g. "content_filter" or "length"
      refusal        the text of message.refusal
      error          the result's error, as from a failed call
      http_status    the status; None means no reply arrived (raw is then None)
      cost           the dollars the reply reports
    Each key changes only its own field, with one exception: a reply that is
    not a normal answer (an error, a refusal, a finish reason other than
    "stop", a status outside 200 to 299) has an empty text unless the script
    gives one. A status that means failure gets an error text if none is given.
    The script is called from the caller's thread, once per call.
    """

    def __init__(self, models_config, script=None):
        self._models = _models_by_id(models_config)
        self._script = script
        self._lock = threading.Lock()
        self._words_by_game_name: dict[str, list[str]] | None = None
        self.calls = 0

    def chat(self, model, prompt, effort, max_tokens, json_mode=True, timeout_s=300) -> dict:
        entry = _check_call(self._models, model, effort, max_tokens)
        prompt_sha256 = _prompt_sha256(prompt)
        scripted = self._scripted(model, prompt, effort)
        with self._lock:
            self.calls += 1

        digest = hashlib.sha256(f"{model}\n{effort}\n{prompt}".encode("utf-8")).digest()
        status = scripted.get("http_status", 200)
        answered = status is not None
        if "text" in scripted:
            text, error = scripted["text"], None
        elif _is_special(scripted):
            text, error = "", None
        else:
            text, error = self._reply(prompt, digest)
        error = scripted.get("error", error)
        if error is None and not answered:
            error = "FakeClient: the script says no reply arrived"
        elif error is None and not 200 <= status <= 299:
            error = f"HTTP {status}: FakeClient: the script says so"

        finish_reason = scripted.get("finish_reason", "stop" if error is None else None)
        native_finish_reason = _FAKE_NATIVE_FINISH.get(finish_reason, finish_reason)
        refusal = scripted.get("refusal")
        usage = _empty_usage()
        if answered:
            usage.update(prompt_tokens=len(prompt) // 4, completion_tokens=len(text) // 4, cost_estimated=False)
        if scripted.get("cost") is not None:
            usage.update(cost=float(scripted["cost"]), cost_estimated=False)

        reply_id = "fake-" + digest.hex()[:12] if answered else None
        raw = None
        if answered:
            raw = _fake_body(reply_id, model, status, text, finish_reason, native_finish_reason, refusal, usage, error)
        return _result(
            text=text,
            finish_reason=finish_reason,
            usage=usage,
            model_returned=model if answered else None,
            id=reply_id,
            latency_s=0.0,
            http_status=status,
            attempts=1,
            downgrades=[],
            error=error,
            prompt_sha256=prompt_sha256,
            request=_request_record(build_body(entry, model, prompt, effort, max_tokens, json_mode), prompt_sha256),
            tries=[_try(1, status, error, 0.0, 0.0, None, reply_id)],
            provider=FAKE_PROVIDER if answered else None,
            native_finish_reason=native_finish_reason,
            created=FAKE_CREATED if answered else None,
            system_fingerprint=None,
            refusal=refusal,
            raw=raw,
        )

    def _scripted(self, model, prompt, effort) -> dict:
        """What the script says about this call: {} for the normal reply. Raises ValueError for a bad script reply."""
        scripted = self._script(model, prompt, effort) if self._script is not None else None
        if scripted is None:
            return {}
        if not isinstance(scripted, dict):
            raise ValueError(f"FakeClient: the script must return None or a dict, got {type(scripted).__name__}")
        unknown = set(scripted) - SCRIPT_KEYS
        if unknown:
            raise ValueError(f"FakeClient: the script may not set {sorted(unknown)}; it may set {sorted(SCRIPT_KEYS)}")
        if not isinstance(scripted.get("text", ""), str):
            raise ValueError("FakeClient: the script's text must be a string")
        return scripted

    def _reply(self, prompt: str, digest: bytes) -> tuple[str, str | None]:
        """(reply text, None), or ("", what is wrong with the prompt)."""
        kind = which_prompt(prompt)
        if kind == "evaluator":
            score = FAKE_SCORES[digest[0] % len(FAKE_SCORES)]
            return json.dumps({"score": score, "why": "Dry-run reply: the score is made up."}), None
        if kind == "decoder":
            return _fake_decoding(prompt, digest), None
        if kind == "encoder":
            words = self._game_words(prompt)
            if not words:
                return "", "FakeClient: the encoder prompt does not name a game found in games/"
            return json.dumps({"explanation": _fake_explanation(words, digest)}), None
        return "", "FakeClient: this is not an encoder, decoder or evaluator prompt"

    def _game_words(self, prompt: str) -> list[str]:
        """The words of the game named in the prompt's first line; [] when there is no such game."""
        named = re.match(r"\s*You are playing (.+?)\.\s*$", prompt.split("\n", 1)[0])
        if not named:
            return []
        with self._lock:
            if self._words_by_game_name is None:
                self._words_by_game_name = _load_game_words()
            return self._words_by_game_name.get(named.group(1), [])


def _is_special(scripted: dict) -> bool:
    """True when the scripted reply is not a normal answer, and so has no text unless the script gives one."""
    status = scripted.get("http_status", 200)
    return (
        scripted.get("error") is not None
        or scripted.get("refusal") is not None
        or scripted.get("finish_reason", "stop") not in ("stop", None)
        or status is None
        or not 200 <= status <= 299
    )


def _fake_body(reply_id, model, status, text, finish_reason, native_finish_reason, refusal, usage, error) -> dict:
    """A reply body shaped like OpenRouter's, holding what the fake result holds.

    A failed call keeps the same shape and gains an `error`, as OpenRouter's
    replies do when a provider fails after the 200 was sent.
    """
    body = {
        "id": reply_id,
        "object": "chat.completion",
        "created": FAKE_CREATED,
        "model": model,
        "provider": FAKE_PROVIDER,
        "system_fingerprint": None,
        "choices": [{
            "index": 0,
            "finish_reason": finish_reason,
            "native_finish_reason": native_finish_reason,
            "message": {"role": "assistant", "content": text, "refusal": refusal, "reasoning": None},
        }],
        "usage": {
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "total_tokens": usage["prompt_tokens"] + usage["completion_tokens"],
            "cost": usage["cost"],
            "completion_tokens_details": {"reasoning_tokens": usage["reasoning_tokens"]},
        },
    }
    if error is not None:
        body["error"] = {"code": status if status >= 400 else 400, "message": error}
    return body


def which_prompt(prompt: str) -> str | None:
    """"encoder", "decoder" or "evaluator", by the labelled line each template ends with.

    The evaluator is looked for first: its guess is free text and could hold the
    other labels. A secret is one line and an explanation is lower case, so
    neither can hold a label that starts a line in capitals.
    """
    text = "\n" + prompt
    if "\nGUESS:" in text and "\nSECRET:" in text:
        return "evaluator"
    if "\nEXPLANATION:" in text:
        return "decoder"
    if "\nSECRET (" in text:
        return "encoder"
    return None


def _load_game_words() -> dict[str, list[str]]:
    """Game name -> its words, read from the JSON files in games/."""
    words_by_name = {}
    for path in sorted(GAMES_DIR.glob("*.json")):
        game = json.loads(path.read_text(encoding="utf-8"))
        words_by_name[game["name"]] = [word for words in game["words"].values() for word in words]
    return words_by_name


def _fake_explanation(words: list[str], digest: bytes) -> str:
    """A fixed number of the game's words, picked by the digest, in short sentences."""
    picked = [words[digest[i % len(digest)] % len(words)] for i in range(_FAKE_EXPLANATION_WORDS)]
    sentences = [
        " ".join(picked[start:start + _FAKE_SENTENCE_WORDS])
        for start in range(0, len(picked), _FAKE_SENTENCE_WORDS)
    ]
    return ". ".join(sentences) + "."


def _fake_decoding(prompt: str, digest: bytes) -> str:
    """A guess and a reasoning that quotes the start of the explanation, word for word."""
    after_label = ("\n" + prompt).rsplit("\nEXPLANATION:", 1)[1]
    explanation = after_label.split("\n", 1)[0].strip()
    guess = "fake guess " + digest.hex()[:8]
    passage = _QUOTABLE.search(explanation)
    if passage:
        reasoning = (
            f'Dry-run reply, not a model\'s. The explanation says "{passage.group(0)}", '
            f"which I take to point at {guess}. I considered no other answer."
        )
    else:
        reasoning = "Dry-run reply, not a model's. The explanation holds nothing to quote."
    return json.dumps({"guess": guess, "reasoning": reasoning})
