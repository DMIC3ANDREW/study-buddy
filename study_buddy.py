# LEVEL 3: The AGENT 🤖🔧
# An agent = a BRAIN + TOOLS + a LOOP.
# The brain decides which tool to use, we run the tool, we tell the brain
# what happened, and it keeps going until it's ready to answer.

import os
import json
import ast
import operator
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("AKASH_API_KEY"), base_url=os.getenv("AKASH_BASE_URL"))
MODEL = os.getenv("AKASH_MODEL")

NOTES_FILE = "notes.txt"
SCORES_FILE = "scores.json"


# =========================================================
# PART 1: THE TOOLS 🔧  (normal Python functions)
# Every tool takes some text in and gives some text back.
# =========================================================

def calculator(problem):
    """Does math safely, like 12*7+3."""
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
           ast.USub: operator.neg}

    def solve(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](solve(node.left), solve(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return ops[type(node.op)](solve(node.operand))
        raise ValueError("I can only do + - * / ** %")

    try:
        problem = problem.replace("x", "*").replace("×", "*").replace("÷", "/").replace("^", "**")
        return str(solve(ast.parse(problem, mode="eval").body))
    except Exception as e:
        return f"Calculator error: {e}"


def save_note(text):
    """Saves a study note into notes.txt."""
    with open(NOTES_FILE, "a", encoding="utf-8") as f:
        f.write("- " + text.strip() + "\n")
    return "Saved the note!"


def read_notes(_=""):
    """Reads all the saved notes."""
    if not os.path.exists(NOTES_FILE):
        return "No notes yet."
    with open(NOTES_FILE, encoding="utf-8") as f:
        return f.read() or "No notes yet."


def load_scores():
    if not os.path.exists(SCORES_FILE):
        return {}
    with open(SCORES_FILE, encoding="utf-8") as f:
        return json.load(f)


def add_point(name):
    """Gives 1 point to a student who got a quiz question right."""
    name = name.strip().title()
    scores = load_scores()
    scores[name] = scores.get(name, 0) + 1
    with open(SCORES_FILE, "w", encoding="utf-8") as f:
        json.dump(scores, f)
    return f"{name} now has {scores[name]} points."


def show_scores(_=""):
    """Shows the scoreboard."""
    scores = load_scores()
    if not scores:
        return "Nobody has points yet."
    return ", ".join(f"{n}: {p}" for n, p in scores.items())


# The toolbox: tool name -> (the function, what it does)
TOOLS = {
    "calculator":  (calculator,  "Does math. Input: a math problem like 12*7+3"),
    "save_note":   (save_note,   "Saves a study note. Input: the note text"),
    "read_notes":  (read_notes,  "Reads all saved notes. Input: nothing"),
    "add_point":   (add_point,   "Gives 1 point to a student. Input: their name"),
    "show_scores": (show_scores, "Shows the scoreboard. Input: nothing"),
}


# =========================================================
# PART 2: THE INSTRUCTIONS 📜  (what we tell the brain)
# =========================================================

tool_list = "\n".join(f"- {name}: {desc}" for name, (_, desc) in TOOLS.items())

RULES = f"""You are Study Buddy, a fun, kind study helper for two kids who study together.

You have these tools:
{tool_list}

ALWAYS reply with ONLY one JSON object and nothing else. Two choices:
1) To use a tool:   {{"tool": "calculator", "input": "12*7"}}
2) To talk to kids: {{"tool": "finish", "input": "your message to the kids"}}

Rules:
- For ANY math, use the calculator. Never guess.
- When asked to quiz, ask ONE question at a time and wait for the answer.
- If a kid answers a quiz question correctly, use add_point with their name, then cheer for them.
- When kids say "remember" or "save", use save_note.
- Keep messages short, simple and fun. Use easy words."""


# =========================================================
# PART 3: THE LOOP 🔁  (think -> use tool -> look -> repeat)
# =========================================================

def ask_brain(messages):
    reply = client.chat.completions.create(model=MODEL, messages=messages, temperature=0.3)
    return reply.choices[0].message.content or ""


def read_json(text):
    """Pulls the JSON out of the brain's reply (brains are sometimes messy)."""
    if "</think>" in text:              # some brains "think out loud" first
        text = text.split("</think>")[-1]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return {"tool": "finish", "input": text.strip()}
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return {"tool": "finish", "input": text.strip()}


def run_agent(messages):
    for step in range(6):               # max 6 steps so it never loops forever
        reply = ask_brain(messages)
        messages.append({"role": "assistant", "content": reply})

        action = read_json(reply)
        tool = action.get("tool", "finish")
        tool_input = str(action.get("input", ""))

        if tool == "finish":            # the brain is done -> answer the kids
            return tool_input

        if tool in TOOLS:               # run the tool the brain picked
            print(f"   🔧 using {tool}({tool_input})")
            result = TOOLS[tool][0](tool_input)
        else:
            result = f"There is no tool called {tool}."

        # tell the brain what the tool said, then loop again
        messages.append({"role": "user", "content": f"TOOL RESULT from {tool}: {result}"})

    return "Hmm, I got a bit stuck. Can you ask me another way?"


# =========================================================
# PART 4: START THE APP ▶️
# =========================================================

def main():
    print("🤖 STUDY BUDDY AGENT")
    kid1 = input("Name of student 1: ").strip() or "Student 1"
    kid2 = input("Name of student 2: ").strip() or "Student 2"
    print(f"\nHi {kid1} and {kid2}! Start each message with your name, like:")
    print(f"   {kid1}: quiz us on fractions")
    print("Type 'bye' to stop.\n")

    messages = [{"role": "system", "content": RULES + f"\n\nThe two students are {kid1} and {kid2}."}]

    while True:
        you = input("You: ").strip()
        if you.lower() in ("bye", "quit", "exit"):
            print("🤖 Study Buddy: Great work today! Final scores ->", show_scores())
            break
        if not you:
            continue

        messages.append({"role": "user", "content": you})
        try:
            answer = run_agent(messages)
        except Exception as e:
            answer = f"Oops, I couldn't reach my brain: {e}"
        print("\n🤖 Study Buddy:", answer, "\n")


if __name__ == "__main__":
    main()