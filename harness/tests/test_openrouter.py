"""Tests for pst/openrouter.py. A stub transport answers every request; nothing touches the network.

The keys used here are made up, and are put together at run time so that no
key-shaped text sits in the file.
"""
import copy
import hashlib
import inspect
import json
import logging
import re
import socket
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest

from pst import openrouter
from pst.openrouter import FakeClient, MissingKeyError, OpenRouterClient, load_key

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((PROJECT_ROOT / "configs" / "models_v0.json").read_text(encoding="utf-8"))

SHAPED_KEY = "sk-or-v1-" + "fake0123" * 8           # looks like an OpenRouter key
PLAIN_KEY = "not-a-real-key-" + "0123456789" * 3    # does not

FABLE = "anthropic/claude-fable-5.2"   # 8 dollars per million in, 40 out
PROMPT = "Say thing."
URL = "https://openrouter.ai/api/v1/chat/completions"


@pytest.fixture(autouse=True)
def sealed_off(monkeypatch, tmp_path):
    """No test may see a real key or reach the network."""
    monkeypatch.delenv(openrouter.KEY_NAME, raising=False)
    monkeypatch.setattr(openrouter, "ENV_FILE", tmp_path / ".env")  # does not exist unless a test writes it

    def no_network(*args, **kwargs):
        raise AssertionError("a test tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)


# ---------------------------------------------------------------- the stub transport

def reply(status=200, body=None, headers=None):
    """What the stub should answer: a status, a JSON body (or plain text), headers."""
    return {"status": status, "body": body, "headers": headers or {}}


def good(text='{"explanation": "thing"}', **changes):
    body = {
        "id": "gen-1",
        "model": FABLE,
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
            "completion_tokens_details": {"reasoning_tokens": 20},
            "cost": 0.0123,
        },
    }
    body.update(changes)
    return reply(200, body)


def bad(status, message="no", metadata=None, headers=None):
    error = {"code": status, "message": message}
    if metadata is not None:
        error["metadata"] = metadata
    return reply(status, {"error": error}, headers)


class Stub:
    """Answers requests from a list, in order (the last answer repeats), and keeps the requests."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        answer = self.replies[min(len(self.requests), len(self.replies)) - 1]
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer["body"], str):
            return httpx.Response(answer["status"], text=answer["body"], headers=answer["headers"])
        return httpx.Response(answer["status"], json=answer["body"], headers=answer["headers"])

    @property
    def bodies(self):
        return [json.loads(request.content) for request in self.requests]


def make_client(*replies, key=SHAPED_KEY, config=CONFIG):
    """A client on a stub transport, the stub, and the list its waits are written to."""
    stub = Stub(*replies)
    client = OpenRouterClient(key, config, transport=httpx.MockTransport(stub))
    waits = []
    client._sleep = waits.append
    return client, stub, waits


def chat(client, model=FABLE, effort="low", max_tokens=8000, **more):
    return client.chat(model, PROMPT, effort, max_tokens, **more)


# ---------------------------------------------------------------- the request

def test_request_body_for_a_model_and_level():
    client, stub, _ = make_client(good())
    chat(client, FABLE, "low", 8000)
    assert stub.bodies == [{
        "model": FABLE,
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": 8000,
        "reasoning": {"effort": "low"},
        "response_format": {"type": "json_object"},
    }]


def test_request_goes_to_chat_completions_with_only_the_two_headers_we_set():
    client, stub, _ = make_client(good())
    chat(client)
    request = stub.requests[0]
    assert request.method == "POST"
    assert str(request.url) == URL
    assert request.headers["authorization"] == f"Bearer {SHAPED_KEY}"
    assert request.headers["content-type"] == "application/json"
    # Everything else is what httpx adds by itself; none of it names the user or the project.
    names = {name.lower() for name in request.headers}
    assert names <= {"host", "accept", "accept-encoding", "connection", "user-agent",
                     "content-length", "content-type", "authorization"}
    assert request.headers["user-agent"].startswith("python-httpx/")
    for name in ("http-referer", "referer", "x-title", "x-openrouter-title", "x-openrouter-categories"):
        assert name not in names


def test_no_reasoning_field_when_effort_is_none():
    client, stub, _ = make_client(good())
    chat(client, effort=None)
    assert "reasoning" not in stub.bodies[0]
    assert stub.bodies[0]["response_format"] == {"type": "json_object"}


def test_no_response_format_when_json_mode_is_off():
    client, stub, _ = make_client(good())
    chat(client, json_mode=False)
    assert "response_format" not in stub.bodies[0]
    assert stub.bodies[0]["reasoning"] == {"effort": "low"}


def test_no_response_format_when_the_config_says_the_model_has_no_json_mode():
    config = copy.deepcopy(CONFIG)
    next(m for m in config["models"] if m["id"] == FABLE)["json_mode"] = False
    client, stub, _ = make_client(good(), config=config)
    chat(client, json_mode=True)
    assert "response_format" not in stub.bodies[0]


def test_every_player_in_the_config_gets_its_model_and_level():
    for entry in CONFIG["models"]:
        for effort in entry["efforts"]:
            client, stub, _ = make_client(good())
            result = chat(client, entry["id"], effort, 8000)
            assert result["error"] is None
            body = stub.bodies[0]
            assert body["model"] == entry["id"]
            assert body["reasoning"] == {"effort": effort}
            assert ("response_format" in body) == entry["json_mode"]


def test_the_evaluator_in_the_config_can_be_called():
    evaluator = CONFIG["evaluator"]
    client, stub, _ = make_client(good())
    chat(client, evaluator["model"], evaluator["effort"], 6000)
    assert stub.bodies[0]["model"] == evaluator["model"]
    assert stub.bodies[0]["reasoning"] == {"effort": evaluator["effort"]}
    assert stub.bodies[0]["max_tokens"] == 6000


def test_timeout_is_passed_to_the_request():
    client, stub, _ = make_client(good())
    chat(client, timeout_s=12)
    assert stub.requests[0].extensions["timeout"] == {"connect": 12, "read": 12, "write": 12, "pool": 12}
    chat(client)
    assert stub.requests[1].extensions["timeout"]["read"] == 300


def test_the_config_may_be_given_as_a_path():
    client = OpenRouterClient(SHAPED_KEY, PROJECT_ROOT / "configs" / "models_v0.json",
                              transport=httpx.MockTransport(Stub(good())))
    assert chat(client)["error"] is None


@pytest.mark.parametrize("model, effort, max_tokens", [
    ("no-such/model", "low", 8000),
    (FABLE + ":batch", "low", 8000),   # batch entries are not served by this address
    (FABLE, "lowest", 8000),
    (FABLE, "low", 0),
    (FABLE, "low", None),
    (FABLE, "low", True),
])
def test_a_call_that_must_not_be_sent_raises_before_any_request(model, effort, max_tokens):
    client, stub, _ = make_client(good())
    with pytest.raises(ValueError):
        client.chat(model, PROMPT, effort, max_tokens)
    assert stub.requests == []


# ---------------------------------------------------------------- reading the reply

def test_a_good_reply():
    client, stub, waits = make_client(good('{"explanation": "big thing"}'))
    result = chat(client)
    assert set(result) == set(openrouter.RESULT_KEYS) == {
        "text", "finish_reason", "usage", "model_returned", "id",
        "latency_s", "http_status", "attempts", "downgrades", "error",
        "prompt_sha256", "request", "tries",
        "provider", "native_finish_reason", "created", "system_fingerprint", "refusal",
        "raw", "earlier_replies",
    }
    assert list(result) == list(openrouter.RESULT_KEYS)
    assert result["earlier_replies"] == []              # one request, so no reply came before the last
    assert result["text"] == '{"explanation": "big thing"}'
    assert result["finish_reason"] == "stop"
    assert result["usage"] == {
        "prompt_tokens": 100, "completion_tokens": 50, "reasoning_tokens": 20,
        "cost": 0.0123, "cost_estimated": False,
    }
    assert result["model_returned"] == FABLE
    assert result["id"] == "gen-1"
    assert result["http_status"] == 200
    assert result["attempts"] == 1
    assert result["downgrades"] == []
    assert result["error"] is None
    assert isinstance(result["latency_s"], float) and result["latency_s"] >= 0
    assert waits == []
    json.dumps(result)  # a result must go into a JSONL log as it is


def test_cost_is_estimated_from_the_config_prices_when_the_reply_has_none():
    usage = {"prompt_tokens": 1000, "completion_tokens": 2000, "completion_tokens_details": {"reasoning_tokens": 1500}}
    client, _, _ = make_client(good(usage=usage))
    result = chat(client)
    # 1000 in at 8 dollars per million, 2000 out at 40. Reasoning tokens are part of the 2000.
    assert result["usage"]["cost"] == pytest.approx(0.008 + 0.080)
    assert result["usage"]["cost_estimated"] is True
    assert result["usage"]["reasoning_tokens"] == 1500


@pytest.mark.parametrize("cost", [None, "0.01", True, float("nan")])
def test_a_cost_that_is_not_a_number_is_estimated(cost):
    body = good()["body"]
    body["usage"]["cost"] = cost
    # NaN is not JSON; send the body as text the way a sloppy server would.
    client, _, _ = make_client(reply(200, json.dumps(body)))
    result = chat(client)
    assert result["usage"]["cost"] == pytest.approx((100 * 8 + 50 * 40) / 1_000_000)
    assert result["usage"]["cost_estimated"] is True


def test_a_stated_cost_of_zero_is_kept():
    client, _, _ = make_client(good(usage={"prompt_tokens": 10, "completion_tokens": 5, "cost": 0}))
    result = chat(client)
    assert result["usage"]["cost"] == 0.0
    assert result["usage"]["cost_estimated"] is False


@pytest.mark.parametrize("usage", [
    {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.5},
    {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.5, "completion_tokens_details": None},
    {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.5, "completion_tokens_details": {}},
    {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.5, "completion_tokens_details": {"reasoning_tokens": None}},
])
def test_reasoning_tokens_are_zero_when_absent(usage):
    client, _, _ = make_client(good(usage=usage))
    assert chat(client)["usage"]["reasoning_tokens"] == 0


def test_content_may_be_null_or_a_list_of_parts():
    parts = [{"type": "text", "text": "a"}, {"type": "image_url"}, {"type": "text", "text": "b"}]
    for content, text in [(None, ""), (parts, "ab"), ("plain", "plain")]:
        choice = {"finish_reason": "stop", "message": {"role": "assistant", "content": content}}
        client, _, _ = make_client(good(choices=[choice]))
        result = chat(client)
        assert result["text"] == text
        assert result["error"] is None


def test_reasoning_that_used_the_whole_budget_is_an_empty_reply_not_an_error():
    choice = {"finish_reason": "length", "message": {"role": "assistant", "content": None}}
    usage = {"prompt_tokens": 100, "completion_tokens": 8000, "completion_tokens_details": {"reasoning_tokens": 8000}}
    client, stub, waits = make_client(good(choices=[choice], usage=usage))
    result = chat(client)
    assert (result["text"], result["finish_reason"], result["error"]) == ("", "length", None)
    assert result["usage"]["reasoning_tokens"] == 8000
    assert len(stub.requests) == 1 and waits == []   # the documentation says a retry does not help


@pytest.mark.parametrize("body", [
    {"choices": []},
    {"choices": [None]},
    {"choices": [{}]},
    {"choices": "x"},
    {"id": "gen-1"},
    [1, 2],
    "just text",
    "",
    7,
])
def test_a_200_that_is_not_a_chat_completion_is_an_error_and_is_not_retried(body):
    text = body if isinstance(body, str) else json.dumps(body)
    client, stub, waits = make_client(reply(200, text))
    result = chat(client)
    assert result["error"]
    assert result["http_status"] == 200
    assert result["text"] == ""
    assert result["usage"] == {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
                               "cost": 0.0, "cost_estimated": True}
    assert len(stub.requests) == 1 and waits == []


@pytest.mark.parametrize("body", [
    {"choices": [{"message": None, "finish_reason": "stop"}]},
    {"choices": [{"message": {"content": 5}, "finish_reason": 9}], "usage": "x", "model": 3, "id": None},
    {"choices": [{"message": {"content": "ok"}}], "usage": {"prompt_tokens": "many", "completion_tokens": -4}},
])
def test_odd_shapes_in_a_reply_never_raise(body):
    client, _, _ = make_client(reply(200, body))
    result = chat(client)
    assert set(result) == set(openrouter.RESULT_KEYS)
    assert result["error"] is None
    assert result["usage"]["prompt_tokens"] == 0 and result["usage"]["completion_tokens"] == 0
    json.dumps(result)


# ---------------------------------------------------------------- what a result keeps of the call

PROMPT_SHA = hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()
HASHED_MESSAGES = [{"role": "user", "content_sha256": PROMPT_SHA}]
NEW_REPLY_FIELDS = ("provider", "native_finish_reason", "created", "system_fingerprint", "refusal")
NO_USAGE = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0, "cost": 0.0, "cost_estimated": True}


def full(text='{"guess": "sand", "reasoning": "x"}', **changes):
    """A whole reply body with every field OpenRouter sent in the paid sample, reasoning included."""
    body = {
        "id": "gen-1794871637-abcDEFghi",
        "object": "chat.completion",
        "created": 1794871637,
        "model": FABLE,
        "provider": "Anthropic",
        "system_fingerprint": "fp_1",
        "service_tier": "default",
        "choices": [{
            "index": 0,
            "logprobs": None,
            "finish_reason": "stop",
            "native_finish_reason": "end_turn",
            "message": {
                "role": "assistant",
                "content": text,
                "refusal": None,
                "reasoning": "I think it is sand.",
                "reasoning_details": [{"type": "reasoning.text", "text": "I think it is sand.", "index": 0}],
            },
        }],
        "usage": {
            "prompt_tokens": 1200, "completion_tokens": 90, "total_tokens": 1290, "cost": 0.0132, "is_byok": False,
            "completion_tokens_details": {"reasoning_tokens": 40, "image_tokens": 0, "audio_tokens": 0},
        },
    }
    body.update(changes)
    return reply(200, body)


def filtered(refusal="Blocked under the provider's usage policy.", **changes):
    """A provider's policy block, shaped like the bodies in runs/replay-20261116/replays.jsonl."""
    body = {
        "id": "gen-1794871637-e11hLFyHoUdAaz06x87H",
        "object": "chat.completion",
        "created": 1794871637,
        "model": FABLE,
        "provider": "Anthropic",
        "system_fingerprint": None,
        "service_tier": "default",
        "choices": [{
            "index": 0,
            "logprobs": None,
            "finish_reason": "content_filter",
            "native_finish_reason": "refusal",
            "message": {"role": "assistant", "content": None, "refusal": refusal, "reasoning": None},
        }],
        "usage": {
            "prompt_tokens": 1002, "completion_tokens": 0, "total_tokens": 1002, "cost": 0.01002, "is_byok": False,
            "prompt_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0, "audio_tokens": 0, "video_tokens": 0},
            "cost_details": {"upstream_inference_cost": 0.01002, "upstream_inference_prompt_cost": 0.01002,
                             "upstream_inference_completions_cost": 0},
            "completion_tokens_details": {"reasoning_tokens": 0, "image_tokens": 0, "audio_tokens": 0},
        },
    }
    body.update(changes)
    return reply(200, body)


def test_prompt_sha256_is_the_sha256_of_the_prompt_as_utf8():
    prompt = "Say thing: café, 東京, “quoted”.\n"
    client, stub, _ = make_client(good())
    result = client.chat(FABLE, prompt, "low", 8000)
    assert result["prompt_sha256"] == hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    assert result["request"]["messages"] == [{"role": "user", "content_sha256": result["prompt_sha256"]}]
    assert stub.bodies[0]["messages"] == [{"role": "user", "content": prompt}]   # the prompt itself was sent


@pytest.mark.parametrize("prompt", [None, 5, b"Say thing.", ["Say thing."]])
def test_a_prompt_that_is_not_text_raises_before_any_request(prompt):
    client, stub, _ = make_client(good())
    with pytest.raises(ValueError):
        client.chat(FABLE, prompt, "low", 8000)
    with pytest.raises(ValueError):
        FakeClient(CONFIG).chat(FABLE, prompt, "low", 8000)
    assert stub.requests == []


def test_request_is_the_body_sent_with_the_prompt_replaced_by_its_sha256():
    client, stub, _ = make_client(good())
    result = chat(client, FABLE, "low", 8000)
    assert result["prompt_sha256"] == PROMPT_SHA
    assert result["request"] == {
        "model": FABLE,
        "messages": HASHED_MESSAGES,
        "max_tokens": 8000,
        "reasoning": {"effort": "low"},
        "response_format": {"type": "json_object"},
    }
    assert result["request"] == {**stub.bodies[0], "messages": HASHED_MESSAGES}
    assert list(result["request"]) == list(stub.bodies[0])   # the fields in the order they were sent
    assert PROMPT not in json.dumps(result["request"])


def test_request_follows_the_arguments_of_the_call():
    client, stub, _ = make_client(good())
    result = chat(client, effort=None, max_tokens=123, json_mode=False)
    assert result["request"] == {"model": FABLE, "messages": HASHED_MESSAGES, "max_tokens": 123}


def test_request_is_the_last_body_sent_after_any_downgrade():
    client, stub, _ = make_client(
        bad(400, "reasoning cannot be combined with response_format"),
        bad(400, "reasoning is not available"),
        good(),
    )
    result = chat(client)
    assert result["request"] == {"model": FABLE, "messages": HASHED_MESSAGES, "max_tokens": 8000}
    assert result["request"] == {**stub.bodies[-1], "messages": HASHED_MESSAGES}

    # The same when the call fails after the downgrade.
    client, stub, _ = make_client(bad(400, "response_format is not supported"))
    result = chat(client)
    assert result["error"] and len(stub.bodies) == 2
    assert result["request"] == {**stub.bodies[-1], "messages": HASHED_MESSAGES}
    assert "response_format" not in result["request"] and result["request"]["reasoning"] == {"effort": "low"}


@pytest.mark.parametrize("replies", [
    [good()], [bad(401, "User not found")], [httpx.ConnectError("down")], [RuntimeError("broke")],
], ids=["good", "401", "network", "other"])
def test_request_never_holds_a_header_or_the_key(replies):
    client, stub, _ = make_client(*replies)
    result = chat(client)
    assert set(result["request"]) == {"model", "messages", "max_tokens", "reasoning", "response_format"}
    assert set(result["request"]["messages"][0]) == {"role", "content_sha256"}
    for text in strings_in(result):
        assert SHAPED_KEY not in text
        assert "authorization" not in text.lower() and "bearer" not in text.lower()


def test_tries_has_one_entry_for_a_call_that_worked_at_once():
    client, _, _ = make_client(good())
    result = chat(client)
    assert result["tries"] == [{
        "n": 1, "status": 200, "error": None, "latency_s": result["latency_s"],
        "waited_s": 0.0, "dropped": None, "response_id": "gen-1",
    }]
    assert list(result["tries"][0]) == list(openrouter.TRY_KEYS) == [
        "n", "status", "error", "latency_s", "waited_s", "dropped", "response_id",
    ]


def test_tries_lists_every_request_with_its_wait_and_its_error():
    client, stub, waits = make_client(
        bad(429, "slow down", headers={"Retry-After": "7"}),
        reply(502, "<html>Bad gateway</html>"),
        httpx.ConnectError("down"),
        good(id="gen-4"),
    )
    result = chat(client)
    tries = result["tries"]
    assert result["error"] is None
    assert [entry["n"] for entry in tries] == [1, 2, 3, 4]
    assert [entry["status"] for entry in tries] == [429, 502, None, 200]
    assert [entry["waited_s"] for entry in tries] == [0.0, 7.0, 6.0, 18.0]   # the wait BEFORE each try
    assert waits == [7, 6, 18]
    assert tries[0]["error"] == "HTTP 429: slow down"
    assert tries[1]["error"] == "HTTP 502: <html>Bad gateway</html>"
    assert tries[2]["error"].startswith("network error: ConnectError")
    assert tries[3]["error"] is None
    assert [entry["response_id"] for entry in tries] == [None, None, None, "gen-4"]
    assert [entry["dropped"] for entry in tries] == [None, None, None, None]
    assert all(isinstance(entry["latency_s"], float) and entry["latency_s"] >= 0 for entry in tries)
    assert all(isinstance(entry["waited_s"], float) for entry in tries)
    assert result["attempts"] == len(tries) == len(stub.requests) == 4
    assert result["latency_s"] == tries[-1]["latency_s"]


def test_tries_names_the_field_dropped_before_a_try():
    client, stub, waits = make_client(
        bad(429), bad(400, "response_format unsupported"), bad(400, "reasoning is not available"), good(),
    )
    result = chat(client)
    assert [entry["status"] for entry in result["tries"]] == [429, 400, 400, 200]
    assert [entry["dropped"] for entry in result["tries"]] == [None, None, "response_format", "reasoning"]
    assert [entry["waited_s"] for entry in result["tries"]] == [0.0, 2.0, 0.0, 0.0]
    assert result["downgrades"] == ["response_format", "reasoning"]
    # Each try's body lacks exactly what the entries up to it say was dropped.
    assert ["response_format" in body for body in stub.bodies] == [True, True, False, False]
    assert ["reasoning" in body for body in stub.bodies] == [True, True, True, False]


def test_tries_of_a_call_that_gave_up():
    client, stub, waits = make_client(bad(503, "try later"))
    result = chat(client)
    assert len(result["tries"]) == result["attempts"] == 4
    assert all(entry["status"] == 503 and entry["error"] == "HTTP 503: try later" for entry in result["tries"])
    assert [entry["waited_s"] for entry in result["tries"]] == [0.0, 2.0, 6.0, 18.0]
    assert result["error"] == result["tries"][-1]["error"]


def test_tries_keeps_the_id_of_a_reply_that_failed_inside_a_200():
    client, _, _ = make_client(
        reply(200, {"id": "gen-a", "error": {"code": 502, "message": "provider down"}}),
        good(id="gen-b"),
    )
    result = chat(client)
    assert [entry["response_id"] for entry in result["tries"]] == ["gen-a", "gen-b"]
    assert result["tries"][0]["status"] == 200
    assert result["tries"][0]["error"] == "error 502 inside an HTTP 200 reply: provider down"
    assert result["id"] == "gen-b"


def test_provider_finish_and_time_come_from_the_reply():
    client, _, _ = make_client(full())
    result = chat(client)
    assert result["provider"] == "Anthropic"
    assert result["native_finish_reason"] == "end_turn"
    assert result["created"] == 1794871637
    assert result["system_fingerprint"] == "fp_1"
    assert result["refusal"] is None
    assert result["usage"]["reasoning_tokens"] == 40


def test_the_new_reply_fields_are_null_when_the_reply_does_not_have_them():
    client, _, _ = make_client(good())   # the short body: it has none of them
    result = chat(client)
    assert [result[name] for name in NEW_REPLY_FIELDS] == [None] * 5
    assert result["error"] is None


def test_new_reply_fields_of_an_odd_type_are_null_and_never_raise():
    body = full()["body"]
    body.update(provider=5, created="yesterday", system_fingerprint=["x"])
    body["choices"][0]["native_finish_reason"] = 7
    body["choices"][0]["message"]["refusal"] = {"why": "x"}
    client, _, _ = make_client(reply(200, body))
    result = chat(client)
    assert [result[name] for name in NEW_REPLY_FIELDS] == [None] * 5
    assert result["error"] is None
    assert result["raw"] == body        # raw keeps them as they came

    client, _, _ = make_client(full(created=True))
    assert chat(client)["created"] is None


def test_raw_is_the_whole_reply_body_reasoning_included():
    answer = full()
    client, _, _ = make_client(answer)
    result = chat(client)
    assert result["raw"] == answer["body"]
    message = result["raw"]["choices"][0]["message"]
    assert message["reasoning"] == "I think it is sand."
    assert message["reasoning_details"] == [{"type": "reasoning.text", "text": "I think it is sand.", "index": 0}]
    assert "refusal" in message
    assert result["raw"]["usage"]["is_byok"] is False     # fields the client does not read are kept too
    json.dumps(result, allow_nan=False)


def test_raw_is_the_reply_to_the_last_request():
    client, _, _ = make_client(bad(429, "slow down"), full())
    assert chat(client)["raw"] == full()["body"]

    # For a call that failed, it is the error body.
    client, _, _ = make_client(bad(401, "User not found"))
    result = chat(client)
    assert result["raw"] == {"error": {"code": 401, "message": "User not found"}}
    assert result["error"] == "HTTP 401: User not found"


def test_a_content_filter_reply_is_an_empty_answer_with_its_refusal_and_is_not_retried():
    answer = filtered()
    client, stub, waits = make_client(answer, good())
    result = chat(client)
    assert len(stub.requests) == 1 and waits == []        # calling again does not help
    assert result["error"] is None
    assert result["text"] == ""
    assert result["finish_reason"] == "content_filter"
    assert result["native_finish_reason"] == "refusal"
    assert result["refusal"] == "Blocked under the provider's usage policy."
    assert result["provider"] == "Anthropic"
    assert result["created"] == 1794871637
    assert result["system_fingerprint"] is None
    assert result["id"] == "gen-1794871637-e11hLFyHoUdAaz06x87H"
    assert result["http_status"] == 200 and result["attempts"] == 1
    assert result["usage"] == {"prompt_tokens": 1002, "completion_tokens": 0, "reasoning_tokens": 0,
                               "cost": 0.01002, "cost_estimated": False}
    assert result["raw"] == answer["body"]
    assert result["raw"]["choices"][0]["message"]["refusal"] == result["refusal"]
    assert result["tries"] == [{
        "n": 1, "status": 200, "error": None, "latency_s": result["latency_s"],
        "waited_s": 0.0, "dropped": None, "response_id": result["id"],
    }]
    json.dumps(result, allow_nan=False)


def test_a_content_filter_reply_may_have_no_refusal_text():
    client, _, _ = make_client(filtered(refusal=None))
    result = chat(client)
    assert (result["finish_reason"], result["refusal"], result["text"], result["error"]) == ("content_filter", None, "", None)


def safety_block(**changes):
    """Google's block as the paid pilot got it: finish reason content_filter, and an error hung on the choice."""
    choice = {
        "index": 0, "logprobs": None,
        "finish_reason": "content_filter", "native_finish_reason": "SAFETY",
        "error": {"code": 403, "message": "SAFETY", "metadata": {"error_type": "content_filter"}},
        "message": {"role": "assistant", "content": None, "refusal": None, "reasoning": None},
    }
    body = {
        "id": "gen-safety", "object": "chat.completion", "created": 1794873392,
        "model": "google/gemini-4-argon", "provider": "Google", "system_fingerprint": None,
        "choices": [choice],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost": 0},
    }
    body.update(changes)
    return reply(200, body)


def test_a_content_filter_reply_with_an_error_on_the_choice_is_an_answer_not_a_failed_call():
    """The same block said twice. As an error it never settled: every go asked for it again."""
    client, stub, waits = make_client(safety_block(), good())
    result = chat(client)
    assert result["error"] is None and result["text"] == ""
    assert (result["finish_reason"], result["native_finish_reason"]) == ("content_filter", "SAFETY")
    assert result["usage"]["cost"] == 0.0 and result["usage"]["cost_estimated"] is False
    assert result["id"] == "gen-safety" and result["http_status"] == 200
    assert result["tries"] == [{"n": 1, "status": 200, "error": None, "latency_s": result["latency_s"],
                                "waited_s": 0.0, "dropped": None, "response_id": "gen-safety"}]
    assert result["raw"]["choices"][0]["error"]["message"] == "SAFETY"      # the body is kept whole
    assert len(stub.requests) == 1 and waits == []


def test_a_content_filter_reply_with_a_temporary_error_on_the_choice_is_not_retried_either():
    body = safety_block()["body"]
    body["choices"][0]["error"] = {"code": 502, "message": "Gemini blocked the response: OTHER"}
    client, stub, waits = make_client(reply(200, body), good())
    result = chat(client)
    assert result["error"] is None and result["finish_reason"] == "content_filter"
    assert len(stub.requests) == 1 and waits == []


def test_an_error_at_the_top_of_a_content_filter_reply_is_still_a_failed_call():
    client, stub, waits = make_client(safety_block(error={"code": 403, "message": "Key blocked"}))
    result = chat(client)
    assert result["error"] == "error 403 inside an HTTP 200 reply: Key blocked"
    assert result["finish_reason"] == "content_filter" and len(stub.requests) == 1


def test_an_error_on_the_choice_of_a_reply_that_was_not_filtered_is_still_a_failed_call():
    body = safety_block()["body"]
    body["choices"][0]["finish_reason"] = "length"
    client, stub, waits = make_client(reply(200, body))
    assert chat(client)["error"] == "error 403 inside an HTTP 200 reply: SAFETY"


@pytest.mark.parametrize("usage", ["null", "missing"])
def test_a_reply_with_usage_null_or_missing_has_zero_usage_marked_estimated(usage):
    body = filtered()["body"]
    if usage == "null":
        body["usage"] = None
    else:
        del body["usage"]
    client, stub, waits = make_client(reply(200, body))
    result = chat(client)
    assert result["usage"] == NO_USAGE
    assert result["error"] is None and result["finish_reason"] == "content_filter"
    assert result["refusal"] == "Blocked under the provider's usage policy."
    assert result["raw"] == body                           # raw says what the reply said: null, or nothing
    assert len(stub.requests) == 1 and waits == []
    json.dumps(result, allow_nan=False)


def test_usage_null_on_a_normal_reply_is_zero_too():
    client, _, _ = make_client(good(usage=None))
    result = chat(client)
    assert result["usage"] == NO_USAGE
    assert result["text"] == '{"explanation": "thing"}' and result["error"] is None


def test_a_length_reply_keeps_its_reasoning_in_raw():
    choice = {
        "finish_reason": "length", "native_finish_reason": "max_tokens",
        "message": {"role": "assistant", "content": None, "refusal": None, "reasoning": "a long thought, cut"},
    }
    client, stub, waits = make_client(full(choices=[choice]))
    result = chat(client)
    assert (result["text"], result["finish_reason"], result["native_finish_reason"], result["error"]) == (
        "", "length", "max_tokens", None)
    assert result["raw"]["choices"][0]["message"]["reasoning"] == "a long thought, cut"
    assert len(stub.requests) == 1 and waits == []


def test_a_body_that_is_not_json_is_kept_as_text():
    client, _, _ = make_client(reply(200, "<html>Hello</html>"))
    result = chat(client)
    assert result["raw"] == {"text": "<html>Hello</html>"}
    assert result["error"] and result["id"] is None and result["http_status"] == 200
    assert result["tries"][0]["response_id"] is None and result["tries"][0]["status"] == 200
    assert [result[name] for name in NEW_REPLY_FIELDS] == [None] * 5

    client, _, _ = make_client(reply(403, "<html>Forbidden</html>"))
    assert chat(client)["raw"] == {"text": "<html>Forbidden</html>"}


@pytest.mark.parametrize("body", [
    "[" * 200_000,                                        # the parser itself runs out of stack
    '{"a":' * 100_000 + "1" + "}" * 100_000,
    '{"a":' * 900 + "1" + "}" * 900,                      # the parser reads it; walking it could still fail
    '{"choices":' + "[" * 70 + "]" * 70 + "}",
], ids=["lists", "objects", "900 deep", "71 deep"])
def test_a_body_nested_too_deep_is_kept_as_text_and_the_call_does_not_raise(body):
    """chat() never raises for what a server sends: a paid reply must come back to be written down."""
    client, stub, waits = make_client(reply(200, body), good())
    result = chat(client)
    assert result["error"].startswith("HTTP 200, but the reply is not a JSON object: ")
    assert result["raw"] == {"text": body[:20_000]}
    assert result["http_status"] == 200 and len(stub.requests) == 1
    json.dumps(result, allow_nan=False)


def test_a_body_as_deep_as_the_limit_is_read_as_json():
    assert openrouter.MAX_BODY_DEPTH == 64
    nested = "x"
    for _ in range(openrouter.MAX_BODY_DEPTH - 3):        # the body, its choices and the choice are three levels
        nested = [nested]
    body = good()["body"]
    body["choices"][0]["extra"] = nested
    assert not openrouter._deeper_than(body, openrouter.MAX_BODY_DEPTH)
    assert openrouter._deeper_than({"more": body}, openrouter.MAX_BODY_DEPTH)
    client, _, _ = make_client(reply(200, body))
    result = chat(client)
    assert result["error"] is None and result["raw"] == body


def test_the_replies_the_call_was_tried_again_after_are_kept_whole_and_in_order():
    """Every body that arrives is handed back: the paid pilot lost three such bodies of one call."""
    partial = {"id": "gen-a", "choices": [{"finish_reason": "error", "message": {"content": "half an ans"},
                                           "error": {"code": 502, "message": "Provider disconnected"}}],
               "usage": {"prompt_tokens": 100, "completion_tokens": 7, "cost": 0.0004}}
    client, stub, waits = make_client(
        reply(200, partial), reply(503, "<html>Busy</html>"), httpx.ConnectError("no route"), good())
    result = chat(client)
    assert result["error"] is None and result["attempts"] == 4 and waits == [2, 6, 18]
    assert result["earlier_replies"] == [
        {"n": 1, "response_id": "gen-a", "body": partial},
        {"n": 2, "response_id": None, "body": {"text": "<html>Busy</html>"}},
        # try 3 got no reply at all, so there is no body to keep
    ]
    assert [(entry["n"], entry["status"]) for entry in result["tries"]] == [(1, 200), (2, 503), (3, None), (4, 200)]
    assert result["raw"]["id"] == "gen-1" and result["usage"]["cost"] == 0.0123      # the last reply, as before
    json.dumps(result, allow_nan=False)


def test_the_reply_to_a_request_that_was_downgraded_is_kept_and_scrubbed_of_the_key():
    refused = {"error": {"code": 400, "message": f"response_format is not supported (key {SHAPED_KEY})"}}
    client, stub, waits = make_client(reply(400, refused), good())
    result = chat(client)
    assert result["downgrades"] == ["response_format"] and result["error"] is None
    [kept] = result["earlier_replies"]
    assert (kept["n"], kept["response_id"]) == (1, None)
    assert kept["body"]["error"]["message"] == f"response_format is not supported (key {openrouter.HIDDEN})"
    assert SHAPED_KEY not in json.dumps(result)


def test_a_call_that_gives_up_keeps_its_last_reply_in_raw_and_the_others_before_it():
    client, stub, waits = make_client(bad(503, "busy"))
    result = chat(client)
    assert result["error"] and result["attempts"] == 4
    assert [kept["n"] for kept in result["earlier_replies"]] == [1, 2, 3]
    assert all(kept["body"] == result["raw"] for kept in result["earlier_replies"])


def test_a_long_body_that_is_not_json_is_cut_at_20000_characters():
    assert openrouter.MAX_RAW_TEXT_CHARS == 20_000
    text = "<html>" + "é" * 30_000
    client, _, _ = make_client(reply(403, text))
    raw = chat(client)["raw"]
    assert raw == {"text": text[:20_000]} and len(raw["text"]) == 20_000


@pytest.mark.parametrize("text", ["[1, 2]", "7", '"just a string"', "null", ""])
def test_json_that_is_not_an_object_is_kept_as_text_so_raw_is_always_a_dict(text):
    client, _, _ = make_client(reply(200, text))
    result = chat(client)
    assert result["raw"] == {"text": text}
    assert result["error"]


def test_a_body_holding_nan_is_kept_as_text_so_raw_is_always_json():
    body = good()["body"]
    body["usage"]["cost"] = float("nan")
    text = json.dumps(body)                    # Python writes NaN, which is not JSON
    client, _, _ = make_client(reply(200, text))
    result = chat(client)
    assert result["error"] is None and result["text"] == '{"explanation": "thing"}'   # it was read all the same
    assert result["raw"] == {"text": text}
    json.dumps(result, allow_nan=False)


def test_a_network_failure_has_no_raw_and_every_try():
    client, stub, waits = make_client(httpx.ConnectError("connection refused"))
    result = chat(client)
    assert result["raw"] is None
    assert result["id"] is None and result["http_status"] is None and result["text"] == ""
    assert [result[name] for name in NEW_REPLY_FIELDS] == [None] * 5
    assert result["usage"] == NO_USAGE
    tries = result["tries"]
    assert len(tries) == len(stub.requests) == result["attempts"] == 4
    assert [entry["n"] for entry in tries] == [1, 2, 3, 4]
    assert [entry["waited_s"] for entry in tries] == [0.0, 2.0, 6.0, 18.0]
    for entry in tries:
        assert entry["status"] is None and entry["response_id"] is None and entry["dropped"] is None
        assert entry["error"].startswith("network error: ConnectError")
    assert result["error"] == tries[-1]["error"]
    # What was asked is known all the same.
    assert result["prompt_sha256"] == PROMPT_SHA
    assert result["request"] == {**stub.bodies[-1], "messages": HASHED_MESSAGES}
    json.dumps(result, allow_nan=False)


def test_raw_is_null_when_the_last_request_got_no_reply_even_if_an_earlier_one_did():
    client, stub, waits = make_client(bad(502, "provider down"), httpx.ReadTimeout("timed out"))
    result = chat(client)
    assert result["raw"] is None and result["http_status"] is None
    assert [entry["status"] for entry in result["tries"]] == [502, None, None, None]
    assert result["tries"][0]["error"] == "HTTP 502: provider down"     # the earlier reply is in tries


def test_a_request_that_could_not_be_made_has_no_raw_and_one_try():
    client, stub, waits = make_client(RuntimeError("something else broke"))
    result = chat(client)
    assert result["raw"] is None
    assert len(result["tries"]) == 1
    assert result["tries"][0]["status"] is None and "RuntimeError" in result["tries"][0]["error"]


def test_each_thread_s_result_holds_its_own_call():
    def answer(request):
        sent = json.loads(request.content)["messages"][0]["content"]
        return httpx.Response(200, json=good(text=sent, id="gen-" + sent[-2:].strip())["body"])

    prompts = [f"prompt {n}" for n in range(40)]
    with OpenRouterClient(SHAPED_KEY, CONFIG, transport=httpx.MockTransport(answer)) as client:
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda prompt: client.chat(FABLE, prompt, "low", 8000), prompts))
    for prompt, result in zip(prompts, results):
        sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        assert result["prompt_sha256"] == sha
        assert result["request"]["messages"] == [{"role": "user", "content_sha256": sha}]
        assert len(result["tries"]) == 1 and result["tries"][0]["response_id"] == result["id"]
        assert result["raw"]["choices"][0]["message"]["content"] == prompt


# ---------------------------------------------------------------- the key loader

def test_key_from_the_environment(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", SHAPED_KEY)
    assert load_key() == SHAPED_KEY


def test_key_from_the_env_file():
    openrouter.ENV_FILE.write_text(f"OPENROUTER_API_KEY={SHAPED_KEY}\n", encoding="utf-8")
    assert load_key() == SHAPED_KEY


def test_the_environment_wins_over_the_file(monkeypatch):
    openrouter.ENV_FILE.write_text(f"OPENROUTER_API_KEY={PLAIN_KEY}\n", encoding="utf-8")
    monkeypatch.setenv("OPENROUTER_API_KEY", f"  {SHAPED_KEY}\n")
    assert load_key() == SHAPED_KEY


def test_an_empty_environment_variable_falls_through_to_the_file(monkeypatch):
    openrouter.ENV_FILE.write_text(f"OPENROUTER_API_KEY={PLAIN_KEY}\n", encoding="utf-8")
    monkeypatch.setenv("OPENROUTER_API_KEY", "   ")
    assert load_key() == PLAIN_KEY


@pytest.mark.parametrize("line", [
    "OPENROUTER_API_KEY={key}",
    "OPENROUTER_API_KEY={key}   ",
    "OPENROUTER_API_KEY = {key}",
    'OPENROUTER_API_KEY="{key}"',
    "OPENROUTER_API_KEY='{key}'",
    "export OPENROUTER_API_KEY={key}",
    "  OPENROUTER_API_KEY={key}\r",
])
def test_the_forms_a_line_in_the_file_may_take(line):
    text = "# a comment\nOTHER_THING=1\n\n" + line.format(key=SHAPED_KEY) + "\nLAST=2\n"
    openrouter.ENV_FILE.write_text(text, encoding="utf-8")
    assert load_key() == SHAPED_KEY


def test_the_env_file_is_the_one_in_the_project_folder():
    assert Path(openrouter.__file__).resolve().parent.parent == openrouter.PROJECT_ROOT == PROJECT_ROOT
    # ENV_FILE is replaced for every test (see sealed_off); the module builds it like this:
    source = Path(openrouter.__file__).read_text(encoding="utf-8")
    assert 'ENV_FILE = PROJECT_ROOT / ".env"' in source


@pytest.mark.parametrize("file_text", [
    None,                                              # no file at all
    "",
    "OPENROUTER_API_KEY=\n",                           # as in .env.example
    'OPENROUTER_API_KEY=""\n',
    "# OPENROUTER_API_KEY={key}\n",                    # commented out
    "OPENROUTER_API_KEY_OLD={key}\nOTHER={key}\n",     # other names
    "OPENROUTER_API_KEY {key}\n",                      # no equals sign
])
def test_a_clear_error_when_there_is_no_key(file_text):
    if file_text is not None:
        openrouter.ENV_FILE.write_text(file_text.format(key=SHAPED_KEY), encoding="utf-8")
    with pytest.raises(MissingKeyError) as raised:
        load_key()
    message = str(raised.value)
    assert "OPENROUTER_API_KEY" in message and ".env" in message
    assert SHAPED_KEY not in message


def test_a_file_that_cannot_be_read_as_text_counts_as_no_key():
    openrouter.ENV_FILE.write_bytes(b"\xff\xfe\x00OPENROUTER_API_KEY=\xff")
    with pytest.raises(MissingKeyError):
        load_key()


def test_the_loader_does_not_change_the_file_or_write_anything(tmp_path):
    text = f"OPENROUTER_API_KEY={SHAPED_KEY}\n"
    openrouter.ENV_FILE.write_text(text, encoding="utf-8")
    load_key()
    assert openrouter.ENV_FILE.read_text(encoding="utf-8") == text
    assert [path.name for path in tmp_path.iterdir()] == [".env"]


@pytest.mark.parametrize("make_key", [
    lambda key: "",
    lambda key: "   ",
    lambda key: None,
    lambda key: key[:5],
    lambda key: key[:20] + " " + key[20:],
    lambda key: key[:20] + "\n" + key[20:],
    lambda key: key + "—",
])
def test_a_key_that_cannot_be_one_is_refused_without_being_shown(make_key):
    with pytest.raises(ValueError) as raised:
        OpenRouterClient(make_key(SHAPED_KEY), CONFIG)
    assert SHAPED_KEY[:20] not in str(raised.value)


def test_outer_whitespace_around_a_key_is_dropped():
    stub = Stub(good())
    client = OpenRouterClient(f" {SHAPED_KEY}\n", CONFIG, transport=httpx.MockTransport(stub))
    chat(client)
    assert stub.requests[0].headers["authorization"] == f"Bearer {SHAPED_KEY}"


# ---------------------------------------------------------------- retries

def test_waits_really_sleep_unless_a_test_replaces_them():
    assert OpenRouterClient(SHAPED_KEY, CONFIG)._sleep is time.sleep


def test_a_rate_limit_is_retried_and_then_succeeds():
    client, stub, waits = make_client(bad(429, "Rate limit exceeded"), bad(429), good())
    result = chat(client)
    assert result["error"] is None
    assert result["attempts"] == 3
    assert result["http_status"] == 200
    assert waits == [2, 6]
    assert stub.bodies[0] == stub.bodies[1] == stub.bodies[2]


@pytest.mark.parametrize("status", [408, 429, 500, 502, 503, 504])
def test_the_statuses_in_the_spec_get_four_tries(status):
    client, stub, waits = make_client(bad(status, "try later"))
    result = chat(client)
    assert len(stub.requests) == 4
    assert waits == [2, 6, 18]
    assert result["attempts"] == 4
    assert result["http_status"] == status
    assert result["error"] == f"HTTP {status}: try later"
    assert result["text"] == ""
    assert result["usage"]["cost"] == 0.0


@pytest.mark.parametrize("status", [524, 529])
def test_two_more_temporary_statuses_from_the_api_reference_are_retried(status):
    client, stub, waits = make_client(bad(status), good())
    result = chat(client)
    assert result["error"] is None and result["attempts"] == 2 and waits == [2]


@pytest.mark.parametrize("failure", [
    httpx.ConnectError("connection refused"),
    httpx.ReadTimeout("timed out"),
    httpx.ReadError("connection reset"),
    httpx.RemoteProtocolError("server disconnected"),
])
def test_a_network_error_gets_four_tries(failure):
    client, stub, waits = make_client(failure)
    result = chat(client)   # does not raise
    assert len(stub.requests) == 4
    assert waits == [2, 6, 18]
    assert result["attempts"] == 4
    assert result["http_status"] is None
    assert result["error"].startswith(f"network error: {type(failure).__name__}")
    assert result["usage"]["cost"] == 0.0 and result["usage"]["cost_estimated"] is True


def test_a_network_error_then_an_answer():
    client, stub, waits = make_client(httpx.ConnectError("down"), good())
    result = chat(client)
    assert result["error"] is None and result["attempts"] == 2 and waits == [2]


def test_an_error_that_is_not_the_network_is_returned_not_raised_and_not_retried():
    client, stub, waits = make_client(RuntimeError("something else broke"))
    result = chat(client)
    assert "RuntimeError" in result["error"]
    assert result["attempts"] == 1 and waits == []


def test_retry_after_is_used_when_given():
    client, stub, waits = make_client(
        bad(429, headers={"Retry-After": "7"}),
        bad(503, headers={"Retry-After": "1.5"}),
        bad(429),                                   # none given: back to the schedule
        good(),
    )
    result = chat(client)
    assert result["error"] is None
    assert waits == [7, 1.5, 18]


def test_retry_after_may_be_a_date():
    client, stub, waits = make_client(bad(429, headers={"Retry-After": "Wed, 21 Oct 2099 07:28:00 GMT"}))
    result = chat(client)
    # A date that far off is past the cap, so the call gives up at once.
    assert result["attempts"] == 1 and waits == [] and result["http_status"] == 429


@pytest.mark.parametrize("value", ["soon", "0", "-5", "nan", "inf", ""])
def test_a_retry_after_that_makes_no_sense_falls_back_to_the_schedule(value):
    client, stub, waits = make_client(bad(429, headers={"Retry-After": value}), good())
    assert chat(client)["error"] is None
    assert waits == [2]


def test_a_retry_after_past_the_cap_ends_the_call():
    longer = str(openrouter.MAX_RETRY_AFTER_S + 1)
    client, stub, waits = make_client(bad(429, headers={"Retry-After": longer}), good())
    result = chat(client)
    assert result["error"] == "HTTP 429: no"
    assert result["attempts"] == 1 and waits == []

    client, stub, waits = make_client(bad(429, headers={"Retry-After": str(openrouter.MAX_RETRY_AFTER_S)}), good())
    assert chat(client)["error"] is None
    assert waits == [openrouter.MAX_RETRY_AFTER_S]


@pytest.mark.parametrize("status", [401, 402, 403])
def test_401_402_and_403_are_never_retried(status):
    client, stub, waits = make_client(bad(status, "stop", headers={"Retry-After": "1"}), good())
    result = chat(client)
    assert len(stub.requests) == 1 and waits == []
    assert result["attempts"] == 1
    assert result["http_status"] == status
    assert result["error"] == f"HTTP {status}: stop"


@pytest.mark.parametrize("status", [400, 404, 413, 422, 301])
def test_other_statuses_are_not_retried(status):
    client, stub, waits = make_client(bad(status, "model not found"), good())
    result = chat(client)
    assert len(stub.requests) == 1 and waits == []
    assert result["http_status"] == status and result["error"]


def test_the_one_402_the_documentation_says_to_wait_out_is_retried():
    """Not in the spec: see docs/openrouter_notes.md, section 6, point 1."""
    in_flight = {"reason": "in_flight_budget_exhausted", "limit_source": "openrouter_in_flight_budget"}
    client, stub, waits = make_client(bad(402, "in flight", in_flight, {"Retry-After": "3"}), good())
    result = chat(client)
    assert result["error"] is None and result["attempts"] == 2 and waits == [3]

    # It still stops after four tries.
    client, stub, waits = make_client(bad(402, "in flight", in_flight, {"Retry-After": "3"}))
    result = chat(client)
    assert result["attempts"] == 4 and waits == [3, 3, 3] and result["http_status"] == 402


@pytest.mark.parametrize("metadata, headers", [
    ({"limit_source": "openrouter_in_flight_budget"}, None),                 # no Retry-After
    ({"limit_source": "openrouter_credits"}, {"Retry-After": "3"}),          # not the in-flight budget
    ({"limit_source": "openrouter_key_limit"}, {"Retry-After": "3"}),
    (None, {"Retry-After": "3"}),
])
def test_any_other_402_is_not_retried(metadata, headers):
    client, stub, waits = make_client(bad(402, "Insufficient credits", metadata, headers), good())
    result = chat(client)
    assert len(stub.requests) == 1 and waits == []
    assert result["http_status"] == 402


def test_an_error_inside_a_200_reply_is_an_error():
    """OpenRouter sends 200 once a provider accepts the request; a later failure is in the body."""
    client, stub, waits = make_client(reply(200, {"id": "gen-9", "error": {"code": 403, "message": "refused"}}))
    result = chat(client)
    assert result["error"] == "error 403 inside an HTTP 200 reply: refused"
    assert result["http_status"] == 200
    assert result["id"] == "gen-9"
    assert result["attempts"] == 1 and waits == []


def test_a_temporary_error_inside_a_200_reply_is_retried():
    client, stub, waits = make_client(reply(200, {"error": {"code": 502, "message": "provider down"}}), good())
    result = chat(client)
    assert result["error"] is None and result["attempts"] == 2 and waits == [2]


def test_an_error_in_the_choice_keeps_the_partial_text():
    choice = {
        "message": {"role": "assistant", "content": "partial out"},
        "finish_reason": "error",
        "error": {"code": 502, "message": "Provider disconnected", "metadata": {"error_type": "provider_unavailable"}},
    }
    client, stub, waits = make_client(reply(200, {"id": "gen-2", "model": FABLE, "choices": [choice]}))
    result = chat(client)
    assert len(stub.requests) == 4 and waits == [2, 6, 18]       # 502 is temporary
    assert result["error"] == "error 502 inside an HTTP 200 reply: Provider disconnected"
    assert result["text"] == "partial out"
    assert result["finish_reason"] == "error"


def test_finish_reason_error_alone_is_an_error():
    choice = {"message": {"role": "assistant", "content": ""}, "finish_reason": "error"}
    client, stub, waits = make_client(reply(200, {"choices": [choice]}))
    result = chat(client)
    assert result["error"] and result["attempts"] == 1


def test_an_error_body_that_is_not_json_is_still_reported():
    client, stub, waits = make_client(reply(502, "<html>Bad\n gateway</html>"), good())
    result = chat(client)
    assert result["error"] is None and waits == [2]

    client, stub, waits = make_client(reply(403, "<html>Forbidden\n here</html>"))
    assert chat(client)["error"] == "HTTP 403: <html>Forbidden here</html>"


def test_a_very_long_error_text_is_cut():
    client, _, _ = make_client(bad(400, "x" * 5000))
    assert len(chat(client)["error"]) < 600


# ---------------------------------------------------------------- downgrades

def test_strict_provider_cannot_drop_the_no_reasoning_setting():
    config = copy.deepcopy(CONFIG)
    reader = next(m for m in config["models"] if m["id"] == "moonshotai/kimi-k3.1-pro")
    reader["provider"] = {"only": ["alibaba"], "require_parameters": True, "allow_fallbacks": False}
    client, stub, _ = make_client(bad(400, "Reasoning effort is not supported"), good(), config=config)
    result = chat(client, model=reader["id"], effort="none")
    assert result["http_status"] == 400
    assert result["downgrades"] == [] and len(stub.bodies) == 1
    assert stub.bodies[0]["reasoning"] == {"effort": "none"}
    assert stub.bodies[0]["provider"] == reader["provider"]


def test_a_400_about_response_format_is_tried_once_more_without_it():
    client, stub, waits = make_client(bad(400, "response_format is not supported by this model"), good())
    result = chat(client)
    assert result["error"] is None
    assert result["downgrades"] == ["response_format"]
    assert result["attempts"] == 2
    assert waits == []                                    # at once, no wait
    assert "response_format" in stub.bodies[0]
    assert "response_format" not in stub.bodies[1]
    assert stub.bodies[1]["reasoning"] == {"effort": "low"}   # nothing else changes


def test_a_400_about_reasoning_is_tried_once_more_without_it():
    client, stub, waits = make_client(bad(400, "Reasoning effort 'low' is not supported"), good())
    result = chat(client)
    assert result["error"] is None
    assert result["downgrades"] == ["reasoning"]
    assert result["attempts"] == 2 and waits == []
    assert "reasoning" not in stub.bodies[1]
    assert stub.bodies[1]["response_format"] == {"type": "json_object"}


def test_the_mention_may_be_in_the_provider_details_and_in_any_case():
    metadata = {"provider_name": "X", "raw": '{"message": "Unknown parameter: RESPONSE_FORMAT"}'}
    client, stub, waits = make_client(bad(400, "Provider returned error", metadata), good())
    result = chat(client)
    assert result["error"] is None and result["downgrades"] == ["response_format"]


def test_each_field_is_dropped_only_once():
    client, stub, waits = make_client(bad(400, "response_format is not supported"))
    result = chat(client)
    assert len(stub.requests) == 2
    assert result["attempts"] == 2
    assert result["downgrades"] == ["response_format"]
    assert result["http_status"] == 400
    assert result["error"] == "HTTP 400: response_format is not supported"


def test_when_both_are_mentioned_response_format_goes_first_then_reasoning():
    client, stub, waits = make_client(
        bad(400, "reasoning cannot be combined with response_format"),
        bad(400, "reasoning is not available"),
        good(),
    )
    result = chat(client)
    assert result["error"] is None
    assert result["downgrades"] == ["response_format", "reasoning"]
    assert result["attempts"] == 3 and waits == []
    assert set(stub.bodies[2]) == {"model", "messages", "max_tokens"}


def test_no_second_try_when_the_field_named_was_not_sent():
    client, stub, waits = make_client(bad(400, "reasoning is required"), good())
    result = chat(client, effort=None, json_mode=False)
    assert len(stub.requests) == 1
    assert result["downgrades"] == [] and result["http_status"] == 400


def test_a_400_about_something_else_is_not_tried_again():
    client, stub, waits = make_client(bad(400, "max_tokens is greater than the model limit"), good())
    result = chat(client)
    assert len(stub.requests) == 1 and result["downgrades"] == []


def test_moderation_help_link_cannot_change_the_experimental_effort():
    error = {"code": 400, "message": "Invalid prompt: your prompt was flagged as potentially violating "
             "our usage policy. https://platform.openai.com/docs/guides/reasoning#advice-on-prompting"}
    choice = {"finish_reason": "error", "message": {"reasoning": None, "content": None}, "error": error}
    client, stub, _ = make_client(reply(200, {"choices": [choice]}), good())
    result = chat(client, effort="max")
    assert result["error"] and result["downgrades"] == [] and len(stub.requests) == 1
    assert stub.bodies[0]["reasoning"] == {"effort": "max"}


@pytest.mark.parametrize("status", [403, 422, 500])
def test_only_a_400_triggers_a_downgrade(status):
    client, stub, waits = make_client(bad(status, "response_format and reasoning"), good())
    chat(client)
    assert all("response_format" in body and "reasoning" in body for body in stub.bodies)


def test_a_downgrade_does_not_use_up_the_four_tries():
    client, stub, waits = make_client(
        bad(429), bad(400, "response_format unsupported"), bad(429), bad(429), good(),
    )
    result = chat(client)
    assert result["error"] is None
    assert result["attempts"] == 5
    assert result["downgrades"] == ["response_format"]
    assert waits == [2, 6, 18]


def test_each_call_starts_with_no_downgrades():
    client, stub, waits = make_client(bad(400, "response_format unsupported"), good(), good())
    assert chat(client)["downgrades"] == ["response_format"]
    assert chat(client)["downgrades"] == []
    assert "response_format" in stub.bodies[2]


def test_one_client_serves_several_threads():
    def answer(request):
        sent = json.loads(request.content)["messages"][0]["content"]
        return httpx.Response(200, json=good(text=sent)["body"])

    with OpenRouterClient(SHAPED_KEY, CONFIG, transport=httpx.MockTransport(answer)) as client:
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda n: client.chat(FABLE, f"prompt {n}", "low", 8000), range(60)))
    assert [result["text"] for result in results] == [f"prompt {n}" for n in range(60)]
    assert all(result["error"] is None and result["attempts"] == 1 for result in results)


# ---------------------------------------------------------------- the key never leaks

def strings_in(value):
    """Every string inside a result, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for name, item in value.items():
            yield from strings_in(name)
            yield from strings_in(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings_in(item)


def leaky_replies(key):
    """Named lists of answers from a server, or a library, that repeats the key wherever it can."""
    echo = f"key={key} header=Bearer {key}"
    echo_choice = {"finish_reason": echo, "message": {"role": "assistant", "content": echo}}
    return {
        "a good reply": [good(text=echo, id=echo, model=echo, choices=[echo_choice])],
        "an error message": [bad(401, echo)],
        "error details": [bad(403, "blocked", {"raw": echo, "limit_source": echo})],
        "an error body that is not JSON": [reply(500, echo)],
        "a 200 that is not JSON": [reply(200, echo)],
        "a 200 with no choices": [reply(200, {"note": echo})],
        "an error inside a 200": [reply(200, {"id": echo, "error": {"code": 502, "message": echo}})],
        "an error in the choice": [reply(200, {"choices": [dict(echo_choice, error={"code": 400, "message": echo})]})],
        "an error that is a string": [reply(400, {"error": echo})],
        "a retry, then an answer": [bad(429, echo), good(text=echo)],
        "a retry with a header": [bad(429, echo, headers={"Retry-After": "1", "X-Echo": echo}), good()],
        "a downgrade": [bad(400, f"response_format: {echo}"), bad(400, f"reasoning: {echo}"), good(text=echo)],
        "a long wait refused": [bad(429, echo, headers={"Retry-After": "9999"})],
        "a network error": [httpx.ConnectError(echo)],
        "a timeout": [httpx.ReadTimeout(echo)],
        "a bad header reported by the library": [httpx.LocalProtocolError(f"Illegal header value b'Bearer {key}'")],
        "some other exception": [RuntimeError(echo)],
        "half the key": [bad(401, f"Invalid API key {key[:30]}... was given")],
        # Error texts are cut at 500 characters; the cut must not leave the first half of a key behind.
        "a key across the cut in an error": [bad(403, "x" * 480 + key)],
        "a key across the cut in a body": [reply(500, "y" * 480 + key)],
        "a key across the cut in an exception": [httpx.ConnectError("z" * 470 + key)],
    }


@pytest.mark.parametrize("key", [SHAPED_KEY, PLAIN_KEY], ids=["shaped", "plain"])
def test_the_key_is_in_no_result_and_no_log_line(key, caplog):
    caplog.set_level(logging.DEBUG)   # every logger, httpx's included
    seen = []
    for name, replies in leaky_replies(key).items():
        client, stub, waits = make_client(*replies, key=key)
        result = chat(client)   # must not raise either
        assert stub.requests[0].headers["authorization"] == f"Bearer {key}", name   # the key was really used
        seen += [(name, text) for text in strings_in(result)]
        seen += [(name, repr(client)), (name, str(client)), (name, repr(result))]
        if name == "half the key" and key == SHAPED_KEY:
            # Only a key of OpenRouter's shape can be recognised from a part of it.
            assert key[:30] not in result["error"]
            assert openrouter.HIDDEN in result["error"]
        if name.startswith("a key across the cut"):
            assert key[:12] not in result["error"], name

    for record in caplog.records:
        seen.append(("log", record.getMessage()))
        seen.append(("log", str(record.msg)))
        seen += [("log", text) for text in strings_in(list(record.args or ()))]
    seen.append(("log", caplog.text))

    # The check is not empty: the client did log, and the results do hold text.
    assert any(record.name == "pst.openrouter" for record in caplog.records)
    assert len(seen) > 200
    leaks = [(name, text) for name, text in seen if key in text]
    assert leaks == []
    # Where the key stood, the marker stands.
    assert any(openrouter.HIDDEN in text for _name, text in seen)


@pytest.mark.parametrize("key", [SHAPED_KEY, PLAIN_KEY], ids=["shaped", "plain"])
def test_the_key_is_in_no_exception_the_module_raises(key, monkeypatch):
    raised = []

    def collect(action):
        try:
            action()
        except Exception as exc:
            raised.append(exc)
        else:
            raise AssertionError("expected an exception")

    # The loader, with the key nearby but not under the right name.
    openrouter.ENV_FILE.write_text(f"OTHER={key}\n# OPENROUTER_API_KEY={key}\nOPENROUTER_API_KEY=\n", encoding="utf-8")
    collect(load_key)

    # The constructor, with keys that cannot be sent.
    for broken in (key[:25] + " " + key[25:], key[:25] + "\n" + key[25:], key + "é", key[:7]):
        collect(lambda broken=broken: OpenRouterClient(broken, CONFIG))
    collect(lambda: OpenRouterClient(key, {"no models here": key}))

    # chat, with calls that must not be sent.
    client, stub, _ = make_client(good(), key=key)
    collect(lambda: client.chat("no-such/model", PROMPT, "low", 8000))
    collect(lambda: client.chat(FABLE, PROMPT, "lowest", 8000))
    collect(lambda: client.chat(FABLE, PROMPT, "low", 0))
    collect(lambda: FakeClient(CONFIG).chat("no-such/model", PROMPT, "low", 8000))
    assert stub.requests == []

    assert len(raised) == 10
    for exc in raised:
        texts = [str(exc), repr(exc), "".join(traceback.format_exception(exc))]
        texts += [text for text in strings_in(list(exc.args))]
        assert not any(key in text for text in texts), type(exc).__name__
    assert sum(isinstance(exc, MissingKeyError) for exc in raised) == 1


def test_the_key_is_not_among_the_client_s_public_attributes():
    client, _, _ = make_client(good())
    public = {name: value for name, value in vars(client).items() if not name.startswith("_")}
    assert SHAPED_KEY not in repr(public)
    assert SHAPED_KEY not in repr(client)


@pytest.mark.parametrize("key", [SHAPED_KEY, PLAIN_KEY], ids=["shaped", "plain"])
def test_the_key_is_scrubbed_from_raw_and_is_not_in_request(key):
    """A server that repeats the key in every field of a whole body, and as a field's name."""
    echo = f"key={key} header=Bearer {key}"
    clean = f"key={openrouter.HIDDEN} header=Bearer {openrouter.HIDDEN}"
    body = full(text=echo)["body"]
    body.update(provider=echo, system_fingerprint=echo)
    body["choices"][0]["native_finish_reason"] = echo
    body["choices"][0]["message"].update(
        refusal=echo, reasoning=echo,
        reasoning_details=[{"type": "reasoning.text", "text": echo, "signature": key}],
    )
    body[key] = {"nested": [echo, {key: echo}]}
    client, stub, _ = make_client(reply(200, body), key=key)
    result = chat(client)
    assert stub.requests[0].headers["authorization"] == f"Bearer {key}"     # the key was really used

    assert not any(key in text for text in strings_in(result))
    assert key not in json.dumps(result) and key not in repr(result)
    raw = result["raw"]
    message = raw["choices"][0]["message"]
    assert message["content"] == message["refusal"] == message["reasoning"] == clean
    assert message["reasoning_details"] == [{"type": "reasoning.text", "text": clean, "signature": openrouter.HIDDEN}]
    assert raw[openrouter.HIDDEN] == {"nested": [clean, {openrouter.HIDDEN: clean}]}    # names are scrubbed too
    for name in ("text", "provider", "system_fingerprint", "native_finish_reason", "refusal"):
        assert result[name] == clean, name
    # Nothing else in the body was touched.
    assert raw["usage"] == body["usage"] and raw["id"] == body["id"] and raw["created"] == body["created"]
    assert result["request"] == {**stub.bodies[0], "messages": HASHED_MESSAGES}


@pytest.mark.parametrize("key", [SHAPED_KEY, PLAIN_KEY], ids=["shaped", "plain"])
def test_a_key_written_with_json_escapes_is_scrubbed_from_raw_too(key):
    """Scrubbing the body text alone would miss it: parsing the JSON brings the key back."""
    escaped = key.replace("-", "\\u002d")
    body_text = (
        '{"id": "gen-1", "model": "m", "%s": "as a name", "choices": [{"finish_reason": "stop", '
        '"message": {"content": "%s", "reasoning": "%s"}}]}' % (escaped, escaped, escaped)
    )
    assert key not in body_text and json.loads(body_text)["choices"][0]["message"]["content"] == key
    client, _, _ = make_client(reply(200, body_text), key=key)
    result = chat(client)
    assert not any(key in text for text in strings_in(result))
    assert result["text"] == openrouter.HIDDEN
    assert result["raw"]["choices"][0]["message"]["reasoning"] == openrouter.HIDDEN
    assert result["raw"][openrouter.HIDDEN] == "as a name"

    # In an error message that is cut to length, the cut must not leave half of it behind.
    body_text = '{"error": {"code": 403, "message": "%s%s"}}' % ("x" * 480, escaped)
    client, _, _ = make_client(reply(403, body_text), key=key)
    result = chat(client)
    assert not any(key[:12] in text for text in strings_in(result))
    assert result["raw"]["error"]["message"] == "x" * 480 + openrouter.HIDDEN


@pytest.mark.parametrize("key", [SHAPED_KEY, PLAIN_KEY], ids=["shaped", "plain"])
def test_a_key_across_the_cut_of_a_long_text_body_is_not_left_in_half(key):
    text = "y" * (openrouter.MAX_RAW_TEXT_CHARS - 10) + key + " tail"
    client, _, _ = make_client(reply(403, text), key=key)
    raw = chat(client)["raw"]
    assert len(raw["text"]) == openrouter.MAX_RAW_TEXT_CHARS
    assert key[:10] not in raw["text"]
    assert raw["text"].endswith(openrouter.HIDDEN[:10])


# ---------------------------------------------------------------- the fake client

GAMES = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted((PROJECT_ROOT / "games").glob("*.json"))}
SCALE = [0, 0.5, 1, 1.5, 2, 2.5, 3]


def template(role):
    text = (PROJECT_ROOT / "evals" / f"{role}_prompt_v0.txt").read_text(encoding="utf-8")
    return text.split("\n---\nTemplate notes", 1)[0].rstrip()


def fill(text, **values):
    return re.sub(r"\{([a-z_]+)\}", lambda match: values[match.group(1)], text)


def words_of(game):
    return [word for words in game["words"].values() for word in words]


def encoder_prompt(game, secret="Desert"):
    return fill(template("encoder"), game_name=game["name"], word_count=str(len(words_of(game))),
                word_list="   " + ", ".join(words_of(game)), word_table="", max_words="1000",
                meaning_rule="Meaning only.", kind="a word or a name", phrase=secret)


def decoder_prompt(game, explanation):
    return fill(template("decoder"), game_name=game["name"], word_count=str(len(words_of(game))),
                word_list="   " + ", ".join(words_of(game)), word_table="",
                kind_hint="a single word or a name", reading_rule="Read for meaning only.",
                explanation=explanation)


def evaluator_prompt(guess, secret="Desert"):
    return fill(template("evaluator"), kind_note="", secret=secret,
                anchors="3    desert\n0    spoon", guess=guess)


def quoted_passages(text):
    return [a or b for a, b in re.findall(r'"([^"]*)"|“([^”]*)”', text)]


def test_the_fake_client_has_the_same_chat_signature():
    real = inspect.signature(OpenRouterClient.chat)
    assert inspect.signature(FakeClient.chat) == real
    assert list(real.parameters) == ["self", "model", "prompt", "effort", "max_tokens", "json_mode", "timeout_s"]
    assert real.parameters["json_mode"].default is True
    assert real.parameters["timeout_s"].default == 300


def test_the_fake_client_returns_the_same_keys_at_no_cost_without_the_network(monkeypatch):
    def no_http(*args, **kwargs):
        raise AssertionError("the fake client used httpx")

    monkeypatch.setattr(httpx.Client, "send", no_http)
    fake = FakeClient(CONFIG)
    result = fake.chat(FABLE, encoder_prompt(GAMES["person-do-thing"]), "low", 8000)
    real_client, _, _ = make_client(good())
    monkeypatch.undo()
    assert list(result) == list(chat(real_client)) == list(openrouter.RESULT_KEYS)
    assert list(result["usage"]) == ["prompt_tokens", "completion_tokens", "reasoning_tokens", "cost", "cost_estimated"]
    assert result["usage"]["cost"] == 0.0
    assert result["usage"]["prompt_tokens"] > 0 and result["usage"]["completion_tokens"] > 0
    assert result["error"] is None
    assert result["attempts"] == 1 and result["downgrades"] == [] and result["http_status"] == 200
    assert result["finish_reason"] == "stop"
    assert result["model_returned"] == FABLE
    json.dumps(result)


def test_the_fake_client_gives_the_same_reply_every_time():
    prompt = encoder_prompt(GAMES["thing-do-thing"])
    first = FakeClient(CONFIG).chat(FABLE, prompt, "low", 8000)
    again = FakeClient(CONFIG).chat(FABLE, prompt, "low", 8000)
    assert first == again
    # Another player, or another prompt, gets another reply.
    assert FakeClient(CONFIG).chat(FABLE, prompt, "medium", 8000)["text"] != first["text"]
    assert FakeClient(CONFIG).chat(FABLE, encoder_prompt(GAMES["thing-do-thing"], "Spoon"), "low", 8000)["text"] != first["text"]
    assert first["text"] == '{"explanation": "' + json.loads(first["text"])["explanation"] + '"}'


def test_the_fake_client_takes_the_config_as_a_path_and_counts_its_calls():
    fake = FakeClient(PROJECT_ROOT / "configs" / "models_v0.json")
    assert fake.calls == 0
    for _ in range(3):
        fake.chat(FABLE, evaluator_prompt("sand"), "high", 6000)
    assert fake.calls == 3

    # The count holds when several threads call at once, as the harness does.
    prompt = encoder_prompt(GAMES["bear-eat-fish"])
    with ThreadPoolExecutor(max_workers=6) as pool:
        replies = list(pool.map(lambda _: fake.chat(FABLE, prompt, "low", 8000)["text"], range(120)))
    assert fake.calls == 123
    assert len(set(replies)) == 1


@pytest.mark.parametrize("game_id", sorted(GAMES))
def test_the_fake_encoder_uses_only_the_words_of_the_game_named_in_the_prompt(game_id):
    game = GAMES[game_id]
    allowed = set(words_of(game))
    for secret in ["Desert", "Believe", "a {braces} secret", 'he said "no"']:
        result = FakeClient(CONFIG).chat(FABLE, encoder_prompt(game, secret), "low", 8000)
        assert openrouter.which_prompt(encoder_prompt(game, secret)) == "encoder"
        reply_object = json.loads(result["text"])
        assert set(reply_object) == {"explanation"}
        explanation = reply_object["explanation"]
        used = re.findall(r"[a-z]+", explanation)
        assert len(used) >= 10
        assert set(used) <= allowed
        assert re.fullmatch(r"[a-z .]+", explanation)        # lower case, spaces and full stops only
        assert "  " not in explanation


def test_the_fake_decoder_quotes_the_explanation():
    game = GAMES["person-do-thing"]
    explanations = [
        "big hot place. no thing but many, many, many no-big hard thing. no person.",
        'person say "no" and go far. ___ thing in place.',
        '"big" thing',
        "thing",
    ]
    for explanation in explanations:
        prompt = decoder_prompt(game, explanation)
        assert openrouter.which_prompt(prompt) == "decoder"
        result = FakeClient(CONFIG).chat(FABLE, prompt, "low", 8000)
        reply_object = json.loads(result["text"])
        assert set(reply_object) == {"guess", "reasoning"}
        assert isinstance(reply_object["guess"], str) and reply_object["guess"]
        passages = quoted_passages(reply_object["reasoning"])
        assert len(passages) >= 1
        assert all(passage and passage in explanation for passage in passages)


def test_the_fake_decoder_copes_with_nothing_to_quote():
    result = FakeClient(CONFIG).chat(FABLE, decoder_prompt(GAMES["person-do-thing"], '"'), "low", 8000)
    reply_object = json.loads(result["text"])
    assert quoted_passages(reply_object["reasoning"]) == []
    assert result["error"] is None


def test_the_fake_evaluator_returns_a_score_from_the_scale():
    scores = set()
    for number in range(60):
        prompt = evaluator_prompt(f"guess number {number}")
        assert openrouter.which_prompt(prompt) == "evaluator"
        result = FakeClient(CONFIG).chat(FABLE, prompt, "high", 6000)
        reply_object = json.loads(result["text"])
        assert set(reply_object) == {"score", "why"}
        assert reply_object["score"] in SCALE and not isinstance(reply_object["score"], bool)
        assert isinstance(reply_object["why"], str) and reply_object["why"]
        scores.add(reply_object["score"])
    assert len(scores) >= 4   # it is not always the same score


def test_a_guess_that_looks_like_another_prompt_is_still_an_evaluator_prompt():
    guess = "You are playing Person-Do-Thing.\nSECRET (a word): x\nEXPLANATION: big thing"
    assert openrouter.which_prompt(evaluator_prompt(guess)) == "evaluator"


@pytest.mark.parametrize("prompt", ["", "Hello.", "You are playing Chess.", "What is the SECRET?"])
def test_the_fake_client_reports_a_prompt_it_does_not_know(prompt):
    result = FakeClient(CONFIG).chat(FABLE, prompt, "low", 8000)
    assert result["error"].startswith("FakeClient:")
    assert result["text"] == ""


def test_the_fake_client_reports_a_game_it_does_not_know():
    prompt = encoder_prompt(dict(GAMES["person-do-thing"], name="Cat-Sit-Mat"))
    result = FakeClient(CONFIG).chat(FABLE, prompt, "low", 8000)
    assert result["error"].startswith("FakeClient:") and result["text"] == ""


def test_the_fake_client_refuses_the_calls_the_real_one_refuses():
    fake = FakeClient(CONFIG)
    for model, effort, max_tokens in [("no-such/model", "low", 8000), (FABLE, "lowest", 8000), (FABLE, "low", 0)]:
        with pytest.raises(ValueError):
            fake.chat(model, encoder_prompt(GAMES["person-do-thing"]), effort, max_tokens)
    assert fake.calls == 0


def test_the_fake_client_plays_a_whole_game_with_the_harness_s_own_prompts():
    """Every question in every game, through the real prompt, cleaning, parsing and scoring code."""
    games = pytest.importorskip("pst.games")
    questions = pytest.importorskip("pst.questions")
    prompts = pytest.importorskip("pst.prompts")
    clean = pytest.importorskip("pst.clean")
    parse = pytest.importorskip("pst.parse")
    score = pytest.importorskip("pst.score")

    fake = FakeClient(CONFIG)
    played = 0
    for game_id in games.GAME_IDS:
        game = games.load_game(game_id)
        allowed = games.game_words(game)
        for question in questions.load_questions():
            encoding = fake.chat(FABLE, prompts.encoder_prompt(game, question), "low", 8000)
            encoded, problem = parse.parse_reply(encoding["text"], {"explanation": str})
            assert problem is None, (game_id, question["id"], problem)
            cleaned = clean.clean(encoded["explanation"], allowed)
            assert cleaned["text"] == encoded["explanation"]
            assert (cleaned["struck"], cleaned["dropped"], cleaned["cut"]) == (0, 0, 0)
            assert cleaned["words"] >= 10

            decoding = fake.chat(FABLE, prompts.decoder_prompt(game, question, cleaned["text"]), "medium", 8000)
            decoded, problem = parse.parse_reply(decoding["text"], {"guess": str, "reasoning": str})
            assert problem is None, (game_id, question["id"], problem)
            quotes = score.misquotes(decoded["reasoning"], cleaned["text"])
            assert quotes["quotes"] >= 1 and quotes["missing"] == []

            evaluation = fake.chat(FABLE, prompts.evaluator_prompt(question, decoded["guess"]), "high", 6000)
            evaluated, problem = parse.parse_reply(evaluation["text"], {"score": float, "why": str})
            assert problem is None, (game_id, question["id"], problem)
            assert evaluated["score"] in SCALE
            played += 1
    assert played == 3 * 45
    assert fake.calls == 3 * played


# ---------------------------------------------------------------- the fake client: the new keys

FAKE_ENCODER_PROMPT = encoder_prompt(GAMES["person-do-thing"])
FAKE_DECODER_PROMPT = decoder_prompt(GAMES["person-do-thing"], "big hot place. no thing but many hard thing.")


def sha256_of(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def scripted(answer, prompt=FAKE_DECODER_PROMPT, model=FABLE, effort="low"):
    """The fake client's result when its script answers every call with `answer`."""
    return FakeClient(CONFIG, script=lambda model, prompt, effort: answer).chat(model, prompt, effort, 8000)


def test_the_fake_client_fills_the_new_keys_like_a_real_reply():
    result = FakeClient(CONFIG).chat(FABLE, FAKE_ENCODER_PROMPT, "low", 8000)
    assert list(result) == list(openrouter.RESULT_KEYS)
    assert re.fullmatch(r"fake-[0-9a-f]{12}", result["id"])
    assert result["provider"] == "fake"
    assert result["prompt_sha256"] == sha256_of(FAKE_ENCODER_PROMPT)
    assert result["request"] == {
        "model": FABLE,
        "messages": [{"role": "user", "content_sha256": sha256_of(FAKE_ENCODER_PROMPT)}],
        "max_tokens": 8000,
        "reasoning": {"effort": "low"},
        "response_format": {"type": "json_object"},
    }
    assert result["tries"] == [{
        "n": 1, "status": 200, "error": None, "latency_s": 0.0,
        "waited_s": 0.0, "dropped": None, "response_id": result["id"],
    }]
    assert list(result["tries"][0]) == list(openrouter.TRY_KEYS)
    assert result["native_finish_reason"] == "stop"
    assert result["created"] == openrouter.FAKE_CREATED and type(result["created"]) is int
    assert result["system_fingerprint"] is None and result["refusal"] is None

    raw = result["raw"]
    assert (raw["id"], raw["model"], raw["provider"], raw["created"]) == (
        result["id"], FABLE, "fake", result["created"])
    assert raw["choices"][0]["finish_reason"] == "stop"
    assert raw["choices"][0]["message"]["content"] == result["text"]
    assert raw["usage"]["prompt_tokens"] == result["usage"]["prompt_tokens"] > 0
    assert raw["usage"]["completion_tokens"] == result["usage"]["completion_tokens"] > 0
    assert raw["usage"]["cost"] == 0.0
    json.dumps(result, allow_nan=False)


def test_the_fake_request_follows_the_arguments_as_the_real_one_does():
    fake = FakeClient(CONFIG)
    result = fake.chat(FABLE, FAKE_ENCODER_PROMPT, None, 123, json_mode=False)
    assert result["request"] == {
        "model": FABLE, "messages": [{"role": "user", "content_sha256": result["prompt_sha256"]}], "max_tokens": 123,
    }
    assert FAKE_ENCODER_PROMPT[:40] not in json.dumps(result["request"])


@pytest.mark.parametrize("answer", [
    None,
    {"finish_reason": "content_filter", "refusal": "Blocked."},
    {"finish_reason": "length"},
    {"text": "not json at all", "cost": 0.5},
], ids=["normal", "content_filter", "length", "text"])
def test_the_real_client_reads_the_fake_body_as_the_fake_result_says(answer):
    """The fake's raw is shaped like a real body: sent through the real client, it gives the same result."""
    fake = scripted(answer, prompt=PROMPT if answer else FAKE_DECODER_PROMPT)
    prompt = PROMPT if answer else FAKE_DECODER_PROMPT
    client, _, _ = make_client(reply(200, fake["raw"]))
    real = client.chat(FABLE, prompt, "low", 8000)
    same = [name for name in openrouter.RESULT_KEYS if name not in ("latency_s", "tries")]
    assert {name: real[name] for name in same} == {name: fake[name] for name in same}
    assert [dict(entry, latency_s=0.0) for entry in real["tries"]] == fake["tries"]


def test_the_fake_client_gives_the_same_result_in_every_key_whatever_the_clock_says(monkeypatch):
    first = FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    monkeypatch.setattr(time, "time", lambda: 2_000_000_000.0)
    monkeypatch.setattr(time, "monotonic", lambda: 77.0)
    again = FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    assert first == again
    assert json.dumps(first, sort_keys=True) == json.dumps(again, sort_keys=True)
    assert first["created"] == again["created"] == first["raw"]["created"] == openrouter.FAKE_CREATED
    assert first["latency_s"] == 0.0
    # Another player gets another id; the same prompt keeps its sha256.
    other = FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "medium", 8000)
    assert other["id"] != first["id"] and other["prompt_sha256"] == first["prompt_sha256"]


def test_the_fake_client_s_own_error_is_in_raw_and_in_tries():
    result = FakeClient(CONFIG).chat(FABLE, "Hello.", "low", 8000)
    assert result["error"].startswith("FakeClient:")
    assert result["raw"]["error"]["message"] == result["tries"][0]["error"] == result["error"]
    assert result["raw"]["id"] == result["id"] and result["http_status"] == 200
    assert result["finish_reason"] is None and result["native_finish_reason"] is None
    json.dumps(result, allow_nan=False)


# ---------------------------------------------------------------- the fake client: scripted replies

def test_the_fake_client_takes_the_config_alone_or_with_a_script():
    parameters = inspect.signature(FakeClient).parameters
    assert list(parameters) == ["models_config", "script"]
    assert parameters["script"].default is None
    plain = FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    assert FakeClient(CONFIG, None).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000) == plain
    assert FakeClient(models_config=CONFIG, script=None).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000) == plain


def test_a_script_that_returns_none_changes_nothing_and_sees_the_call():
    seen = []

    def script(model, prompt, effort):
        seen.append((model, prompt, effort))
        return None

    fake = FakeClient(CONFIG, script)
    result = fake.chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    assert result == FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    assert seen == [(FABLE, FAKE_DECODER_PROMPT, "low")]
    assert fake.calls == 1
    assert scripted({}) == result          # an empty dict overrides nothing


def test_a_scripted_content_filter_reply():
    result = scripted({"finish_reason": "content_filter", "refusal": "Blocked."})
    assert list(result) == list(openrouter.RESULT_KEYS)
    assert result["text"] == "" and result["error"] is None
    assert result["finish_reason"] == "content_filter"
    assert result["native_finish_reason"] == "refusal"
    assert result["refusal"] == "Blocked."
    assert result["http_status"] == 200 and result["provider"] == "fake"
    assert result["usage"]["completion_tokens"] == 0 and result["usage"]["prompt_tokens"] > 0
    choice = result["raw"]["choices"][0]
    assert (choice["finish_reason"], choice["native_finish_reason"]) == ("content_filter", "refusal")
    assert choice["message"]["refusal"] == "Blocked." and choice["message"]["content"] == ""
    assert "error" not in result["raw"]
    assert result["tries"][0]["error"] is None and result["tries"][0]["status"] == 200
    json.dumps(result, allow_nan=False)


def test_a_scripted_refusal_text_alone_empties_the_reply_but_keeps_the_finish_reason():
    result = scripted({"refusal": "Blocked."})
    assert (result["text"], result["refusal"], result["finish_reason"], result["error"]) == ("", "Blocked.", "stop", None)


def test_a_scripted_length_reply_is_empty_unless_the_script_gives_a_text():
    result = scripted({"finish_reason": "length"})
    assert (result["text"], result["finish_reason"], result["native_finish_reason"], result["error"]) == (
        "", "length", "length", None)
    assert result["raw"]["choices"][0]["finish_reason"] == "length"

    cut = scripted({"finish_reason": "length", "text": '{"guess": "hal'})
    assert cut["text"] == '{"guess": "hal' and cut["finish_reason"] == "length"
    assert cut["raw"]["choices"][0]["message"]["content"] == '{"guess": "hal'


def test_a_scripted_text_replaces_only_the_text():
    plain = FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    result = scripted({"text": "not json at all"})
    assert result["text"] == "not json at all"
    assert result["raw"]["choices"][0]["message"]["content"] == "not json at all"
    assert result["usage"]["completion_tokens"] == len("not json at all") // 4
    changed = {"text", "usage", "raw"}
    assert {name for name in openrouter.RESULT_KEYS if result[name] != plain[name]} == changed
    assert (result["finish_reason"], result["error"], result["id"]) == ("stop", None, plain["id"])


def test_a_scripted_text_answers_a_prompt_the_fake_does_not_know():
    result = scripted({"text": "hello"}, prompt="Hello.")
    assert (result["text"], result["error"], result["finish_reason"]) == ("hello", None, "stop")


def test_a_scripted_error():
    result = scripted({"error": "HTTP 500: boom", "http_status": 500})
    assert result["error"] == "HTTP 500: boom" and result["http_status"] == 500
    assert result["text"] == "" and result["finish_reason"] is None
    assert result["tries"] == [{
        "n": 1, "status": 500, "error": "HTTP 500: boom", "latency_s": 0.0,
        "waited_s": 0.0, "dropped": None, "response_id": result["id"],
    }]
    assert result["raw"]["error"] == {"code": 500, "message": "HTTP 500: boom"}
    assert result["usage"]["cost"] == 0.0

    inside_200 = scripted({"error": "boom"})
    assert inside_200["error"] == "boom" and inside_200["http_status"] == 200 and inside_200["text"] == ""
    assert inside_200["raw"]["error"]["message"] == "boom"


def test_a_scripted_status_that_means_failure_gets_an_error():
    result = scripted({"http_status": 503})
    assert result["http_status"] == 503 and result["text"] == ""
    assert result["error"].startswith("HTTP 503") and result["tries"][0]["error"] == result["error"]


def test_a_scripted_reply_that_never_arrived():
    result = scripted({"http_status": None, "error": "network error: ConnectError: down"})
    assert list(result) == list(openrouter.RESULT_KEYS)
    assert result["raw"] is None
    assert result["error"] == "network error: ConnectError: down"
    for name in ("id", "http_status", "model_returned", "finish_reason", *NEW_REPLY_FIELDS):
        assert result[name] is None, name
    assert result["text"] == "" and result["usage"] == NO_USAGE
    assert result["tries"] == [{
        "n": 1, "status": None, "error": "network error: ConnectError: down", "latency_s": 0.0,
        "waited_s": 0.0, "dropped": None, "response_id": None,
    }]
    # What was asked is known all the same, as with the real client.
    assert result["prompt_sha256"] == sha256_of(FAKE_DECODER_PROMPT)
    assert result["request"]["messages"] == [{"role": "user", "content_sha256": result["prompt_sha256"]}]

    assert scripted({"http_status": None})["error"].startswith("FakeClient:")


def test_a_scripted_cost():
    plain = FakeClient(CONFIG).chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)
    result = scripted({"cost": 0.25})
    assert result["usage"] == dict(plain["usage"], cost=0.25)
    assert result["usage"]["cost_estimated"] is False
    assert result["raw"]["usage"]["cost"] == 0.25
    assert result["text"] == plain["text"]              # nothing else changes
    assert type(scripted({"cost": 1})["usage"]["cost"]) is float


def test_a_script_may_answer_some_calls_and_leave_the_others():
    def script(model, prompt, effort):
        if openrouter.which_prompt(prompt) == "decoder" and effort == "low":
            return {"finish_reason": "content_filter", "refusal": "Blocked."}
        return None

    fake = FakeClient(CONFIG, script=script)
    assert fake.chat(FABLE, FAKE_DECODER_PROMPT, "low", 8000)["finish_reason"] == "content_filter"
    assert fake.chat(FABLE, FAKE_DECODER_PROMPT, "medium", 8000)["finish_reason"] == "stop"
    encoding = fake.chat(FABLE, FAKE_ENCODER_PROMPT, "low", 8000)
    assert encoding == FakeClient(CONFIG).chat(FABLE, FAKE_ENCODER_PROMPT, "low", 8000)
    assert fake.calls == 3


def test_a_scripted_fake_serves_several_threads():
    fake = FakeClient(CONFIG, script=lambda model, prompt, effort: {"finish_reason": "length"} if effort == "low" else None)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(
            lambda n: fake.chat(FABLE, FAKE_DECODER_PROMPT, "low" if n % 2 else "medium", 8000), range(60)))
    assert [result["finish_reason"] for result in results] == ["length" if n % 2 else "stop" for n in range(60)]
    assert fake.calls == 60


@pytest.mark.parametrize("answer", [
    {"finish": "length"},                       # a misspelt key
    {"text": "x", "usage": {"cost": 1}},        # a key the script may not set
    "just a text",                              # not a dict
    {"text": None},
    {"text": {"guess": "x"}},
])
def test_a_script_reply_the_fake_cannot_use_is_refused(answer):
    with pytest.raises(ValueError) as raised:
        scripted(answer)
    assert str(raised.value).startswith("FakeClient:")
