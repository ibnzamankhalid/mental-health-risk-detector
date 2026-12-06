"""Rule-based wellbeing coach.

Free, private and predictable: no external AI service is called. It suggests
evidence-informed self-help techniques (paced breathing, grounding, short
mindfulness, sleep hygiene, study/work stress tips) and always routes crisis
language to helplines. It is NOT therapy.
"""

from __future__ import annotations

import re

from .safety import detect_crisis_language

THEMES = {
    "sleep": r"\b(sleep|slept|insomnia|tired|exhausted|awake|nightmare|bed)\w*",
    "study_work": r"\b(exam|test|study|studies|assignment|deadline|class|grade|work|job|boss|project|thesis)\w*",
    "money": r"\b(money|rent|bill|bills|debt|loan|salary|afford|broke|pay)\w*",
    "relationships": r"\b(partner|boyfriend|girlfriend|husband|wife|friend|family|parents|mother|father|breakup|fight|argu)\w*",
    "lonely": r"\b(alone|lonely|loneliness|nobody|no one|isolated)\b",
    "panic": r"\b(panic|anxious|anxiety|heart racing|can'?t breathe|chest|shaking|overwhelm)\w*",
}

TECHNIQUES = {
    "breathing": {
        "icon": "🌬️",
        "title": "Box breathing (2 minutes)",
        "why": "Slow, paced breathing activates the body's calming (parasympathetic) response.",
        "steps": [
            "Sit comfortably and relax your shoulders.",
            "Breathe **in** through your nose for 4 seconds.",
            "**Hold** for 4 seconds.",
            "Breathe **out** slowly for 4 seconds.",
            "**Hold** for 4 seconds. Repeat 6 to 8 times, following the circle.",
        ],
    },
    "grounding": {
        "icon": "🌱",
        "title": "5-4-3-2-1 grounding",
        "why": "Moving attention to your senses interrupts racing, anxious thoughts.",
        "steps": [
            "Name **5** things you can see.",
            "Name **4** things you can touch.",
            "Name **3** things you can hear.",
            "Name **2** things you can smell.",
            "Name **1** thing you can taste, then take one slow breath.",
        ],
    },
    "meditation": {
        "icon": "🧘",
        "title": "2-minute mindful pause",
        "why": "Short, regular mindfulness practice is linked with lower perceived stress.",
        "steps": [
            "Close your eyes or soften your gaze.",
            "Notice the breath at your nose or belly. Don't change it.",
            "When a thought appears, name it gently (\"planning\", \"worrying\") and return to the breath.",
            "Scan your body from head to toe and soften any tight spot.",
            "Finish by noticing one thing you are grateful for today.",
        ],
    },
    "sleep": {
        "icon": "😴",
        "title": "Better sleep tonight",
        "why": "Sleep and stress feed each other; small routines help break the cycle.",
        "steps": [
            "Keep the same wake-up time every day, even after a bad night.",
            "Screens off 30 to 60 minutes before bed; dim the lights.",
            "No caffeine after mid-afternoon.",
            "If you can't sleep after ~20 minutes, get up, do something calm in low light, then return.",
            "Write tomorrow's worries on paper before bed to 'park' them.",
        ],
    },
    "study_work": {
        "icon": "📚",
        "title": "Taming exam / work pressure",
        "why": "Breaking work into small, concrete steps reduces the feeling of overload.",
        "steps": [
            "Write down everything on your mind, then pick the **one** most important task.",
            "Work in 25-minute focus blocks with 5-minute breaks (Pomodoro).",
            "Start with a 2-minute version of the task to beat procrastination.",
            "Ask for help or an extension early; it's easier than at the last minute.",
            "Protect sleep: tired brains remember less.",
        ],
    },
    "connect": {
        "icon": "🤝",
        "title": "Reach out to someone",
        "why": "Social support is one of the strongest buffers against stress.",
        "steps": [
            "Think of one person you trust: a friend, family member, teacher or counsellor.",
            "Send a simple message: \"Hey, I'm having a rough time. Can we talk?\"",
            "If talking feels hard, write it down first.",
            "Your university or workplace may offer free counselling.",
            "Helplines are there for exactly this, even when it's not an emergency.",
        ],
    },
}

THEME_TO_TECHNIQUES = {
    "panic": ["breathing", "grounding"],
    "sleep": ["sleep", "meditation"],
    "study_work": ["study_work", "breathing"],
    "money": ["connect", "breathing"],
    "relationships": ["connect", "meditation"],
    "lonely": ["connect", "grounding"],
}

INTENTS = [
    ("breathing", r"\b(breath\w*|breathe|calm down|relax)\b"),
    ("grounding", r"\b(ground\w*|5-4-3-2-1|present)\b"),
    ("meditation", r"\b(meditat\w*|mindful\w*)\b"),
    ("sleep", r"\b(sleep\w*|insomnia|night)\b"),
    ("study_work", r"\b(exam\w*|study|studies|deadline\w*|assignment\w*|work|procrastinat\w*)\b"),
    ("connect", r"\b(talk to someone|lonely|alone|friend\w*|counsel\w*)\b"),
]


def detect_themes(text: str) -> list[str]:
    t = text.lower()
    return [name for name, pat in THEMES.items() if re.search(pat, t)]


def plan_for(risk: float, text: str = "") -> list[str]:
    """Pick up to 3 techniques for a given stress score and text."""
    picks: list[str] = []
    themes = detect_themes(text)
    for rank in (0, 1):  # first choice for every theme, then second choices
        for theme in themes:
            options = THEME_TO_TECHNIQUES.get(theme, [])
            if len(options) > rank and options[rank] not in picks:
                picks.append(options[rank])
    defaults = ["breathing", "grounding", "meditation"] if risk >= 0.5 else ["meditation", "sleep"]
    for tech in defaults:
        if tech not in picks:
            picks.append(tech)
    return picks[:3]


def reply(message: str, risk: float | None = None) -> dict:
    """Return {'text', 'techniques', 'crisis'} for one user message."""
    crisis = detect_crisis_language(message)
    if crisis:
        return {
            "text": "I'm really sorry you're feeling this way. You deserve support right now. "
                    "**Please contact a helpline or someone you trust immediately**; the numbers are just below. "
                    "If you are in danger, call **999** (Bangladesh) or your local emergency number. "
                    "While you reach out, let's slow your breathing together.",
            "techniques": ["breathing"],
            "crisis": crisis,
        }
    low = message.lower().strip()
    if re.fullmatch(r"(hi|hello|hey|salam|assalamu ?alaikum)[!. ]*", low):
        return {"text": "Hi! I'm the MindScan coach. Tell me how you're feeling, or tap one of the exercises above.",
                "techniques": [], "crisis": []}
    if re.search(r"\b(thank|thanks|thx)\b", low):
        return {"text": "You're welcome. Be kind to yourself today. 💛", "techniques": [], "crisis": []}
    short_request = len(low.split()) <= 6 or re.search(r"\b(help me|how (do|can) i|show me|teach me|exercise)\b", low)
    for tech, pat in INTENTS:
        if short_request and re.search(pat, low):
            return {"text": f"Here's something that can help: **{TECHNIQUES[tech]['title']}**.",
                    "techniques": [tech], "crisis": []}

    themes = detect_themes(message)
    techs = plan_for(risk if risk is not None else 0.5, message)
    if risk is not None and risk >= 0.8:
        opener = "That sounds really heavy, and it makes sense that you feel stressed."
    elif risk is not None and risk >= 0.5:
        opener = "Thanks for sharing that. It sounds like there's quite a bit on your mind."
    else:
        opener = "Thanks for sharing. It sounds like you're handling things, and a small reset can still help."
    if themes:
        nice = {"study_work": "study or work", "money": "money", "relationships": "relationships", "sleep": "sleep",
                "lonely": "feeling alone", "panic": "anxiety"}
        opener += " I noticed " + ", ".join(nice[t] for t in themes if t in nice) + " in what you wrote."
    return {"text": opener + " Here are a few things you could try:", "techniques": techs[:2], "crisis": []}
