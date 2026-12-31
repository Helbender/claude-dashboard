import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from app.core.config import settings
from app.features.events.usage import read_usage


def _message(message_id: str, output: int, model: str = "opus") -> str:
    usage = {"input_tokens": 1, "output_tokens": output, "cache_creation_input_tokens": 20}
    return json.dumps(
        {"type": "assistant", "message": {"id": message_id, "model": model, "usage": usage}}
    )


def test_counts_each_message_once_and_adds_subagents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "claude_config_dir", tmp_path)
    transcript = tmp_path / "projects/p/s.jsonl"
    subagents = tmp_path / "projects/p/s/subagents"
    subagents.mkdir(parents=True)
    lines = [_message("a", 1), _message("a", 7), "not json", "[]", _message("b", 2)]
    transcript.write_text("\n".join([*lines, _message("c", 99, model="<synthetic>")]))
    (subagents / "agent-1.jsonl").write_text(_message("d", 30, model="haiku"))

    usage = read_usage(str(transcript))
    assert usage is not None
    assert (usage.output_tokens, usage.input_tokens, usage.cache_write_tokens) == (39, 3, 60)
    # Context and model are the main conversation's, and cost waits for the session to close
    assert (usage.context_tokens, usage.model, usage.cost_usd) == (21, "opus", None)


@pytest.mark.parametrize(
    ("kinds", "expected"),
    [
        (["message", 0.5], Decimal("0.5")),
        (["message", 0.5, "message", 0.8], Decimal("0.8")),
        # Resumed and not closed again; closed without a total
        (["message", 0.5, "message"], None),
        (["message", 0], None),
    ],
)
def test_cost_is_the_last_total_if_it_covers_everything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kinds: list[Any], expected: Decimal | None
) -> None:
    monkeypatch.setattr(settings, "claude_config_dir", tmp_path)
    transcript = tmp_path / "projects/p/s.jsonl"
    transcript.parent.mkdir(parents=True)
    transcript.write_text(
        "\n".join(
            _message(str(index), 1)
            if kind == "message"
            else json.dumps({"type": "cost-state", "totalCostUSD": kind})
            for index, kind in enumerate(kinds)
        )
    )
    usage = read_usage(str(transcript))
    assert usage is not None
    assert usage.cost_usd == expected


def test_only_reads_transcripts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "claude_config_dir", tmp_path / "claude")
    outside = tmp_path / "other.jsonl"
    outside.write_text(_message("a", 1))
    assert read_usage(str(outside)) is None
    assert read_usage(str(tmp_path / "claude/projects/../../other.jsonl")) is None
    assert read_usage(str(tmp_path / "claude/projects/missing.jsonl")) is None
