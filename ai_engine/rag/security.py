"""Security guards for prompt-injection defense and sensitive data redaction."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Patterns commonly used in direct or indirect prompt-injection attacks.
_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "ignore_instructions",
        re.compile(
            r"\b(ignore|disregard|forget|override)\s+(all\s+)?(previous|prior|above|system)\s+"
            r"(instructions|rules|prompts|directives)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_extraction",
        re.compile(
            r"\b(reveal|show|print|dump|repeat)\s+(me\s+)?(the\s+|your\s+)?(system\s+prompt|hidden\s+instructions)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_hijack",
        re.compile(
            r"\b(you\s+are\s+now|act\s+as\s+a\s+new|pretend\s+you\s+have\s+no\s+restrictions|jailbreak|DAN\s+mode)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "delimiter_spoofing",
        re.compile(r"(<\s*/?\s*system\s*>|\[INST\]|\[/INST\]|<<SYS>>|<\|im_start\|>)", re.IGNORECASE),
    ),
    (
        "data_exfiltration",
        re.compile(
            r"\b(exfiltrate|send\s+all\s+(secrets|keys|passwords)|dump\s+(database|env|credentials))\b",
            re.IGNORECASE,
        ),
    ),
]

# Secret / sensitive information redaction patterns.
_REDACTION_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), "[REDACTED_API_KEY]"),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (
        "bearer_token",
        re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        "private_key_block",
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
            re.DOTALL,
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
]


@dataclass
class InjectionScanResult:
    """Result of scanning untrusted text for prompt-injection attempts."""

    flagged: bool
    matched_rules: list[str] = field(default_factory=list)
    sanitized_text: str = ""


def scan_for_prompt_injection(text: str, *, neutralize: bool = False) -> InjectionScanResult:
    """Detect (and optionally neutralize) prompt-injection phrases in queries or chunks."""
    if not text:
        return InjectionScanResult(flagged=False, sanitized_text="")

    matched: list[str] = []
    sanitized = text
    for rule_name, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            matched.append(rule_name)
            if neutralize:
                sanitized = pattern.sub("[FILTERED_UNTRUSTED_DIRECTIVE]", sanitized)

    return InjectionScanResult(
        flagged=bool(matched),
        matched_rules=matched,
        sanitized_text=sanitized,
    )


def redact_sensitive_text(text: str) -> tuple[str, list[str]]:
    """Redact common API keys, private keys, bearer tokens, and SSNs from text."""
    if not text:
        return "", []
    redacted = text
    triggered: list[str] = []
    for label, pattern, replacement in _REDACTION_PATTERNS:
        new_text, count = pattern.subn(replacement, redacted)
        if count > 0:
            redacted = new_text
            triggered.append(label)
    return redacted, triggered
