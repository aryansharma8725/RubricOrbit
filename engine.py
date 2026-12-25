from conversation import INTENT
from contextlib import nullcontext
from time import sleep
from groq import Groq
from orbit_judge import evaluate_response

MODES = {
    "Explain a concept": ("What concept would you like to understand?",
                          "Explain clearly in beginner-friendly steps with a concrete example."),
    "Write code": ("What would you like to build or code?",
                   "Provide working code in the requested language with a short explanation and example usage."),
    "Compare ideas": ("What two ideas would you like to compare?",
                      "Compare options using common criteria, trade-offs and when each fits. Ask for missing options if needed.")
}

def instructions(mode):
    preference = f"Preferred mode when relevant: {mode}. {MODES[mode][1]}" if mode in MODES else ""
    return preference + "\n" + INTENT + "\n"

def context(turns, name):
    messages = []
    for turn in turns[-8:]:
        if name not in turn["answers"]:
            continue
        messages.append(dict(role="user", content=turn["question"]))
        messages.append(dict(role="assistant", content=turn["answers"][name]))
    return messages

def compare(question, turns, selected, models, key, progress=None, mode=None):
    client = Groq(api_key=key, timeout=45, max_retries=0)
    answers, scores, failures = {}, {}, {}
    for name in selected:
        prior = context(turns, name)
        try:
            def request(limit):
                return client.chat.completions.create(
                model=models[name], messages=[dict(role="system", content=instructions(mode) + (
                    "For explanatory answers, use Markdown **bold** for a few key terms "
                    "and short bullet labels. Keep body text normal. Never insert formatting "
                    "inside code, math, or structured data. Follow the user's requested "
                    "format instead whenever specified."))]+prior+[dict(role="user", content=question)],
                max_completion_tokens=limit)
            reply = request(1500)
            if not reply.choices or not (reply.choices[0].message.content or "").strip():
                reply = request(2400)
            if not reply.choices:
                failures[name] = "No reply after two attempts."
                continue
            answer = (reply.choices[0].message.content or "").strip()
        except Exception as exc:
            code = getattr(exc, "status_code", None)
            failures[name] = {429:"Rate limit reached. Wait before retrying.",
                401:"Check your Groq key.", 403:"Model access denied.",
                404:"Model unavailable.", 413:"Request too large.",
                400:"Groq rejected this request."}.get(code,
                f"Groq HTTP {code}" if code else type(exc).__name__)
            continue
        if not answer:
            failures[name] = ("Generation reached the token limit." if
                reply.choices[0].finish_reason == "length" else "Model returned empty text.")
        if answer:
            answers[name] = answer
    turn = dict(question=question, mode=mode, names=list(selected), answers=answers,
                scores=scores, winners=[], failures=failures)
    retry(turn, turns, key, progress)
    return turn

def retry(turn, prior, key, progress=None):
    scores = turn["scores"]
    errors = turn.setdefault("errors", {})
    for name, answer in turn["answers"].items():
        if name in scores:
            continue
        args = (turn["question"], answer, key, context(prior, name))
        grade = evaluate_response(*args, mode=turn.get("mode"))
        for attempt in (1, 2):
            if not grade.get("temporary"):
                break
            delay = grade.get("delay", 0)
            if delay > 60:
                grade["error"] += f" Retry after {delay:.0f} seconds."
                break
            if not delay > 0:
                delay = (10 if grade.get("limited") else 2) * attempt
            message = f"Retrying evaluation… {name} · {attempt}/2 · waiting {delay:g}s"
            with progress(message) if progress else nullcontext():
                sleep(delay)
                grade = evaluate_response(*args, mode=turn.get("mode"))
        if "error" in grade:
            errors[name] = grade["error"]
            if grade.get("limited"):
                break
        else:
            scores[name] = grade
            errors.pop(name, None)
    rank(turn)

def rank(turn):
    scores, names = turn["scores"], turn["names"]
    turn.update(winners=[], reason="", order=[])
    if len(names) < 2 or any(n not in scores for n in names):
        return
    fields = ("total_score", "accuracy", "relevance", "instruction_following",
              "completeness", "clarity")
    turn["order"] = sorted(names, key=lambda n: tuple(scores[n][f] for f in fields),
                           reverse=True)
    leaders = list(names)
    steps = []
    for field in fields:
        best = max(scores[n][field] for n in leaders)
        remaining = [n for n in leaders if scores[n][field] == best]
        if field != "total_score" and len(remaining) < len(leaders):
            steps.append(f"{field.replace('_', ' ').capitalize()} ({best})")
        leaders = remaining
        if len(leaders) == 1:
            break
    if steps:
        turn["reason"] = "Equal totals. Tie broken by " + " then ".join(steps) + ". "
    if len(leaders) > 1:
        turn["reason"] += "The leading answers match on all five criteria. No single winner."
    turn["winners"] = leaders
