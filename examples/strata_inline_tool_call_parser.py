"""Parser-only reproduction for Strata issue #8057. This does not execute tools."""
from serve import frontend

CALL_1 = ("<tool_call>\n<function=read>\n<parameter=file_path>\n"
          "fixture://alpha\n</parameter>\n</function>\n</tool_call>")
CALL_2 = ("<tool_call>\n<function=inspect>\n<parameter=name>\n"
          "beta\n</parameter>\n</function>\n</tool_call>")
TOOLS = [
    {"name": "read", "description": "", "input_schema": {"type": "object"}},
    {"name": "inspect", "description": "", "input_schema": {"type": "object"}},
]

for label, text in {"inline": "Checking." + CALL_1 + CALL_2,
                    "newline": "Checking.\n" + CALL_1 + CALL_2}.items():
    parser = frontend.OutputParser(thinking=True, tools=TOOLS, stream_tools=False, recover=True)
    events = list(parser.feed(text) or []) + list(parser.finish(None) or [])
    calls = [event for event in events if getattr(event, "kind", None) == "tool_call"]
    print(label, {"rescued": parser.rescued, "refused": parser.refused, "parsed_calls": len(calls)})
