"""All-in-one calculator. Needs only Python 3.8+ with Tkinter.
Run: python all_calculator.py
"""
import ast
import math
import operator
import re
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk

BG, PANEL, KEY, OP = "#14213d", "#1d2d50", "#2b3f6b", "#3d5a98"
TEXT, MUTED, ACCENT, DANGER = "#f4f7ff", "#9fb0d0", "#ffb703", "#ff6b6b"
FONT = "Segoe UI"


# ---------- safe expression evaluator (no eval) ----------
def evaluate(expression, degrees=True, x=None):
    s = expression.replace("×", "*").replace("÷", "/").replace("−", "-")
    s = s.replace("^", "**").replace("√", "sqrt")
    s = re.sub(r"(\d+(?:\.\d*)?)%", r"(\1/100)", s)           # 50% -> 0.5
    s = re.sub(r"(?<=[\d)π])(?=[a-df-zπ(]|e(?![+-]?\d))", "*", s)  # 2π -> 2*π
    s = re.sub(r"(?<=[π)])(?=\d)", "*", s)

    to_rad = math.radians if degrees else (lambda v: v)
    from_rad = math.degrees if degrees else (lambda v: v)

    def fact(n):
        if n != int(n) or not 0 <= n <= 170:
            raise ValueError("Factorial needs a whole number, 0 to 170")
        return math.factorial(int(n))

    functions = {
        "sin": lambda v: math.sin(to_rad(v)),
        "cos": lambda v: math.cos(to_rad(v)),
        "tan": lambda v: math.tan(to_rad(v)),
        "asin": lambda v: from_rad(math.asin(v)),
        "acos": lambda v: from_rad(math.acos(v)),
        "atan": lambda v: from_rad(math.atan(v)),
        "log": math.log10, "ln": math.log, "sqrt": math.sqrt,
        "abs": abs, "fact": fact,
    }
    names = {"pi": math.pi, "π": math.pi, "e": math.e}
    if x is not None:
        names["x"] = x
    operators = {
        ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: math.pow,
    }

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name) and node.id in names:
            return names[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in operators:
            return operators[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = walk(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in functions and len(node.args) == 1):
            return functions[node.func.id](walk(node.args[0]))
        raise ValueError("Check the expression")

    return walk(ast.parse(s, mode="eval").body)


def pretty(value):
    return f"{value:.12G}"


# ---------- widgets ----------
def button(parent, text, command, color=KEY, fg=TEXT, size=14):
    # A Label styled as a button, so colours also work on macOS
    b = tk.Label(parent, text=text, bg=color, fg=fg, font=(FONT, size),
                 cursor="hand2", padx=8, pady=8)
    b.bind("<Button-1>", lambda e: command())
    b.bind("<Enter>", lambda e: b.config(bg=ACCENT, fg=BG))
    b.bind("<Leave>", lambda e: b.config(bg=color, fg=fg))
    return b


def label(parent, text="", size=11, fg=MUTED, **kw):
    return tk.Label(parent, text=text, bg=BG, fg=fg, font=(FONT, size), **kw)


def entry(parent, size=13, **kw):
    return tk.Entry(parent, bg=PANEL, fg=TEXT, insertbackground=ACCENT,
                    relief="flat", font=(FONT, size), highlightthickness=2,
                    highlightbackground=PANEL, highlightcolor=ACCENT, **kw)


# ---------- pages ----------
class Scientific(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.degrees = True
        self.answer = "0"

        self.display = entry(self, size=28, justify="right")
        self.display.pack(fill="x", ipady=14)
        self.result = label(self, "", 16, ACCENT, anchor="e")
        self.result.pack(fill="x", pady=6)
        self.display.bind("<Return>", lambda e: self.equals())
        self.display.bind("<Escape>", lambda e: self.clear())
        self.display.bind("<KeyRelease>", lambda e: self.preview())

        grid = tk.Frame(self, bg=BG)
        grid.pack(fill="both", expand=True)
        rows = [
            ["DEG", "sin", "cos", "tan", "(", ")"],
            ["x!", "asin", "acos", "atan", "C", "⌫"],
            ["x²", "ln", "7", "8", "9", "÷"],
            ["^", "log", "4", "5", "6", "×"],
            ["√", "π", "1", "2", "3", "−"],
            ["Ans", "e", "0", ".", "%", "+"],
        ]
        for r, row in enumerate(rows):
            grid.rowconfigure(r, weight=1)
            for c, key in enumerate(row):
                grid.columnconfigure(c, weight=1, uniform="key")
                color = OP if key in "÷×−+" else KEY if key.isdigit() or key == "." else PANEL
                b = button(grid, key, lambda k=key: self.press(k), color,
                           DANGER if key == "C" else TEXT)
                b.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
                if key == "DEG":
                    self.mode_button = b
        button(self, "=", self.equals, ACCENT, BG, 18).pack(fill="x", padx=2, pady=(4, 0))
        self.display.focus_set()

    def press(self, key):
        if key == "C":
            self.clear()
        elif key == "⌫":
            position = self.display.index("insert")
            if position:
                self.display.delete(position - 1)
        elif key == "DEG":
            self.degrees = not self.degrees
            self.mode_button.config(text="DEG" if self.degrees else "RAD")
        else:
            functions = ("sin", "cos", "tan", "asin", "acos", "atan", "ln", "log", "√")
            text = {"x!": "fact(", "x²": "^2", "Ans": f"({self.answer})"}.get(key, key)
            if key in functions:
                text = key + "("
            self.display.insert("insert", text)
        self.preview()

    def clear(self):
        self.display.delete(0, "end")
        self.result.config(text="")

    def preview(self):
        try:
            value = pretty(evaluate(self.display.get(), self.degrees))
            self.result.config(text=value, fg=ACCENT)
        except Exception:
            self.result.config(text="")

    def equals(self):
        try:
            self.answer = pretty(evaluate(self.display.get(), self.degrees))
        except ZeroDivisionError:
            self.result.config(text="Can't divide by zero", fg=DANGER)
        except Exception:
            self.result.config(text="Check the expression", fg=DANGER)
        else:
            self.display.delete(0, "end")
            self.display.insert(0, self.answer)
            self.result.config(text="")


class Graph(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x")
        label(bar, "y =").pack(side="left")
        self.function = entry(bar)
        self.function.insert(0, "sin(x)")
        self.function.pack(side="left", fill="x", expand=True, padx=6, ipady=4)
        label(bar, "x from −/+").pack(side="left")
        self.span = entry(bar, width=6)
        self.span.insert(0, "10")
        self.span.pack(side="left", padx=6, ipady=4)
        button(bar, "Plot", self.plot, ACCENT, BG, 11).pack(side="left")
        self.note = label(self, "Angles are in radians here.")
        self.note.pack(anchor="w", pady=4)
        self.canvas = tk.Canvas(self, bg=PANEL, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.function.bind("<Return>", lambda e: self.plot())
        self.canvas.bind("<Configure>", lambda e: self.plot())

    def plot(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        try:
            span = abs(float(self.span.get()))
            if not 0 < span < 1e9:
                raise ValueError
        except ValueError:
            self.note.config(text="Enter a positive number for the range.", fg=DANGER)
            return
        points = []
        for px in range(w):
            x = -span + 2 * span * px / max(w - 1, 1)
            try:
                y = evaluate(self.function.get(), False, x)
                points.append((px, y if math.isfinite(y) else None))
            except Exception:
                points.append((px, None))
        values = sorted(abs(y) for _, y in points if y is not None)
        if not values:
            self.note.config(text="Nothing to plot. Check the function.", fg=DANGER)
            return
        # ignore the most extreme 5% so curves like tan(x) stay readable
        top = values[int(len(values) * 0.95) - 1] * 1.1 or 1
        c.create_line(0, h / 2, w, h / 2, fill=MUTED)
        c.create_line(w / 2, 0, w / 2, h, fill=MUTED)
        c.create_text(w - 4, h / 2 + 12, text=pretty(span), fill=MUTED, anchor="e")
        c.create_text(w / 2 + 6, 10, text=f"{top:.3g}", fill=MUTED, anchor="w")
        previous = None
        for px, y in points:
            current = None if y is None else (px, h / 2 - y / top * h / 2)
            if previous and current and abs(current[1] - previous[1]) < h:
                c.create_line(*previous, *current, fill=ACCENT, width=2)
            previous = current
        self.note.config(text="Angles are in radians here.", fg=MUTED)


class Programmer(tk.Frame):
    BASES = {"DEC": 10, "HEX": 16, "OCT": 8, "BIN": 2}

    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.base = tk.StringVar(value="DEC")
        choices = tk.Frame(self, bg=BG)
        choices.pack(anchor="w")
        for name in self.BASES:
            tk.Radiobutton(choices, text=name, value=name, variable=self.base,
                           command=self.update_result, bg=BG, fg=TEXT,
                           selectcolor=PANEL, activebackground=BG,
                           activeforeground=ACCENT, font=(FONT, 11)).pack(side="left")
        label(self, "First number").pack(anchor="w", pady=(12, 2))
        self.a = entry(self)
        self.a.pack(fill="x", ipady=6)
        label(self, "Operation").pack(anchor="w", pady=(12, 2))
        self.operation = ttk.Combobox(self, state="readonly", values=[
            "None", "+", "-", "×", "÷ (whole)", "AND", "OR", "XOR", "<<", ">>"])
        self.operation.set("None")
        self.operation.pack(fill="x", ipady=4)
        label(self, "Second number").pack(anchor="w", pady=(12, 2))
        self.b = entry(self)
        self.b.pack(fill="x", ipady=6)
        self.output = label(self, "", 15, ACCENT, justify="left", anchor="w",
                            wraplength=480)
        self.output.pack(fill="x", pady=20)
        for widget in (self.a, self.b):
            widget.bind("<KeyRelease>", lambda e: self.update_result())
        self.operation.bind("<<ComboboxSelected>>", lambda e: self.update_result())

    def update_result(self):
        try:
            base = self.BASES[self.base.get()]
            a = int(self.a.get(), base)
            name = self.operation.get()
            if name != "None":
                b = int(self.b.get(), base)
                if name in ("<<", ">>") and not 0 <= b <= 256:
                    raise ValueError
                a = {"+": operator.add, "-": operator.sub, "×": operator.mul,
                     "÷ (whole)": operator.floordiv, "AND": operator.and_,
                     "OR": operator.or_, "XOR": operator.xor,
                     "<<": operator.lshift, ">>": operator.rshift}[name](a, b)
            self.output.config(fg=ACCENT, text=(
                f"DEC   {a}\nHEX   {a:X}\nOCT   {a:o}\nBIN   {a:b}"))
        except ZeroDivisionError:
            self.output.config(text="Can't divide by zero", fg=DANGER)
        except ValueError:
            self.output.config(text="Enter valid numbers for this base", fg=DANGER)


class Converter(tk.Frame):
    # each value = size in the category's base unit
    UNITS = {
        "Length": {"metre": 1, "kilometre": 1000, "centimetre": .01, "millimetre": .001,
                   "mile": 1609.344, "foot": .3048, "inch": .0254},
        "Weight": {"kilogram": 1, "gram": .001, "tonne": 1000,
                   "pound": .45359237, "ounce": .028349523125},
        "Area": {"sq metre": 1, "sq foot": .09290304, "acre": 4046.8564224,
                 "hectare": 10000},
        "Volume": {"litre": 1, "millilitre": .001, "cubic metre": 1000,
                   "US gallon": 3.785411784},
        "Speed": {"m/s": 1, "km/h": 1 / 3.6, "mph": .44704, "knot": 1852 / 3600},
        "Time": {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800},
        "Data": {"byte": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4},
        "Temperature": {"Celsius": None, "Fahrenheit": None, "Kelvin": None},
    }

    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        boxes = []
        for title in ("Category", "From", "To"):
            label(self, title).pack(anchor="w", pady=(8, 2))
            box = ttk.Combobox(self, state="readonly")
            box.pack(fill="x", ipady=4)
            boxes.append(box)
        self.category, self.source, self.target = boxes
        self.category.config(values=list(self.UNITS))
        self.category.set("Length")
        label(self, "Value").pack(anchor="w", pady=(8, 2))
        self.value = entry(self)
        self.value.insert(0, "1")
        self.value.pack(fill="x", ipady=6)
        self.output = label(self, "", 22, ACCENT, wraplength=480)
        self.output.pack(pady=24)
        self.category.bind("<<ComboboxSelected>>", lambda e: self.load_units())
        self.source.bind("<<ComboboxSelected>>", lambda e: self.convert())
        self.target.bind("<<ComboboxSelected>>", lambda e: self.convert())
        self.value.bind("<KeyRelease>", lambda e: self.convert())
        self.load_units()

    def load_units(self):
        units = list(self.UNITS[self.category.get()])
        for box, unit in ((self.source, units[0]), (self.target, units[1])):
            box.config(values=units)
            box.set(unit)
        self.convert()

    def convert(self):
        try:
            v = float(self.value.get())
        except ValueError:
            self.output.config(text="Enter a number", fg=DANGER)
            return
        a, b = self.source.get(), self.target.get()
        if self.category.get() == "Temperature":
            c = {"Celsius": v, "Fahrenheit": (v - 32) * 5 / 9, "Kelvin": v - 273.15}[a]
            result = {"Celsius": c, "Fahrenheit": c * 9 / 5 + 32, "Kelvin": c + 273.15}[b]
        else:
            units = self.UNITS[self.category.get()]
            result = v * units[a] / units[b]
        self.output.config(text=f"{pretty(result)} {b}", fg=ACCENT)


# ---------- form calculators ----------
def emi(amount, rate, months):
    p, r, n = float(amount), float(rate) / 1200, int(months)
    if p <= 0 or r < 0 or n <= 0:
        raise ValueError
    payment = p / n if r == 0 else p * r * (1 + r)**n / ((1 + r)**n - 1)
    return (f"Monthly EMI: {payment:,.2f}\nTotal interest: {payment * n - p:,.2f}\n"
            f"Total payment: {payment * n:,.2f}")


def gst(amount, rate):
    a, r = float(amount), float(rate) / 100
    return (f"Add GST: {a * (1 + r):,.2f}  (tax {a * r:,.2f})\n"
            f"Remove GST: {a / (1 + r):,.2f}  (tax {a - a / (1 + r):,.2f})")


def percentage(part, whole):
    a, b = float(part), float(whole)
    return (f"{pretty(a)}% of {pretty(b)} = {pretty(a * b / 100)}\n"
            f"{pretty(a)} is {pretty(a / b * 100)}% of {pretty(b)}\n"
            f"Change from {pretty(a)} to {pretty(b)}: {pretty((b - a) / abs(a) * 100)}%")


def bmi(weight, height):
    w, h = float(weight), float(height) / 100
    if w <= 0 or h <= 0:
        raise ValueError
    value = w / h**2
    group = ("Underweight" if value < 18.5 else "Healthy" if value < 25
             else "Overweight" if value < 30 else "Obese")
    return f"BMI: {value:.1f}\n{group} (WHO adult ranges)"


def parse_date(text):
    return datetime.strptime(text.strip(), "%d-%m-%Y").date()


def dates(start, end):
    a, b = sorted((parse_date(start), parse_date(end)))
    years = b.year - a.year - ((b.month, b.day) < (a.month, a.day))
    days = (b - a).days
    return f"{days:,} days\n{days // 7:,} weeks and {days % 7} days\n{years} full years"


class Form(tk.Frame):
    def __init__(self, parent, fields, function):
        super().__init__(parent, bg=BG)
        self.function = function
        self.entries = []
        for title, default in fields:
            label(self, title).pack(anchor="w", pady=(8, 2))
            box = entry(self)
            box.insert(0, default)
            box.pack(fill="x", ipady=6)
            box.bind("<Return>", lambda e: self.calculate())
            self.entries.append(box)
        button(self, "Calculate", self.calculate, ACCENT, BG, 13).pack(fill="x", pady=16)
        self.output = label(self, "", 15, ACCENT, justify="left", wraplength=480)
        self.output.pack(anchor="w")

    def calculate(self):
        try:
            text = self.function(*(box.get() for box in self.entries))
            self.output.config(text=text, fg=ACCENT)
        except (ValueError, ZeroDivisionError, OverflowError):
            self.output.config(text="Check the values you entered.", fg=DANGER)


# ---------- main window ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("All Calculator")
        self.geometry("720x620")
        self.minsize(660, 580)
        self.configure(bg=BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=PANEL, background=KEY,
                        foreground=TEXT, arrowcolor=ACCENT, bordercolor=PANEL)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL)],
                  foreground=[("readonly", TEXT)])

        sidebar = tk.Frame(self, bg=PANEL, width=150)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        body = tk.Frame(self, bg=BG, padx=18, pady=18)
        body.pack(side="right", fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)

        today = date.today().strftime("%d-%m-%Y")
        pages = {
            "Scientific": Scientific(body),
            "Graph": Graph(body),
            "Programmer": Programmer(body),
            "Converter": Converter(body),
            "Loan EMI": Form(body, [("Loan amount", "500000"), ("Yearly interest %", "9"),
                                    ("Months", "60")], emi),
            "GST": Form(body, [("Amount", "1000"), ("GST %", "18")], gst),
            "Percentage": Form(body, [("First number", "20"), ("Second number", "150")],
                               percentage),
            "BMI": Form(body, [("Weight (kg)", "65"), ("Height (cm)", "170")], bmi),
            "Date / Age": Form(body, [("Start date or birthday (DD-MM-YYYY)", "01-01-2000"),
                                      ("End date (DD-MM-YYYY)", today)], dates),
        }
        self.tabs = {}
        for name, page in pages.items():
            page.grid(row=0, column=0, sticky="nsew")
            tab = tk.Label(sidebar, text=name, bg=PANEL, fg=MUTED, font=(FONT, 12),
                           anchor="w", padx=18, pady=10, cursor="hand2")
            tab.pack(fill="x")
            tab.bind("<Button-1>", lambda e, n=name: self.show(n))
            self.tabs[name] = (tab, page)
        self.show("Scientific")

    def show(self, name):
        for key, (tab, page) in self.tabs.items():
            active = key == name
            tab.config(bg=BG if active else PANEL, fg=ACCENT if active else MUTED)
            if active:
                page.tkraise()


if __name__ == "__main__":
    App().mainloop()
