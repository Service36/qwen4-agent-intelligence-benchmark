"""Small authenticated client for the installed Strata OpenAI-compatible API."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
import uuid
from typing import Callable

BASE_URL = os.environ.get("STRATA_API_BASE_URL", "http://127.0.0.1:8081")


class StrataClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        # Match the existing Native 1M acceptance client. The key is never logged or serialized.
        key = os.environ.get("STRATA_API_KEY", "").strip()
        if not key:
            raise RuntimeError("Set STRATA_API_KEY in the process environment.")
        return {"Authorization": "Bearer " + key}

    def get_json(self, path: str, timeout: float = 15.0) -> tuple[int, object]:
        req = urllib.request.Request(self.base_url + path, headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw = response.read(4_000_000)
                return response.status, json.loads(raw)
        except urllib.error.HTTPError as exc:
            raw = exc.read(100_000).decode("utf-8", "replace")
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                data = {"error": {"type": "http_error", "message": raw[:1000]}}
            return exc.code, data

    def chat(self, body: dict, *, timeout: float = 600.0,
             stop_requested: Callable[[], bool] | None = None) -> dict:
        request_id = str(uuid.uuid4())
        payload = dict(body)
        payload.update({"stream": True, "stream_options": {"include_usage": True}})
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = self._headers()
        headers["Content-Type"] = "application/json"
        headers["X-Request-ID"] = request_id
        req = urllib.request.Request(self.base_url + "/v1/chat/completions", data=data,
                                    headers=headers, method="POST")
        started = time.perf_counter()
        first_token_s = None
        text_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_parts: dict[int, dict] = {}
        events: list[dict] = []
        usage = timings = finish_reason = error = None
        http_status = None
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                http_status = response.status
                for raw in response:
                    if stop_requested and stop_requested():
                        raise InterruptedError("benchmark stopped by signal")
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    chunk = line[5:].strip()
                    if chunk == "[DONE]":
                        break
                    try:
                        event = json.loads(chunk)
                    except json.JSONDecodeError:
                        continue
                    events.append(event)
                    if event.get("error"):
                        error = event["error"]
                    if event.get("usage"):
                        usage = event["usage"]
                    if event.get("timings"):
                        timings = event["timings"]
                    choices = event.get("choices") or []
                    for choice in choices:
                        finish_reason = choice.get("finish_reason") or finish_reason
                        delta = choice.get("delta") or {}
                        content = delta.get("content")
                        reasoning = delta.get("reasoning_content")
                        if content:
                            text_parts.append(content)
                            if first_token_s is None:
                                first_token_s = time.perf_counter() - started
                        if reasoning:
                            reasoning_parts.append(reasoning)
                            if first_token_s is None:
                                first_token_s = time.perf_counter() - started
                        for item in delta.get("tool_calls") or []:
                            idx = item.get("index", 0)
                            row = tool_parts.setdefault(idx, {"id": None, "type": "function", "function": {"name": "", "arguments": ""}})
                            if item.get("id"):
                                row["id"] = item["id"]
                            if item.get("type"):
                                row["type"] = item["type"]
                            fn = item.get("function") or {}
                            if fn.get("name"):
                                row["function"]["name"] += fn["name"]
                            if fn.get("arguments"):
                                row["function"]["arguments"] += fn["arguments"]
        except urllib.error.HTTPError as exc:
            http_status = exc.code
            raw = exc.read(100_000).decode("utf-8", "replace")
            try:
                error = json.loads(raw).get("error", {"type": "http_error", "message": raw[:1000]})
            except json.JSONDecodeError:
                error = {"type": "http_error", "message": raw[:1000]}
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            error = {"type": "transport_error", "message": type(exc).__name__}
        elapsed = time.perf_counter() - started
        tool_calls = [tool_parts[i] for i in sorted(tool_parts)]
        assistant = {
            "role": "assistant",
            "content": "".join(text_parts),
            "reasoning_content": "".join(reasoning_parts),
        }
        if tool_calls:
            assistant["tool_calls"] = tool_calls
        return {
            "request_id": request_id,
            "http_status": http_status,
            "elapsed_s": elapsed,
            "ttft_s": first_token_s,
            "finish_reason": finish_reason,
            "usage": usage,
            "timings": timings,
            "error": error,
            "assistant": assistant,
            "events": events,
        }

    def correlate_recent_metric(self, request_started_epoch: float, request_ended_epoch: float,
                                prompt_tokens: int | None, finish_reason: str | None) -> dict:
        """Best-effort correlation with Strata's recent request telemetry; ambiguous rows are not guessed."""
        code, metrics = self.get_json("/metrics", timeout=15)
        if code != 200 or not isinstance(metrics, dict):
            return {"available": False, "reason": "metrics_endpoint_unavailable"}
        rows = metrics.get("requests") or []
        candidates = []
        for row in rows:
            at = row.get("time")
            tokens = row.get("prompt_tokens")
            if not isinstance(at, (int, float)) or not isinstance(tokens, int):
                continue
            if request_started_epoch - 3.0 <= at <= request_ended_epoch + 3.0 and tokens == prompt_tokens:
                if finish_reason is None or row.get("finish") == finish_reason:
                    candidates.append(row)
        if len(candidates) != 1:
            return {"available": False, "reason": "no_unique_time_prompt_finish_match", "candidate_count": len(candidates)}
        row = candidates[0]
        fields = ("id", "time", "finish", "prompt_tokens", "prompt_total", "prompt_read", "reused",
                  "drafts_offered", "drafts_accepted", "hit_rate", "duration_s", "first_engine_token_s",
                  "prompt_ms", "decode_ms", "decode_tok_s", "engine_generated", "file_blobs", "file_mb", "ram_blobs",
                  "reasoning_recoveries", "reasoning_repeat_coverage")
        return {"available": True, "correlation": "unique recent row matching prompt tokens, finish reason, and request time window",
                "metrics_id": row.get("id"), "values": {k: row.get(k) for k in fields}}
