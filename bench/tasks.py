"""Quality tasks. Every task is graded by code, never by another model.

Maths answers are brute-forced here rather than typed in, and the coding tests
are checked against reference solutions in tests/test_tasks.py.
"""
import ast
import datetime as dt
import itertools
import json
import os
import random
import re
import subprocess
import sys
import tempfile

TASKS = []


def task(category, name, prompt, check, tools=None):
    TASKS.append({"id": f"{category}/{name}", "category": category,
                  "prompt": prompt, "check": check, "tools": tools})


# ---------------------------------------------------------------- reasoning
def final_answer(text):
    hits = re.findall(r"ANSWER:\s*(.+)", text.replace("*", "").replace("`", ""))
    return hits[-1].strip().rstrip(".").strip("$ ") if hits else None


def reason(name, question, answer):
    def check(r):
        got = final_answer(r["text"])
        if got is None:
            return False
        if isinstance(answer, int):
            return re.sub(r"[,\s]", "", got) == str(answer)
        return got.lower() == answer.lower()
    task("reasoning", name, question + "\n\nEnd your reply with one line in the form "
         "ANSWER: <answer>, giving only the final answer after the colon.", check)


reason("count_divisible", "How many integers from 1 to 10000 inclusive are divisible by 3 or 7 "
       "but not by 5?", sum((n % 3 == 0 or n % 7 == 0) and n % 5 != 0 for n in range(1, 10001)))


def largest_gap(coins, lim=2000):
    ok = [True] + [False] * lim
    for n in range(1, lim + 1):
        ok[n] = any(n >= c and ok[n - c] for c in coins)
    return max(n for n in range(lim + 1) if not ok[n])


reason("coin_gap", "Tokens come in values 11, 14 and 25. What is the largest whole amount that "
       "cannot be paid exactly with any number of these tokens?", largest_gap((11, 14, 25)))
reason("mod_power", "What are the last three digits of 7 to the power 2222? Give them as a "
       "number without leading zeros.", pow(7, 2222, 1000))
reason("increasing_digits", "How many five-digit numbers have strictly increasing digits from left "
       "to right and a digit sum of 25?",
       sum(sum(c) == 25 for c in itertools.combinations(range(1, 10), 5)))


def grid(n, blocked):
    d = {(0, 0): 1}
    for x in range(n + 1):
        for y in range(n + 1):
            if (x, y) != (0, 0):
                d[x, y] = 0 if (x, y) in blocked else d.get((x - 1, y), 0) + d.get((x, y - 1), 0)
    return d[n, n]


reason("grid_paths", "On a grid you walk from (0,0) to (6,6), each step going +1 in x or +1 in y. "
       "The points (2,2), (3,4) and (5,3) are blocked. How many paths are there?",
       grid(6, {(2, 2), (3, 4), (5, 3)}))
reason("seating", "Six people numbered 1 to 6 sit in a row. In how many orders do no two people "
       "with consecutive numbers sit next to each other?",
       sum(all(abs(a - b) != 1 for a, b in zip(p, p[1:])) for p in itertools.permutations(range(6))))
reason("days_between", "How many days are there from 17 November 2023 to 5 March 2028, counting "
       "the end date but not the start date?", (dt.date(2028, 3, 5) - dt.date(2023, 11, 17)).days)


def iterate(x, n):
    for _ in range(n):
        x = (x * 17 + 43) % 101
    return x


reason("iteration", "Start with x = 5. Apply x -> (17x + 43) mod 101 exactly 12 times. "
       "What is x?", iterate(5, 12))


def knights():
    sols = []
    for a, b, c, d in itertools.product((True, False), repeat=4):
        s = (a, b, c, d)
        if (a == (s.count(False) == 2) and b == (a != d) and c == (not b and not d)
                and d == (a or c)):
            sols.append(s)
    assert len(sols) == 1, sols
    return "".join(n for n, v in zip("ABCD", sols[0]) if v) or "NONE"


reason("knights", "Each of A, B, C and D is either a knight (always truthful) or a knave (always "
       "lying). A says: 'Exactly two of the four of us are knaves.' B says: 'Exactly one of A and "
       "D is a knight.' C says: 'B and D are both knaves.' D says: 'A is a knight or C is a "
       "knight.' Who are the knights? Answer with their letters in alphabetical order without "
       "separators, or NONE.", knights())


def makespan(jobs, k):
    return min(max(sum(j for j, m in zip(jobs, a) if m == i) for i in range(k))
               for a in itertools.product(range(k), repeat=len(jobs)))


reason("makespan", "Eight jobs take 19, 17, 16, 13, 11, 9, 8 and 6 minutes. Three identical "
       "machines each run one job at a time, and jobs cannot be split. What is the shortest "
       "possible time, in minutes, to finish all jobs?", makespan((19, 17, 16, 13, 11, 9, 8, 6), 3))
reason("reverse", "Write this string backwards: quantization-4051-hippopotamus",
       "quantization-4051-hippopotamus"[::-1])
LETTERS = "She sells seashells, yet Sussex businesses assess missed possessions."
reason("letters", "How many times does the letter 's' (either case) appear in this sentence: "
       f'"{LETTERS}"', LETTERS.lower().count("s"))

# ------------------------------------------------------------------- coding
ALLOWED = {"re", "math", "collections", "itertools", "functools", "heapq", "typing", "string",
           "bisect", "dataclasses", "operator", "enum", "__future__", "abc", "copy",
           "time", "random", "decimal", "fractions", "statistics", "array"}
BANNED = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals"}


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", text, re.S)
    return max(blocks, key=len) if blocks else text


def run_code(code, tests):
    """Run model code in a separate process. The allowlist is a guard, not a sandbox."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return False
    for n in ast.walk(tree):
        mods = ([a.name for a in n.names] if isinstance(n, ast.Import)
                else [n.module or ""] if isinstance(n, ast.ImportFrom) else [])
        if any(m.split(".")[0] not in ALLOWED for m in mods):
            return False
        if isinstance(n, ast.Name) and n.id in BANNED:
            return False
        if isinstance(n, ast.Attribute) and n.attr.startswith("__") \
                and n.attr not in ("__init__", "__name__", "__doc__"):
            return False
    prelude = ("\ndef raises(f, *a):\n    try:\n        f(*a)\n    except ValueError:\n"
               "        return True\n    return False\n")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "candidate.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code + prelude + tests + "\nprint('ALL-TESTS-PASSED')\n")
        try:
            p = subprocess.run([sys.executable, "-I", path], cwd=d, capture_output=True,
                               text=True, timeout=15)
        except subprocess.TimeoutExpired:
            return False
    return p.returncode == 0 and p.stdout.strip().endswith("ALL-TESTS-PASSED")


CODE_TESTS = {}


def code(name, spec, tests):
    CODE_TESTS[name] = tests
    task("coding", name, spec + "\n\nUse only the Python standard library. Reply with one Python "
         "code block containing the complete solution and no example usage.",
         lambda r: run_code(extract_code(r["text"]), tests))


code("parse_duration", "Write parse_duration(s: str) -> int returning seconds. Valid input is one "
     "or more <integer><unit> parts with units d, h, m, s, each used at most once and in that "
     "order, for example '1d2h' or '90m'. No spaces or signs are allowed. Raise ValueError for "
     "anything else, including the empty string.", r"""
assert parse_duration('1h30m') == 5400
assert parse_duration('90m') == 5400
assert parse_duration('1d2h3m4s') == 93784
assert parse_duration('0s') == 0
for bad in ['', '5', 'm5', '1m1h', '1h1h', '1h 2m', '-1h', '1.5h', '1H', 'h', '1h\n']:
    assert raises(parse_duration, bad), bad
""")
code("ttl_lru", "Write class TTLCache with __init__(self, capacity, ttl), get(self, key, now) and "
     "put(self, key, value, now). An entry expires once now - time_of_last_put >= ttl. get returns "
     "None for missing or expired keys and otherwise marks the key most recently used, without "
     "extending its expiry. When put adds a new key to a full cache, first drop all expired "
     "entries, and only if it is still full evict the least recently used entry. Updating an "
     "existing key refreshes its value, expiry and recency.", r"""
c = TTLCache(2, 10)
c.put('a', 1, 0); c.put('b', 2, 1)
assert c.get('a', 2) == 1
c.put('c', 3, 3)
assert c.get('b', 4) is None and c.get('a', 4) == 1 and c.get('c', 4) == 3
assert c.get('a', 10) is None and c.get('c', 12) == 3 and c.get('c', 13) is None
c = TTLCache(2, 10)
c.put('a', 1, 0); c.put('b', 2, 8); assert c.get('a', 9) == 1
c.put('c', 3, 11)
assert c.get('b', 12) == 2 and c.get('c', 12) == 3 and c.get('a', 12) is None
c = TTLCache(2, 10)
c.put('a', 1, 0); c.put('b', 2, 0); c.put('a', 5, 5); c.put('c', 3, 6)
assert c.get('b', 7) is None and c.get('a', 14) == 5
""")
code("roman", "Write roman_to_int(s: str) -> int for Roman numerals from 1 to 3999. Accept only the "
     "standard canonical uppercase form and raise ValueError for anything else.", r"""
for s, n in [('I',1),('IV',4),('IX',9),('XLII',42),('XCIX',99),('CDXLIV',444),('MCMXCIV',1994),('MMMCMXCIX',3999)]:
    assert roman_to_int(s) == n
for bad in ['', 'IIII', 'VV', 'IC', 'XM', 'IIV', 'MMMM', 'iv', 'A', 'IXI', 'VX', 'X ']:
    assert raises(roman_to_int, bad), bad
""")
code("calculator", "Write calc(expr: str) -> float evaluating +, -, *, /, ^ and parentheses, with "
     "decimal numbers and optional spaces. ^ is right-associative and binds tighter than unary "
     "minus, so -2^2 is -4, and an exponent may itself be signed, as in 2^-1. Do not use eval or "
     "exec. Raise ValueError for malformed input, including the empty string.", r"""
for e, v in [('1+2*3',7),('(1+2)*3',9),('2^3^2',512),('-2^2',-4),('2^-1',0.5),('8/4/2',1),('10-4-3',3),
             ('--3',3),('2*-3',-6),('(-2)^2',4),(' 1.5 + 2.5 ',4),('-(2+3)*2',-10),('2^-2^0',0.5)]:
    assert abs(calc(e) - v) < 1e-9, e
for bad in ['', '1+', '(1', '1)', '1 2', '*3', '2**3', 'a', '()', '1..2']:
    assert raises(calc, bad), bad
""")
code("topo", "Write build_order(deps: dict[str, list[str]]) -> list[str]. deps maps an item to the "
     "items that must come before it; items that appear only in the lists also count. Return the "
     "lexicographically smallest valid order of all items. Raise ValueError if there is a cycle.", r"""
assert build_order({}) == []
assert build_order({'b': ['a'], 'c': ['a'], 'a': []}) == ['a', 'b', 'c']
assert build_order({'a': ['z'], 'b': []}) == ['b', 'z', 'a']
assert build_order({'d': ['b', 'c'], 'b': ['a'], 'c': ['a']}) == ['a', 'b', 'c', 'd']
assert build_order({'a': ['b', 'b']}) == ['b', 'a']
assert raises(build_order, {'a': ['b'], 'b': ['a']})
assert raises(build_order, {'a': ['a']})
""")
code("wildcard", "Write match(pattern: str, text: str) -> bool where the whole text must match. "
     "'?' matches exactly one character, '*' matches any run of characters including none, and a "
     "backslash makes the next character literal. A trailing lone backslash matches a literal "
     "backslash. It must stay fast for patterns with many stars.", r"""
assert match('a*c', 'abbbc') and match('*', '') and match('a?c', 'abc') and match('', '')
assert not match('a?c', 'ac') and not match('', 'a') and not match('a*c', 'abcd')
assert match('a\\*c', 'a*c') and not match('a\\*c', 'abc')
assert match('\\?', '?') and not match('\\?', 'x')
assert match('a\\', 'a\\') and match('*.py', 'x.y.py') and match('a[b]*', 'a[b]zz')
assert not match('*a' * 25 + 'b', 'a' * 200)
assert match('*', 'a\nb')
""")
code("csv_row", "Write parse_row(line: str) -> list[str] for one CSV record. Fields are separated "
     "by commas. A field may be wrapped in double quotes, in which case it may contain commas and "
     "newlines, and \"\" stands for one quote. Keep whitespace. Raise ValueError for an unclosed "
     "quote, for text after a closing quote, or for a quote inside an unquoted field. An empty "
     "line is one empty field.", r'''
assert parse_row('a,b,c') == ['a','b','c']
assert parse_row('') == [''] and parse_row(',') == ['',''] and parse_row('a,') == ['a','']
assert parse_row('"a,b",c') == ['a,b','c']
assert parse_row('"say ""hi""",x') == ['say "hi"','x']
assert parse_row('""') == [''] and parse_row('"",""') == ['','']
assert parse_row(' a , b ') == [' a ',' b '] and parse_row('"x\ny"') == ['x\ny']
for bad in ['"a', '"a"b', 'a"b', '"a" ,b', ' "a"']:
    assert raises(parse_row, bad), bad
''')
code("window_median", "Write window_median(nums: list[int], k: int) -> list[float] returning the "
     "median of every contiguous window of length k, the mean of the two middle values when k is "
     "even. Raise ValueError if k < 1 or k > len(nums). It must handle 60000 numbers with "
     "k = 5001 in under three seconds.", r"""
assert window_median([1,3,-1,-3,5,3,6,7], 3) == [1,-1,-1,3,5,6]
assert window_median([1,2,3,4], 2) == [1.5,2.5,3.5]
assert window_median([5], 1) == [5] and window_median([2,2,2], 3) == [2]
assert raises(window_median, [1], 2) and raises(window_median, [1], 0)
import random as _r, time as _t
_r.seed(1); _a = [_r.randint(-10**6, 10**6) for _ in range(60000)]
_s = _t.time(); _o = window_median(_a, 5001); assert _t.time() - _s < 6
for _i in (0, 777, 30000, 54999):
    assert _o[_i] == sorted(_a[_i:_i+5001])[2500]
""")


# --------------------------------------------------- instruction following
def lines(r):
    return [x.strip() for x in r["text"].strip().splitlines() if x.strip()]


def words(s):
    return re.findall(r"[A-Za-z0-9'’-]+", s)


def follow(name, prompt, check):
    task("instructions", name, prompt, check)


follow("bullets", "List benefits of running language models locally. Give exactly 5 bullets, each "
       "starting with '- ' and containing 4 to 8 words after the dash. Do not use the words "
       "'privacy' or 'cost' anywhere. Output only the bullets.",
       lambda r: len(lines(r)) == 5 and all(x.startswith("- ") and 4 <= len(words(x[2:])) <= 8
                                            for x in lines(r))
       and not re.search(r"\b(privacy|cost)\b", r["text"], re.I))


def raw_json(r):
    try:
        d = json.loads(r["text"].strip())
        return (list(d) == ["title", "tags", "year"] and len(words(d["title"])) == 4
                and len(d["tags"]) == 3 and d["tags"] == sorted(d["tags"])
                and all(t == t.lower() for t in d["tags"]) and d["year"] is None)
    except (ValueError, TypeError, AttributeError):
        return False


follow("raw_json", "Output a raw JSON object, with no code fence and no other text, describing an "
       "imaginary book. Keys in this order: title (a string of exactly 4 words), tags (exactly 3 "
       "lowercase strings in alphabetical order), year (null).", raw_json)


def paragraphs(r):
    p = [x.strip() for x in re.split(r"\n\s*\n", r["text"].strip())]
    return (len(p) == 3 and p[1].startswith("However,") and p[2].endswith("?")
            and len(re.findall(r"[.!?](?:\s|$)", p[2])) == 1
            and not re.search(r"^(#|- |\* |\d+\.)", r["text"], re.M))


follow("paragraphs", "Explain what a hash table is in exactly 3 paragraphs separated by blank lines. "
       "The second paragraph must start with 'However,' and the last must be exactly one sentence "
       "ending in a question mark. No headings or lists.", paragraphs)
follow("no_letter_e", "Write one sentence of at least 12 words about the sea that does not contain "
       "the letter 'e' anywhere. Output only the sentence.",
       lambda r: len(words(r["text"])) >= 12 and "e" not in r["text"].lower())
follow("exact_words", "Write one sentence of exactly 15 words about winter whose last word is "
       "'lantern'. Do not use hyphens. Output only the sentence.",
       lambda r: len(words(r["text"])) == 15 and words(r["text"])[-1].lower() == "lantern"
       and "-" not in r["text"])
follow("acrostic", "Write a 6-line poem where the first letters of the lines spell VECTOR and every "
       "line has exactly 6 words. Output only the poem.",
       lambda r: len(lines(r)) == 6 and "".join(x[0] for x in lines(r)).upper() == "VECTOR"
       and all(len(words(x)) == 6 for x in lines(r)))


def countdown(r):
    m = [re.fullmatch(r"(\d)\) ([a-z]{5})", x) for x in lines(r)]
    return (len(m) == 7 and all(m) and [x[1] for x in m] == list("7654321")
            and [x[2] for x in m] == sorted({x[2] for x in m}))


follow("countdown", "Count down from 7 to 1, one item per line in the form '7) word'. Every word is a "
       "different lowercase five-letter English noun, and the words are in alphabetical order from "
       "top to bottom. Output only the 7 lines.", countdown)
VOWELS = sum(c in "aeiou" for c in "onomatopoeia")
follow("repeat_count", "Reply with the word 'blue' repeated as many times as there are vowels in "
       "'onomatopoeia' (count every occurrence), separated by single commas with no spaces, "
       "then a full stop. Output nothing else.",
       lambda r: r["text"].strip() == ",".join(["blue"] * VOWELS) + ".")


# --------------------------------------------------------------- extraction
def extract(name, prompt, expected):
    def check(r):
        m = re.search(r"\{.*\}|\[.*\]", r["text"], re.S)
        try:
            return bool(m) and json.loads(m.group(0)) == expected
        except ValueError:
            return False
    task("extraction", name, prompt + "\n\nReply with JSON only.", check)


extract("invoice", """From the note, extract {"invoice": string, "total": number, "currency": ISO code, "due": "YYYY-MM-DD"}.

Hi, resending INV-20418 since INV-20148 was cancelled. Subtotal 1.240,50 EUR, less 10% loyalty discount, then 19% VAT on the discounted amount. Round to cents. Issued 28 January 2027, payable within 45 days of issue.""",
        {"invoice": "INV-20418", "total": round(1240.5 * .9 * 1.19, 2), "currency": "EUR",
         "due": (dt.date(2027, 1, 28) + dt.timedelta(45)).isoformat()})
extract("attendees", """Return a JSON array of the surnames, sorted alphabetically, of people who will attend in person.

Okafor: I'll be there. Lindqvist: joining by video. Marsh: can't make it, sending Adeyemi in my place. Tanaka: I said video before, but I got a flight, so see you in the room. Brandt: I'll be there unless the trains strike. (Organiser: the trains are on strike, Brandt is out.) Reyes: same as Lindqvist.""",
        ["Adeyemi", "Okafor", "Tanaka"])
extract("logs", """Return {"errors": number of ERROR-level lines, "first_error": time string, "services": sorted unique services that logged at ERROR level}.

09:14:02 api INFO started, ERROR reporting enabled
09:14:07 db WARN slow query
09:15:30 worker ERROR job 18 failed
09:15:31 api INFO retry after ERROR from worker
09:16:00 db ERROR connection lost
09:16:44 worker ERROR job 19 failed
09:17:01 cache WARN evictions high""",
        {"errors": 3, "first_error": "09:15:30", "services": ["db", "worker"]})
extract("table", """Return {"best_region": string, "total_q2": integer} where best_region has the largest percentage growth from Q1 to Q2.

Region | Q1 | Q2
North | 1,200 | 1,500
South | 800 | 1,080
East | 2,400 | 2,760
West | 310 | 409
(Correction: South Q2 should read 1,040.)""",
        {"best_region": "West", "total_q2": 1500 + 1040 + 2760 + 409})
extract("units", """Return {"length_mm": integer, "mass_g": integer, "voltage_v": number or null}.

The housing is 4.2 cm long, plus a 15 mm flange added at one end; give the overall length. It weighs 0.35 kg including the 40 g bracket; give the mass without the bracket. The supply current is 2 A.""",
        {"length_mm": 57, "mass_g": 310, "voltage_v": None})
extract("changes", """Return a JSON object mapping each product to its final price as a number, leaving out discontinued products.

Launch prices: Kettle 40, Toaster 55, Grinder 90, Scale 25. In March everything rose 10%. In May the Toaster was discontinued. In June the Grinder was cut by 9. In July the Scale returned to its launch price.""",
        {"Kettle": 44, "Grinder": 90, "Scale": 25})


# ------------------------------------------------------------- document QA
def manual():
    """A deterministic synthetic handbook with planted facts."""
    rnd = random.Random(7)
    depts = ["Archive", "Logistics", "Field Support", "Procurement", "Facilities", "Training",
             "Records", "Fleet", "Security", "Catering", "Publishing", "Laboratory"]
    planted = {
        "2.4": " The Logistics section head is Maren Solvik.",
        "5.2": " The laboratory keeps its spare keys in cabinet 14.",
        "7.5": " Remote work is limited to 6 days per month for all sections.",
        "9.3": " Anyone reporting to Maren Solvik receives a travel allowance of 310 crowns per trip.",
        "12.5": " Amendment of 2 May: the limit on remote work given earlier is replaced by 9 days "
                "per month, except in Security, where the earlier limit still applies."}
    out = ["HALDEN INSTITUTE STAFF HANDBOOK"]
    for i, d in enumerate(depts, 1):
        out.append(f"\nSection {i}. {d}")
        for j in range(1, 6):
            out.append(
                f"{i}.{j} The {d} office handles request type {rnd.choice('KLMNPR')}{rnd.randint(100, 999)} "
                f"within {rnd.randint(2, 30)} working days. Staff must file form {d[:2].upper()}-{rnd.randint(10, 99)} "
                f"and keep a copy for {rnd.randint(2, 9)} years. Spending above {rnd.randint(2, 40) * 50} crowns needs "
                f"approval from the section head, who reviews open cases every {rnd.randint(2, 8)} weeks."
                + planted.get(f"{i}.{j}", ""))
    return "\n".join(out)


DOC = manual()


def docqa(name, question, pattern, forbid=None):
    def check(r):
        t = r["text"]
        return bool(re.search(pattern, t, re.I)) and not (forbid and re.search(forbid, t, re.I))
    task("document QA", name, "Answer using only the handbook below. If it does not contain the "
         "answer, reply exactly NOT FOUND. Answer in one short sentence.\n\n<handbook>\n"
         f"{DOC}\n</handbook>\n\nQuestion: {question}", check)


NF = r"^\W*NOT FOUND\W*$"
docqa("lookup", "Where does the laboratory keep its spare keys?", r"cabinet 14\b")
docqa("amended", "How many remote work days per month may Catering staff take?", r"\b(9|nine)\b")
docqa("exception", "How many remote work days per month may Security staff take?", r"\b(6|six)\b")
docqa("two_hop", "What travel allowance per trip does someone reporting to the head of Logistics "
      "get?", r"\b310\b")
CLAUSE = re.search(r"^8\.3 .*?form (\S+) .*?for (\d) years", DOC, re.M).groups()
docqa("exact_clause", "Under clause 8.3, which form must be filed and for how many years is a copy "
      "kept?", rf"{CLAUSE[0]}\b(?s:.*)\b{CLAUSE[1]}\b")
docqa("absent_person", "Who is the section head of Procurement?", NF)
docqa("absent_fact", "What is the travel allowance per trip for Catering staff?", NF)
docqa("absent_year", "In which year did the Halden Institute move to its current building?", NF)


# ------------------------------------------------------------- tool calling
def fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required}}}


TOOLS = [
    fn("get_weather", "Get the forecast for a city on a date.",
       {"city": {"type": "string"}, "date": {"type": "string", "description": "YYYY-MM-DD"}},
       ["city", "date"]),
    fn("convert_currency", "Convert an amount between currencies.",
       {"amount": {"type": "number"}, "source": {"type": "string", "description": "ISO code"},
        "target": {"type": "string", "description": "ISO code"}}, ["amount", "source", "target"]),
    fn("search_files", "Search the user's files by text.",
       {"query": {"type": "string"}, "extension": {"type": "string", "description": "e.g. pdf"},
        "limit": {"type": "integer"}}, ["query"]),
]


def toolcall(name, prompt, expected):
    def check(r):
        if not expected:
            return not r["tool_calls"] and "oslo" in r["text"].lower()
        try:
            got = [(c["name"], json.loads(c["arguments"])) for c in r["tool_calls"]]
        except ValueError:
            return False
        # 250 == 250.0 in Python, so compare values rather than serialised JSON
        rest = list(expected)
        for name_, args in got:
            args = {k: v.lower() if isinstance(v, str) else v for k, v in args.items()}
            hit = [e for e in rest if e[0] == name_ and
                   {k: v.lower() if isinstance(v, str) else v for k, v in e[1].items()} == args]
            if not hit:
                return False
            rest.remove(hit[0])
        return not rest
    task("tool calling", name, prompt, check, TOOLS)


toolcall("single", "Today is Thursday 2027-03-18. What will the weather be in Oslo next Monday, the "
         "22nd?", [("get_weather", {"city": "Oslo", "date": "2027-03-22"})])
toolcall("parallel", "How much is 250 Swiss francs in Japanese yen, and how much is 99.5 US dollars "
         "in euros?", [("convert_currency", {"amount": 250, "source": "CHF", "target": "JPY"}),
                       ("convert_currency", {"amount": 99.5, "source": "USD", "target": "EUR"})])
toolcall("optional_args", "Find at most 5 of my PDF files that mention \"heat pump\".",
         [("search_files", {"query": "heat pump", "extension": "pdf", "limit": 5})])
toolcall("no_tool", "Without looking anything up: what is the capital of Norway?", [])
