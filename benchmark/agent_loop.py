"""A complete client-side agent loop over Strata API tool calls and virtual tools."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import time
from collections import Counter
from typing import Callable

from .api_client import StrataClient
from .scenarios import SCENARIOS, SYSTEM_PROMPT
from .telemetry import ResourceSampler
from .tokenizer_utils import QwenTokenizer, request_shell, tool_history_messages
from .virtual_tools import VirtualSystem, invoke_tool, tool_schemas

MAX_STEPS = 16
MAX_TOKENS_PER_REQUEST = 6144
MAX_COMPLETION_TOKENS_PER_RUN = 24576


def atomic_json(path: pathlib.Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with tmp.open("rb") as f:
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _tool_signature(name: str, arguments: str) -> str:
    try:
        val = json.dumps(json.loads(arguments), ensure_ascii=False, sort_keys=True)
    except json.JSONDecodeError:
        val = arguments
    return name + ":" + val


def _is_context_error(error: dict | None) -> bool:
    message = str((error or {}).get("message", "")).lower()
    return any(s in message for s in ("context length", "max context", "prompt is too long", "too many tokens", "context is full"))


def _api_failure_class(response: dict) -> str:
    if response.get("http_status") is None:
        return "infrastructure_error"
    if _is_context_error(response.get("error")):
        return "generation_limit"
    if response.get("http_status") in (502, 503, 504):
        return "infrastructure_error"
    return "api_error"


def _checkpoint(path: pathlib.Path | None, state: dict) -> None:
    if path:
        atomic_json(path, state)


def run_agent_case(*, kv: str, effort: str, seed: int, scenario_id: str, context_target: int,
                   user_prompt: str, fixture_sha256: str, profile_manifest_sha256: str,
                   api: StrataClient, tokenizer: QwenTokenizer, checkpoint_path: pathlib.Path | None,
                   resume: dict | None = None, stop_requested: Callable[[], bool] | None = None,
                   runtime_check: Callable[[], tuple[bool, dict]] | None = None) -> dict:
    spec = SCENARIOS[scenario_id]
    schemas = tool_schemas(scenario_id)
    now_id = resume.get("run_id") if resume else hashlib.sha256(f"{time.time_ns()}:{scenario_id}:{kv}:{effort}:{seed}".encode()).hexdigest()[:20]
    system = VirtualSystem(scenario_id, resume.get("virtual_state") if resume else None)
    messages = resume.get("messages") if resume else [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_prompt}]
    traces = list(resume.get("api_traces", [])) if resume else []
    step_records = list(resume.get("steps", [])) if resume else []
    total_completion = int(resume.get("completion_tokens_total", 0)) if resume else 0
    final_text = str(resume.get("final_text", "")) if resume else ""
    run_started = time.time() - (float(resume.get("elapsed_s", 0)) if resume else 0)
    max_context = int(profile_max_context or (resume or {}).get("profile_max_context", 1048576 if kv == "q4_0" else 131072))
    sampler = ResourceSampler()
    sampler.start()
    finish = "running"
    api_failure = None
    repeated = Counter()
    last_signature = None
    for step in range(len(step_records), MAX_STEPS):
        if stop_requested and stop_requested():
            finish = "interrupted"
            break
        body = request_shell(messages, schemas, effort, seed=seed, max_tokens=MAX_TOKENS_PER_REQUEST)
        local_prompt_tokens = tokenizer.count(body)
        if local_prompt_tokens + MAX_TOKENS_PER_REQUEST + 64 > max_context:
            finish = "generation_limit"
            api_failure = {"type": "context_budget_precheck", "message": "serialized prompt plus fixed output allowance exceeds the active model context"}
            break
        api_status_before = api.get_json("/v1/status", timeout=15)
        status_obj = api_status_before[1] if api_status_before[0] == 200 and isinstance(api_status_before[1], dict) else {}
        activity_before = status_obj.get("activity") or {}
        wait_started = time.monotonic()
        while int(activity_before.get("in_flight") or 0) > 0:
            if stop_requested and stop_requested():
                finish = "interrupted"
                break
            if time.monotonic() - wait_started > 600:
                finish = "infrastructure_error"
                api_failure = {"type": "external_request_busy", "message": "another inference request remained active for 600 seconds"}
                break
            time.sleep(2)
            code, latest = api.get_json("/v1/status", timeout=15)
            activity_before = (latest.get("activity") or {}) if code == 200 and isinstance(latest, dict) else {"in_flight": 1}
        if finish != "running":
            break
        if runtime_check:
            runtime_ok, runtime_detail = runtime_check()
            if not runtime_ok:
                finish = "profile_mismatch"
                api_failure = {"type": "profile_mismatch", "details": runtime_detail}
                break
        request_started_epoch = time.time()
        try:
            response = api.chat(body, timeout=900, stop_requested=stop_requested)
        except InterruptedError:
            finish = "interrupted"
            api_failure = {"type": "interrupted", "message": "stream closed after stop signal"}
            break
        actual_usage = response.get("usage") or {}
        request_ended_epoch = time.time()
        after_code, after_status = api.get_json("/v1/status", timeout=15)
        activity_after = (after_status.get("activity") or {}) if after_code == 200 and isinstance(after_status, dict) else {}
        before_requests = activity_before.get("requests")
        after_requests = activity_after.get("requests")
        external_overlap = max(0, int(after_requests) - int(before_requests) - 1) if isinstance(before_requests, int) and isinstance(after_requests, int) else None
        engine_metrics = api.correlate_recent_metric(request_started_epoch, request_ended_epoch,
                                                     actual_usage.get("prompt_tokens"), response.get("finish_reason"))
        completion = int(actual_usage.get("completion_tokens") or 0)
        total_completion += completion
        trace = {
            "step": step + 1, "request_id": response.get("request_id"),
            "request": body, "response": response,
            "engine_request_metrics": engine_metrics,
            "possible_external_requests_during_call": external_overlap,
            "context": {"local_rendered_prompt_tokens": local_prompt_tokens,
                        "server_prompt_tokens": actual_usage.get("prompt_tokens"),
                        "cached_prompt_tokens": (actual_usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
                        "token_count_delta": (actual_usage.get("prompt_tokens") - local_prompt_tokens) if isinstance(actual_usage.get("prompt_tokens"), int) else None,
                        "context_target": context_target, "context_target_delta": local_prompt_tokens - context_target,
                        "message_components": tokenizer.message_components(messages),
                        "prompt_new_tokens": actual_usage.get("prompt_tokens"),
                        "conversation_cache_hit": bool((actual_usage.get("prompt_tokens_details") or {}).get("cached_tokens"))},
            "external_activity_before": {k: activity_before.get(k) for k in ("requests", "in_flight", "last_request_at")},
            "external_activity_after": {k: activity_after.get(k) for k in ("requests", "in_flight", "last_request_at")},
        }
        traces.append(trace)
        if response.get("error") or response.get("http_status") != 200:
            finish = _api_failure_class(response)
            api_failure = response.get("error") or {"type": "http_error", "status": response.get("http_status")}
            _checkpoint(checkpoint_path, {"run_id": now_id, "fixture_sha256": fixture_sha256,
                                          "profile_manifest_sha256": profile_manifest_sha256, "kv": kv,
                                          "effort": effort, "seed": seed, "scenario_id": scenario_id,
                                          "context_target": context_target, "profile_max_context": max_context,
                                          "messages": messages, "virtual_state": system.snapshot(), "api_traces": traces,
                                          "steps": step_records, "completion_tokens_total": total_completion,
                                          "final_text": final_text, "elapsed_s": time.time() - run_started})
            break
        assistant = response.get("assistant") or {"role": "assistant", "content": ""}
        finish_reason = response.get("finish_reason")
        tool_calls = assistant.get("tool_calls") or []
        step_records.append({"step": step + 1, "finish_reason": finish_reason,
                             "prompt_tokens": actual_usage.get("prompt_tokens"),
                             "completion_tokens": completion,
                             "reasoning_tokens": (actual_usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                             "tool_call_count": len(tool_calls), "wall_s": response.get("elapsed_s"),
                             "ttft_s": response.get("ttft_s"), "timings": response.get("timings")})
        if finish_reason == "length":
            messages.append(assistant)
            finish = "generation_limit"
            final_text = assistant.get("content") or ""
            break
        if not tool_calls:
            messages.append(assistant)
            finish = "completed"
            final_text = assistant.get("content") or ""
            break
        executed_calls = []
        for call in tool_calls:
            if stop_requested and stop_requested():
                finish = "interrupted"
                break
            call_id = call.get("id") or f"missing-{step}-{len(step_records)}"
            fn = call.get("function") or {}
            name, arguments = fn.get("name", ""), fn.get("arguments", "{}")
            signature = _tool_signature(name, arguments)
            repeated[signature] = repeated[signature] + 1 if signature == last_signature else 1
            last_signature = signature
            result = invoke_tool(system, name, arguments, call_id)
            if system.data.get("events"):
                system.data["events"][-1]["agent_step"] = step + 1
            executed_calls.append({"call_id": call_id, "name": name, "arguments": arguments, "result": result})
            if repeated[signature] >= 3:
                finish = "loop_detected"
                break
        messages.extend(tool_history_messages(assistant, executed_calls))
        if finish != "running":
            break
        if total_completion >= MAX_COMPLETION_TOKENS_PER_RUN:
            finish = "generation_limit"
            break
        _checkpoint(checkpoint_path, {"run_id": now_id, "fixture_sha256": fixture_sha256,
                                      "profile_manifest_sha256": profile_manifest_sha256, "kv": kv,
                                      "effort": effort, "seed": seed, "scenario_id": scenario_id,
                                      "context_target": context_target, "profile_max_context": max_context,
                                      "messages": messages, "virtual_state": system.snapshot(), "api_traces": traces,
                                      "steps": step_records, "completion_tokens_total": total_completion,
                                      "final_text": final_text, "elapsed_s": time.time() - run_started})
    else:
        finish = "step_limit"
    resources = sampler.stop()
    if checkpoint_path and finish in ("interrupted", "infrastructure_error", "api_error", "profile_mismatch"):
        _checkpoint(checkpoint_path, {"run_id": now_id, "fixture_sha256": fixture_sha256,
                                      "profile_manifest_sha256": profile_manifest_sha256, "kv": kv,
                                      "effort": effort, "seed": seed, "scenario_id": scenario_id,
                                      "context_target": context_target, "profile_max_context": max_context,
                                      "messages": messages, "virtual_state": system.snapshot(), "api_traces": traces,
                                      "steps": step_records, "completion_tokens_total": total_completion,
                                      "final_text": final_text, "elapsed_s": time.time() - run_started})
    evaluated = system.evaluate(final_text, "completed" if finish == "completed" else finish)
    all_tool_calls = sum(x.get("tool_call_count", 0) for x in step_records)
    reasoning_tokens = sum(int(x.get("reasoning_tokens") or 0) for x in step_records)
    completion_tokens = sum(int(x.get("completion_tokens") or 0) for x in step_records)
    passing_events = [e for e in evaluated.get("events", []) if e.get("tool") == "run_tests" and (e.get("result") or {}).get("passed") is True]
    first_pass_step = min((int(e.get("agent_step") or 0) for e in passing_events), default=None)
    elapsed_to_first_pass = (sum(float(x.get("wall_s") or 0) for x in step_records if x.get("step", 0) <= first_pass_step)
                             if first_pass_step is not None else None)
    outcome = "successful_completion" if finish == "completed" and evaluated["task_success"] else \
              "unsuccessful_completion" if finish == "completed" else finish
    result = {
        "schema_version": 1, "run_id": now_id, "kv": kv, "effort": effort,
        "scenario_id": scenario_id, "scenario_title": spec["title"], "context_target_tokens": context_target,
        "seed": seed, "fixture_sha256": fixture_sha256,
        "profile_manifest_sha256": profile_manifest_sha256,
        "started_at_epoch": run_started, "elapsed_s": time.time() - run_started,
        "finish_status": finish, "classification": outcome, "api_error": api_failure,
        "agent_steps": step_records, "tool_calls": all_tool_calls,
        "completion_tokens": completion_tokens, "reasoning_tokens": reasoning_tokens,
        "first_passing_check_step": first_pass_step, "wall_seconds_to_first_passing_check": elapsed_to_first_pass,
        "final_text": final_text, "score_evidence": evaluated,
        "resource_metrics": resources, "api_traces": traces,
        "possible_external_requests_during_calls": sum(int(x.get("possible_external_requests_during_call") or 0) for x in traces),
        "sampling": {"temperature": 0.0, "top_p": 1.0, "seed": seed,
                     "max_tokens_per_request": MAX_TOKENS_PER_REQUEST,
                     "completion_token_budget": MAX_COMPLETION_TOKENS_PER_RUN,
                     "max_steps": MAX_STEPS},
        "reasoning_preservation_policy": "prior reasoning_content is retained in every assistant message; Qwen template default preserves it when preserve_thinking is undefined",
    }
    if checkpoint_path and finish not in ("interrupted", "infrastructure_error", "api_error", "profile_mismatch"):
        checkpoint_path.unlink(missing_ok=True)
    return result
