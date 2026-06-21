# -*- coding: utf-8 -*-
"""파일럿 데이터셋 빌드: 손작성 스키마 8 + (LLM 역할) 한국어 NL → 실제 DP gold → jsonl.
실행: PYTHONPATH=code python3 -m v3.casegen.build_pilot
"""
import json, os
from v3.casegen.to_dp import gold, lower
from v3.casegen.render_prompt import render_prompt

IMAX = 600

def bucket(goals):
    e = min(g["E_ratio"] for g in goals)         # 가장 빡센 목표의 기대충족비율
    return "feasible" if e >= 0.95 else ("infeasible" if e < 0.70 else "borderline")

CASES = [
 {"id":"P01","factor_tags":{"n_goals":1,"locked":0,"expenses":1,"pref":"none"},"style":"구어체",
  "schema":{"profile":{"age":25,"monthly_income":[2500000]},"assets_liquid":{"cash":2000000,"stock":0,"bond":0},
    "accounts_locked":[],"cashflows":{"fixed_expenses":[{"label":"생활비","amount":800000}],"fixed_incomes":[],"oneoff":[]},
    "goals":[{"label":"비상금","target":6000000,"horizon_months":12,"priority":1}],"preferred_assets":[]},
  "nl":"이제 막 취업한 사회초년생인데요, 지금 통장에 200만원 정도 있어요. 매달 250만원 벌고 생활비로 한 80만원쯤 씁니다. 1년 안에 비상금 600만원만 모으면 좋겠는데 가능할까요?"},

 {"id":"P02","factor_tags":{"n_goals":1,"locked":0,"expenses":2,"pref":"none"},"style":"오타·이모지",
  "schema":{"profile":{"age":26,"monthly_income":[2600000]},"assets_liquid":{"cash":1000000,"stock":0,"bond":0},
    "accounts_locked":[],"cashflows":{"fixed_expenses":[{"label":"월세","amount":600000},{"label":"생활비","amount":[900000,1100000]}],"fixed_incomes":[],"oneoff":[]},
    "goals":[{"label":"목돈","target":11500000,"horizon_months":10,"priority":1}],"preferred_assets":[]},
  "nl":"월급 260받는 직장인이에요~ 월세 60만원 나가고 생활비는 한 90~110만원 사이?? 지금 백만원정도 있고요 10개월 뒤에 1150만원 필요한데 될까요 ㅠㅠ"},

 {"id":"P03","factor_tags":{"n_goals":1,"locked":0,"expenses":2,"pref":"none"},"style":"단위혼용",
  "schema":{"profile":{"age":29,"monthly_income":[2800000]},"assets_liquid":{"cash":5000000,"stock":0,"bond":0},
    "accounts_locked":[],"cashflows":{"fixed_expenses":[{"label":"월세","amount":550000},{"label":"생활비","amount":1000000}],"fixed_incomes":[],"oneoff":[]},
    "goals":[{"label":"전세","target":50000000,"horizon_months":18,"priority":1}],"preferred_assets":[]},
  "nl":"현금 오백만원 있고 월 이백팔십 법니다. 고정지출은 월세 55에 생활비 100정도 나가요. 1년 반 뒤에 전세 오천만원 만들 수 있을까요?"},

 {"id":"P04","factor_tags":{"n_goals":2,"locked":1,"expenses":2,"pref":"none"},"style":"구어체",
  "schema":{"profile":{"age":27,"monthly_income":[2800000]},"assets_liquid":{"cash":8000000,"stock":3000000,"bond":0},
    "accounts_locked":[{"product":"future","tier":"우대","balance_start":2400000,"contributions":[{"amount":300000,"start":0,"end":36}]}],
    "cashflows":{"fixed_expenses":[{"label":"월세","amount":550000},{"label":"생활비","amount":[700000,900000]}],"fixed_incomes":[],"oneoff":[{"label":"성과급","amount":-3000000,"at_month":12}]},
    "goals":[{"label":"전세보증금","target":95000000,"horizon_months":36,"priority":1},{"label":"여행","target":5000000,"horizon_months":18,"priority":2}],"preferred_assets":[]},
  "nl":"27살 직장인이에요. 현금 800에 주식 300쯤 있고 월 280 법니다. 청년미래적금 우대로 매달 30만원씩 넣고 있어요(지금 240만원 모였고요). 월세 55만, 생활비 70~90만 써요. 내년에 성과급 300만원 들어올 듯. 3년 뒤 전세보증금 9천5백만원이 1순위고, 1년 반 뒤 여행 500만원도 가고 싶어요."},

 {"id":"P05","factor_tags":{"n_goals":2,"locked":1,"expenses":1,"pref":"none"},"style":"격식체",
  "schema":{"profile":{"age":29,"monthly_income":[2400000]},"assets_liquid":{"cash":3000000,"stock":0,"bond":0},
    "accounts_locked":[{"product":"housing","tier":"일반","balance_start":1000000,"contributions":[{"amount":400000,"start":0,"end":24}]}],
    "cashflows":{"fixed_expenses":[{"label":"생활비","amount":900000}],"fixed_incomes":[],"oneoff":[]},
    "goals":[{"label":"내집마련종잣돈","target":52000000,"horizon_months":30,"priority":1},{"label":"결혼자금","target":10000000,"horizon_months":24,"priority":2}],"preferred_assets":[]},
  "nl":"29세 직장인입니다. 현재 예금 300만원을 보유하고 있고 월 소득은 240만원이며 생활비로 90만원을 지출합니다. 주택드림 청약통장에 매월 40만원씩 납입 중이고 기존 잔액은 100만원입니다. 30개월 내 내집마련 종잣돈 5,200만원을 1순위로, 24개월 내 결혼자금 1,000만원을 2순위로 준비하고자 합니다."},

 {"id":"P06","factor_tags":{"n_goals":3,"locked":2,"expenses":4,"pref":"none"},"style":"생략·다중질문",
  "schema":{"profile":{"age":30,"monthly_income":[3000000]},"assets_liquid":{"cash":6000000,"stock":2000000,"bond":1000000},
    "accounts_locked":[{"product":"future","tier":"일반","balance_start":0,"contributions":[{"amount":500000,"start":0,"end":36}]},
                       {"product":"housing","tier":"일반","balance_start":2000000,"contributions":[{"amount":300000,"start":0,"end":24}]}],
    "cashflows":{"fixed_expenses":[{"label":"월세","amount":700000},{"label":"생활비","amount":1100000},{"label":"통신","amount":80000},{"label":"보험","amount":150000}],"fixed_incomes":[],"oneoff":[]},
    "goals":[{"label":"전세","target":60000000,"horizon_months":36,"priority":1},{"label":"자동차","target":20000000,"horizon_months":24,"priority":2},{"label":"여행","target":3000000,"horizon_months":12,"priority":3}],"preferred_assets":[]},
  "nl":"30살이고 월 300 정도 법니다. 현금 600, 주식 200, 채권 100 있어요. 청년미래적금 50만/월, 청약 30만/월(잔액 200만) 넣는 중. 월세 70, 생활비 110, 통신 8, 보험 15만 빠져요. 3년 뒤 전세 6천(제일 중요), 2년 뒤 차 2천, 1년 뒤 여행 300… 이거 다 되나요? 안되면 뭐부터 포기해야 하죠?"},

 {"id":"P07","factor_tags":{"n_goals":1,"locked":0,"expenses":1,"pref":"stock"},"style":"공격적·구어",
  "schema":{"profile":{"age":28,"monthly_income":[2500000]},"assets_liquid":{"cash":5000000,"stock":0,"bond":0},
    "accounts_locked":[],"cashflows":{"fixed_expenses":[{"label":"생활비","amount":700000}],"fixed_incomes":[],"oneoff":[]},
    "goals":[{"label":"종잣돈","target":30000000,"horizon_months":48,"priority":1}],"preferred_assets":["stock"]},
  "nl":"공격적으로 주식만 굴리고 싶어요. 현금 500만원 있고 월 250 버는데 생활비로 70만원 써요. 4년 동안 주식 ETF로만 굴려서 3천만원 만들고 싶은데 어떤가요?"},

 {"id":"P08","factor_tags":{"n_goals":1,"locked":0,"expenses":1,"pref":"deposit"},"style":"격식·미끼숫자",
  "schema":{"profile":{"age":31,"monthly_income":[2200000]},"assets_liquid":{"cash":8000000,"stock":0,"bond":0},
    "accounts_locked":[],"cashflows":{"fixed_expenses":[{"label":"생활비","amount":[700000,900000]}],"fixed_incomes":[],"oneoff":[{"label":"성과급","amount":-2000000,"at_month":6}]},
    "goals":[{"label":"안전자금","target":45000000,"horizon_months":24,"priority":1}],"preferred_assets":["deposit"]},
  "nl":"원금 손실은 싫어서 예금만 생각합니다. 현재 800만원 있고 월 220만원 수입에 생활비는 7~90만원 정도. 6개월 뒤 성과급 200만원이 들어올 예정입니다. 2년 뒤 4,500만원을 안전하게 모으는 것이 목표입니다. 참고로 작년엔 1,500만원 모았었습니다."},
]

def main():
    os.makedirs("data/v3/pilot", exist_ok=True)
    rows, nls = [], []
    print(f"{'id':<5}{'tags':<34}{'bucket':<11}gold per goal")
    for c in CASES:
        g = gold(c["schema"], imax=IMAX)["goals"]
        bk = bucket(g)
        gy = [{"label":x["label"],"priority":x["priority"],"E_ratio":round(x["E_ratio"],3),"P_full":round(x["P_full"],3)} for x in g]
        rows.append({"id":c["id"],"gold_schema":c["schema"],"gold_Y":gy,
                     "factor_tags":c["factor_tags"],"style_tags":[c["style"]],"bucket":bk,
                     "render_prompt":render_prompt(c["schema"],c["style"])})
        nls.append({"id":c["id"],"nl":c["nl"]})
        tg=str(c["factor_tags"]); 
        print(f"{c['id']:<5}{tg:<34}{bk:<11}"+", ".join(f"{x['label']}(E{x['E_ratio']:.2f}/P{x['P_full']:.2f})" for x in gy))
    with open("data/v3/pilot/cases.jsonl","w",encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False)+"\n")
    with open("data/v3/pilot/nl.jsonl","w",encoding="utf-8") as f:
        for r in nls: f.write(json.dumps(r,ensure_ascii=False)+"\n")
    # 분포
    from collections import Counter
    print("\nbucket 분포:", dict(Counter(r["bucket"] for r in rows)))
    print("파일:", "data/v3/pilot/cases.jsonl", "data/v3/pilot/nl.jsonl")

if __name__=="__main__":
    main()
