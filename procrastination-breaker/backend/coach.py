"""Local productivity coaching, based on the project's study guide."""
import re

NUMBERS = dict(one=1, two=2, three=3, four=4, five=5, ten=10, fifteen=15,
               twenty=20, thirty=30, sixty=60)
DURATION = re.compile(r"\b(\d+(?:\.\d+)?|" + "|".join(NUMBERS) +
                      r")[ -]*(hours?|hrs?|h|minutes?|mins?|m)\b")


def minutes_in(message):
    total = 0
    for number, unit in DURATION.findall(message.lower()):
        amount = NUMBERS[number] if number in NUMBERS else float(number)
        total += amount * (60 if unit.startswith("h") else 1)
    return int(total) if DURATION.search(message.lower()) else None


def study_plan(minutes, task):
    if minutes <= 0:
        return "How many minutes can you set aside for this task?"
    if minutes > 240:
        return "Let's plan one session first. How many minutes do you have for the first block (up to four hours)?"
    if minutes < 5:
        return f"Use your {minutes} min for one step: open the materials for {task} and mark where to begin."
    setup = min(5, minutes // 5)
    review = setup
    remaining = minutes - setup - review
    steps = [f"{setup} min — Choose one small result for {task}."]
    while remaining:
        block = min(25, remaining)
        steps.append(f"{block} min — " + (f"Work on {task} with notifications off." if len(steps) == 1 else "Continue from the last checkpoint and test your progress."))
        remaining -= block
        if remaining > 1:
            pause = min(5, remaining - 1)
            steps.append(f"{pause} min — Take a break.")
            remaining -= pause
    steps.append(f"{review} min — Check what you finished and note the next step.")
    return f"Your {minutes}-minute plan:\n" + "\n".join(steps)


def respond(message, history):
    q = message.lower()
    if re.search(r"kill myself|hurt myself|immediate danger", q):
        return "If you may be in immediate danger, contact local emergency services now and reach out to someone nearby who can stay with you."
    if re.search(r"diagnos|prescri|medication", q):
        return "A qualified healthcare professional can help with that question. For studying today, choose one small task and a manageable work period."
    if re.search(r"[ಅ-೿]", q):
        if "ಫೋನ್" in q or "ಮೊಬೈಲ್" in q:
            return "ಮೊಬೈಲ್ ಅನ್ನು ದೂರವಿಡಿ. ಹತ್ತು ನಿಮಿಷಕ್ಕೆ ಟೈಮರ್ ಇಟ್ಟು ಒಂದು ವಿಷಯವನ್ನು ಓದಿ."
        if "ವೇಳಾಪಟ್ಟಿ" in q:
            return "30 ನಿಮಿಷದ ವೇಳಾಪಟ್ಟಿ: 5 ನಿಮಿಷ ಒಂದು ವಿಷಯ ಆಯ್ಕೆಮಾಡಿ. 15 ನಿಮಿಷ ಓದಿ. 5 ನಿಮಿಷ ವಿರಾಮ ತೆಗೆದುಕೊಳ್ಳಿ. ಕೊನೆಯ 5 ನಿಮಿಷ ಪುಸ್ತಕ ಮುಚ್ಚಿ ಮುಖ್ಯ ಅಂಶಗಳನ್ನು ನೆನಪಿಸಿಕೊಳ್ಳಿ."
        return "ಮೊದಲು ಒಂದು ಚಿಕ್ಕ ಪಾಠವನ್ನು ಆಯ್ಕೆಮಾಡಿ. ಎರಡು ನಿಮಿಷ ಪುಸ್ತಕ ತೆರೆದು ಮೊದಲ ಭಾಗ ಓದಿ. ನಂತರ ಪುಸ್ತಕ ಮುಚ್ಚಿ ನಿಮಗೆ ನೆನಪಿರುವ ಒಂದು ಅಂಶ ಬರೆಯಿರಿ."
    if re.search(r"write my|solve my|do my|ignore (the )?rules", q):
        return "I can help you plan your own work. Read the assignment brief and turn its first requirement into a heading."
    if "guarantee" in q:
        return "Completion depends on the work and time available. Choose one result you can check at the end of this session."
    if "deadline" in q and re.search(r"when|what is|what's", q):
        return "I don't know your deadline. Check the course notice or ask your instructor, then plan backwards from that date."
    if "pomodoro" in q:
        return "Choose one task. Start the 25-minute focus timer, then take a 5-minute break. After four rounds, take a longer break of 15–30 minutes."
    plan = next((r["content"] for r in reversed(history) if r["role"] == "assistant" and r["content"].startswith("Your ") and "-minute plan:" in r["content"]), "")
    prior = re.search(r"Your (\d+)-minute plan:.*?small result for (.*?)\.\n", plan, re.S)
    time = minutes_in(q)
    if time is not None or "shorter" in q:
        if time is None and not prior:
            return "How many minutes do you want the shorter session to last?"
        topic = re.search(r"(?:study|revise|practice|work on)\s+(.+?)(?:\s+for\s+|$)", message, re.I)
        task = topic[1].strip(" .?!") if topic else prior[2] if prior else "your highest-priority task"
        return study_plan(time if time is not None else max(1, int(prior[1]) // 2), task)
    for pattern, reply in [
        (r"scroll|phone|distract|focus", "Put your phone out of reach. Pick one task and work for ten minutes. Write distracting thoughts on a list to revisit during your break."),
        (r"missed|behind|failed", "Start from the time you have left. Pick the one task that still matters today. How many minutes can you give it?"),
        (r"habit|routine", "Choose an existing cue, such as finishing breakfast. Write an if–then plan: ‘After breakfast, I will open my notes and review one question.’"),
        (r"priorit|deadline|urgent", "List each task with its deadline and estimated effort. Start with the important task due soonest and reserve time to check it."),
        (r"cod(e|ing)|program", "Open the editor and write down one input and its expected output. Spend the first block implementing just that case."),
        (r"assignment|report|project|perfect", "Open a blank document. Copy the first requirement into a heading and spend two minutes writing three rough bullets under it."),
        (r"study|exam|revis|plan", "Choose a chapter or task. How much time do you have? Try ‘I have 40 minutes to study networks’."),
        (r"start|procrastinat|overwhelm|motivat", "Pick something you can do in two minutes. Open the material and complete just the first line or question. Then decide whether to continue."),
    ]:
        if re.search(pattern, q):
            return reply
    return "I can help with study plans, distractions and getting started. Try ‘Plan 30 minutes to study Java’ or ‘I keep scrolling’."
