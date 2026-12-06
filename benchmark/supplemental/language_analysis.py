"""Unicode based language-anomaly heuristics for saved traces; results are review flags, not ground truth."""
from __future__ import annotations

import collections
import json
import pathlib
import re
import unicodedata

TECH_TERMS = {"api", "yaml", "json", "python", "qwen", "strata", "kv", "gpu", "cpu", "http", "https", "url", "sql", "docker", "systemd", "config", "configs", "token", "tokens", "prompt", "prefill", "decode", "cache", "rollback", "commit", "branch", "schema", "regex", "ast", "utf", "sha256", "linux", "ubuntu", "rocm", "cuda", "mtp", "int8", "q4_0", "iq3_m", "iq4_nl", "openai", "endpoint", "tool", "tools", "benchmark", "dataset", "fixture", "runtime", "engine", "memory", "high", "low", "seed", "status", "log", "logs", "vram", "ram", "jsonl", "csv", "html", "server", "service", "request", "response", "model", "file", "check", "test", "result", "context", "thread", "client", "source", "data", "performance", "reasoning", "report", "script", "agent", "agents", "temperature", "sampling", "system", "user", "prompted", "strict", "pass", "fail", "rollback", "prefill", "decode", "usage", "tool_call"}
URL_RE = re.compile(r"(?:https?://|www\.)\S+|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", re.I)
PATH_RE = re.compile(r"(?<!\w)(?:[A-Za-z]:\\|/|\.\.?/)[^\s,;]+|\b(?:[\w.-]+/)+[\w.-]+\b")
CODE_RE = re.compile(r"```.*?```|`[^`]+`", re.S)
TOKEN_RE = re.compile(r"[\w]+(?:[-'][\w]+)*", re.UNICODE)
SENT_RE = re.compile(r"(?<=[.!?。！？])\s+|\n+")
RU_CUES = {"и", "в", "на", "что", "это", "для", "как", "но", "при", "если", "модель", "ответ", "данные", "ошибка", "результат", "проверка", "пользователь", "контекст", "можно", "нужно", "были", "будет", "является", "поэтому", "однако"}
EN_CUES = {"the", "and", "is", "are", "was", "were", "with", "from", "this", "that", "for", "not", "can", "could", "should", "because", "there", "their", "we", "you", "it", "result", "however", "therefore"}
ABSURD_PATTERNS = [re.compile(x, re.I) for x in (r"\b(?:Ты|вы|я)[- ]?(?:offer|output|tool|check)[- ]?(?:ил|ил(?:а)?|е|ах)\b", r"\b(?:в|на|кто|что)[A-Za-z]{3,}(?:е|а|ы|ить|ил)\b", r"\b(?:[А-Яа-я]{2,})(?:offer|output|token|check|think)[А-Яа-я]+\b")]


def _scripts(word: str) -> set[str]:
    out = set()
    for ch in word:
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        for marker, label in (("CYRILLIC", "Cyrillic"), ("LATIN", "Latin"), ("CJK", "Han"), ("HIRAGANA", "Japanese"), ("KATAKANA", "Japanese"), ("ARABIC", "Arabic"), ("GREEK", "Greek"), ("HEBREW", "Hebrew")):
            if marker in name:
                out.add(label)
                break
        else:
            out.add("Other")
    return out


def _mask_exempt(text: str) -> str:
    text = CODE_RE.sub(" ", text)
    text = re.sub(r"\[[^\]\n]{1,160}\]\((?:https?://)?[^)\n]{1,500}\)", " ", text)
    text = URL_RE.sub(" ", text)
    text = PATH_RE.sub(" ", text)
    text = re.sub(r"(?m)^\s*(?:\$|PS>)\s*[^\n]+", " ", text)
    text = re.sub(r"(?mi)^\s*(?:bash|python3?|curl|git|llm|systemctl|ssh|sudo|pip|docker)\s+[^\n]+", " ", text)
    # Quoted material is treated as source text rather than the speaker's language choice.
    text = re.sub(r"(?:\"[^\"\n]*\"|'[^'\n]*'|«[^»\n]*»|“[^”\n]*”)", " ", text)
    return text


def analyze_text(text: str, *, expected_language: str = "ru", output_tokens: int | None = None) -> dict:
    masked = _mask_exempt(text or "")
    tokens = list(TOKEN_RE.finditer(masked))
    mixed = []
    han = []
    foreign = []
    damaged = []
    for match in tokens:
        word = match.group(0)
        lower = word.lower()
        scripts = _scripts(word)
        if "Han" in scripts:
            han.append(word)
        if len(scripts) > 1:
            mixed.append({"fragment": word, "scripts": sorted(scripts)})
            if not (lower.replace("_", "") in TECH_TERMS or lower in TECH_TERMS):
                damaged.append(word)
        letters = sum(ch.isalpha() for ch in word)
        if expected_language == "ru" and "Latin" in scripts and "Cyrillic" not in scripts and letters >= 3 and lower not in TECH_TERMS and not lower.isupper():
            foreign.append(word)
        elif expected_language == "en" and "Cyrillic" in scripts and "Latin" not in scripts and letters >= 3 and lower not in TECH_TERMS:
            foreign.append(word)
    switches = []
    for sentence in SENT_RE.split(masked):
        seq = []
        for m in TOKEN_RE.finditer(sentence):
            word = m.group(0).lower()
            scripts = _scripts(word)
            if scripts == {"Cyrillic"}:
                seq.append(("ru", word))
            elif scripts == {"Latin"} and word not in TECH_TERMS:
                seq.append(("en", word))
            elif "Han" in scripts:
                seq.append(("zh", word))
        transitions = [(seq[i - 1], seq[i]) for i in range(1, len(seq)) if seq[i - 1][0] != seq[i][0]]
        switches.extend({"sentence_fragment": sentence[:240], "from": a[0], "to": b[0], "anchors": [a[1], b[1]]} for a, b in transitions)
    repeated = []
    normalized = [m.group(0).lower() for m in TOKEN_RE.finditer(masked)]
    for n in (3, 4, 5, 6):
        counts = collections.Counter(tuple(normalized[i:i+n]) for i in range(max(0, len(normalized)-n+1)))
        repeated.extend({"phrase": " ".join(phrase), "count": count} for phrase, count in counts.items() if count >= 3)
    absurd = []
    for pat in ABSURD_PATTERNS:
        absurd.extend(m.group(0) for m in pat.finditer(masked))
    anomalies = len(han) + len(mixed) + len(foreign) + len(damaged) + len(switches) + len(repeated) + len(absurd)
    if output_tokens is None:
        output_tokens = max(1, len(tokens))
    return {"heuristic_only": True, "expected_language": expected_language, "anomaly_count": anomalies,
            "output_tokens_for_rate": output_tokens, "anomalies_per_1000_tokens": round(1000 * anomalies / max(1, output_tokens), 4),
            "han_character_count": sum(sum(1 for c in x if "CJK UNIFIED IDEOGRAPH" in unicodedata.name(c, "")) for x in han),
            "han_fragments": han, "foreign_word_fragments": foreign, "mixed_script_words": mixed,
            "damaged_word_fragments": damaged, "sentence_language_switches": switches,
            "repeated_phrases": repeated, "possible_absurd_constructions": absurd}


def analyze_result(row: dict, tokenizer=None) -> dict:
    final = row.get("final_text") or ""
    reasoning = []
    tool_args = []
    for trace in row.get("api_traces", []):
        response = trace.get("response") or {}
        assistant = response.get("assistant") or {}
        if assistant.get("reasoning_content"):
            reasoning.append(assistant["reasoning_content"])
        for call in assistant.get("tool_calls") or []:
            args = ((call.get("function") or {}).get("arguments"))
            if args:
                tool_args.append(args)
    def tok_count(text, fallback):
        if tokenizer:
            try: return tokenizer.count_text(text)
            except Exception: pass
        return max(1, len(TOKEN_RE.findall(text))) if text else 0
    user_text = ""
    system_text = ""
    for trace in row.get("api_traces", []):
        request = trace.get("request") or {}
        for msg in request.get("messages", []):
            if msg.get("role") == "user":
                user_text = str(msg.get("content") or "")
                break
            if msg.get("role") == "system" and not system_text:
                system_text = str(msg.get("content") or "")
        if user_text: break
    effective_prompt = system_text + "\n" + user_text[-2000:]
    cyr = sum(1 for c in effective_prompt if "CYRILLIC" in unicodedata.name(c, ""))
    lat = sum(1 for c in effective_prompt if "LATIN" in unicodedata.name(c, ""))
    expected_language = "ru" if cyr > max(10, lat * 0.25) else "en"
    channels = {"final_user_answer": analyze_text(final, expected_language=expected_language, output_tokens=tok_count(final, None)),
                "reasoning_content": analyze_text("\n".join(reasoning), expected_language="any", output_tokens=int(row.get("reasoning_tokens") or tok_count("\n".join(reasoning), None))),
                "tool_arguments": analyze_text("\n".join(tool_args), expected_language="any", output_tokens=tok_count("\n".join(tool_args), None))}
    channel_counts = {k: v["anomaly_count"] for k,v in channels.items()}
    return {"run_id": row.get("run_id"), "kv": row.get("kv"), "effort": row.get("effort"), "scenario_id": row.get("scenario_id"),
            "context_target_tokens": row.get("context_target_tokens"), "expected_final_language": expected_language, "channels": channels,
            "response_has_language_anomaly": channel_counts["final_user_answer"] > 0,
            "heuristics_note": "Unicode and lexicon heuristics may flag names, loanwords, quoted text, or domain jargon; inspect saved fragments."}


def analyze_directory(results_root: pathlib.Path, output_path: pathlib.Path) -> dict:
    records = []
    for path in sorted(results_root.glob("**/*.json")):
        try: row = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError): continue
        if "api_traces" in row and "final_text" in row:
            records.append(analyze_result(row))
    data = {"schema_version": 1, "analysis_type": "supplemental_language_heuristics", "result_count": len(records), "results": records}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data
