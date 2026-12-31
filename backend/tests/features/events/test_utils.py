import time

import pytest

from app.features.events.utils import MAX_SUMMARY, redact, summarize_tool


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("export API_KEY=abc123", "abc123"),
        ("DB_PASSWORD='hunter two' make", "hunter two"),
        ('{"password": "hunter2"}', "hunter2"),
        ("tool --api-key abc123 run", "abc123"),
        ("tool --token=abc123", "abc123"),
        ("curl -H 'Authorization: Basic dXNlcjpwYXNz' x", "dXNlcjpwYXNz"),
        ("curl -H 'X-Auth: Bearer abcdef123456'", "abcdef123456"),
        ("psql postgresql://app:s3cret@localhost/app", "s3cret"),
        ("postgresql://app:p@ss@localhost/app", "p@ss"),
        ("git clone https://0123abcd@github.com/a/b", "0123abcd"),
        ("curl -s -u ana:pass123 https://x.dev", "pass123"),
        ("sshpass -p hunter2 ssh x", "hunter2"),
        ("PASSPHRASE=foo123", "foo123"),
        ('curl -d "{\\"password\\": \\"hunter2\\"}"', "hunter2"),
        ("echo ghp_abcdefghijklmnopqrstuvwx", "ghp_"),
        ("echo sk-ant-api03-abcdefghij", "api03"),
        ("x eyJhbGciOi.eyJzdWIiOi.c2lnbmF0", "eyJ"),
        ("-----BEGIN RSA PRIVATE KEY-----\nMIIabc\n", "MIIabc"),
        ("x aB3dE5gH7jK9mN1pQ3rS5tU7vW9xY1zA x", "aB3dE5"),
    ],
)
def test_redact_hides_secrets(text: str, secret: str) -> None:
    assert secret not in redact(text)


@pytest.mark.parametrize(
    "text",
    [
        "git commit -m 'fix token refresh'",
        "backend/app/core/config.py",
        "git show 5b1a2ab0c9d8e7f6a5b4c3d2e1f00112233445566",
        "e0e70092-45a6-459c-9f52-3a8901d0b1c7",
    ],
)
def test_redact_keeps_ordinary_text(text: str) -> None:
    assert redact(text) == text


@pytest.mark.parametrize("text", ["token", "--token", "-", "a", "curl -u", "://", "token='", " "])
def test_redact_is_fast_on_repeated_text(text: str) -> None:
    start = time.perf_counter()
    redact(text * 2000)
    assert time.perf_counter() - start < 0.5


def test_redact_shortens() -> None:
    assert len(redact("a " * 100_000)) == MAX_SUMMARY + 1


def test_summary_drops_url_query() -> None:
    summary = summarize_tool("WebFetch", {"url": "https://x.dev/a?sig=1", "prompt": "p"})
    assert summary == "https://x.dev/a"
