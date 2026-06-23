# -*- coding: utf-8 -*-
"""results.jsonl → 보고서/웹페이지용 산출물 자동 생성(재실행=갱신):
  report/figures/*.png  · report/summary.json · report/results_macros.tex · report/results_tables.tex
실행: PYTHONPATH=code python3 -m experiment.report
"""
import json
import os
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experiment.analyze import summary, by_group, mcnemar, bootstrap_ci_sa_diff

_HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(_HERE, "..", "data")
REPORT = os.path.join(_HERE, "..", "report")
FIGDIR = os.path.join(REPORT, "figures")
COND = ["A", "B_off", "B_on"]
CLABEL = {"A": "A (LLM only)", "B_off": "B (LLM+DP)", "B_on": "B+self-correct"}
COLORS = {"A": "#bdbdbd", "B_off": "#5b8def", "B_on": "#2a4d9b"}


def _load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def _bar_by(ax, groups, title, xlabel):
    """groups: {gkey: {cond: SA}} → grouped bars."""
    keys = list(groups.keys())
    x = range(len(keys))
    w = 0.26
    for i, c in enumerate(COND):
        vals = []
        for k in keys:
            v = groups[k].get(c)
            vals.append(v.get("SA") if isinstance(v, dict) and v.get("SA") is not None else 0)
        ax.bar([xi + (i - 1) * w for xi in x], vals, w, label=CLABEL[c], color=COLORS[c])
    ax.set_xticks(list(x)); ax.set_xticklabels([str(k) for k in keys])
    ax.set_ylabel("Solving Accuracy"); ax.set_xlabel(xlabel); ax.set_title(title)
    ax.set_ylim(0, 1); ax.legend(fontsize=8)


def generate(results_path=None, out=None):
    results_path = results_path or os.path.join(DATA, "results.jsonl")
    out = out or REPORT
    figdir = os.path.join(out, "figures")
    os.makedirs(figdir, exist_ok=True)
    res = _load(results_path)
    s_ = summary(res, COND)
    bg = by_group(res, "bucket", COND)
    ng = by_group(res, "n_goals", COND)
    fac = {k: by_group(res, k, COND) for k in ("locked", "expenses", "incomes", "pref")}
    mc_ab = mcnemar(res, "A", "B_off")
    mc_bb = mcnemar(res, "B_off", "B_on")
    ci = bootstrap_ci_sa_diff(res, "A", "B_off")

    # ── 그림 ──
    fig, ax = plt.subplots(figsize=(5, 3.2))
    sa = [s_[c]["SA"] for c in COND]; er = [s_[c]["ER"] for c in COND]
    xpos = range(len(COND))
    ax.bar([x - 0.18 for x in xpos], sa, 0.36, label="SA", color="#2a4d9b")
    ax.bar([x + 0.18 for x in xpos], er, 0.36, label="ER", color="#9bbcf0")
    ax.set_xticks(list(xpos)); ax.set_xticklabels([CLABEL[c] for c in COND], fontsize=8)
    ax.set_ylim(0, 1); ax.set_title("Solving Accuracy & Execution Rate"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "fig_conditions.png"), dpi=140); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.2))
    _bar_by(ax, ng, "SA by number of goals (complexity)", "n_goals")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "fig_ngoals.png"), dpi=140); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.2))
    _bar_by(ax, bg, "SA by feasibility bucket", "bucket")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "fig_bucket.png"), dpi=140); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.2))
    _bar_by(ax, fac["incomes"], "SA by number of income sources", "incomes")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "fig_incomes.png"), dpi=140); plt.close(fig)

    # ── summary.json (웹페이지용) ──
    def _sa(g):
        return {k: {c: (g[k][c].get("SA") if isinstance(g[k].get(c), dict) else None) for c in COND} for k in g}
    summ = {"n": len(res), "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "conditions": s_,
            "by_bucket": _sa(bg), "by_ngoals": _sa(ng),
            "by_factor": {f: _sa(fac[f]) for f in fac},
            "mcnemar": {"A_vs_Boff": mc_ab, "Boff_vs_Bon": mc_bb}, "ci_Boff_minus_A": ci}
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summ, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out, "summary.js"), "w", encoding="utf-8") as f:   # 하위 호환성 유지
        f.write("window.SUMMARY = " + json.dumps(summ, ensure_ascii=False) + ";\n")

    # ── index.html 인라인 데이터 삽입 ──
    html_path = os.path.join(_HERE, "..", "..", "index.html")
    if os.path.exists(html_path):
        import re
        with open(html_path, "r", encoding="utf-8") as f:
            html = f.read()
        pattern = r'(<script id="inline-data">)(.*?)(</script>)'
        replacement = r'\1\nwindow.SUMMARY = ' + json.dumps(summ, ensure_ascii=False) + r';\n\3'
        new_html = re.sub(pattern, replacement, html, flags=re.DOTALL)
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(new_html)

    # ── LaTeX 매크로(본문 인라인 숫자) ──
    def pct(x):
        return "%.1f" % (100 * x) if x is not None else "--"

    def pfmt(p):
        if p <= 0:
            return "0"
        import math
        e = int(math.floor(math.log10(p)))
        return ("%.1f\\times10^{%d}" % (p / 10 ** e, e)) if e <= -3 else ("%.3f" % p)

    m = []
    m.append("\\newcommand{\\rN}{%d}" % len(res))
    m.append("\\newcommand{\\rSAa}{%s}" % pct(s_["A"]["SA"]))
    m.append("\\newcommand{\\rSAboff}{%s}" % pct(s_["B_off"]["SA"]))
    m.append("\\newcommand{\\rSAbon}{%s}" % pct(s_["B_on"]["SA"]))
    m.append("\\newcommand{\\rERboff}{%s}" % pct(s_["B_off"]["ER"]))
    m.append("\\newcommand{\\rERbon}{%s}" % pct(s_["B_on"]["ER"]))
    m.append("\\newcommand{\\rpAB}{$%s$}" % pfmt(mc_ab["p"]))
    m.append("\\newcommand{\\rpBB}{$%s$}" % pfmt(mc_bb["p"]))
    m.append("\\newcommand{\\rCIlo}{%s}" % pct(ci["lo"]))
    m.append("\\newcommand{\\rCIhi}{%s}" % pct(ci["hi"]))
    m.append("\\newcommand{\\rCIpt}{%s}" % pct(ci["point"]))
    with open(os.path.join(out, "results_macros.tex"), "w", encoding="utf-8") as f:
        f.write("\n".join(m) + "\n")

    # ── LaTeX 표 ──
    T = []
    T.append("\\begin{tabular}{lccc}")
    T.append("\\hline 조건 & SA(\\%) & ER(\\%) & 평균$|\\Delta E|$ \\\\ \\hline")
    for c in COND:
        T.append("%s & %s & %s & %.3f \\\\" % (CLABEL[c].replace("_", "\\_"), pct(s_[c]["SA"]),
                                               pct(s_[c]["ER"]), s_[c]["mean_dE"] or 0))
    T.append("\\hline\\end{tabular}")
    with open(os.path.join(out, "results_tables.tex"), "w", encoding="utf-8") as f:
        f.write("\n".join(T) + "\n")

    print("n=%d → %s 에 figures/ · summary.json · results_macros.tex · results_tables.tex 생성" % (len(res), out))
    print("  SA: A %s%% | B_off %s%% | B_on %s%%  (McNemar A-Boff p=%s)" %
          (pct(s_["A"]["SA"]), pct(s_["B_off"]["SA"]), pct(s_["B_on"]["SA"]), pfmt(mc_ab["p"])))
    return summ


if __name__ == "__main__":
    generate()
