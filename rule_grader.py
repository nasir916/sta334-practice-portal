"""Rule-based grader for Practice Sets 6 onwards.

The marking rules live in grading_rules.json. Each part has a list of criteria
that follow the answer scheme. Code is compared by meaning (spacing, quotes,
argument order, |> or %>%, T or TRUE do not matter). Written answers are
marked by key points, so their marks are an estimate.
"""
import ast
import json
import os
import random
import re

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grading_rules.json")
with open(_PATH, encoding="utf-8") as _f:
    RULES = json.load(_f)

POS = {  # positional argument names
    "read.csv": ["file", "header", "sep"], "read.table": ["file", "header", "sep"],
    "read.delim": ["file", "header", "sep"], "read.csv2": ["file", "header", "sep"],
    "read_csv": ["file"], "read_excel": ["path", "sheet"], "read_xlsx": ["path", "sheet"],
    "read_sav": ["file"], "read_spss": ["file"], "read_dta": ["file"], "read_stata": ["file"],
    "write.csv": ["x", "file"], "aes": ["x", "y"], "ggplot": ["data", "mapping"],
    "ggtitle": ["label"], "xlab": ["label"], "ylab": ["label"], "labs": [],
}


def _quotes(t):
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("–", "-"), ("—", "-"), ("−", "-")):
        t = t.replace(a, b)
    return t


def norm(code):
    """Remove comments and spaces outside quotes and unify equivalent syntax."""
    out, q = [], None
    for ch in _quotes(code)[:6000]:
        if q == "#":
            if ch == "\n":
                q = None
                out.append(";")
        elif q:
            out.append("'" if ch == q else ch)
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            out.append("'")
        elif ch == "#":
            q = "#"
        elif ch == "\n":
            out.append("\n")
        elif not ch.isspace():
            out.append(ch)
    c = "".join(out)
    c = re.sub(r"\n+", ";", c)
    c = re.sub(r"([-+,(=|&]|%>%|\|>|<-);+", r"\1", c)          # statement continues on the next line
    c = re.sub(r";+(?=[),+]|%>%|\|>)", "", c)
    c = c.replace("|>", "%>%").replace("<-", "=")
    c = re.sub(r"\b(dplyr|ggplot2|readr|readxl|haven|utils|base|stats)::", "", c)
    c = c.replace("colour=", "color=").replace("summarize(", "summarise(")
    c = re.sub(r"=T(?=[,)])", "=TRUE", c)
    return re.sub(r"=F(?=[,)])", "=FALSE", c)


def split_args(s):
    parts, depth, q, cur = [], 0, False, ""
    for ch in s:
        if ch == "'":
            q = not q
        if not q:
            depth += ch in "([{"
            depth -= ch in ")]}"
            if ch == "," and depth == 0:
                parts.append(cur)
                cur = ""
                continue
        cur += ch
    return [p for p in parts + [cur] if p]


def calls(c, fn):
    """All calls of fn as (position, positional arguments, named arguments)."""
    res = []
    for m in re.finditer(r"(?<![\w.])" + re.escape(fn) + r"\(", c):
        depth, q, i = 1, False, m.end()
        while i < len(c) and depth:
            if c[i] == "'":
                q = not q
            elif not q:
                depth += c[i] == "("
                depth -= c[i] == ")"
            i += 1
        if depth:
            continue
        pos, named = [], {}
        for a in split_args(c[m.end():i - 1]):
            k = re.match(r"([A-Za-z_.][\w.]*)=(?!=)(.*)$", a, re.S)
            if k:
                named[k.group(1)] = k.group(2)
            else:
                pos.append(a)
        names = POS.get(fn)
        if names:
            free = [n for n in names if n not in named]
            rest = []
            for a in pos:
                if free:
                    named[free.pop(0)] = a
                else:
                    rest.append(a)
            pos = rest
        res.append((m.start(), pos, named))
    return res


def has_lib(c, p):
    names = [p] + (["tidyverse"] if p in ("dplyr", "ggplot2", "readr") else [])
    return any(re.search(r"(library|require)\('?" + n + r"'?\)", c) for n in names)


def assigned(c, v):
    return bool(re.search(r"(?:^|;)" + re.escape(v) + r"=(?!=)", c) or re.search(r"->" + re.escape(v) + r"(?![\w.])", c))


def uses(c, d):
    return bool(re.search(r"(?<![\w.'])" + re.escape(d) + r"(?=%>%|,|\))", c))


def _value(expr, env):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name):
            return env[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b}[type(n.op)]()
        raise ValueError
    return ev(ast.parse(expr[:200], mode="eval"))


def same_expr(a, b):
    """True when two arithmetic expressions give the same values."""
    rnd = random.Random(7)
    env = {n: rnd.uniform(2, 50) for n in set(re.findall(r"[A-Za-z_]\w*", b))}
    try:
        return abs(_value(a, env) - _value(b, env)) < 1e-6
    except Exception:
        return False


def _flip(cond):
    m = re.match(r"([\w.]+)(>=|<=|>|<)([\w.]+)$", cond)
    return cond if not m else m.group(3) + {">": "<", "<": ">", ">=": "<=", "<=": ">="}[m.group(2)] + m.group(1)


def _title(c):
    return any("title" in n for _, _, n in calls(c, "labs")) or bool(calls(c, "ggtitle"))


def _lab(c, a):
    return any(a in n for _, _, n in calls(c, "labs")) or bool(calls(c, a + "lab"))


def _aes(c):
    m = {}
    for _, _, n in calls(c, "aes"):
        m.update(n)
    return m


def text_match(rule, t):
    """rule: groups joined with ' & '; every group is a regular expression."""
    groups = rule.split(" & ")
    return sum(bool(re.search(g, t)) for g in groups) / len(groups)


def check(cr, c, t):
    """Fraction (0 to 1) of a criterion that is achieved."""
    k = cr["k"]
    if k == "text":
        f = text_match(cr["re"], t)
        return f if cr.get("part") else float(f == 1)
    if k == "anyof":
        return sum(sorted((text_match(r, t) for r in cr["opts"]), reverse=True)[:cr["n"]]) / cr["n"]
    if k == "median":
        ok = 0
        for lab, lo, hi in cr["items"]:
            nums = re.findall(r"(?:" + lab + r")[^0-9]{0,40}(\d+(?:\.\d+)?)", t) + re.findall(r"(\d+(?:\.\d+)?)(?:(?!\band\b)[^0-9,;.\n]){0,25}(?:" + lab + r")", t)
            ok += any(lo <= float(n) <= hi for n in nums)
        return ok / len(cr["items"])
    if k == "lib":
        return float(has_lib(c, cr["p"]))
    if k == "call":
        best = 0
        for alt in cr["alts"]:
            for _, _, n in calls(c, alt["fn"]):
                hit = [n.get(a) == v or (n.get(a) is None and a in alt.get("opt", [])) for a, v in alt["args"].items()]
                best = max(best, float(all(hit)))
        return best
    if k == "assign":
        return float(assigned(c, cr["v"]) and any(calls(c, f) for f in cr["fn"]))
    if k == "plotdata":
        d = cr["d"]
        return float(any(n.get("data") == d for _, _, n in calls(c, "ggplot")) or (d + "%>%ggplot(") in c)
    if k == "aes":
        m = _aes(c)
        good = [m.get(a) == v for a, v in cr["args"].items()]
        if not calls(c, "ggplot"):
            return 0
        return 1 if all(good) else (0.5 if any(good) else 0)
    if k == "base":  # data and aes together
        return (check({"k": "plotdata", "d": cr["d"]}, c, t) + check({"k": "aes", "args": cr["args"]}, c, t)) / 2
    if k == "geom":
        best = 0
        for g in [cr["fn"]] + cr.get("also", []):
            for _, _, n in calls(c, g):
                miss = [a for a, v in cr.get("args", {}).items()
                        if not (n.get(a) == v or (a == "position" and n.get(a) == "position_" + v.strip("'") + "()") or (n.get(a) is None and a in cr.get("opt", [])))]
                best = max(best, 1 if not miss else (0 if cr.get("strict") else 0.5))
        if cr.get("plus") and re.search(r"%>%geom_", c):
            best = 0
        return best
    if k == "fillmap":
        m = _aes(c)
        return float(cr["v"] in (m.get("fill"), m.get("color")))
    if k == "aescolor":
        return float(_aes(c).get("color") == cr["v"] or bool(re.search(r"color='?" + cr["v"], c)) and bool(calls(c, "aes") or "aes" in t))
    if k == "title":
        return float(_title(c))
    if k == "xlab":
        return float(_lab(c, "x"))
    if k == "ylab":
        return float(_lab(c, "y"))
    if k == "xylab":
        return (_lab(c, "x") + _lab(c, "y")) / 2
    if k == "narm":
        full = cr["d"] + "$" + cr["c"]
        for _, pos, n in calls(c, cr["fn"]):
            args = pos + [n[a] for a in ("x",) if a in n]
            col = full in args or cr["d"] + "[['" + cr["c"] + "']]" in args or (cr["c"] in args and uses(c, cr["d"]))
            return (1 + col + (n.get("na.rm") == "TRUE")) / 3
        return 0
    if k == "from":  # out <- data %>%
        return (assigned(c, cr["out"]) + uses(c, cr["d"])) / 2
    if k == "uses":
        return float(uses(c, cr["d"]) and bool(calls(c, cr["fn"])))
    if k == "verb":  # dplyr verb with unnamed arguments
        for at, pos, n in calls(c, cr["fn"]):
            args = [a for a in pos if a != cr["d"]]
            if cr["fn"] == "filter":
                args = [y for a in args for y in a.split("&") if y]
                want = [set([w, _flip(w)] + cr.get("same", [])) for w in cr["args"]]
                ok = len(args) == len(want) and all(any(a.strip("()") in w or a in w for a in args) for w in want)
            else:
                ok = sorted(args) in [sorted(x) for x in [cr["args"]] + cr.get("alts", [])]
            if ok and cr.get("after"):
                ok = any(p < at for p, _, _ in calls(c, cr["after"]))
            if ok:
                return 1.0
        return 0.0
    if k == "rename":
        return float(any(n.get(cr["new"]) == cr["old"] for _, _, n in calls(c, "rename")))
    if k == "mutate":
        return float(any(cr["new"] in n and same_expr(n[cr["new"]], cr["ex"]) for _, _, n in calls(c, "mutate")))
    if k == "summ":
        for _, _, n in calls(c, "summarise"):
            for _, pos, nn in calls(n.get(cr["new"], ""), cr["fn"]):
                if pos == [cr["c"]] or nn.get("x") == cr["c"]:
                    return 1.0
            if any(p == [cr["c"]] for v in n.values() for _, p, _ in calls(v, cr["fn"])):
                return 0.5
        return 0.0
    if k == "sumisna":
        return float(re.search(r"sum\(is\.na\(" + re.escape(cr["d"] + "$" + cr["c"]) + r"\)\)", c) is not None)
    raise ValueError(k)


def grade(set_idx, q_no, sub_no, answer):
    part = RULES[f"{set_idx}|{q_no}|{sub_no}"]
    total = part["marks"]
    answer = (answer or "").strip()
    if not answer:
        return 0.0, total, "No answer provided."
    c = norm(answer)
    t = re.sub(r"\s+", " ", _quotes(answer).lower().replace("`", ""))
    score, good, miss = 0.0, [], []
    for cr in part["criteria"]:
        f = check(cr, c, t)
        score += f * cr["m"]
        (good if f == 1 else miss).append(cr["say"] + (" (partly)" if 0 < f < 1 else ""))
    if part.get("full_if") and check(part["full_if"], c, t) == 1:
        return float(total), total, "Correct."
    score = min(float(total), round(score * 4) / 4)
    if not miss:
        return float(total), total, "Correct."
    msg = ("Correct: " + "; ".join(good) + ". " if good else "") + "Check: " + "; ".join(miss) + "."
    if part.get("written"):
        msg += " Written answers are marked by key points, so compare yours with the answer scheme."
    return score, total, msg


def max_marks(set_idx, q_no, sub_no):
    return RULES[f"{set_idx}|{q_no}|{sub_no}"]["marks"]


def handles(set_idx, q_no, sub_no):
    return f"{set_idx}|{q_no}|{sub_no}" in RULES
