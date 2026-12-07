import ast
import datetime
import hashlib
import hmac
import json
import math
import operator
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import uuid
from collections import Counter
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Super Chat AI"
LEARNED_FILE = "learned.json"
MODEL_FILE = "trained_model.json"
USERS_FILE = "users.json"
MAX_FILE_CHARS = 200_000
STORED_FILE_CHARS = 50_000
MIN_PASSWORD = 6
PBKDF2_ROUNDS = 200_000

# ---------- Colors and fonts ----------
BG = "#212121"
SIDEBAR = "#171717"
PANEL = "#2f2f2f"
HOVER = "#3a3a3a"
BORDER = "#3a3a3a"
ACCENT = "#10a37f"
ACCENT_HOVER = "#0d8c6d"
DANGER = "#8a3b30"
DANGER_HOVER = "#a14a3e"
BLUE = "#2d5f9a"
BLUE_HOVER = "#3a72b8"
MUSTARD = "#8a6d1f"
MUSTARD_HOVER = "#a6842a"
TEXT = "#ececec"
MUTED = "#9b9b9b"
CODE_GREEN = "#9ef0a1"

FONT = ("Segoe UI", 11)
FONT_BOLD = ("Segoe UI", 11, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_TITLE = ("Segoe UI", 22, "bold")
MONO = ("Consolas", 10)

# =========================================================
# 1. BUILT-IN KNOWLEDGE (included in training)
# =========================================================
INTENTS = [
    {"patterns": ["hello", "hi", "hey", "good morning", "good evening"],
     "responses": ["Hello! How can I help you?", "Hi there! What would you like to know?"]},
    {"patterns": ["how are you", "how is it going", "how do you do"],
     "responses": ["I'm doing well, thank you for asking. How about you?"]},
    {"patterns": ["what is your name", "who are you", "your name"],
     "responses": [f"I am {APP_NAME}, a small offline assistant written in Python."]},
    {"patterns": ["who made you", "who created you", "who built you"],
     "responses": ["I was built by a Python programmer as a learning project."]},
    {"patterns": ["what can you do", "your abilities", "help me", "help"],
     "responses": ["I can chat, do math (for example: 12 * 7 + 3), tell the time and date, "
                   "read text files you attach, teach you Python on the Learn page, and open "
                   "code templates for apps and games on the Code page."]},
    {"patterns": ["what time is it", "current time", "time now", "tell me the time"],
     "action": "time"},
    {"patterns": ["what is the date", "what day is it", "today date", "current date"],
     "action": "date"},
    {"patterns": ["thank you", "thanks", "thank you very much", "thanks a lot"],
     "responses": ["You're welcome!", "Glad I could help!"]},
    {"patterns": ["bye", "goodbye", "see you", "good night"],
     "responses": ["Goodbye! Have a great day.", "Good night! Sleep well."]},
    {"patterns": ["tell me a joke", "joke", "make me laugh"],
     "responses": ["Why did the computer go to the doctor? Because it had a virus."]},
    {"patterns": ["what is python", "about python"],
     "responses": ["Python is a popular programming language that is easy to read and write."]},
    {"patterns": ["what is a variable", "define variable"],
     "responses": ["A variable is a name that stores a value, for example: age = 20"]},
    {"patterns": ["what is a function", "define function"],
     "responses": ["A function is a reusable block of code. You create it with def and call it by name."]},
    {"patterns": ["what is a loop", "define loop"],
     "responses": ["A loop repeats code. In Python you use for loops and while loops."]},
    {"patterns": ["teach me python", "python course", "how do i learn python"],
     "responses": ["Open the Learn page in the sidebar. It has a step-by-step Python course."]},
    {"patterns": ["make a game", "create a game", "make an app", "create an app"],
     "responses": ["Open the Code page, load a template, then click Open as app window to run it."]},
    {"patterns": ["what is ai", "artificial intelligence"],
     "responses": ["Artificial intelligence is the field of building systems that perform "
                   "tasks which normally need human intelligence."]},
    {"patterns": ["what is a computer", "define computer"],
     "responses": ["A computer is a machine that processes data by following instructions."]},
    {"patterns": ["what is the sun", "about the sun"],
     "responses": ["The sun is a star at the center of our solar system. It gives us light and heat."]},
    {"patterns": ["what is water", "about water"],
     "responses": ["Water is a liquid made of hydrogen and oxygen that all living things need."]},
]

FALLBACK = ("I'm not sure about that yet. You can teach me on the Train page, "
            "or type: teach: your question => your answer")

STOP_WORDS = {"the", "a", "an", "is", "are", "was", "what", "of", "in", "to", "and", "it",
              "this", "that", "how", "does", "do", "me", "tell", "about", "on", "for", "file",
              "my", "you", "i", "can", "please"}
SUMMARY_RE = re.compile(r"summar|overview|what('s| is) (in|this)|about (this|the) file|contents")


# =========================================================
# 2. CODE TEMPLATES (apps and games)
# =========================================================
TEMPLATES = {
    "Guess the number": '''import random
import tkinter as tk

secret = random.randint(1, 100)
tries = 0

def guess(event=None):
    global tries
    text = entry.get().strip()
    if not text.isdigit():
        info.config(text="Please type a whole number.")
        return
    value = int(text)
    tries += 1
    if value < secret:
        info.config(text="Too low. Try again.")
    elif value > secret:
        info.config(text="Too high. Try again.")
    else:
        info.config(text=f"Correct! You got it in {tries} tries.")
        button.config(state="disabled")
    entry.delete(0, tk.END)

root = tk.Tk()
root.title("Guess the number")
root.geometry("340x200")
tk.Label(root, text="I picked a number from 1 to 100", font=("Segoe UI", 12)).pack(pady=10)
entry = tk.Entry(root, font=("Segoe UI", 12), justify="center")
entry.pack()
entry.bind("<Return>", guess)
button = tk.Button(root, text="Guess", command=guess)
button.pack(pady=8)
info = tk.Label(root, text="", font=("Segoe UI", 11))
info.pack()
entry.focus()
root.mainloop()
''',

    "To-do app": '''import tkinter as tk

def add_task(event=None):
    text = entry.get().strip()
    if text:
        listbox.insert(tk.END, text)
        entry.delete(0, tk.END)

def remove_task():
    for i in reversed(listbox.curselection()):
        listbox.delete(i)

root = tk.Tk()
root.title("To-do app")
root.geometry("320x400")

entry = tk.Entry(root, font=("Segoe UI", 12))
entry.pack(fill="x", padx=10, pady=10)
entry.bind("<Return>", add_task)

listbox = tk.Listbox(root, font=("Segoe UI", 12))
listbox.pack(fill="both", expand=True, padx=10)

tk.Button(root, text="Add", command=add_task).pack(side="left", padx=10, pady=10)
tk.Button(root, text="Remove selected", command=remove_task).pack(side="right", padx=10, pady=10)
root.mainloop()
''',

    "Tic-tac-toe": '''import tkinter as tk

player = "X"
board = [""] * 9
buttons = []

def check_winner():
    lines = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6),
             (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
    for a, b, c in lines:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if "" not in board:
        return "draw"
    return None

def click(i):
    global player
    if board[i] or check_winner():
        return
    board[i] = player
    buttons[i].config(text=player, state="disabled")
    result = check_winner()
    if result:
        status.config(text="Draw!" if result == "draw" else f"{result} wins!")
    else:
        player = "O" if player == "X" else "X"
        status.config(text=f"Turn: {player}")

def reset():
    global player
    player = "X"
    for i in range(9):
        board[i] = ""
        buttons[i].config(text="", state="normal")
    status.config(text="Turn: X")

root = tk.Tk()
root.title("Tic-tac-toe")
grid = tk.Frame(root)
grid.pack(padx=10, pady=10)
for i in range(9):
    b = tk.Button(grid, text="", width=6, height=3, font=("Segoe UI", 18),
                  command=lambda i=i: click(i))
    b.grid(row=i // 3, column=i % 3)
    buttons.append(b)
status = tk.Label(root, text="Turn: X", font=("Segoe UI", 12))
status.pack()
tk.Button(root, text="Restart", command=reset).pack(pady=8)
root.mainloop()
''',

    "Turtle art": '''import turtle

t = turtle.Turtle()
t.speed(0)
colors = ["red", "orange", "yellow", "green", "blue", "purple"]
for i in range(72):
    t.color(colors[i % len(colors)])
    t.forward(i * 3)
    t.right(59)
turtle.done()
''',
}


# =========================================================
# 3. PYTHON COURSE
# =========================================================
LESSONS = [
    {"title": "Hello, World!",
     "text": "print() shows text on the screen. Text goes inside quotes.",
     "code": 'print("Hello, World!")\nprint("Python is fun")'},
    {"title": "Variables and types",
     "text": "A variable stores a value under a name. Common types are int (whole numbers), "
             "float (decimals), str (text) and bool (True or False).",
     "code": 'name = "Sai"\nage = 20\nheight = 5.8\nis_student = True\n'
             'print(name, age, height, is_student)\nprint(type(age))'},
    {"title": "Getting input",
     "text": "input() asks the user a question and returns their answer as text. int() turns "
             "text into a whole number. The Code page runs without a keyboard, so this example "
             "uses fixed values. In your own scripts, run them in a terminal to use input().",
     "code": 'name = "Sai"\nage = int("20")\nprint("Next year", name, "will be", age + 1)'},
    {"title": "If, elif and else",
     "text": "If statements run code only when a condition is true. Indentation (4 spaces) "
             "marks the code inside each block.",
     "code": 'score = 72\nif score >= 90:\n    print("Excellent")\nelif score >= 60:\n'
             '    print("Passed")\nelse:\n    print("Try again")'},
    {"title": "Loops: for and while",
     "text": "A for loop repeats over a range or a list. A while loop repeats while a condition "
             "is true.",
     "code": 'for i in range(1, 6):\n    print("Count", i)\n\nn = 3\nwhile n > 0:\n'
             '    print("Countdown", n)\n    n -= 1\nprint("Go!")'},
    {"title": "Lists",
     "text": "A list holds many items in order. Use append() to add, len() to count, and an index "
             "such as [0] to read one item. Counting starts at 0.",
     "code": 'fruits = ["apple", "banana", "mango"]\nfruits.append("orange")\n'
             'print(fruits[0])\nprint(len(fruits))\nfor f in fruits:\n    print(f.upper())'},
    {"title": "Dictionaries",
     "text": "A dictionary stores pairs of key and value, such as a name and its value. Read or "
             "change a value with dict[key].",
     "code": 'student = {"name": "Sai", "marks": 88}\nstudent["city"] = "Shirdi"\n'
             'print(student["name"], student["marks"])\nfor key, value in student.items():\n'
             '    print(key, "=", value)'},
    {"title": "Functions",
     "text": "A function is a named, reusable block of code. Define it with def, give it inputs "
             "(parameters), and send back a result with return.",
     "code": 'def add(a, b):\n    return a + b\n\ndef greet(name="friend"):\n'
             '    print("Hello,", name)\n\nprint(add(3, 4))\ngreet("Sai")\ngreet()'},
    {"title": "Classes and objects",
     "text": "A class is a blueprint for objects. Objects hold their own data (attributes) and "
             "can run methods (functions inside the class).",
     "code": 'class Dog:\n    def __init__(self, name):\n        self.name = name\n\n'
             '    def bark(self):\n        print(self.name, "says woof!")\n\n'
             'd = Dog("Bruno")\nd.bark()'},
    {"title": "Reading and writing files",
     "text": "open() reads or writes a file. The with block closes the file automatically.",
     "code": 'with open("notes.txt", "w", encoding="utf-8") as f:\n    f.write("Hello file\\n")\n'
             'with open("notes.txt", encoding="utf-8") as f:\n    print(f.read())'},
    {"title": "Handling errors",
     "text": "try and except let your program recover from errors instead of crashing.",
     "code": 'try:\n    number = int("abc")\nexcept ValueError:\n    print("That is not a number")\n'
             'else:\n    print(number)'},
    {"title": "Modules and libraries",
     "text": "import brings in extra tools that come with Python, such as math and random.",
     "code": 'import math\nimport random\n\nprint(math.sqrt(49))\nprint(random.randint(1, 6))'},
    {"title": "Building apps with tkinter",
     "text": "tkinter comes with Python and draws windows, buttons and text boxes. This is the "
             "To-do app template. Open it, then click Open as app window.",
     "code": TEMPLATES["To-do app"]},
    {"title": "Building games",
     "text": "A game is a loop that checks input, updates the state and redraws the screen. This "
             "is the Tic-tac-toe template. Open it, then click Open as app window.",
     "code": TEMPLATES["Tic-tac-toe"]},
]


# =========================================================
# 4. SAFE MATH (no eval())
# =========================================================
OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("exponent too large")
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calculate(expression):
    expr = expression.replace("^", "**").replace("x", "*").strip()
    if not expr:
        return None
    try:
        result = _eval_node(ast.parse(expr, mode="eval"))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError):
        return None
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    elif isinstance(result, float):
        result = round(result, 6)
    return result


def try_math(message):
    text = message.lower().strip()
    for prefix in ["calc", "calculate", "how much is", "what is", "what's", "="]:
        if text.startswith(prefix):
            text = text[len(prefix):].strip()
            break
    if re.fullmatch(r"[\d\s+\-*/().%^x]+", text) and re.search(r"\d", text) \
            and re.search(r"[+\-*/^x%]", text):
        return calculate(text)
    return None


# =========================================================
# 5. TRAINABLE MODEL (TF-IDF word weights + nearest match)
# =========================================================
def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class Model:
    def __init__(self, examples, idf):
        self.examples = examples
        self.idf = idf
        self.vectors = [self._vector(e["question"]) for e in examples]

    def _vector(self, text):
        counts = Counter(tokenize(text))
        vec = {w: c * self.idf[w] for w, c in counts.items() if w in self.idf}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        return {w: v / norm for w, v in vec.items()} if norm else {}

    @staticmethod
    def train(examples):
        docs = [set(tokenize(e["question"])) for e in examples]
        n = len(docs)
        df = Counter(w for d in docs for w in d)
        idf = {w: math.log((n + 1) / (count + 1)) + 1 for w, count in df.items()}
        return Model(examples, idf)

    def predict(self, text):
        vec = self._vector(text)
        best_index, best_score = -1, 0.0
        for i, example_vec in enumerate(self.vectors):
            score = sum(v * example_vec.get(w, 0.0) for w, v in vec.items())
            if score > best_score:
                best_index, best_score = i, score
        if best_index < 0:
            return None, 0.0
        return self.examples[best_index], best_score

    def to_dict(self):
        return {"examples": self.examples, "idf": self.idf}

    @staticmethod
    def from_dict(data):
        return Model(data["examples"], data["idf"])


def builtin_examples():
    out = []
    for intent in INTENTS:
        for pattern in intent["patterns"]:
            if "action" in intent:
                out.append({"question": pattern, "action": intent["action"]})
            else:
                out.append({"question": pattern, "answer": intent["responses"][0]})
    return out


def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def answer_text(example):
    if example is None:
        return "(no answer)"
    return example.get("action") or example.get("answer", "(no answer)")


# =========================================================
# 6. FILE HELPERS
# =========================================================
def summarize_file(att):
    text = att["content"]
    lines = text.splitlines()
    nonempty = [l.strip() for l in lines if l.strip()]
    out = f"{att['name']} has {len(lines)} lines and {len(text.split())} words."
    if nonempty:
        out += "\n\nIt starts with:\n" + "\n".join(nonempty[:3])
    return out


def find_in_file(question, att):
    q = set(tokenize(question)) - STOP_WORDS
    if not q:
        return None
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", att["content"]) if s.strip()]
    scored = []
    for s in sentences:
        words = set(tokenize(s))
        overlap = len(q & words)
        if overlap:
            scored.append((overlap / math.sqrt(len(words)), s))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    best = [s[:400] for _, s in scored[:3]]
    return f"From {att['name']}:\n\n" + "\n\n".join(best)


# =========================================================
# 7. ACCOUNTS (password hashing and chat history)
# =========================================================
def hash_password(password, salt=None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 salt.encode("utf-8"), PBKDF2_ROUNDS).hex()
    return salt, digest


class Accounts:
    def __init__(self):
        self.data = load_json(USERS_FILE, {})

    @staticmethod
    def valid_name(name):
        return re.fullmatch(r"[A-Za-z0-9_]{3,20}", name) is not None

    def authenticate(self, name, password):
        """Returns 'new', 'ok', 'set' (legacy account given its first password) or 'bad'."""
        key = name.lower()
        account = self.data.get(key)
        if account is None:
            salt, digest = hash_password(password)
            self.data[key] = {"display": name, "created": time.strftime("%Y-%m-%d %H:%M"),
                              "salt": salt, "hash": digest, "chats": []}
            save_json(USERS_FILE, self.data)
            return "new"
        if "hash" not in account:
            salt, digest = hash_password(password)
            account["salt"], account["hash"] = salt, digest
            save_json(USERS_FILE, self.data)
            return "set"
        _, digest = hash_password(password, account["salt"])
        return "ok" if hmac.compare_digest(digest, account["hash"]) else "bad"

    def display_name(self, key):
        return self.data[key]["display"]

    def chats(self, key):
        return self.data[key]["chats"]

    def save_chat(self, key, chat):
        chats = self.data[key]["chats"]
        chat["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        for i, c in enumerate(chats):
            if c["id"] == chat["id"]:
                chats[i] = chat
                break
        else:
            chats.insert(0, chat)
        chats.sort(key=lambda c: c["updated"], reverse=True)
        save_json(USERS_FILE, self.data)

    def delete_chat(self, key, chat_id):
        self.data[key]["chats"] = [c for c in self.data[key]["chats"] if c["id"] != chat_id]
        save_json(USERS_FILE, self.data)


# =========================================================
# 8. THE CHATBOT
# =========================================================
class Bot:
    THRESHOLD = 0.25

    def __init__(self):
        self.learned = load_json(LEARNED_FILE, [])
        saved = load_json(MODEL_FILE, None)
        if saved and saved.get("builtin") == builtin_examples():
            self.model = Model.from_dict(saved)
            self.trained_learned = saved.get("learned", [])
        else:
            self.model, self.trained_learned = None, None
            self.train()

    @property
    def needs_training(self):
        return self.model is None or self.learned != self.trained_learned

    def add_example(self, question, answer):
        self.learned.append({"question": question, "answer": answer})
        save_json(LEARNED_FILE, self.learned)

    def delete_example(self, index):
        del self.learned[index]
        save_json(LEARNED_FILE, self.learned)

    def train(self):
        examples = builtin_examples() + self.learned
        self.model = Model.train(examples)
        self.trained_learned = [dict(x) for x in self.learned]
        data = self.model.to_dict()
        data["learned"] = self.trained_learned
        data["builtin"] = builtin_examples()
        save_json(MODEL_FILE, data)
        return len(examples)

    def evaluate(self):
        correct, failures = 0, []
        for ex in self.model.examples:
            predicted, _ = self.model.predict(ex["question"])
            if predicted is not None and answer_text(predicted) == answer_text(ex):
                correct += 1
            else:
                failures.append((ex["question"], answer_text(predicted), answer_text(ex)))
        return correct, len(self.model.examples), failures

    def reply(self, message, attachment=None):
        message = (message or "").strip()
        if not message and attachment is None:
            return None

        if message.lower().startswith("teach:"):
            body = message[len("teach:"):]
            if "=>" not in body:
                return "Use the format: teach: your question => your answer"
            question, answer = [p.strip() for p in body.split("=>", 1)]
            if not question or not answer:
                return "Both the question and the answer must be filled in."
            self.add_example(question, answer)
            return "Learned it. Go to the Train page and click Train to include it."

        if attachment:
            if not message or SUMMARY_RE.search(message.lower()):
                return summarize_file(attachment)
            found = find_in_file(message, attachment)
            if found:
                return found

        result = try_math(message)
        if result is not None:
            return f"The answer is {result}."

        if self.model is None:
            return "The model isn't trained yet. Open the Train page and click Train."

        example, score = self.model.predict(message)
        if example is None or score < self.THRESHOLD:
            return FALLBACK
        if example.get("action") == "time":
            return "The time is " + datetime.datetime.now().strftime("%I:%M %p") + "."
        if example.get("action") == "date":
            return "Today is " + datetime.date.today().strftime("%A, %B %d, %Y") + "."
        return example.get("answer", FALLBACK)


# =========================================================
# 9. GUI
# =========================================================
class App:
    def __init__(self, root, bot):
        self.root = root
        self.bot = bot
        self.accounts = Accounts()
        self.user = None
        self.current = None
        self.pending = None
        self.current_page = "chat"
        self.current_lesson = 0
        self.bubbles = []
        self.welcome = None
        self.typing_row = None
        self.typing_label = None

        root.title(APP_NAME)
        root.geometry("1100x760")
        root.minsize(900, 620)
        root.configure(bg=BG)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG,
                        bordercolor=BG, lightcolor=PANEL, darkcolor=PANEL, arrowcolor=MUTED)

        self.login_frame = tk.Frame(root, bg=BG)
        self.app_frame = tk.Frame(root, bg=BG)

        self.build_login()
        self.build_sidebar(self.app_frame)

        self.main = tk.Frame(self.app_frame, bg=BG)
        self.main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.pages = {name: tk.Frame(self.main, bg=BG) for name in ["chat", "learn", "code", "train"]}
        self.build_chat_page()
        self.build_learn_page()
        self.build_code_page()
        self.build_train_page()
        self.refresh_list()
        self.refresh_status()

        self.show_login()

    # ---------- helpers ----------
    def make_button(self, parent, text, command, color=PANEL):
        hover = {ACCENT: ACCENT_HOVER, DANGER: DANGER_HOVER, BLUE: BLUE_HOVER,
                 MUSTARD: MUSTARD_HOVER}.get(color, HOVER)
        b = tk.Button(parent, text=text, command=command,
                      bg=color, fg="white" if color != PANEL else TEXT,
                      activebackground=hover, activeforeground="white", relief=tk.FLAT, bd=0,
                      padx=14, pady=7, cursor="hand2", font=FONT)
        b.bind("<Enter>", lambda e: b.config(bg=hover))
        b.bind("<Leave>", lambda e: b.config(bg=color))
        return b

    def make_entry(self, parent):
        return tk.Entry(parent, font=FONT, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                        relief=tk.FLAT, highlightthickness=1, highlightbackground=BORDER,
                        highlightcolor=ACCENT)

    def write_text(self, widget, text, tag=None):
        widget.config(state=tk.NORMAL)
        widget.insert(tk.END, text, tag or ())
        widget.see(tk.END)
        widget.config(state=tk.DISABLED)

    # ---------- login page ----------
    def build_login(self):
        f = self.login_frame
        card = tk.Frame(f, bg=BG)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text=f"✦ {APP_NAME}", bg=BG, fg=TEXT,
                 font=("Segoe UI", 26, "bold")).pack(pady=(0, 8))
        tk.Label(card, text="Sign in to save your chats and reopen them later.",
                 bg=BG, fg=MUTED, font=FONT).pack(pady=(0, 4))
        tk.Label(card, text="New usernames create an account. Passwords are stored as hashes, "
                            "never as plain text.",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(pady=(0, 22))

        tk.Label(card, text="Username", bg=BG, fg=TEXT, font=FONT_SMALL,
                 anchor="w").pack(fill=tk.X)
        self.login_entry = self.make_entry(card)
        self.login_entry.config(width=32)
        self.login_entry.pack(ipady=8, fill=tk.X, pady=(2, 12))

        tk.Label(card, text=f"Password (at least {MIN_PASSWORD} characters)", bg=BG, fg=TEXT,
                 font=FONT_SMALL, anchor="w").pack(fill=tk.X)
        self.password_entry = self.make_entry(card)
        self.password_entry.config(show="*")
        self.password_entry.pack(ipady=8, fill=tk.X, pady=(2, 0))
        self.password_entry.bind("<Return>", lambda e: self.sign_in())
        self.login_entry.bind("<Return>", lambda e: self.password_entry.focus_set())

        self.login_error = tk.Label(card, text="", bg=BG, fg="#ff8a80", font=FONT_SMALL)
        self.login_error.pack(pady=(8, 8))

        self.make_button(card, "Sign in", self.sign_in, ACCENT).pack(fill=tk.X)
        self.make_button(card, "Continue as guest (history not saved)",
                         self.guest).pack(fill=tk.X, pady=(8, 0))

    def sign_in(self):
        name = self.login_entry.get().strip()
        password = self.password_entry.get()
        if not Accounts.valid_name(name):
            self.login_error.config(text="Use 3 to 20 letters, numbers or underscores for the username.")
            return
        if len(password) < MIN_PASSWORD:
            self.login_error.config(text=f"Password must be at least {MIN_PASSWORD} characters.")
            return
        result = self.accounts.authenticate(name, password)
        if result == "bad":
            self.login_error.config(text="Wrong password for that username.")
            self.password_entry.delete(0, tk.END)
            return
        self.user = name.lower()
        self.login_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)
        self.login_error.config(text="")
        if result == "set":
            messagebox.showinfo(APP_NAME, "This account was created before passwords existed. "
                                          "The password you just typed is now saved for it.")
        self.start_session()

    def guest(self):
        self.user = None
        self.start_session()

    def start_session(self):
        self.current = self.blank_chat()
        self.pending = None
        self.refresh_chips()
        self.refresh_sidebar()
        self.render_chat()
        self.login_frame.pack_forget()
        self.app_frame.pack(fill=tk.BOTH, expand=True)
        self.show_page("chat")

    def show_login(self):
        self.app_frame.pack_forget()
        self.login_frame.pack(fill=tk.BOTH, expand=True)
        self.login_entry.focus_set()

    def sign_out(self):
        self.user = None
        self.current = None
        self.pending = None
        self.password_entry.delete(0, tk.END)
        self.show_login()

    # ---------- sidebar ----------
    def build_sidebar(self, parent):
        sb = tk.Frame(parent, bg=SIDEBAR, width=250)
        sb.pack(side=tk.LEFT, fill=tk.Y)
        sb.pack_propagate(False)

        tk.Label(sb, text=f"✦ {APP_NAME}", bg=SIDEBAR, fg=TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=20, pady=(22, 14))

        self.nav_buttons = {}
        self.nav_btn(sb, "new", "+  New chat", self.new_chat)
        self.nav_btn(sb, "chat", "Chat", lambda: self.show_page("chat"))
        self.nav_btn(sb, "learn", "Learn Python", lambda: self.show_page("learn"))
        self.nav_btn(sb, "code", "Code & Build", lambda: self.show_page("code"))
        self.nav_btn(sb, "train", "Train", lambda: self.show_page("train"))

        account = tk.Frame(sb, bg=SIDEBAR)
        account.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=12)
        self.account_label = tk.Label(account, bg=SIDEBAR, fg=TEXT, font=FONT_SMALL, anchor="w")
        self.account_label.pack(fill=tk.X, pady=(0, 6))
        self.account_btn = self.make_button(account, "Sign in", self.show_login)
        self.account_btn.pack(fill=tk.X)

        self.sidebar_status = tk.Label(sb, bg=SIDEBAR, fg=MUTED, font=FONT_SMALL,
                                       justify="left", wraplength=210, anchor="w")
        self.sidebar_status.pack(side=tk.BOTTOM, anchor="w", padx=20, pady=(0, 6))

        tk.Label(sb, text="Recent chats", bg=SIDEBAR, fg=MUTED,
                 font=FONT_SMALL).pack(anchor="w", padx=20, pady=(18, 4))
        self.history_frame = tk.Frame(sb, bg=SIDEBAR)
        self.history_frame.pack(fill=tk.BOTH, expand=True, padx=8)

    def nav_btn(self, parent, key, text, command):
        b = tk.Button(parent, text=text, command=command, bg=SIDEBAR, fg=TEXT,
                      activebackground=HOVER, activeforeground=TEXT, relief=tk.FLAT, bd=0,
                      anchor="w", padx=14, pady=8, font=FONT, cursor="hand2")
        b.pack(fill=tk.X, padx=12, pady=2)
        b.bind("<Enter>", lambda e: b.config(bg=HOVER))
        b.bind("<Leave>", lambda e: self.update_nav_colors())
        self.nav_buttons[key] = b

    def update_nav_colors(self):
        for key, b in self.nav_buttons.items():
            b.config(bg=HOVER if key == self.current_page else SIDEBAR)

    def show_page(self, name):
        self.current_page = name
        for page in self.pages.values():
            page.pack_forget()
        self.pages[name].pack(fill=tk.BOTH, expand=True)
        if name == "chat":
            self.input.focus_set()
        self.update_nav_colors()

    def refresh_sidebar(self):
        for w in self.history_frame.winfo_children():
            w.destroy()

        if self.user is None:
            tk.Label(self.history_frame, text="Sign in to save and reopen your chats.",
                     bg=SIDEBAR, fg=MUTED, font=FONT_SMALL, wraplength=200,
                     justify="left").pack(anchor="w", padx=12, pady=4)
        else:
            chats = self.accounts.chats(self.user)
            if not chats:
                tk.Label(self.history_frame, text="No saved chats yet.", bg=SIDEBAR, fg=MUTED,
                         font=FONT_SMALL).pack(anchor="w", padx=12, pady=4)
            for c in chats[:40]:
                active = self.current is not None and c["id"] == self.current["id"]
                bg = HOVER if active else SIDEBAR
                row = tk.Frame(self.history_frame, bg=SIDEBAR)
                row.pack(fill=tk.X, pady=1)
                tk.Button(row, text=c["title"][:26], bg=bg, fg=TEXT, activebackground=HOVER,
                          activeforeground=TEXT, relief=tk.FLAT, bd=0, anchor="w", padx=10,
                          pady=6, font=FONT_SMALL, cursor="hand2",
                          command=lambda cid=c["id"]: self.open_chat(cid)
                          ).pack(side=tk.LEFT, fill=tk.X, expand=True)
                tk.Button(row, text="×", bg=bg, fg=MUTED, activebackground=DANGER,
                          activeforeground="white", relief=tk.FLAT, bd=0, padx=6, font=FONT,
                          cursor="hand2", command=lambda cid=c["id"]: self.delete_chat(cid)
                          ).pack(side=tk.RIGHT)

        if self.user:
            self.account_label.config(text="Signed in as " + self.accounts.display_name(self.user))
            self.account_btn.config(text="Sign out", command=self.sign_out)
        else:
            self.account_label.config(text="Guest (chats are not saved)")
            self.account_btn.config(text="Sign in", command=self.show_login)

    # ---------- chat history ----------
    def blank_chat(self):
        return {"id": uuid.uuid4().hex, "title": "New chat", "messages": []}

    def new_chat(self):
        self.current = self.blank_chat()
        self.pending = None
        self.refresh_chips()
        self.render_chat()
        self.refresh_sidebar()
        self.show_page("chat")

    def open_chat(self, chat_id):
        for c in self.accounts.chats(self.user):
            if c["id"] == chat_id:
                self.current = c
                break
        self.pending = None
        self.refresh_chips()
        self.render_chat()
        self.refresh_sidebar()
        self.show_page("chat")

    def delete_chat(self, chat_id):
        self.accounts.delete_chat(self.user, chat_id)
        if self.current and self.current["id"] == chat_id:
            self.current = self.blank_chat()
            self.render_chat()
        self.refresh_sidebar()

    def persist(self):
        if self.user:
            self.accounts.save_chat(self.user, self.current)
            self.refresh_sidebar()

    # ---------- chat page ----------
    def build_chat_page(self):
        p = self.pages["chat"]

        header = tk.Frame(p, bg=BG)
        header.pack(side=tk.TOP, fill=tk.X, padx=24, pady=(14, 4))
        tk.Label(header, text=APP_NAME, bg=BG, fg=TEXT, font=FONT_BOLD).pack(side=tk.LEFT)
        self.model_label = tk.Label(header, text="", bg=BG, fg=MUTED, font=FONT_SMALL)
        self.model_label.pack(side=tk.RIGHT)

        tk.Label(p, text="Runs offline. Answers come from built-in knowledge, the examples you "
                         "train it on, and any files you attach.",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(side=tk.BOTTOM, pady=(0, 10))

        bar = tk.Frame(p, bg=BG)
        bar.pack(side=tk.BOTTOM, fill=tk.X, padx=60)

        self.chips = tk.Frame(bar, bg=BG)
        self.chips.pack(side=tk.TOP, fill=tk.X, anchor="w")

        box = tk.Frame(bar, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        box.pack(side=tk.TOP, fill=tk.X)

        self.send_btn = tk.Button(box, text="↑", command=self.on_send, bg=ACCENT, fg="white",
                                  activebackground=ACCENT_HOVER, activeforeground="white",
                                  relief=tk.FLAT, bd=0, width=3, font=("Segoe UI", 12, "bold"),
                                  cursor="hand2")
        self.send_btn.pack(side=tk.RIGHT, padx=10, pady=10)

        attach = tk.Button(box, text="+", command=self.attach_file, bg=PANEL, fg=MUTED,
                           activebackground=HOVER, activeforeground=TEXT, relief=tk.FLAT, bd=0,
                           width=3, font=("Segoe UI", 14, "bold"), cursor="hand2")
        attach.pack(side=tk.LEFT, padx=(8, 0), pady=6)
        attach.bind("<Enter>", lambda e: attach.config(bg=HOVER))
        attach.bind("<Leave>", lambda e: attach.config(bg=PANEL))

        self.input = tk.Text(box, height=2, wrap=tk.WORD, bg=PANEL, fg=TEXT, font=FONT,
                             relief=tk.FLAT, bd=0, padx=12, pady=10, insertbackground=TEXT)
        self.input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.input.bind("<Return>", self.on_enter)

        scroll = ttk.Scrollbar(p, orient="vertical")
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas = tk.Canvas(p, bg=BG, highlightthickness=0, yscrollcommand=scroll.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))
        scroll.config(command=self.canvas.yview)

        self.inner = tk.Frame(self.canvas, bg=BG)
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self.on_wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def on_wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def on_canvas_resize(self, event):
        self.canvas.itemconfig(self.win, width=event.width)
        self.bubbles = [(lbl, kind) for lbl, kind in self.bubbles if lbl.winfo_exists()]
        for label, kind in self.bubbles:
            label.config(wraplength=int(event.width * 0.65) if kind == "user"
                         else max(200, event.width - 110))

    def scroll_bottom(self):
        self.root.after(60, lambda: self.canvas.yview_moveto(1.0))

    def avatar(self, parent):
        c = tk.Canvas(parent, width=34, height=34, bg=BG, highlightthickness=0)
        c.create_oval(2, 2, 32, 32, fill=ACCENT, outline=ACCENT)
        c.create_text(17, 17, text="AI", fill="white", font=("Segoe UI", 9, "bold"))
        return c

    def show_welcome(self):
        name = self.accounts.display_name(self.user) if self.user else None
        title = f"Hi {name}, what can I help with?" if name else "What can I help with?"
        self.welcome = tk.Frame(self.inner, bg=BG)
        self.welcome.pack(pady=70)
        tk.Label(self.welcome, text=title, bg=BG, fg=TEXT, font=FONT_TITLE).pack(pady=(0, 6))
        tk.Label(self.welcome, text="Ask a question, try some math, attach a text file with +, "
                                    "learn Python, or build an app.",
                 bg=BG, fg=MUTED, font=FONT).pack(pady=(0, 24))
        grid = tk.Frame(self.welcome, bg=BG)
        grid.pack()
        suggestions = ["What time is it?", "12 * 7 + 3", "Tell me a joke", "What is a function?"]
        for i, text in enumerate(suggestions):
            b = tk.Button(grid, text=text, bg=PANEL, fg=TEXT, activebackground=HOVER,
                          activeforeground=TEXT, relief=tk.FLAT, bd=0, font=FONT,
                          padx=18, pady=14, width=22, cursor="hand2",
                          command=lambda t=text: self.send(t))
            b.grid(row=i // 2, column=i % 2, padx=8, pady=8)
            b.bind("<Enter>", lambda e, b=b: b.config(bg=HOVER))
            b.bind("<Leave>", lambda e, b=b: b.config(bg=PANEL))

    def clear_chat_view(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.bubbles = []
        self.welcome = None
        self.typing_row = None
        self.typing_label = None

    def render_chat(self):
        self.clear_chat_view()
        if not self.current["messages"]:
            self.show_welcome()
        for m in self.current["messages"]:
            att = m.get("attachment")
            self.add_message(m["role"], m["text"], att["name"] if att else None)
        self.scroll_bottom()
        self.refresh_status()

    def add_message(self, role, text, attachment_name=None):
        if self.welcome is not None:
            self.welcome.destroy()
            self.welcome = None

        row = tk.Frame(self.inner, bg=BG)
        row.pack(fill=tk.X, padx=24, pady=10)

        if role == "user":
            content = text
            if attachment_name:
                tag = f"[File: {attachment_name}]"
                content = f"{tag}\n{text}" if text else tag
            bubble = tk.Label(row, text=content, bg=PANEL, fg=TEXT, font=FONT, justify="left",
                              padx=16, pady=10, wraplength=560)
            bubble.pack(side=tk.RIGHT)
            self.bubbles.append((bubble, "user"))
        else:
            self.avatar(row).pack(side=tk.LEFT, anchor="n", padx=(0, 12))
            msg = tk.Label(row, text=text, bg=BG, fg=TEXT, font=FONT, justify="left",
                           anchor="w", wraplength=640)
            msg.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=4)
            self.bubbles.append((msg, "bot"))
        self.scroll_bottom()

    def show_typing(self):
        self.typing_row = tk.Frame(self.inner, bg=BG)
        self.typing_row.pack(fill=tk.X, padx=24, pady=10)
        self.avatar(self.typing_row).pack(side=tk.LEFT, anchor="n", padx=(0, 12))
        self.typing_label = tk.Label(self.typing_row, text="●", bg=BG, fg=MUTED, font=FONT)
        self.typing_label.pack(side=tk.LEFT, pady=6)
        self.animate_typing(0)
        self.scroll_bottom()

    def animate_typing(self, step):
        if self.typing_label is None:
            return
        try:
            self.typing_label.config(text=["●", "● ●", "● ● ●"][step % 3])
        except tk.TclError:
            return
        self.root.after(350, self.animate_typing, step + 1)

    def remove_typing(self):
        if self.typing_row is not None:
            try:
                self.typing_row.destroy()
            except tk.TclError:
                pass
        self.typing_row = None
        self.typing_label = None

    # ---------- files ----------
    def attach_file(self):
        path = filedialog.askopenfilename(
            title="Add a file",
            filetypes=[("Text files", "*.txt *.md *.py *.csv *.json *.log *.html *.xml *.ini *.cfg"),
                       ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                raw = f.read()
        except OSError as e:
            self.add_message("bot", f"I couldn't open that file: {e}")
            return
        if b"\x00" in raw[:4096]:
            self.add_message("bot", "That file looks binary (image, PDF, Word, etc.). I can only "
                                    "read plain text files such as .txt, .md, .py, .csv or .json.")
            return
        text = raw.decode("utf-8", errors="replace")
        if len(text) > MAX_FILE_CHARS:
            text = text[:MAX_FILE_CHARS] + "\n...[file truncated]"
        self.pending = {"name": os.path.basename(path), "content": text}
        self.refresh_chips()
        self.input.focus_set()

    def refresh_chips(self):
        for w in self.chips.winfo_children():
            w.destroy()
        if not self.pending:
            return
        chip = tk.Frame(self.chips, bg=PANEL)
        chip.pack(anchor="w", pady=(0, 8))
        lines = self.pending["content"].count("\n") + 1
        tk.Label(chip, text=f"File: {self.pending['name']}  ·  {lines} lines", bg=PANEL, fg=TEXT,
                 font=FONT_SMALL, padx=10, pady=6).pack(side=tk.LEFT)
        tk.Button(chip, text="×", command=self.remove_pending, bg=PANEL, fg=MUTED,
                  activebackground=DANGER, activeforeground="white", relief=tk.FLAT, bd=0,
                  padx=8, font=FONT, cursor="hand2").pack(side=tk.LEFT)

    def remove_pending(self):
        self.pending = None
        self.refresh_chips()

    # ---------- sending ----------
    def on_enter(self, event):
        if event.state & 0x0001:
            return None
        self.on_send()
        return "break"

    def on_send(self):
        text = self.input.get("1.0", tk.END).strip()
        if (not text and not self.pending) or self.typing_row is not None:
            return
        self.input.delete("1.0", tk.END)
        attachment, self.pending = self.pending, None
        self.refresh_chips()
        self.send(text, attachment)

    def send(self, text, attachment=None):
        if self.welcome is not None:
            self.welcome.destroy()
            self.welcome = None
        if self.typing_row is not None or (not text and not attachment):
            return
        stored = None
        if attachment:
            stored = {"name": attachment["name"],
                      "content": attachment["content"][:STORED_FILE_CHARS]}
        self.current["messages"].append({"role": "user", "text": text, "attachment": stored})
        if self.current["title"] == "New chat":
            self.current["title"] = (text or attachment["name"])[:40]
        self.add_message("user", text, attachment["name"] if attachment else None)
        self.show_typing()
        self.root.after(450, lambda: self.finish_reply(text, attachment))

    def finish_reply(self, text, attachment):
        self.remove_typing()
        reply = self.bot.reply(text, attachment) or "..."
        self.add_message("bot", reply)
        self.current["messages"].append({"role": "bot", "text": reply})
        self.persist()
        self.refresh_status()

    # ---------- learn page ----------
    def build_learn_page(self):
        p = self.pages["learn"]
        wrap = tk.Frame(p, bg=BG, padx=28, pady=20)
        wrap.pack(fill=tk.BOTH, expand=True)

        tk.Label(wrap, text="Learn Python", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Pick a lesson, read it, then open its example in the Code page "
                            "to run and change it.",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", pady=(2, 12))

        body = tk.Frame(wrap, bg=BG)
        body.pack(fill=tk.BOTH, expand=True)

        left = tk.Frame(body, bg=BG, width=240)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)
        self.lesson_list = tk.Listbox(left, bg=PANEL, fg=TEXT, font=FONT_SMALL, relief=tk.FLAT,
                                      highlightthickness=0, selectbackground=ACCENT,
                                      selectforeground="white", bd=0, activestyle="none")
        for i, lesson in enumerate(LESSONS):
            self.lesson_list.insert(tk.END, f"{i + 1:>2}. {lesson['title']}")
        self.lesson_list.pack(fill=tk.BOTH, expand=True)
        self.lesson_list.bind("<<ListboxSelect>>", self.show_lesson)

        right = tk.Frame(body, bg=BG)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(16, 0))
        self.lesson_text = tk.Text(right, wrap=tk.WORD, bg=PANEL, fg=TEXT, font=FONT,
                                   relief=tk.FLAT, bd=0, padx=18, pady=14, state=tk.DISABLED)
        self.lesson_text.pack(fill=tk.BOTH, expand=True)
        self.lesson_text.tag_config("title", font=("Segoe UI", 15, "bold"))
        self.lesson_text.tag_config("code", font=MONO, foreground=CODE_GREEN)
        self.make_button(right, "Open example in Code page",
                         self.open_lesson_example, ACCENT).pack(anchor="w", pady=(10, 0))

        self.lesson_list.selection_set(0)
        self.show_lesson()

    def show_lesson(self, event=None):
        sel = self.lesson_list.curselection()
        if sel:
            self.current_lesson = sel[0]
        lesson = LESSONS[self.current_lesson]
        self.lesson_text.config(state=tk.NORMAL)
        self.lesson_text.delete("1.0", tk.END)
        self.lesson_text.insert(tk.END, lesson["title"] + "\n\n", "title")
        self.lesson_text.insert(tk.END, lesson["text"] + "\n\nExample:\n\n")
        self.lesson_text.insert(tk.END, lesson["code"] + "\n", "code")
        self.lesson_text.config(state=tk.DISABLED)

    def open_lesson_example(self):
        self.set_code(LESSONS[self.current_lesson]["code"])
        self.show_page("code")

    # ---------- code page ----------
    def build_code_page(self):
        p = self.pages["code"]
        wrap = tk.Frame(p, bg=BG, padx=28, pady=20)
        wrap.pack(fill=tk.BOTH, expand=True)

        tk.Label(wrap, text="Code & Build", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Write Python here. Run prints output below. Open as app window "
                            "starts GUI apps and games in their own window.",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", pady=(2, 12))

        tpl = tk.Frame(wrap, bg=BG)
        tpl.pack(fill=tk.X, pady=(0, 10))
        tk.Label(tpl, text="Templates:", bg=BG, fg=MUTED, font=FONT_SMALL).pack(side=tk.LEFT, padx=(0, 8))
        for name in TEMPLATES:
            self.make_button(tpl, name, lambda n=name: self.set_code(TEMPLATES[n])).pack(
                side=tk.LEFT, padx=(0, 6))

        self.editor = tk.Text(wrap, height=14, bg=PANEL, fg=TEXT, font=MONO,
                              insertbackground=TEXT, relief=tk.FLAT, bd=0, padx=12, pady=10,
                              undo=True, wrap=tk.NONE)
        self.editor.pack(fill=tk.BOTH, expand=True)
        self.set_code('print("Hello from ' + APP_NAME + '!")')

        buttons = tk.Frame(wrap, bg=BG)
        buttons.pack(fill=tk.X, pady=10)
        self.make_button(buttons, "Run (console output)", self.run_code, ACCENT).pack(side=tk.LEFT)
        self.make_button(buttons, "Open as app window", self.open_app, BLUE).pack(side=tk.LEFT, padx=(8, 0))
        self.make_button(buttons, "Clear output", lambda: self.write_output("", "info")).pack(
            side=tk.LEFT, padx=(8, 0))

        tk.Label(wrap, text="Output", bg=BG, fg=TEXT, font=FONT_BOLD).pack(anchor="w", pady=(4, 6))
        self.output = tk.Text(wrap, height=9, bg=PANEL, fg=TEXT, font=MONO, relief=tk.FLAT,
                              bd=0, padx=12, pady=10, state=tk.DISABLED, wrap=tk.WORD)
        self.output.pack(fill=tk.BOTH, expand=True)
        self.output.tag_config("ok", foreground=CODE_GREEN)
        self.output.tag_config("fail", foreground="#ff8a80")
        self.output.tag_config("info", foreground=MUTED)

    def set_code(self, code):
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", code)

    def write_output(self, text, tag="info"):
        self.output.config(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text, tag)
        self.output.config(state=tk.DISABLED)

    def write_temp(self, code):
        path = os.path.join(tempfile.gettempdir(), f"superchat_{uuid.uuid4().hex}.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        return path

    def run_code(self):
        code = self.editor.get("1.0", tk.END)
        self.write_output("Running...", "info")
        results = queue.Queue()
        threading.Thread(target=self._run_worker, args=(code, results), daemon=True).start()
        self.root.after(100, self._poll_results, results)

    def _run_worker(self, code, results):
        path = self.write_temp(code)
        try:
            proc = subprocess.run([sys.executable, path], capture_output=True, text=True,
                                  timeout=10)
            out = (proc.stdout + proc.stderr).strip() or "(no output)"
            tag = "ok" if proc.returncode == 0 else "fail"
        except subprocess.TimeoutExpired:
            out = ("Stopped: the program ran longer than 10 seconds. For windows and games, "
                   "use Open as app window.")
            tag = "fail"
        except OSError as e:
            out, tag = f"Could not run the code: {e}", "fail"
        results.put((out, tag))

    def _poll_results(self, results):
        try:
            out, tag = results.get_nowait()
        except queue.Empty:
            self.root.after(100, self._poll_results, results)
            return
        self.write_output(out, tag)

    def open_app(self):
        code = self.editor.get("1.0", tk.END)
        try:
            path = self.write_temp(code)
            subprocess.Popen([sys.executable, path])
            self.write_output("Launched in a new window. Close that window when you are done.", "ok")
        except OSError as e:
            self.write_output(f"Could not launch the app: {e}", "fail")

    # ---------- train page ----------
    def build_train_page(self):
        p = self.pages["train"]
        wrap = tk.Frame(p, bg=BG, padx=36, pady=24)
        wrap.pack(fill=tk.BOTH, expand=True)

        tk.Label(wrap, text="Train your model", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Add question and answer examples, click Train, then use Test "
                            "to check them or Use to chat with the model.",
                 bg=BG, fg=MUTED, font=FONT_SMALL).pack(anchor="w", pady=(2, 16))

        card = tk.Frame(wrap, bg=PANEL, padx=18, pady=16)
        card.pack(fill=tk.X)
        card.columnconfigure(1, weight=1)
        tk.Label(card, text="Question", bg=PANEL, fg=TEXT, font=FONT_BOLD).grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=4)
        self.q_entry = self.make_entry(card)
        self.q_entry.grid(row=0, column=1, sticky="ew", ipady=6, pady=4)
        tk.Label(card, text="Answer", bg=PANEL, fg=TEXT, font=FONT_BOLD).grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=4)
        self.a_entry = self.make_entry(card)
        self.a_entry.grid(row=1, column=1, sticky="ew", ipady=6, pady=4)
        self.a_entry.bind("<Return>", lambda e: self.add_example())
        self.make_button(card, "Add example", self.add_example, ACCENT).grid(
            row=2, column=1, sticky="w", pady=(10, 0))

        tk.Label(wrap, text="Your examples", bg=BG, fg=TEXT, font=FONT_BOLD).pack(anchor="w", pady=(18, 6))
        list_frame = tk.Frame(wrap, bg=BG)
        list_frame.pack(fill=tk.X)
        lscroll = ttk.Scrollbar(list_frame, orient="vertical")
        lscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = tk.Listbox(list_frame, bg=PANEL, fg=TEXT, font=MONO, height=6,
                                  relief=tk.FLAT, highlightthickness=0, selectbackground=ACCENT,
                                  selectforeground="white", yscrollcommand=lscroll.set, bd=0)
        self.listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        lscroll.config(command=self.listbox.yview)

        buttons = tk.Frame(wrap, bg=BG)
        buttons.pack(fill=tk.X, pady=12)
        self.make_button(buttons, "Delete selected", self.delete_selected, DANGER).pack(side=tk.LEFT)
        self.make_button(buttons, "Train", self.train_clicked, ACCENT).pack(side=tk.LEFT, padx=(8, 0))
        self.make_button(buttons, "Test", self.test_clicked, BLUE).pack(side=tk.LEFT, padx=(8, 0))
        self.make_button(buttons, "Use", self.use_clicked, MUSTARD).pack(side=tk.LEFT, padx=(8, 0))

        tk.Label(wrap, text="Results", bg=BG, fg=TEXT, font=FONT_BOLD).pack(anchor="w", pady=(6, 6))
        self.log = tk.Text(wrap, height=10, bg=PANEL, fg=TEXT, font=MONO, relief=tk.FLAT,
                           bd=0, padx=12, pady=10, state=tk.DISABLED, wrap=tk.WORD)
        self.log.pack(fill=tk.BOTH, expand=True)
        self.log.tag_config("ok", foreground=CODE_GREEN)
        self.log.tag_config("fail", foreground="#ff8a80")
        self.log.tag_config("info", foreground=MUTED)

    def log_write(self, text, tag=None):
        self.write_text(self.log, text + "\n", tag)

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for ex in self.bot.learned:
            self.listbox.insert(tk.END, f"{ex['question']}  =>  {ex['answer']}")

    def refresh_status(self):
        n = len(self.bot.model.examples) if self.bot.model else 0
        if self.bot.model is None:
            text = "Not trained yet"
        elif self.bot.needs_training:
            text = "Unsaved changes. Click Train."
        else:
            text = f"Trained · {n} examples"
        self.model_label.config(text=text)
        self.sidebar_status.config(text=f"Model: {text}")

    def add_example(self):
        q, a = self.q_entry.get().strip(), self.a_entry.get().strip()
        if not q or not a:
            self.log_write("Fill in both the question and the answer.", "info")
            return
        self.bot.add_example(q, a)
        self.q_entry.delete(0, tk.END)
        self.a_entry.delete(0, tk.END)
        self.q_entry.focus_set()
        self.refresh_list()
        self.refresh_status()
        self.log_write(f"Added: '{q}' => '{a}'. Click Train to include it.", "info")

    def delete_selected(self):
        selected = self.listbox.curselection()
        if not selected:
            self.log_write("Select an example in the list first.", "info")
            return
        for index in sorted(selected, reverse=True):
            self.bot.delete_example(index)
        self.refresh_list()
        self.refresh_status()
        self.log_write("Deleted. Click Train to update the model.", "info")

    def train_clicked(self):
        self.log_write("Training...", "info")
        total = self.bot.train()
        own = len(self.bot.learned)
        self.log_write(f"Training done: {total} examples ({total - own} built-in + {own} yours).", "ok")
        self.log_write("Saved to " + MODEL_FILE, "info")
        self.refresh_status()

    def test_clicked(self):
        if self.bot.needs_training:
            self.log_write("You have unsaved changes. Click Train first, then Test.", "fail")
            return
        correct, total, failures = self.bot.evaluate()
        pct = 100 * correct / total if total else 0
        self.log_write(f"Test result: {correct}/{total} correct ({pct:.1f}%)",
                       "ok" if not failures else "info")
        if failures:
            for question, got, expected in failures[:20]:
                self.log_write(f"  FAIL  '{question}' -> got '{got}', expected '{expected}'", "fail")
        else:
            self.log_write("  Perfect: every training example gets the right answer.", "ok")
        self.log_write("Note: this checks the exact training questions. Use the chat with "
                       "different wording to test real understanding.", "info")

    def use_clicked(self):
        if self.bot.needs_training:
            self.log_write("You have unsaved changes. Click Train first, then Use.", "fail")
            return
        self.show_page("chat")
        self.add_message("bot", f"Using the trained model ({len(self.bot.model.examples)} examples). "
                                "Ask me something to test it.")


# =========================================================
# 10. MAIN
# =========================================================
if __name__ == "__main__":
    root = tk.Tk()
    App(root, Bot())
    root.mainloop()
