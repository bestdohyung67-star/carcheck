# 파일명: price_compare.py
# 프로젝트: 카체크(CarCheck) - ②가격비교 기능 (v1.9, 13주차: 판정 구간을 한 표로 통합해 price_level 추가 / 12주차: CSV 읽기 통일, 0원 시세 방지)
# 데이터 출처: Kaggle "Used Car Price Prediction Dataset" (used_cars.csv, 미국 시장 / USD 기준)
#
# [중요] 자동차365 첨부형 API는 개인 신청이 사실상 불가능하다고 확인되어(6주차 검토 보고서 참고),
# 이번 주는 Kaggle의 공개 중고차 데이터셋으로 '가격비교' 기능의 로직 자체를 구현·검증한다.
# 이 데이터셋은 미국 시장(USD, mile) 기준이므로, 7주차부터는 비교군 가격을 원/달러 환율로
# 원화 환산해 국내 사용자가 원화 광고가격을 그대로 입력할 수 있게 했다.
# 단, 환산값은 '미국 시세를 원화로 바꾼 값'이지 국내 시세 자체는 아니며,
# 추후 국내 데이터로 교체하는 것을 전제로 한다.

import math
import os
import re
import statistics

from data_files import DataFileError, read_csv_rows

# CSV 경로를 이 파일 위치 기준으로 고정 (어느 폴더에서 실행해도 찾을 수 있도록)
DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "used_cars.csv")

# [7주차] 국내 시장 기준으로 보기 위한 원/달러 환율 (기본값, 화면에서 수정 가능)
# 환율은 매일 변하므로 실행 시점의 매매기준율로 바꿔서 쓰는 것을 전제로 함
DEFAULT_USD_TO_KRW = 1490


def parse_price(text):
    """'$10,300' -> 10300"""
    return int(text.replace("$", "").replace(",", "").strip())


def parse_mileage(text):
    """'51,000 mi.' -> 51000"""
    return int(text.replace("mi.", "").replace(",", "").strip())


def load_dataset(path=DATA_PATH):
    """CSV를 읽어 가격·주행거리를 정수로 변환한 레코드 리스트로 반환"""
    # [12주차] 열 이름 확인을 행마다 하지 않고 파일을 읽을 때 한 번 확인 (BOM 때문에 0건이 되던 문제)
    rows = read_csv_rows(path, ["brand", "model", "model_year", "milage", "price", "accident"])
    records = []
    for row in rows:
        try:
            brand, model = fix_brand_model(row["brand"].strip(), row["model"].strip())
            records.append({
                "brand": brand,
                "model": model,
                "model_year": int(row["model_year"]),
                "mileage": parse_mileage(row["milage"]),
                "price": parse_price(row["price"]),
                "accident": row["accident"],
            })
        except (ValueError, AttributeError):
            continue  # 값 형식이 깨진 행만 건너뜀 (예외 처리)
    if not records:
        raise DataFileError(f"{os.path.basename(path)}에서 읽을 수 있는 매물이 0건입니다. 파일 내용을 확인해주세요.")
    return records


# 원본 CSV에서 두 단어짜리 브랜드가 잘려 저장된 경우 (예: brand='Land', model='Rover Range Rover Sport')
SPLIT_BRANDS = {"Alfa": "Romeo", "Aston": "Martin", "Land": "Rover"}

# 모델명 첫 단어만으로는 구분이 안 되는 경우(Tesla Model 3, Santa Fe 등)는 두 단어까지 사용
TWO_WORD_PREFIX = {"model", "santa", "land", "grand", "range", "new", "type", "flying"}
# 레인지로버는 세부 모델(스포츠/이보크/벨라)마다 가격대가 크게 달라 세 단어까지 구분
THREE_WORD_MODELS = {("range", "rover", "sport"), ("range", "rover", "evoque"), ("range", "rover", "velar")}


def fix_brand_model(brand, model):
    """'Land' + 'Rover Range Rover Sport' -> 'Land Rover' + 'Range Rover Sport'"""
    words = model.split()
    if brand in SPLIT_BRANDS and words and words[0] == SPLIT_BRANDS[brand]:
        return f"{brand} {words[0]}", " ".join(words[1:])
    return brand, model
MILE_TO_KM = 1.609


def base_model_name(model):
    """'Palisade SEL' -> 'Palisade', 'Model 3 Long Range' -> 'Model 3'"""
    words = model.split()
    if len(words) >= 3 and tuple(w.lower() for w in words[:3]) in THREE_WORD_MODELS:
        return " ".join(words[:3])
    if len(words) >= 2 and words[0].lower() in TWO_WORD_PREFIX:
        return " ".join(words[:2])
    return words[0] if words else model


def get_model_names(records, brand):
    """브랜드를 고르면 그 브랜드의 대표 모델명 목록을 매물 수가 많은 순으로 반환 (드롭다운용)"""
    counts = {}
    for r in records:
        if r["brand"] == brand:
            name = base_model_name(r["model"])
            counts[name] = counts.get(name, 0) + 1
    return sorted(counts, key=lambda n: (-counts[n], n))


def find_comparables(records, brand, model, year, year_range=2):
    """같은 브랜드 + 같은 대표 모델명 + 연식 ±year_range 범위의 매물만 추림"""
    brand, model = brand.strip().lower(), model.strip().lower()
    return [r for r in records
            if r["brand"].lower() == brand
            and base_model_name(r["model"]).lower() == model
            and abs(r["model_year"] - year) <= year_range]


# [13주차] 판정 구간을 한 표로 모음: 화면 문구(judge_price)와 체크리스트용 코드(price_level)가 같은 기준을 쓰도록
PRICE_LEVELS = [(-50, "suspect", "⚠️ 시세보다 지나치게 저렴 — 허위매물/상태 의심"),
                (-10, "cheap", "저렴한 편 (상태 확인 권장)"),
                (10, "fair", "적정가"),
                (30, "pricey", "다소 비쌈")]
VERY_PRICEY = ("very_pricey", "매우 비쌈")


def _price_level(diff_pct):
    for limit, code, text in PRICE_LEVELS:
        if diff_pct <= limit:
            return code, text
    return VERY_PRICEY


def judge_price(diff_pct):
    """시세 대비 가격차이(%)를 구간별 문구로 변환"""
    return _price_level(diff_pct)[1]


def price_level(diff_pct):
    """시세 대비 가격차이(%)를 구간 코드(suspect/cheap/fair/pricey/very_pricey)로 변환"""
    return _price_level(diff_pct)[0]


def usd_to_krw(usd, rate=DEFAULT_USD_TO_KRW):
    """달러 금액을 원화로 환산 (원 단위 정수)"""
    if rate <= 0:
        raise ValueError("환율은 0보다 커야 합니다.")
    return int(round(usd * rate))


# ==================================================
# [10주차] 연식 감가 보정
# 비교 매물의 연식이 내 차와 다르면, 연식 차이만큼 가격을 보정한 뒤 중앙값을 구한다.
# 감가율은 임의로 정하지 않고 데이터에서 직접 추정: 같은 모델끼리 비교했을 때
# 연식이 1년 다르면 log(가격)이 평균 얼마나 달라지는지(모델 내 기울기)를 구한다.
# ==================================================
_slope_cache = {}


def estimate_year_slope(records):
    """같은 브랜드·대표모델 안에서 연식 1년당 log(가격) 변화량 (모델별 평균을 뺀 뒤 기울기)"""
    key = id(records)
    if key in _slope_cache:
        return _slope_cache[key]
    groups = {}
    for r in records:
        groups.setdefault((r["brand"], base_model_name(r["model"])), []).append(r)
    num = den = 0.0
    for g in groups.values():
        if len(g) < 3 or len({r["model_year"] for r in g}) < 2:
            continue
        mean_y = statistics.mean(r["model_year"] for r in g)
        mean_p = statistics.mean(math.log(r["price"]) for r in g)
        for r in g:
            dx = r["model_year"] - mean_y
            num += dx * (math.log(r["price"]) - mean_p)
            den += dx * dx
    slope = num / den if den else 0.0
    _slope_cache[key] = slope
    return slope


def adjusted_price(record, target_year, slope):
    """매물 가격을 내 차 연식 기준으로 보정 (예: 3년 더 새 차면 3년치만큼 낮춤)"""
    return record["price"] * math.exp(slope * (target_year - record["model_year"]))


def median_price_usd(comparables, target_year, slope=0.0, adjust=True):
    prices = [adjusted_price(r, target_year, slope) if adjust else r["price"] for r in comparables]
    return statistics.median(prices)


# ==================================================
# [11주차] 국내 차명으로 해외 시세 데이터의 같은 모델 찾기
# 화면에서 차를 한 번만 고르게 하려고, 국내 차명(예: '팰리세이드(PALISADE)')을
# Kaggle 데이터의 (브랜드, 대표모델)로 연결한다. 못 찾으면 None → 시세는 사용자가 직접 입력.
# ==================================================
KR_BRANDS = ("Hyundai", "Kia", "Genesis")
IMPORT_PREFIX = {"MERCEDES-BENZ": "Mercedes-Benz", "BMW": "BMW", "AUDI": "Audi", "LEXUS": "Lexus",
                 "렉서스": "Lexus", "TESLA": "Tesla", "VOLVO": "Volvo", "PORSCHE": "Porsche", "TOYOTA": "Toyota",
                 "HONDA": "Honda", "CHEVROLET": "Chevrolet", "FORD": "Ford", "JEEP": "Jeep", "MINI": "MINI",
                 "LAND ROVER": "Land Rover", "MODEL ": "Tesla"}
VARIANT_WORDS = ("하이브리드", "HYBRID", "일렉트릭", "ELECTRIC")


def _norm(text):
    """괄호 속 내용·공백·하이픈 제거 후 대문자 ('아반떼(AVANTE)' -> '아반떼')"""
    return re.sub(r"[\s\-]", "", re.sub(r"\(.*?\)", "", str(text))).upper()


def _inner(text):
    """괄호 속 내용만 ('옵티마(K5)' -> 'K5')"""
    m = re.search(r"\((.*?)\)", str(text))
    return re.sub(r"[\s\-]", "", m.group(1)).upper() if m else ""


def find_us_model(records, kr_name, ko_name_func):
    """국내 차명 -> (브랜드, 대표모델) 또는 None. ko_name_func는 car_names_ko.model_ko"""
    upper = str(kr_name).upper()
    prefix = next((k for k in IMPORT_PREFIX if upper.startswith(k)), None)
    brands = [IMPORT_PREFIX[prefix]] if prefix else list(KR_BRANDS)
    rest = upper[len(prefix):] if prefix and prefix != "MODEL " else upper
    for w in VARIANT_WORDS:                       # '쏘렌토 하이브리드' -> '쏘렌토' (같은 모델로 비교)
        rest = rest.replace(w, "")
    wanted = {k for k in (_norm(rest), _inner(rest)) if k}
    candidates = [(b, m) for b in brands for m in get_model_names(records, b)]
    for brand, model in candidates:               # 1순위: 영문 모델명이 그대로 같은 경우 (K5 -> Kia K5)
        if _norm(model) in wanted:
            return brand, model
    for brand, model in candidates:               # 2순위: 한국어 표시명으로 연결 (아반떼 -> Elantra)
        ko = ko_name_func(brand, model)
        if wanted & {k for k in (_norm(ko), _inner(ko)) if k}:
            return brand, model
    return None


def get_market_info(records, brand, model_keyword, year,
                    rate=DEFAULT_USD_TO_KRW, year_ranges=(2, 4), min_sample=3, adjust_year=True):
    """구매비용계산 자동입력용: 비교군의 원화 시세 중앙값과 주행거리 중앙값(km), 추정 차종을 반환
    [9주차] 연식 ±2년에서 매물이 부족하면 ±4년까지 넓혀서 다시 찾는다."""
    comparables, used_range = [], year_ranges[0]
    for yr in year_ranges:
        comparables = find_comparables(records, brand, model_keyword, year, yr)
        used_range = yr
        if len(comparables) >= min_sample:
            break
    if len(comparables) < min_sample:
        return {
            "status": "insufficient_data",
            "sample_count": len(comparables),
            "message": f"연식 ±{used_range}년까지 넓혀도 비교 가능한 매물이 {len(comparables)}건뿐이라 "
                       f"시세를 추정하기 어렵습니다. (최소 {min_sample}건 필요) 차량가격을 직접 입력해주세요.",
        }
    slope = estimate_year_slope(records) if adjust_year else 0.0
    prices_krw = [usd_to_krw(adjusted_price(r, year, slope), rate) for r in comparables]
    mileages_km = [int(r["mileage"] * MILE_TO_KM) for r in comparables]
    return {
        "status": "ok",
        "sample_count": len(comparables),
        "year_range": used_range,
        "expanded": used_range != year_ranges[0],
        "year_adjusted": adjust_year,
        "annual_depreciation_pct": round((1 - math.exp(-slope)) * 100, 1),
        "rate": rate,
        "median_price_krw": int(statistics.median(prices_krw)),
        "min_price_krw": min(prices_krw),
        "max_price_krw": max(prices_krw),
        "median_mileage_km": int(statistics.median(mileages_km)),
    }


def price_diff_pct(user_price_krw, median_price_krw):
    """입력 가격이 시세 중앙값보다 몇 % 높은지/낮은지"""
    if median_price_krw <= 0:   # [12주차] 0원 시세로 나누면 ZeroDivisionError가 나던 문제
        raise ValueError("비교할 시세는 0원보다 커야 합니다.")
    return round((user_price_krw - median_price_krw) / median_price_krw * 100, 1)


if __name__ == "__main__":
    data = load_dataset()
    print(f"데이터 {len(data)}건 로드 완료\n")
    for brand, model, year, ad_price in [("Hyundai", "Palisade", 2021, 50000000),
                                         ("Hyundai", "Elantra", 2019, 15000000)]:
        info = get_market_info(data, brand, model, year)
        print(f"[{brand} {model} {year}] {info.get('message') or ''}")
        if info["status"] == "ok":
            diff = price_diff_pct(ad_price, info["median_price_krw"])
            print(f"  시세 {info['median_price_krw']:,}원 (연식 ±{info['year_range']}년, {info['sample_count']}건)"
                  f" / 광고가 {ad_price:,}원 -> {judge_price(diff)} ({diff:+}%)")
