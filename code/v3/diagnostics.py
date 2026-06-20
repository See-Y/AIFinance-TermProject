# -*- coding: utf-8 -*-
"""컴파일러 진단(Diagnostic) — 자기수정 루프용 정밀 피드백.

진단은 boolean이 아니라 '어디·왜·어떻게(+did-you-mean+시그니처)'를 담는다.
"""
from dataclasses import dataclass, field
import difflib


@dataclass
class Diagnostic:
    code: str
    severity: str            # "error" | "clarify"
    target: str
    message: str
    loc: tuple = None        # (line, col) or None
    suggestions: list = field(default_factory=list)
    signature: str = ""
    fix: str = ""

    def format(self):
        head = "[%s]" % self.code
        if self.loc:
            head += " (line %s)" % self.loc[0]
        s = "%s %s: %s" % (head, self.target, self.message)
        if self.suggestions:
            s += " — 혹시 %s?" % " / ".join(self.suggestions)
        if self.signature:
            s += "\n    %s" % self.signature
        if self.fix:
            s += "\n    → %s" % self.fix
        return s


def did_you_mean(name, candidates, n=2, cutoff=0.5):
    return difflib.get_close_matches(str(name), list(candidates), n=n, cutoff=cutoff)
