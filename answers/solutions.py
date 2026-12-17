"""Every Workshop's answers, worked out again: appendix H prints what this gives.

    python3 solutions.py [answers.txt]

For each chapter with a module here, aNN.py, it reads the chapter's
measurements, chNN/measNN.json, asks the module for its answers and checks
that there are as many as the chapter prints questions, numbered as they are;
then it writes them all, chapter by chapter, to answers.txt. The appendix and
tools/checkup.py run the same function, so the text file, the book and the
measurements cannot drift apart.
"""
import importlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
NUMBERED = re.compile(r"(\d+)\. ")


def chapters():
    """the numbers of the chapters that have a module of answers"""
    return sorted(int(f[1:3]) for f in os.listdir(HERE) if re.fullmatch(r"a\d\d\.py", f))


def worked(n):
    """chapter n's answers, without their numbers, as many as its questions"""
    mod = importlib.import_module(f"a{n:02d}")
    with open(os.path.join(ROOT, f"ch{n:02d}", f"meas{n:02d}.json")) as f:
        m = json.load(f)
    a = mod.answers(m)
    q = mod.questions(m) if hasattr(mod, "questions") else mod.QUESTIONS
    assert len(a) == len(q), (n, len(a), len(q))
    out = []
    for k, text in enumerate(a, start=1):
        # the first modules number their answers themselves: the number must
        # be the question's, and it is printed once
        lead = NUMBERED.match(text)
        if lead:
            assert int(lead.group(1)) == k, (n, k, text[:40])
            text = text[lead.end():]
        assert text and not NUMBERED.match(text), (n, k)
        out.append(text)
    return out


def text():
    lines = []
    for n in chapters():
        lines += [f"Chapter {n}", ""]
        lines += [f"{k}. {a}" for k, a in enumerate(worked(n), start=1)] + [""]
    return "\n".join(lines)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "answers.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write(text())
    print(out)
