from dataclasses import dataclass
from typing import List, Optional, Any
import inspect
import json
import math


@dataclass
class TestType:
    id: str
    code: str
    name: str
    state: str


@dataclass
class Institution:
    id: Optional[str] = None
    code: Optional[str] = None
    name: Optional[str] = None


@dataclass
class User:
    id: str
    userIdentity: str
    firstName: str
    lastName: str
    middleName: Optional[str] = None


@dataclass
class Property:
    code: str
    name: str
    dataType: str
    value: Any = None
    valueType: Optional[str] = None
    required: Optional[bool] = None
    rangeMin: Any = None
    rangeMax: Any = None
    default: Optional[bool] = None


@dataclass
class Result:
    code: str
    name: str
    value: Any = None
    order: Optional[int] = None
    dataType: Optional[str] = None
    valueType: Optional[str] = None
    arrayDimensions: Optional[int] = None
    additional: Optional[bool] = None
    associateChild: Any = None


@dataclass
class SysInfo:
    cts: str
    mts: str
    rev: int


@dataclass
class TestRecordDataClass:
    # celý záznam o teste .json
    id: str
    state: str
    stateTs: str
    stateUserIdentity: str
    date: str
    testType: TestType
    institution: Institution
    user: User
    runNumber: str
    passed: bool
    problems: bool
    properties: List[Property]
    results: List[Result]
    cts: str
    sys: SysInfo
    defects: List[Any]
    comments: Optional[str]
    attachments: List[Any]
    components: List[Any]

    @classmethod
    def from_dict(cls, d: dict) -> "TestRecordDataClass":
        """Spracovanie slovníka na dátovú triedu."""
        return cls(
            id=d.get("id", ""),
            state=d.get("state", ""),
            stateTs=d.get("stateTs", ""),
            stateUserIdentity=d.get("stateUserIdentity", ""),
            date=d.get("date", ""),
            testType=TestType(**d.get("testType", {})),
            institution=Institution(**d.get("institution", {})),
            user=User(**d.get("user", {})),
            runNumber=d.get("runNumber", ""),
            passed=d.get("passed", False),
            problems=d.get("problems", False),
            properties=[Property(**p) for p in d.get("properties", [])],
            results=[Result(**r) for r in d.get("results", [])],
            cts=d.get("cts", ""),
            sys=SysInfo(**d.get("sys", {})),
            defects=d.get("defects", []),
            comments=d.get("comments"),
            attachments=d.get("attachments", []),
            components=d.get("components", [])
        )


class StatEstimator:
    """Odhad pre štatistické grafy (Wilsonov interval spoľahlivosti) – ľahko predefinovateľný."""

    @staticmethod
    def wilson_interval(prop, n, z=1.96):
        """
        Vráti (lower_pct, upper_pct) – dolnú a hornú hranicu Wilsonovho intervalu v % (0.0 .. 100.0).
        Ak n <= 0, vráti (0.0, 0.0).
        """
        if n <= 0:
            return 0.0, 0.0

        p = min(max(float(prop), 0.0), 1.0)
        z_val = float(z)
        z2 = z_val * z_val
        denom = 1.0 + z2 / n
        center = p + z2 / (2.0 * n)
        margin = z_val * math.sqrt(max(0.0, (p * (1.0 - p) / n) + (z2 / (4.0 * n * n))))

        lower = max(0.0, (center - margin) / denom) * 100.0
        upper = min(1.0, (center + margin) / denom) * 100.0
        return lower, upper

    @staticmethod
    def stat(prop, tot, inc, z=1.96, exclude_incomplete=True):
        """
        prop: podiel / pravdepodobnosť v rozsahu 0.0 .. 1.0
        tot: celkový počet testov danej metódy
        inc: počet neúplných testov
        Parametre za prvými tromi (napr. z, exclude_incomplete) sa automaticky
        registrujú v SETTINGS a dajú sa upravovať v Nastaveniach.
        """
        if tot <= 0:
            return 0.0

        n = max(0, tot - inc) if exclude_incomplete else tot
        if n <= 0:
            return 0.0

        lower, _ = StatEstimator.wilson_interval(prop, n, z=z)
        return lower


stat = StatEstimator.stat


def get_extra_stat_params() -> dict:
    """Vráti všetky parametre metódy stat() za prvými tromi (prop, tot, inc) a ich predvolené hodnoty."""
    fn = StatEstimator.stat
    sig = inspect.signature(fn)
    params = {}
    for idx, (name, param) in enumerate(sig.parameters.items()):
        if idx < 3:
            continue
        params[name] = None if param.default is inspect.Parameter.empty else param.default
    return params


if __name__ == "__main__":
    filepath = "20USE4L0000181_MODULE_IV_PS_V1_69e6484bb3d4daa62c98bca2.json"
    with open(filepath, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    record = TestRecordDataClass.from_dict(raw_data)
    print(record.results[0].value)