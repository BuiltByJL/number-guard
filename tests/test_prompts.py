import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import prompts


def _swift_instructions(src: str) -> str:
    block = re.search(r'let instructionsText = """\n(.*?)\n\s*"""', src, re.S).group(1)
    lines = [l[4:] if l.startswith("    ") else l for l in block.split("\n")]
    return "\n".join(lines).replace("\\\n", "")


def test_instructions_match_swift_copy():
    src = (ROOT / "apple" / "apple_cleanup.swift").read_text()
    assert prompts.INSTRUCTIONS == _swift_instructions(src)


def test_examples_match_swift_copy():
    src = (ROOT / "apple" / "apple_cleanup.swift").read_text()
    for raw, cleaned in prompts.EXAMPLES:
        assert f'"{raw}"' in src
        assert '"' + cleaned.replace("\n", "\\n") + '"' in src
    assert len(prompts.EXAMPLES) == 9


def test_messages_shape():
    assert len(prompts.messages("hi", "full")) == 1 + 18 + 1
    assert len(prompts.messages("hi", "instr")) == 2
    assert prompts.messages("hi", "instr")[-1]["content"] == "<transcript>\nhi\n</transcript>"
