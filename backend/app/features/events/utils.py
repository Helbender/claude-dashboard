"""Turns hook payloads into short text that is safe to store."""

import re
from typing import Any

HIDDEN = "[oculto]"
MAX_SUMMARY = 300
MAX_TITLE = 80
# Looked at before cutting to MAX_SUMMARY; also keeps the patterns fast on huge prompts
_MAX_SCANNED = 2000

_SECRET_WORD = (
    r"(?:api[_-]?key|access[_-]?key|token|secret|passw(?:or)?d|passphrase|pwd|credential|cookie)"
)
# Possessive (*+) and bounded: without that, long runs of dashes or words take seconds
_SECRETS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*-----|$)", re.S), HIDDEN),
    # https://user:password@host, https://token@host
    (re.compile(r"://[^\s/\"']+@"), f"://{HIDDEN}@"),
    (re.compile(r"(?i)(authorization\\?[\"']?\s*[:=]\s*)[^\"'\r\n]+"), rf"\1{HIDDEN}"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[\w.~+/=-]{8,}"), rf"\1 {HIDDEN}"),
    # curl -u user:password, sshpass -p password
    (re.compile(r"(\bcurl\b[^|;\n]*?\s(?:-u|--user)[\s=]*)\S+"), rf"\1{HIDDEN}"),
    (re.compile(r"(\bsshpass\s+-p\s*)\S+"), rf"\1{HIDDEN}"),
    # MY_TOKEN=x, "password": "x", --api-key x
    (
        re.compile(
            rf"(?i)({_SECRET_WORD}[\w-]*+\\?[\"']?(?:\s*[:=]\s*|\s+(?=[\"']))"
            rf"|--(?:(?!{_SECRET_WORD})[\w-]){{0,40}}{_SECRET_WORD}[\w-]*+\s+)"
            r"(\\?\"[^\"]*\"?|'[^']*'?|[^\s\"'&;,]+)"
        ),
        rf"\1{HIDDEN}",
    ),
    (
        re.compile(
            r"\b(?:sk-|pk_|rk_|sk_|gh[a-z]_|github_pat_|glpat-|xox[a-z]-|AKIA|AIza|npm_|hf_)[\w-]{10,}"
        ),
        HIDDEN,
    ),
    (re.compile(r"\beyJ[\w-]+\.[\w-]+(?:\.[\w-]+)?"), HIDDEN),
    # Anything long that mixes cases and digits looks like a key
    (re.compile(r"\b(?=\w*[a-z])(?=\w*[A-Z])(?=\w*\d)\w{32,}\b"), HIDDEN),
)

# Only these arguments are ever stored: never file contents, never unknown (MCP) arguments
_SUMMARY_KEYS = ("file_path", "notebook_path", "command", "pattern", "url", "query", "description")


def redact(text: str) -> str:
    text = text[:_MAX_SCANNED]
    for pattern, replacement in _SECRETS:
        text = pattern.sub(replacement, text)
    if len(text) > MAX_SUMMARY:
        text = text[:MAX_SUMMARY] + "…"
    # Postgres text cannot hold NUL
    return text.replace("\x00", "")


def make_title(text: str) -> str | None:
    """First line with text, short enough for a list."""
    line = next((line.strip() for line in redact(text).splitlines() if line.strip()), None)
    if line and len(line) > MAX_TITLE:
        return line[:MAX_TITLE].rstrip() + "…"
    return line


def summarize_tool(tool_name: str | None, tool_input: dict[str, Any]) -> str | None:
    if tool_name is None or tool_name.startswith("mcp__"):
        return None
    for key in _SUMMARY_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return redact(value.partition("?")[0] if key == "url" else value)
    return None
