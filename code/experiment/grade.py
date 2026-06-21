# -*- coding: utf-8 -*-
"""채점: A/B 답 vs gold_Y (목표별 {E_ratio,P_full}). SA(τ)·|Δ|·과낙관.

grade_case(pred_goals, gold_goals, tau=0.05):
  목표는 label로 매칭. 케이스 SA = 모든 목표가 |ΔE_ratio|≤τ & |ΔP_full|≤τ.
  매칭 실패/결측 목표는 오답(SA=False). 과낙관 = 예측−정답(+면 낙관).
"""
TAU = 0.05


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def grade_case(pred_goals, gold_goals, tau=TAU):
    pred_goals = pred_goals or []
    per = []
    dEs, dPs = [], []
    case_sa = True
    for gg in gold_goals:
        lab = gg["label"]
        pg = next((p for p in pred_goals if p.get("label") == lab), None)
        pe = _num(pg.get("E_ratio")) if pg else None
        pp = _num(pg.get("P_full")) if pg else None
        if pe is None or pp is None:
            per.append({"label": lab, "matched": False, "SA": False})
            case_sa = False
            continue
        dE = abs(pe - gg["E_ratio"]); dP = abs(pp - gg["P_full"])
        sa = (dE <= tau) and (dP <= tau)
        per.append({"label": lab, "matched": True, "SA": sa,
                    "dE": dE, "dP": dP,
                    "over_E": pe - gg["E_ratio"], "over_P": pp - gg["P_full"]})
        dEs.append(dE); dPs.append(dP)
        case_sa = case_sa and sa
    mean_dE = sum(dEs) / len(dEs) if dEs else None
    mean_dP = sum(dPs) / len(dPs) if dPs else None
    return {"case_SA": case_sa, "goals": per, "mean_dE": mean_dE, "mean_dP": mean_dP}
