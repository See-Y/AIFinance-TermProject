# -*- coding: utf-8 -*-
"""DSL v3 노드 정의 (임베디드 파이썬 DSL의 '문법' = dataclass 시그니처).

이 파일이 단일 출처(single source of truth)다: 프롬프트 시그니처·검증 필드·did-you-mean
후보가 모두 여기서 introspection으로 파생된다(코드↔프롬프트 드리프트 방지).
주의: 이 dataclass들은 *해석*으로만 생성된다(컴파일러가 직접 빌드). LLM 코드를 실행하지 않는다.
"""
import dataclasses
from dataclasses import dataclass, field


@dataclass
class Profile:
    age: int
    income: int = None
    household_pct: int = None


@dataclass
class Wealth:
    start: int


@dataclass
class Goal:
    label: str
    target: int
    horizon: int
    priority: int
    flexible: bool = False


@dataclass
class Contribution:
    amount: int
    start: str = "+0m"
    end: str = None


@dataclass
class Inflow:
    label: str
    amount: int
    at: str = "+0m"


@dataclass
class Expense:
    label: str
    amount: int
    due: str = "+0m"


@dataclass
class RecurringExpense:
    label: str
    amount: int
    start: str = "+0m"
    end: str = None


@dataclass
class Account:
    product: str
    monthly: int
    start: str = "+0m"
    tier: str = "일반"


@dataclass
class MaxVol:
    pct: float


@dataclass
class NoStock:
    pass


@dataclass
class LiquidOnly:
    pass


@dataclass
class Plan:
    wealth: Wealth
    goals: list
    profile: Profile = None
    flows: list = field(default_factory=list)
    accounts: list = field(default_factory=list)
    risk: str = "mid"
    constraints: list = field(default_factory=list)


NODES = {c.__name__: c for c in [
    Plan, Profile, Wealth, Goal, Contribution, Inflow, Expense,
    RecurringExpense, Account, MaxVol, NoStock, LiquidOnly]}

# 금액 단위 헬퍼: 만(800) -> 8_000_000, 억(1) -> 100_000_000
UNIT_HELPERS = {"만": 10_000, "억": 100_000_000}

FLOW_NODES = {"Contribution", "Inflow", "Expense", "RecurringExpense"}
CONSTRAINT_NODES = {"MaxVol", "NoStock", "LiquidOnly"}


def field_names(cls):
    return [f.name for f in dataclasses.fields(cls)]


def required_fields(cls):
    out = []
    for f in dataclasses.fields(cls):
        if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING:
            out.append(f.name)
    return out


def signature(name):
    cls = NODES[name]
    parts = []
    for f in dataclasses.fields(cls):
        if f.default is not dataclasses.MISSING:
            parts.append("%s=%r" % (f.name, f.default))
        elif f.default_factory is not dataclasses.MISSING:
            parts.append("%s=[]" % f.name)
        else:
            parts.append(f.name)
    return "%s(%s)" % (name, ", ".join(parts))
