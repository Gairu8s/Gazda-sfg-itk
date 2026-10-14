from dataclasses import dataclass, field
from typing import List, Optional, Any
import json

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

#toto nie je až tak dôležité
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

#nie je pre mňa dôležité 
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
    #celý záznam o teste .json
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

# Príklad použitia dátovej triedy
if __name__ == "__main__":
    filepath = "20USE4L0000181_MODULE_IV_PS_V1_69e6484bb3d4daa62c98bca2.json"
    with open(filepath, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
        
    record = TestRecordDataClass.from_dict(raw_data)
    print(record.results[0].value)