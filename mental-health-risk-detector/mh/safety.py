"""Crisis-language detection and support resources.

The keyword check is a safety net that runs *independently* of the model:
if someone writes about self-harm, they should see support resources even if
the classifier scores the text as low risk.
"""

from __future__ import annotations

import re

# Phrases that indicate possible self-harm / suicidal ideation. Kept explicit and
# conservative: this is a "show resources" trigger, not a diagnosis.
CRISIS_PATTERNS = [
    r"\bkill(ing)?\s+my\s*self\b",
    r"\bend(ing)?\s+(my|it)\s+(life|all)\b",
    r"\bend\s+it\s+all\b",
    r"\bsuicid(e|al)\b",
    r"\bwant(ed)?\s+to\s+die\b",
    r"\b(don'?t|do\s+not)\s+want\s+to\s+(live|be\s+alive|wake\s+up)\b",
    r"\bno\s+reason\s+to\s+live\b",
    r"\bbetter\s+off\s+(dead|without\s+me)\b",
    r"\bself[-\s]?harm(ing)?\b",
    r"\bcut(ting)?\s+my\s*self\b",
    r"\bhurt(ing)?\s+my\s*self\b",
    r"\boverdose\b",
    r"\btake\s+my\s+(own\s+)?life\b",
    r"\bnot\s+be\s+(here|around)\s+anymore\b",
]
_CRISIS_RE = re.compile("|".join(CRISIS_PATTERNS), re.IGNORECASE)


def detect_crisis_language(text: str) -> list[str]:
    """Return the crisis phrases found in ``text`` (empty list if none)."""
    if not text:
        return []
    return sorted({m.group(0).lower() for m in _CRISIS_RE.finditer(text)})


# Verified against findahelpline.com (Dec 2026). Numbers can change: the
# README asks maintainers to re-check them before each release.
# Each entry: (name, number shown, note, tel: link target)
RESOURCES = {
    "Bangladesh": [
        ("National Emergency Service", "999", "Police, ambulance, fire — 24/7", "999"),
        ("Kaan Pete Roi (emotional support)", "+880 9612-119911", "kaanpeteroi.org", "+8809612119911"),
        ("Talk Hope", "+880 9638 881 888", "Free, 24/7", "+8809638881888"),
        ("Child Helpline", "1098", "Free and confidential, 24/7", "1098"),
    ],
    "United States": [
        ("988 Suicide & Crisis Lifeline", "Call or text 988", "24/7", "988"),
    ],
    "United Kingdom & Ireland": [
        ("Samaritans", "116 123", "Free, 24/7", "116123"),
    ],
    "India": [
        ("Tele-MANAS", "14416", "Free, 24/7", "14416"),
    ],
}
FIND_A_HELPLINE = "https://findahelpline.com"

# Stress scores at or above this show helplines immediately (not hidden in an expander).
HIGH_RISK = 0.90
