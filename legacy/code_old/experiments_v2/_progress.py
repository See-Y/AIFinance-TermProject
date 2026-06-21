# -*- coding: utf-8 -*-
"""실험 진행상황 표시 헬퍼 (stderr, 한 줄 갱신 + ETA)."""
import sys
import time


def prog(iterable, label="", every=1):
    """리스트를 감싸 진행률을 stderr에 한 줄로 갱신 출력하며 그대로 yield.
    사용: for x in prog(records, "3arm"): ...
    """
    items = list(iterable)
    n = len(items)
    t0 = time.time()
    for i, x in enumerate(items):
        yield x
        done = i + 1
        if done % every == 0 or done == n:
            el = time.time() - t0
            eta = el / done * (n - done) if done else 0.0
            sys.stderr.write("\r[%s] %d/%d  경과 %.0fs  남음 ~%.0fs   "
                             % (label, done, n, el, eta))
            sys.stderr.flush()
    sys.stderr.write("\n")
    sys.stderr.flush()


def stage(msg):
    """단계 시작 알림(굵직한 한 줄)."""
    sys.stderr.write("\n>>> %s\n" % msg)
    sys.stderr.flush()
