"""Re-grades the stored answers with the current graders: python -m bench.regrade

Model output is kept in results/raw.jsonl, so a grader fix never needs a rerun.
Writes results/grades.json and prints every verdict that changed.
"""
import json

from .run import RAW, ROOT
from .tasks import TASKS


def main():
    checks = {t["id"]: t["check"] for t in TASKS}
    grades = {}
    for line in RAW.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if d["kind"] != "quality":
            continue
        grades[d["key"]] = bool(checks[d["task"]](d))
        if grades[d["key"]] != d["passed"]:
            print("changed:", d["key"], d["passed"], "->", grades[d["key"]])
    (ROOT / "results" / "grades.json").write_text(json.dumps(grades, indent=1))
    print(len(grades), "graded,", sum(grades.values()), "passed")


if __name__ == "__main__":
    main()
