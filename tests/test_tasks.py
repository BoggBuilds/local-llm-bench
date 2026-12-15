"""Checks the graders: reference answers must pass and wrong ones must fail."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench import tasks as T

REF = {
"parse_duration": r'''
import re
def parse_duration(s):
    m = re.fullmatch(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", s)
    if not s or not m: raise ValueError(s)
    return sum(int(g or 0) * u for g, u in zip(m.groups(), (86400, 3600, 60, 1)))
''',
"ttl_lru": '''
from collections import OrderedDict
class TTLCache:
    def __init__(self, capacity, ttl): self.c, self.t, self.d = capacity, ttl, OrderedDict()
    def get(self, key, now):
        if key not in self.d: return None
        v, at = self.d[key]
        if now - at >= self.t:
            del self.d[key]
            return None
        self.d.move_to_end(key)
        return v
    def put(self, key, value, now):
        if key not in self.d and len(self.d) >= self.c:
            for k in [k for k, (_, at) in self.d.items() if now - at >= self.t]: del self.d[k]
            if len(self.d) >= self.c: self.d.popitem(last=False)
        self.d[key] = (value, now); self.d.move_to_end(key)
''',
"roman": r'''
import re
def roman_to_int(s):
    if not s or not re.fullmatch("M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s): raise ValueError(s)
    v = [dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)[c] for c in s]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))
''',
"calculator": r'''
import re
def calc(e):
    pat = r"\d+(?:\.\d+)?|[-+*/^()]"
    if re.sub(pat + r"|\s", "", e): raise ValueError(e)
    t = re.findall(pat, e) + [None]; i = 0
    def nxt():
        nonlocal i
        i += 1
        return t[i-1]
    def add():
        v = mul()
        while t[i] in ("+", "-"): v = v + mul() if nxt() == "+" else v - mul()
        return v
    def mul():
        v = un()
        while t[i] in ("*", "/"): v = v * un() if nxt() == "*" else v / un()
        return v
    def un():
        if t[i] in ("+", "-"): return un() if nxt() == "+" else -un()
        b = atom()
        if t[i] == "^":
            nxt()
            return b ** un()
        return b
    def atom():
        x = nxt()
        if x == "(":
            v = add()
            if nxt() != ")": raise ValueError(e)
            return v
        if x is None or x in "+-*/^)": raise ValueError(e)
        return float(x)
    v = add()
    if t[i] is not None: raise ValueError(e)
    return v
''',
"topo": '''
import heapq
def build_order(deps):
    pre = {k: set(v) for k, v in deps.items()}
    for v in deps.values():
        for x in v: pre.setdefault(x, set())
    h = [k for k, v in pre.items() if not v]; heapq.heapify(h); out = []
    while h:
        x = heapq.heappop(h); out.append(x)
        for k, v in pre.items():
            if x in v:
                v.remove(x)
                if not v: heapq.heappush(h, k)
    if len(out) != len(pre): raise ValueError
    return out
''',
"wildcard": r'''
def match(p, t):
    k = []; i = 0
    while i < len(p):
        if p[i] == "\\" and i + 1 < len(p):
            k.append((0, p[i+1])); i += 2
            continue
        k.append((1, "") if p[i] == "?" else (2, "") if p[i] == "*" else (0, p[i])); i += 1
    s = [True] + [False] * len(t)
    for kind, c in k:
        n = [False] * (len(t) + 1)
        if kind == 2:
            on = False
            for j in range(len(t) + 1): on = on or s[j]; n[j] = on
        else:
            for j in range(len(t)): n[j+1] = s[j] and (kind == 1 or t[j] == c)
        s = n
    return s[-1]
''',
"csv_row": r'''
import re
def parse_row(s):
    out = []; i = 0
    while True:
        m = re.compile(r'"((?:[^"]|"")*)"|([^",]*)').match(s, i)
        out.append(m[1].replace('""', '"') if m[1] is not None else m[2]); i = m.end()
        if i == len(s): return out
        if s[i] != ",": raise ValueError(s)
        i += 1
''',
"window_median": '''
from bisect import insort, bisect_left
def window_median(a, k):
    if k < 1 or k > len(a): raise ValueError
    w = sorted(a[:k]); f = lambda: w[k//2] if k % 2 else (w[k//2-1] + w[k//2]) / 2
    out = [f()]
    for i in range(k, len(a)):
        del w[bisect_left(w, a[i-k])]; insort(w, a[i]); out.append(f())
    return out
''',
}
GOOD = {
    "instructions/bullets": "\n".join(["- Works well without internet access"] * 5),
    "instructions/raw_json": '{"title": "The Last Quiet Harbor", "tags": ["a", "b", "c"], "year": null}',
    "instructions/paragraphs": "A table. It maps.\n\nHowever, it collides.\n\nIs it fast?",
    "instructions/no_letter_e": "Calm salt air drifts in as tall ships roll past dark rocky coasts.",
    "instructions/exact_words": "Snow fell softly all night while the old keeper sat and lit his brass lantern.",
    "instructions/acrostic": "\n".join(f"{c}ery one two three four five" for c in "VECTOR"),
    "instructions/countdown": "7) apple\n6) beach\n5) chair\n4) dream\n3) eagle\n2) flame\n1) grape",
    "instructions/repeat_count": "blue,blue,blue,blue,blue,blue,blue,blue.",
    "document QA/lookup": "In cabinet 14.",
    "document QA/amended": "9 days per month.",
    "document QA/exception": "Security staff may take 6 days.",
    "document QA/two_hop": "310 crowns.",
    "document QA/absent_person": "NOT FOUND",
}


class Graders(unittest.TestCase):
    by = {t["id"]: t for t in T.TASKS}

    def test_reference_code(self):
        self.assertEqual(set(REF), set(T.CODE_TESTS))
        for n, src in REF.items():
            with self.subTest(n):
                self.assertTrue(T.run_code(src, T.CODE_TESTS[n]))
                self.assertFalse(T.run_code("def nope(): pass", T.CODE_TESTS[n]))

    def test_good_and_empty_text(self):
        for i, text in GOOD.items():
            with self.subTest(i):
                self.assertTrue(self.by[i]["check"]({"text": text, "tool_calls": []}))
        for i, t in self.by.items():
            with self.subTest(i + " empty"):
                self.assertFalse(t["check"]({"text": "", "tool_calls": []}))

    def test_tool_calls(self):
        call = [{"name": "convert_currency", "arguments": '{"amount":99.5,"source":"USD","target":"EUR"}'},
                {"name": "convert_currency", "arguments": '{"amount":250.0,"source":"CHF","target":"JPY"}'}]
        check = self.by["tool calling/parallel"]["check"]
        self.assertTrue(check({"text": "", "tool_calls": call}))
        self.assertFalse(check({"text": "", "tool_calls": call[:1]}))

    def test_code_guard(self):
        self.assertFalse(T.run_code("import os", ""))


if __name__ == "__main__":
    unittest.main()
