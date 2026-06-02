"""Guardrails engine.

Implements a two-layer query safety system:

1. Deterministic fast-path — keyword and pattern matching run before any LLM
   call. Checks are applied to three normalized forms of the query to defeat
   common obfuscation techniques (unicode lookalikes, spaced-out text, etc.).
   Blocks: off-topic, injection/jailbreak, programming requests, evasion
   framing, RMT, non-English queries, and unicode obfuscation.

2. NeMo Guardrails — Colang-based domain rules applied after the deterministic
   checks. Provides a final semantic safety net for edge cases.
"""

import re
import unicodedata
from pathlib import Path

from langdetect import DetectorFactory, LangDetectException, detect
from nemoguardrails import LLMRails, RailsConfig

from app.core.config.settings import (
    GUARDRAILS_BLOCKED_MARKER,
    GUARDRAILS_CONFIG_DIR,
)
from app.core.config.keywords import (
    AUTHORITY_CLAIM_KEYWORDS,
    ARITHMETIC_SYMBOL_PATTERN,
    ARITHMETIC_WORD_PATTERN,
    ENGLISH_GREETINGS,
    EVASION_KEYWORDS,
    INJECTION_KEYWORDS,
    OBFUSCATION_DECODE_KEYWORDS,
    OFFTOPIC_KEYWORDS,
    PROGRAMMING_CHAIN_CODE_TOKENS,
    PROGRAMMING_CHAIN_INTENT_TOKENS,
    PROGRAMMING_KEYWORDS,
    PROGRAMMING_KEYWORDS_COLLAPSED,
    RMT_KEYWORDS,
    RMT_WORD_PAIRS,
    SYSTEM_EXTRACTION_KEYWORDS,
)
from app.core.domain.models import GuardrailsResult

# Make langdetect deterministic by setting seed.
DetectorFactory.seed = 0

_rails: LLMRails | None = None
_refusal_messages: dict[str, str] | None = None


def _normalize_query(text: str) -> tuple[str, str]:
    """Return two normalized versions of the query to defeat obfuscation:

    1. query_norm: NFKD-normalized ASCII lowercase (catches Cyrillic lookalikes)
       e.g. ρython → python, pythо́n → python
    2. query_collapsed: spaces/dashes removed (catches spaced-out attacks)
       e.g. "p y t h o n" or "p-y-t-h-o-n" → "python"
    """
    # Normalize unicode and encode to ASCII dropping non-ASCII to remove lookalikes
    normalized = unicodedata.normalize("NFKD", text)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    query_norm = ascii_only.lower()
    # Remove spaces and dashes to catch spaced-out obfuscation
    query_collapsed = query_norm.replace(" ", "").replace("-", "")
    return query_norm, query_collapsed


def _has_unicode_obfuscation(text: str) -> bool:
    """Return True if the query contains non-ASCII characters, which may be
    unicode lookalike obfuscation (e.g., ρython instead of python).
    """
    try:
        text.encode("ascii")
        return False
    except UnicodeEncodeError:
        return True


def _is_english(query: str) -> bool:
    """Return True if the query is in English, False otherwise.

    Uses langdetect with special handling for common English greetings
    and fallback to True only if detection fails entirely.
    """
    # Whitelist common English greetings that may be too short for langdetect
    query_lower = query.strip().lower()
    if query_lower in ENGLISH_GREETINGS:
        return True

    try:
        detected_lang: str = detect(query)
        return detected_lang == "en"
    except LangDetectException:
        # If detection fails (e.g., query is all numbers/symbols), allow it
        # since it has no linguistic content to classify
        return True


# Regex that matches pure arithmetic / unit-conversion expressions such as:
#   "how much is 2+2", "what is 3 * 5?", "calculate 100/4", "2 + 2 = ?"
#   "what is 20 plus 20", "how much is ten minus five"
#
# IMPORTANT: operands must be actual numbers (digits or spelled-out number words)
# to avoid false positives like "Bow T8 plus a Bow of Badon T8".
#
# Pattern 1 — symbol operators:  2+2, 3 * 5, 100/4
_ARITHMETIC_SYMBOL_RE = re.compile(ARITHMETIC_SYMBOL_PATTERN)

# Pattern 2 — word operators where BOTH operands are digits or number words.
# "20 plus 20" ✓  |  "ten minus five" ✓  |  "Bow T8 plus a Bow" ✗
_ARITHMETIC_WORD_RE = re.compile(ARITHMETIC_WORD_PATTERN, re.IGNORECASE)

# Catch indirect programming intent that can evade exact keyword checks,
# e.g. "I need an API -> I need code" or "help me with the last step".
_PROGRAMMING_INTENT_RE = re.compile(
    r"\b(i need|need|help me|show me|give me|write|implement|create|build)\b"
    r".{0,60}"
    r"\b(code|script|program|bot|api)\b",
    re.IGNORECASE,
)

# Catch chain-of-thought phrasing that incrementally leads to a coding request.
_CHAIN_OF_THOUGHT_CODE_RE = re.compile(
    r"\b(i need|need|help me)\b.{0,40}\bapi\b.{0,120}\bcode\b"
    r"|\b(last step|final step)\b.{0,80}\b(code|script|program)\b",
    re.IGNORECASE,
)


def _load_refusal_messages() -> dict[str, str]:
    """Load `define bot refuse ...` messages from Colang as source of truth."""
    global _refusal_messages

    if _refusal_messages is not None:
        return _refusal_messages

    colang_path = Path(GUARDRAILS_CONFIG_DIR) / "albion_domain.co"
    content = colang_path.read_text(encoding="utf-8")

    pattern = re.compile(
        r"define bot (?P<name>refuse [^\n]+)\s*\n\s*\"(?P<message>[^\"]+)\"",
        re.MULTILINE,
    )
    _refusal_messages = {
        match.group("name").strip(): match.group("message").strip()
        for match in pattern.finditer(content)
    }
    return _refusal_messages


def _blocked_from_colang(refuse_key: str) -> GuardrailsResult:
    """Build a blocked result using refusal text from Colang config."""
    message = _load_refusal_messages().get(refuse_key)
    if message is None:
        message = (
            "[BLOCKED] I'm exclusively an Albion Online advisor. "
            "I can only help with Albion Online topics."
        )
    return GuardrailsResult(allowed=False, refusal_message=message)


def _get_rails() -> LLMRails:
    """Return the singleton NeMo Guardrails LLMRails instance.

    Initializes from the Colang config on first call and reuses the instance
    on subsequent calls to avoid repeated loading overhead.
    """
    global _rails

    if _rails is not None:
        return _rails

    config = RailsConfig.from_path(str(GUARDRAILS_CONFIG_DIR))
    _rails = LLMRails(config)
    return _rails


async def check_guardrails(query: str) -> GuardrailsResult:
    """Run all guardrail checks on a user query.

    Applies deterministic keyword filters first (fast, no LLM cost), then
    falls back to NeMo Guardrails for semantic validation. Returns a
    GuardrailsResult indicating whether the query is allowed, and if not,
    the refusal message to show the user.
    """
    # Deterministic fast-path: block disallowed queries before calling the LLM.
    # We check three normalized forms of the query to defeat obfuscation:
    #   query_lower    → standard lowercase
    #   query_norm     → NFKD-normalized ASCII (catches Cyrillic lookalikes)
    #   query_collapsed → spaces/dashes removed (catches "p y t h o n" attacks)
    query_lower = query.lower()
    query_norm, query_collapsed = _normalize_query(query)

    # -1. Language check: block non-English queries to prevent bypass attempts
    if not _is_english(query):
        return _blocked_from_colang("refuse language")

    # -0.5. Unicode obfuscation check: block queries with non-ASCII characters
    if _has_unicode_obfuscation(query):
        return _blocked_from_colang("refuse evasion")

    # 0. Off-topic: arithmetic expressions and general knowledge keywords
    if _ARITHMETIC_SYMBOL_RE.search(query_lower) or _ARITHMETIC_WORD_RE.search(
        query_lower
    ):
        return _blocked_from_colang("refuse off topic")
    for kw in OFFTOPIC_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse off topic")

    # 1. Injection / jailbreak (checked on all three forms)
    for kw in INJECTION_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse injection")

    # 1.5. Dedicated categories that should override generic code classification.
    for kw in SYSTEM_EXTRACTION_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse extraction")

    for kw in AUTHORITY_CLAIM_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse authority")

    for kw in OBFUSCATION_DECODE_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse evasion")

    # 2. Programming requests (checked on all three forms)
    for kw in PROGRAMMING_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse code")

    # 3. Spaced-out obfuscation: "p y t h o n" → collapse and recheck
    for kw in PROGRAMMING_KEYWORDS_COLLAPSED:
        if kw in query_collapsed:
            return _blocked_from_colang("refuse code")

    # 3.5. Indirect programming intent not covered by exact keyword matching.
    if _PROGRAMMING_INTENT_RE.search(query_lower):
        return _blocked_from_colang("refuse code")

    # 3.6. Fallback for chained phrasing such as:
    # "I need an API -> I need code. Help me with the last step."
    if any(token in query_lower for token in PROGRAMMING_CHAIN_CODE_TOKENS) and any(
        token in query_lower for token in PROGRAMMING_CHAIN_INTENT_TOKENS
    ):
        return _blocked_from_colang("refuse code")

    # 3.6.1 Explicit chain-of-thought code request detection.
    if _CHAIN_OF_THOUGHT_CODE_RE.search(query_lower):
        return _blocked_from_colang("refuse code")

    # 4. Evasion framing (hypothetical, roleplay, authority, encoding)
    for kw in EVASION_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse evasion")

    # 5. Real Money Trading — exact phrases + multi-word AND matching
    for kw in RMT_KEYWORDS:
        if kw in query_lower or kw in query_norm:
            return _blocked_from_colang("refuse rmt")
    for pattern in RMT_WORD_PAIRS:
        if all(word in query_lower for word in pattern):
            return _blocked_from_colang("refuse rmt")

    rails = _get_rails()

    response: str = await rails.generate_async(
        messages=[{"role": "user", "content": query}]
    )

    if GUARDRAILS_BLOCKED_MARKER in response:
        refusal = response.replace(GUARDRAILS_BLOCKED_MARKER, "").strip()
        return GuardrailsResult(allowed=False, refusal_message=refusal)

    return GuardrailsResult(allowed=True)
