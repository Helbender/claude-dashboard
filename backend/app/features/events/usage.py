"""Tokens, context and cost of a session, read from Claude Code's transcript (JSONL).

The transcript format is internal to Claude Code: anything unexpected is skipped, so a change
there costs numbers, not errors.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.core.config import settings


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    context_tokens: int | None = None
    cost_usd: Decimal | None = None
    model: str | None = None


def _lines(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8", errors="replace") as file:
        for line in file:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                yield entry


def _count(usage: dict[str, Any], key: str) -> int:
    value = usage.get(key)
    return value if isinstance(value, int) else 0


def read_usage(transcript_path: str) -> Usage | None:
    """None when the file is missing or is not one of Claude Code's transcripts."""
    path = Path(transcript_path).resolve()
    if not path.is_relative_to((settings.claude_config_dir / "projects").resolve()):
        return None
    if not path.is_file():
        return None

    result = Usage()
    # A message spans several lines that repeat its usage: keep the last one per message id
    messages: dict[str, dict[str, Any]] = {}
    # ponytail: re-reads whole files every turn; remember the offset if transcripts reach 100s of MB
    for file in (path, *(path.parent / path.stem / "subagents").glob("*.jsonl")):
        is_main = file == path
        for entry in _lines(file):
            if is_main and entry.get("type") == "cost-state":
                # Running total, written when the session closes. Zero after real messages means
                # it was not recorded; unknown models make it too low
                cost = entry.get("totalCostUSD")
                known = (
                    isinstance(cost, int | float)
                    and (cost > 0 or not messages)
                    and not entry.get("hasUnknownModelCost")
                )
                result.cost_usd = Decimal(str(cost)) if known else None
            message = entry.get("message")
            if entry.get("type") != "assistant" or not isinstance(message, dict):
                continue
            usage, model = message.get("usage"), message.get("model")
            if not isinstance(usage, dict) or model == "<synthetic>":
                continue
            messages[str(message.get("id"))] = usage
            if is_main:
                # A resumed session: the last total no longer covers everything
                result.cost_usd = None
            if is_main and not entry.get("isSidechain"):
                result.model = model if isinstance(model, str) else None
                result.context_tokens = (
                    _count(usage, "input_tokens")
                    + _count(usage, "cache_read_input_tokens")
                    + _count(usage, "cache_creation_input_tokens")
                )

    for usage in messages.values():
        result.input_tokens += _count(usage, "input_tokens")
        result.output_tokens += _count(usage, "output_tokens")
        result.cache_read_tokens += _count(usage, "cache_read_input_tokens")
        result.cache_write_tokens += _count(usage, "cache_creation_input_tokens")
    return result
