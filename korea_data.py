# 파일명: korea_data.py
# 프로젝트: 카체크(CarCheck) - 국내 공공데이터 연동 (10주차)
#
# 1) kr_car_specs.csv   : 제주특별자치도_차량별자동차등록대수정보(2024.05, 42만여 대)를 차명별로 요약한 국내 제원표
#                         → 배기량·연료·차종종별(승용/승합/화물)·차종분류(경형/소형/중형/대형)로 카체크 차종을 판별
# 2) kr_standard_price.csv : 서울시 「2026년 차량 시가표준액표 1」(행정안전부 기준) PDF에서 추출한 형식별 기준가격을
#                         차명별로 묶은 표 (최소·중앙·최대, 단위 천원)
#    시가표준액 = 기준가격 × 경과연수별 잔가율 (천원 이하 절사)  ← 같은 PDF의 비영업용 잔가율표 사용
#
# 원본 파일에서 두 CSV를 다시 만드는 과정은 build_korea_data.py 참고.

import datetime
import os
import re

from data_files import read_csv_rows

_DIR = os.path.dirname(os.path.abspath(__file__))
SPECS_PATH = os.path.join(_DIR, "kr_car_specs.csv")
PRICE_PATH = os.path.join(_DIR, "kr_standard_price.csv")

# 「2026년 차량 시가표준액표」 비영업용 경과연수별 잔가율 (인덱스 = 경과연수, 0 = 1년 미만, 20년 이후는 20년 값)
RESIDUAL = {
    "승용_국산": [0.826, 0.725, 0.614, 0.518, 0.437, 0.368, 0.311, 0.262, 0.221, 0.186, 0.157,
                0.132, 0.112, 0.094, 0.079, 0.067, 0.063, 0.060, 0.057, 0.053, 0.050],
    "승용_외산": [0.842, 0.729, 0.605, 0.500, 0.412, 0.340, 0.281, 0.232, 0.172, 0.142, 0.117,
                0.097, 0.080, 0.066, 0.054, 0.050, 0.048, 0.046, 0.044, 0.042, 0.040],
    "승합": [0.810, 0.726, 0.609, 0.510, 0.426, 0.357, 0.298, 0.250, 0.215, 0.184, 0.157,
           0.134, 0.113, 0.096, 0.081, 0.067, 0.058, 0.056, 0.054, 0.052, 0.050],
}

# 데이터에 좌석 수가 없어, 국내에서 7~10인승으로 팔리는 대표 차명은 직접 지정
SEVEN_SEAT_NAMES = ("카니발", "스타리아", "팰리세이드", "투리스모")


def name_key(name):
    """'팰리세이드(PALISADE)' -> '팰리세이드' (괄호 속 영문·공백 제거, 대문자)"""
    return re.sub(r"\s+", "", re.sub(r"\(.*?\)", "", str(name))).upper()


def load_specs(path=SPECS_PATH):
    """차명별 제원 목록 (등록대수가 많은 순)"""
    rows = read_csv_rows(path, ["차명", "등록대수", "대표배기량", "대표연료", "차종종별", "차종분류", "대표등록현황", "시가표준액키"])
    for r in rows:
        r["등록대수"] = int(r["등록대수"])
        r["대표배기량"] = int(float(r["대표배기량"])) if r["대표배기량"] else 0
    return rows


def load_prices(path=PRICE_PATH):
    """시가표준액표 키 -> 기준가격 정보"""
    out = {}
    for r in read_csv_rows(path, ["키", "차명", "차종", "국산여부", "형식수", "기준가격_최소_천원", "기준가격_중앙_천원", "기준가격_최대_천원"]):
        for col in ("형식수", "기준가격_최소_천원", "기준가격_중앙_천원", "기준가격_최대_천원"):
            r[col] = int(r[col])
        out.setdefault(r["키"], r)
    return out


def _seats_from_status(status):
    """'승합일반 15인 이하' -> 15"""
    m = re.search(r"(\d+)인", status or "")
    return int(m.group(1)) if m else None


def category_for(spec):
    """국내 제원 -> 카체크 차종(chagap_calculator.CAR_WEIGHTS의 키), 근거, 신뢰도"""
    kind, size = spec["차종종별"], spec["차종분류"]
    fuel, cc = spec["대표연료"], spec["대표배기량"]
    electric = fuel in ("전기", "수소")
    if kind == "화물":
        return ("화물 전기차" if electric else "화물차"), f"차종종별 화물 · 연료 {fuel}", "높음"
    if kind == "승합":
        seats = _seats_from_status(spec["대표등록현황"])
        if seats is None or seats <= 15:
            return "승합 / 소형 11~15인승", f"승합 · {spec['대표등록현황']}", "높음"
        if seats <= 35:
            return "승합 / 중형 16~35인승", f"승합 · {spec['대표등록현황']}", "높음"
        return "승합 / 대형 36인승 이상", f"승합 · {spec['대표등록현황']}", "높음"
    if kind != "승용":
        return None, f"차종종별 {kind}(카체크 계산 대상 아님)", None
    if electric:
        return "승용 전기/수소차", f"연료 {fuel}", "높음"
    if size == "경형":
        return "경차 / 1,000cc 미만", f"차종분류 경형 · {cc}cc", "높음"
    if any(n in spec["차명"] for n in SEVEN_SEAT_NAMES):
        return "승용 / 소형 7~10인승 미만", "7~10인승 대표 차명(좌석 수는 데이터에 없음)", "중간"
    if cc < 1600:
        cat = "승용 / 1,000~1,600cc 미만"
    elif cc < 2000:
        cat = "승용 / 1,600~2,000cc 미만"
    else:
        cat = "승용 / 2,000cc 이상"
    return cat, f"대표 배기량 {cc:,}cc · 연료 {fuel}", "높음"


def residual_rate(kind, origin, maker_year, base_year=None):
    """경과연수별 잔가율 (2026년 제작 → 1년 미만, 2025년 제작 → 1년 ...)"""
    base_year = base_year or datetime.date.today().year
    elapsed = min(max(0, base_year - int(maker_year)), 20)
    table = RESIDUAL["승합"] if kind == "승합" else RESIDUAL["승용_외산" if origin == "외산" else "승용_국산"]
    return table[elapsed], elapsed


def estimate_standard_price(price_info, maker_year, base_year=None):
    """기준가격(최소·중앙·최대) × 잔가율 → 시가표준액 추정 (원, 천원 이하 절사)"""
    rate, elapsed = residual_rate(price_info["차종"], price_info["국산여부"], maker_year, base_year)
    calc = lambda thousand: int(thousand * rate) * 1000      # 천원 단위에서 절사
    return {
        "min": calc(price_info["기준가격_최소_천원"]),
        "median": calc(price_info["기준가격_중앙_천원"]),
        "max": calc(price_info["기준가격_최대_천원"]),
        "rate": rate, "elapsed": elapsed, "forms": price_info["형식수"],
    }


def lookup(car_name, maker_year, specs=None, prices=None, base_year=None):
    """국내 차명 하나로 차종 판별 + 시가표준액 추정을 한 번에"""
    specs = specs if specs is not None else load_specs()
    prices = prices if prices is not None else load_prices()
    spec = next((s for s in specs if s["차명"] == car_name), None)
    if spec is None:
        raise ValueError(f"국내 제원 데이터에 없는 차명입니다: {car_name}")
    category, reason, confidence = category_for(spec)
    info = prices.get(spec["시가표준액키"]) if spec["시가표준액키"] else None
    std = estimate_standard_price(info, maker_year, base_year) if info else None
    return {"spec": spec, "category": category, "reason": reason, "confidence": confidence,
            "standard_price": std, "price_name": info["차명"] if info else None}


if __name__ == "__main__":
    specs, prices = load_specs(), load_prices()
    print(f"국내 차명 {len(specs):,}개 / 시가표준액 차명 {len(prices):,}개\n")
    for name, year in [("아반떼(AVANTE)", 2021), ("레이", 2022), ("팰리세이드(PALISADE)", 2021),
                       ("아이오닉5 (IONIQ5)", 2022), ("포터Ⅱ (PORTERⅡ)", 2020)]:
        r = lookup(name, year, specs, prices)
        std = r["standard_price"]
        std_txt = (f"시가표준액 약 {std['median']:,}원 (범위 {std['min']:,}~{std['max']:,}원, 잔가율 {std['rate']})"
                   if std else "시가표준액표에 없음")
        print(f"{name} {year}년식 -> {r['category']} ({r['reason']}, {r['confidence']}) / {std_txt}")
