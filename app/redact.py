"""First-layer PII redaction, applied locally before text leaves the application."""
import re

PATTERNS = [
    ("EMAIL", r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    ("CARD", r"\b(?:\d[ -]?){13,16}\b"),
    ("NIC", r"\b(?:\d{9}[VvXx]|\d{12})\b"),
    ("PHONE", r"(?<!\w)(?:\+94[ -]?|0)\d{2}[ -]?\d{3}[ -]?\d{4}\b"),
    ("IP", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    ("SECRET", r"(?i)\b(?:password|passwd|pwd|pin)\s*(?:is|:|=)\s*\S+"),
]


def redact(text):
    for label, pattern in PATTERNS:
        text = re.sub(pattern, f"[{label}]", text)
    return text
