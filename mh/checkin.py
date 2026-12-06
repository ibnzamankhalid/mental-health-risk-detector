"""Smart check-in: a short guided conversation about the user's own post.

1. The user shares a post / paragraph / speech.
2. MindScan picks out what the post is about (themes, the exact words used, and
   the sentence with the strongest stress signal) and builds 5 follow-up
   questions that refer to those specifics.
3. Each answer is scored: tap answers have a fixed score, typed answers are
   scored by the BERT model (the app passes the score in).
4. The final stress level combines the post (35%) and the answers (65%) and is
   broken down into dimensions (intensity, duration, body & sleep, control,
   support, outlook, and the language of the answers).

Rule-based on purpose: free, private, predictable, no external AI service.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .safety import detect_crisis_language

POST_WEIGHT = 0.35
MAX_QUESTIONS = 5

DIMENSIONS = {
    "intensity": "Intensity",
    "duration": "Duration",
    "body": "Body & sleep",
    "control": "Sense of control",
    "support": "Support",
    "outlook": "Outlook",
    "words": "Your own words",
}

# what the post is about: (theme, regex capturing the user's own word)
TOPICS = [
    ("study", r"\b(exams?|tests?|assignments?|deadlines?|studies|studying|thesis|grades?|classes|semester|results?)\b"),
    ("work", r"\b(work|job|boss|office|manager|shifts?|career|interviews?|projects?)\b"),
    ("money", r"\b(money|rent|bills?|debts?|loans?|salary|fees|tuition|afford)\b"),
    ("relationship", r"\b(partner|boyfriend|girlfriend|husband|wife|fianc[ée]e?|ex|crush|relationship|marriage)\b"),
    ("family", r"\b(family|parents?|mom|mum|mother|dad|father|brother|sister|siblings?)\b"),
    ("friends", r"\b(friends?|roommates?|classmates?)\b"),
    ("sleep", r"\b(sleep|slept|sleeping|insomnia|nights?|tired|exhausted|awake)\b"),
    ("health", r"\b(health|sick|illness|pain|doctor|hospital|diagnos\w*)\b"),
    ("body", r"\b(chest|heart racing|panic|shaking|breathe|headaches?|stomach)\b"),
    ("lonely", r"\b(alone|lonely|loneliness|isolated|nobody|no one)\b"),
    ("future", r"\b(future|career|decision|uncertain|uncertainty|what if|next year|graduat\w*)\b"),
    ("self", r"\b(failure|worthless|not good enough|useless|ugly|stupid|disappoint\w*)\b"),
]

FEELINGS = r"\b(overwhelmed|drowning|exhausted|stressed|anxious|scared|afraid|worried|angry|sad|hopeless|numb|lost|stuck|empty|frustrated|nervous|guilty|ashamed|tired|burnt out|burned out)\b"


@dataclass
class Question:
    id: str
    dim: str
    text: str
    options: list[tuple[str, float]] = field(default_factory=list)  # empty = open question
    hint: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Understanding the post
# --------------------------------------------------------------------------- #
def analyse_post(text: str, sentence_scores: list[tuple[str, float]] | None = None) -> dict:
    """Return the specifics the questions will refer to."""
    low = text.lower()
    topics: list[tuple[str, str]] = []
    for theme, pat in TOPICS:
        m = re.search(pat, low)
        if m and theme not in [t for t, _ in topics]:
            topics.append((theme, m.group(1)))
    topics.sort(key=lambda tw: low.find(tw[1]))  # in the order the user mentioned them
    feelings = list(dict.fromkeys(m.group(1) for m in re.finditer(FEELINGS, low)))
    quote = ""
    if sentence_scores:
        best = max(sentence_scores, key=lambda s: s[1])
        if best[1] >= 0.5:
            quote = best[0]
    if not quote:
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.split()) >= 4]
        if sents:
            quote = max(sents, key=lambda s: len(re.findall(FEELINGS, s.lower())) * 10 + len(s.split()))
    words = quote.split()
    if len(words) > 16:
        quote = " ".join(words[:16]) + "…"
    return {"topics": topics, "feelings": feelings, "quote": quote.strip()}


ANCHORS = {
    "study": "the pressure of your {w}",
    "work": "the pressure at work",
    "money": "the money worries",
    "relationship": "the situation with your {w}",
    "family": "the situation with your {w}",
    "friends": "things with your {w}",
    "sleep": "the lack of sleep",
    "health": "the worry about your health",
    "body": "the anxiety",
    "lonely": "feeling alone",
    "future": "the uncertainty about what's next",
    "self": "feeling like a {w}",
}


def anchor_phrase(theme: str, word: str) -> str:
    """A short noun phrase for the main topic, e.g. 'the pressure of your exams'."""
    return ANCHORS.get(theme, "this").format(w=word)


def _the(word: str) -> str:
    """'exams' -> 'your exams', 'rent' -> 'the rent'."""
    if word in {"rent", "future", "money", "work", "uncertainty"}:
        return word if word in {"money", "work"} else f"the {word}"
    return f"your {word}"


# --------------------------------------------------------------------------- #
# Question bank
# --------------------------------------------------------------------------- #
SCALE_CONTROL = [("Most of it", 0.15), ("About half", 0.45), ("Very little", 0.75), ("None at all", 0.95)]
SCALE_FREQ = [("Rarely", 0.15), ("Sometimes", 0.45), ("Often", 0.75), ("Almost constantly", 0.95)]
SCALE_DURATION = [("Just today", 0.2), ("A few days", 0.45), ("A few weeks", 0.7), ("Months or longer", 0.9)]
SCALE_SUPPORT = [("Yes, a few people", 0.1), ("One person", 0.35), ("I'm not sure", 0.65), ("No one", 0.9)]
SCALE_OUTLOOK = [("Better", 0.15), ("About the same", 0.5), ("Worse", 0.8), ("I can't picture it", 0.92)]
SCALE_SLEEP = [("Sleeping well", 0.1), ("A bit restless", 0.4), ("Often lying awake", 0.72), ("Barely sleeping", 0.95)]
SCALE_HEAVY = [("1 · light", 0.1), ("2", 0.3), ("3", 0.5), ("4", 0.75), ("5 · crushing", 0.95)]
SCALE_AFTER_TALK = [("Lighter", 0.15), ("About the same", 0.45), ("Heavier", 0.75), ("I avoid talking to them", 0.85)]
SCALE_REACH = [("Yes, easily", 0.1), ("Probably", 0.35), ("I'm not sure", 0.65), ("No", 0.88)]
SCALE_ENERGY = [("1 · drained", 0.85), ("2", 0.65), ("3", 0.45), ("4", 0.25), ("5 · full of energy", 0.08)]
SCALE_BODY = [("Not really", 0.1), ("A few times a week", 0.45), ("Every day", 0.75), ("Many times a day", 0.95)]


def _topic_questions(theme: str, w: str) -> list[Question]:
    """Specific questions for one theme, phrased with the user's own word `w`."""
    tw = _the(w)
    bank = {
        "study": [
            Question("study_control", "control", f"When you picture {tw}, how much of it feels within your control "
                     "right now?", SCALE_CONTROL),
            Question("study_open", "words", f"If {tw} suddenly became 20% lighter tomorrow, what's the very first "
                     "thing you would do with that space?", hint="Type a sentence or two"),
        ],
        "work": [
            Question("work_control", "control", f"How much say do you feel you have over what happens with {tw}?",
                     SCALE_CONTROL),
            Question("work_open", "words", f"What part of {tw} follows you home, even when you're supposed to be "
                     "resting?", hint="Type a sentence or two"),
        ],
        "money": [
            Question("money_freq", "control", f"How often does {tw} cross your mind when you're trying to relax?",
                     SCALE_FREQ),
            Question("money_open", "words", f"What is the specific worry about {tw} that feels most urgent, and "
                     "by when does it need solving?", hint="Type a sentence or two"),
        ],
        "relationship": [
            Question("rel_after", "support", f"After you talk with your {w}, do you usually feel…", SCALE_AFTER_TALK),
            Question("rel_open", "words", f"What do you wish your {w} understood about how you're feeling right "
                     "now?", hint="Type a sentence or two"),
        ],
        "family": [
            Question("fam_after", "support", f"After a conversation with your {w}, do you usually feel…",
                     SCALE_AFTER_TALK),
            Question("fam_open", "words", f"If you could say one honest sentence to your {w} without any "
                     "consequences, what would it be?", hint="Type a sentence or two"),
        ],
        "friends": [
            Question("friends_support", "support", f"Could you message one of your {w if w.endswith('s') else w + 's'}"
                     " tonight and tell them how you really feel?", SCALE_REACH),
        ],
        "sleep": [
            Question("sleep_scale", "body", "How have your nights been over the past week?", SCALE_SLEEP),
            Question("sleep_open", "words", "When you lie awake, what is the thought that keeps coming back?",
                     hint="Type a sentence or two"),
        ],
        "health": [
            Question("health_body", "body", "How often does your body remind you of this, through pain, tension or "
                     "tiredness?", SCALE_BODY),
        ],
        "body": [
            Question("body_freq", "body", f"How often do you notice physical signs like that {w}, a racing heart "
                     "or tight muscles?", SCALE_BODY),
        ],
        "lonely": [
            Question("lonely_support", "support", "If something went wrong tonight, is there someone you could "
                     "message right away?", SCALE_SUPPORT),
        ],
        "future": [
            Question("future_outlook", "outlook", "Imagine yourself one month from now. How do you expect things "
                     "to feel?", SCALE_OUTLOOK),
        ],
        "self": [
            Question("self_open", "words", f"You used the word “{w}”. Would you say that about a close "
                     "friend in the same situation? What would you tell them instead?", hint="Type a sentence or two"),
        ],
    }
    return bank.get(theme, [])


def build_questions(text: str, risk: float, sentence_scores: list[tuple[str, float]] | None = None) -> list[dict]:
    """Five follow-up questions tied to the post. Returns plain dicts (safe for session_state)."""
    info = analyse_post(text, sentence_scores)
    topics, feelings, quote = info["topics"], info["feelings"], info["quote"]
    calm = risk < 0.35
    # the main topic is the one in the sentence with the strongest signal, else the first one mentioned
    in_quote = [(t, w) for t, w in topics if w in quote.lower()]
    main = (in_quote or topics or [None])[0]
    if main:
        topics = [main] + [tw for tw in topics if tw != main]
        anchor = anchor_phrase(*main)
    else:
        anchor = f"feeling {feelings[0]}" if feelings else "this feeling"
    quote = quote.rstrip(".!? ")

    qs: list[Question] = []
    # 1) open reflection on their own words: the most specific question of all
    if quote and calm:
        qs.append(Question("quote_good", "words", f"You wrote: \u201c{quote}\u201d. What made that feel good, and "
                           "how could you get a little more of it this week?", hint="Type a sentence or two"))
    elif quote:
        qs.append(Question("quote_open", "words", f"You wrote: \u201c{quote}\u201d. When during the day does that "
                           "feeling hit you hardest, and what is usually happening right then?",
                           hint="Type a sentence or two"))
    elif feelings:
        qs.append(Question("feel_open", "words", f"You said you feel {feelings[0]}. If that feeling could talk, "
                           "what would it be asking you for?", hint="Type a sentence or two"))
    else:
        qs.append(Question("open_general", "words", "What's taking up the most space in your mind as you write "
                           "this?", hint="Type a sentence or two"))
    # 2) intensity (or energy, for calm posts), anchored to their main topic
    if calm:
        qs.append(Question("energy", "intensity", "On a scale of 1 to 5, how is your energy today?", SCALE_ENERGY))
    else:
        qs.append(Question("intensity", "intensity", f"On a scale of 1 to 5, how heavy is {anchor} for you right "
                           "now?", SCALE_HEAVY))
    # 3) topic-specific questions (first topic's tap question, then others), avoiding repeated dimensions
    used_dims = {q.dim for q in qs}
    topic_qs = [q for t, w in topics for q in _topic_questions(t, w)]
    for q in topic_qs:  # main topic first: its tap question, then its open question
        if len(qs) >= (MAX_QUESTIONS if len(topics) > 1 else MAX_QUESTIONS - 1):
            break
        if q.dim not in used_dims or (q.dim == "words" and sum(x.dim == "words" for x in qs) < 2):
            qs.append(q)
            used_dims.add(q.dim)
    # 4) fill with general dimensions that are still missing
    general = [
        Question("duration", "duration", f"How long has {anchor} been weighing on you like this?", SCALE_DURATION),
        Question("support", "support", "Is there someone you could talk to about this, honestly, this week?",
                 SCALE_SUPPORT),
        Question("sleep_general", "body", "How have you been sleeping over the past week?", SCALE_SLEEP),
        Question("outlook", "outlook", "Imagine one month from now. How do you expect things to feel?",
                 SCALE_OUTLOOK),
        Question("coping_open", "words", "Think of the last time you felt even a little better. What were you "
                 "doing, and who were you with?", hint="Type a sentence or two"),
    ]
    if calm:  # calmer posts get a lighter, more positive check-in (no "how long has this weighed on you")
        general = [q for q in general if q.id != "duration"]
        general.insert(0, Question("worry_open", "words", "Is there anything small sitting at the back of your mind "
                                   "that you haven't said yet?", hint="Type a sentence, or 'nothing'"))
    for q in general:
        if len(qs) >= MAX_QUESTIONS:
            break
        if q.dim not in used_dims or q.dim == "words" and sum(x.dim == "words" for x in qs) < 2:
            qs.append(q)
            used_dims.add(q.dim)
    # keep the open reflection first and an outlook / duration question near the end
    return [q.to_dict() for q in qs[:MAX_QUESTIONS]]


# --------------------------------------------------------------------------- #
# Answers and scoring
# --------------------------------------------------------------------------- #
def score_answer(question: dict, answer: str, text_risk: float | None = None) -> dict:
    """Score one answer. Tap answers use the option score; typed answers use the model's score."""
    crisis = detect_crisis_language(answer)
    score = None
    for label, value in question.get("options", []):
        if answer.strip().lower() == label.lower():
            score = value
            break
    dim = question["dim"]
    if score is None:  # typed answer (also for a tap question answered in words)
        if text_risk is not None and len(answer.split()) >= 3:
            score = float(text_risk)
            if question.get("options"):
                dim = "words"
        else:
            score = None
    if crisis:
        score = max(score or 0.0, 0.97)
    return {"qid": question["id"], "dim": dim, "answer": answer, "score": score, "crisis": crisis}


REACTIONS_HIGH = [
    "That sounds really draining. Thank you for being honest about it.",
    "That's a lot to carry. I'm glad you're putting it into words.",
    "I hear you. That would wear anyone down.",
]
REACTIONS_MID = [
    "Thanks, that helps me understand.",
    "Got it. That's useful to know.",
    "Okay, I see the picture a bit more clearly now.",
]
REACTIONS_LOW = [
    "That's good to hear, and it's a real strength.",
    "Nice. Hold on to that.",
    "Good, that counts for a lot.",
]


def reaction(scored: dict, n: int, open_answer: bool = False) -> str:
    """Short empathetic acknowledgement. Typed answers never get the cheerful replies."""
    if scored["crisis"]:
        return ("Thank you for telling me. What you just wrote matters more than any score. **Please reach out to "
                "one of the helplines below or someone you trust right now.** You don't have to go through this alone.")
    s = scored["score"]
    if s is None:
        return "Thanks for sharing."
    pool = REACTIONS_HIGH if s >= 0.7 else REACTIONS_MID if s >= 0.35 or open_answer else REACTIONS_LOW
    return pool[n % len(pool)]


def combine(post_risk: float, answers: list[dict]) -> dict:
    """Final stress level from the post and the answers, with a per-dimension breakdown."""
    scored = [a for a in answers if a.get("score") is not None]
    ans_avg = sum(a["score"] for a in scored) / len(scored) if scored else None
    overall = post_risk if ans_avg is None else POST_WEIGHT * post_risk + (1 - POST_WEIGHT) * ans_avg
    crisis = sorted({c for a in answers for c in a.get("crisis", [])})
    if crisis:
        overall = max(overall, 0.95)
    dims: dict[str, list[float]] = {}
    for a in scored:
        dims.setdefault(a["dim"], []).append(a["score"])
    profile = {DIMENSIONS[d]: sum(v) / len(v) for d, v in dims.items() if d in DIMENSIONS}
    return {
        "overall": float(overall),
        "post": float(post_risk),
        "answers": None if ans_avg is None else float(ans_avg),
        "profile": profile,
        "level": level(overall),
        "crisis": crisis,
        "insights": insights(dims, post_risk, ans_avg),
    }


def level(score: float) -> str:
    return ("Very high" if score >= 0.85 else "High" if score >= 0.65 else "Moderate" if score >= 0.4
            else "Low")


def insights(dims: dict[str, list[float]], post_risk: float, ans_avg: float | None) -> list[str]:
    """Short, human observations from the answers."""
    avg = {d: sum(v) / len(v) for d, v in dims.items()}
    out: list[str] = []
    if ans_avg is not None and ans_avg - post_risk >= 0.2:
        out.append("Your answers carried **more stress than your first post** showed. Sometimes it only comes out "
                   "once we slow down and look closer.")
    elif ans_avg is not None and post_risk - ans_avg >= 0.25:
        out.append("Your post sounded heavier than your answers. Putting it into words may already have helped, or "
                   "you have more resources than it first seemed.")
    if avg.get("body", 0) >= 0.7:
        out.append("Your **body is carrying this**: sleep or physical tension came up strongly. Rest is not a luxury "
                   "here, it is part of the fix.")
    if avg.get("control", 0) >= 0.7:
        out.append("You feel you have **little control** right now. Breaking things into one small, doable next step "
                   "can bring some of that back.")
    if avg.get("duration", 0) >= 0.7:
        out.append("This has been going on **for a while**. If it keeps going, talking to a counsellor is a strong, "
                   "sensible step, not a dramatic one.")
    if avg.get("support", 0) >= 0.65:
        out.append("You may be facing this **without much support**. Telling even one person can make it lighter.")
    elif "support" in avg and avg["support"] <= 0.35:
        out.append("You have **people you can lean on**. That is one of the strongest protections against stress.")
    if avg.get("outlook", 0) >= 0.8:
        out.append("It's **hard to picture things getting better** right now. That feeling is common under stress, "
                   "and it often changes faster than we expect. Please don't carry it alone.")
    elif "outlook" in avg and avg["outlook"] <= 0.2:
        out.append("You expect things to **improve**. Hold on to that; hope is a real resource.")
    if avg.get("intensity", 0) >= 0.85:
        out.append("You rated the weight of this as **very heavy**. Be gentle with yourself today.")
    if not out:
        out.append("Your answers look fairly **balanced**. Keep the habits that are working for you.")
    return out[:4]
