# 파일명: chagap_calculator.py
# 프로젝트: 카체크(CarCheck) - 중고차 실지출 총필요자금 구간 추정기 (v5.3, 11주차)
# v5.2 변경: 보험다모아 실제 조회(9개 보험사 × 5회)로 보험료 구간과 마일리지 할인율을 다시 정함
# v5.3 변경: 콘솔 입력·출력 코드를 console_app.py로 분리 → 이 파일은 계산과 검증만 담당
# v5.1 변경: 만 18세 미만·0원 입력 차단, 시가표준액·보험플랜 검증을 validate_inputs로 통합,
#           콘솔에서 차종을 번호로 선택, 오류 메시지 한국어화, 미사용 코드 제거

# ==================================================
# 0. 요율 / 설정값
# ==================================================
RATES = {
    "dealer_fee": {"수도권": 440000, "지방": 330000},
    "transfer_misc_fee": 50000,
    "perf_ins": {"base": 50000, "mid_add": 50000, "high_add": 100000},
    "perf_mid": {"mileage": 50000, "age": 5},
    "perf_high": {"mileage": 100000, "age": 10},
}

# [핵심] 차종별 위험 가중치 (낮은 순서대로 정렬됨)
# UI 파일(app.py)에서 이 딕셔너리의 키값을 불러오면 자동으로 이 순서대로 드롭다운이 구성됩니다.
CAR_WEIGHTS = {
    "경차 / 1,000cc 미만": 0.90,           # 가장 저렴 (부품비 저렴, 세제 혜택)
    "승용 / 1,000~1,600cc 미만": 0.95,     # 소형/준중형
    "승용 / 1,600~2,000cc 미만": 1.00,     # 표준 기준점 (중형 세단)
    "승용 / 소형 7~10인승 미만": 1.05,     # 중형 SUV, 카니발 9인승 등
    "승용 / 2,000cc 이상": 1.10,           # 대형 세단 (수리비 증가)
    "승합 / 소형 11~15인승": 1.15,         # 탑승객 상해 책임 증가
    "승용 전기/수소차": 1.20,              # 고가 배터리 수리비 리스크
    "승합 / 중형 16~35인승": 1.25,         # 다수 승객 탑승 (버스류)
    "화물차": 1.30,                        # 대형 사고 및 긴 주행거리 리스크
    "승합 / 대형 36인승 이상": 1.40,       # 대형 버스 (막대한 대인 책임)
    "화물 전기차": 1.45                    # 화물차 리스크 + 고가 배터리 리스크
}

INSURANCE_QUOTE = {
    "대인Ⅰ": 1146140,
    "대인Ⅱ(무한)": 2100240,
    "대물(2천)": 1892990,
    "대물(2억)": 2736150,
    "자기신체": 32090,
    "무보험차": 55130,
    "긴급출동": 42380,
}
QUOTE_CAR_VALUE = 4570000
SELF_DAMAGE_QUOTE = 1345930
SELF_DAMAGE_RATE = SELF_DAMAGE_QUOTE / QUOTE_CAR_VALUE
QUOTE_PROFILE_WEIGHT = 2.16

PLANS = {
    "최소":   ["대인Ⅰ", "대물(2천)", "자기신체", "무보험차", "긴급출동"],
    "표준":   ["대인Ⅰ", "대인Ⅱ(무한)", "대물(2억)", "자기신체", "무보험차", "긴급출동"],
    "풀커버": ["대인Ⅰ", "대인Ⅱ(무한)", "대물(2억)", "자기신체", "무보험차", "긴급출동", "자차"],
}
# [10주차] 보험료 구간: 예전에는 ±10%로 임의로 정했으나, 보험다모아 실제 조회 5회(K5·만 19세·최소 담보,
# 9개사 중 이상치 AXA 제외)에서 '가장 싼 보험사'는 중간값보다 평균 16% 낮고, '가장 비싼 보험사'는 56% 높았다.
INS_RANGE = {"low": -0.16, "high": 0.56}

# [10주차] 마일리지 특약: 같은 조건에서 연간주행거리만 바꿔 조회한 보험료를 15,000km 대비 비율로 정리 (9개사 중간값)
# 3,000km 0.700 / 10,000km 0.876 / 15,000km 1.000 → 사이 값은 직선으로 보간, 15,000km 이상·미가입은 할인 없음
MILEAGE_POINTS = [(3000, 0.700), (10000, 0.876), (15000, 1.000)]

LIMITS = {
    "car_price": (1, 500000000),     # 0원 차량은 계산 의미가 없으므로 1원 이상
    "base_price": (0, 500000000),    # 0 = 모름
    "mileage": (0, 1000000),
    "car_age": (0, 40),
    "driver_age": (18, 100),         # 운전면허 취득 가능 연령(만 18세) 이상
    "driver_exp": (0, 82),
    "annual_km": (0, 100000),        # 0 = 마일리지 특약 미가입
}

# 오류 메시지에 변수명 대신 보여줄 한국어 이름
LABELS = {
    "car_price": "차량 가격", "base_price": "시가표준액", "mileage": "주행거리",
    "car_age": "연식(경과 년수)", "driver_age": "운전자 만 나이", "driver_exp": "운전 경력", "annual_km": "연간 예상 주행거리",
}

# ==================================================
# 2. 세부 계산 함수
# ==================================================
def calc_registration_tax(car_price, car_category, base_price=0):
    """문자열 분석을 통한 자동 세율 지정 및 세금 감면 적용 로직"""
    taxable = max(car_price, base_price)
    
    # 1. 세율 판별 (지방세법 기준)
    if "경차" in car_category:
        rate = 0.04  # 경차 4%
    elif "승합" in car_category or "화물" in car_category:
        rate = 0.05  # 승합 및 화물 5%
    else:
        rate = 0.07  # 일반 승용 7%
        
    tax = int(taxable * rate)
    
    # 2. 법정 감면 한도 적용
    if "경차" in car_category:
        tax = max(0, tax - 750000)  # 경차 취득세 최대 75만 원 감면
    elif "전기" in car_category or "수소" in car_category:
        tax = max(0, tax - 1400000) # 친환경차 취득세 최대 140만 원 감면
        
    return tax

def calc_perf_insurance(mileage, car_age):
    p = RATES["perf_ins"]
    if mileage > RATES["perf_high"]["mileage"] or car_age > RATES["perf_high"]["age"]:
        return p["base"] + p["high_add"]
    if mileage > RATES["perf_mid"]["mileage"] or car_age > RATES["perf_mid"]["age"]:
        return p["base"] + p["mid_add"]
    return p["base"]

# [10주차] 보험료 요소별 검증 현황
#   검증 완료 : 기준 보험료(보험다모아 9개사 중간값과 0.8% 차이), 보험사 간 차이(INS_RANGE), 마일리지 할인(MILEAGE_POINTS)
#   미검증    : 나이·경력·사고이력·차종 가중치 → 보험다모아는 본인 인증으로만 조회돼 다른 나이 조건을 확인할 수 없음.
#              공개 자료에서 보험사별 연령·경력 요율표는 찾지 못했고, 아래 언론 보도의 대략적 경향과만 비교함
#              - '26세 이상 한정'은 전 연령 대비 최대 약 30% 할인 (2002년 자료) ↔ 이 모델: 19세 1.8 → 26~29세 1.2 (약 33% 낮음)
#              - 첫 가입자는 3년 무사고보다 최고 약 40% 비쌈 (2003년 보도) ↔ 이 모델: 경력 0년 1.2 → 3~4년 0.85 (약 29% 낮음)
#              자료가 오래되고 보험사별 수치가 아니어서 '방향과 크기가 크게 어긋나지 않는다' 정도만 확인한 상태
def get_insurance_weight(driver_age, driver_exp, has_accident, car_category):
    """운전자 연령, 경력, 사고 이력 및 차종별 위험 가중치 동시 반영"""
    
    # 1. 나이 가중치 (40~50대 최저점 U자 곡선 반영)
    if driver_age < 24: age_w = 1.8
    elif driver_age < 26: age_w = 1.5
    elif driver_age < 30: age_w = 1.2
    elif driver_age < 40: age_w = 1.0
    elif driver_age < 60: age_w = 0.8
    elif driver_age < 70: age_w = 1.0
    else: age_w = 1.2

    # 2. 경력 가중치 (장기 무사고 혜택 극대화)
    if driver_exp == 0: exp_w = 1.2
    elif driver_exp < 3: exp_w = 1.0
    elif driver_exp < 5: exp_w = 0.85
    elif driver_exp < 10: exp_w = 0.6
    else: exp_w = 0.4

    # 3. 사고 이력 가중치
    acc_w = 1.3 if has_accident == "Y" else 1.0
    
    # 4. 차종별 가중치 적용
    car_w = CAR_WEIGHTS.get(car_category, 1.0)
    
    return round(age_w * exp_w * acc_w * car_w, 3)

def calc_insurance(car_price, weight, plan):
    ratio = weight / QUOTE_PROFILE_WEIGHT
    items = {}
    for name in PLANS[plan]:
        base = car_price * SELF_DAMAGE_RATE if name == "자차" else INSURANCE_QUOTE[name]
        items[name] = round(base * ratio)
    return items, sum(items.values())

def mileage_factor(annual_km):
    """연간 주행거리 → 보험료 배율 (0이면 마일리지 특약 미가입으로 보고 1.0)"""
    if not annual_km:
        return 1.0
    points = MILEAGE_POINTS
    if annual_km <= points[0][0]:
        return points[0][1]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if annual_km <= x2:
            return round(y1 + (y2 - y1) * (annual_km - x1) / (x2 - x1), 3)
    return points[-1][1]

# ==================================================
# 3. 통합 계산 엔진
# ==================================================
def validate_inputs(car_price, region, mileage, car_age,
                    driver_age, driver_exp, has_accident, car_category,
                    base_price=0, plan="표준", annual_km=0):
    """모든 입력 검증을 이 함수 한곳에서 처리 (문제가 있으면 ValueError)"""
    if region not in RATES["dealer_fee"]:
        raise ValueError("지역은 '수도권' 또는 '지방'이어야 합니다.")
    if has_accident not in ("Y", "N"):
        raise ValueError("사고이력은 'Y' 또는 'N'이어야 합니다.")
    if car_category not in CAR_WEIGHTS:
        raise ValueError("올바른 차량 구분을 선택해주세요.")
    if plan not in PLANS:
        raise ValueError("보험 가입 수준은 '최소'/'표준'/'풀커버' 중 하나여야 합니다.")
    for name, val in (("car_price", car_price), ("base_price", base_price),
                      ("mileage", mileage), ("car_age", car_age),
                      ("driver_age", driver_age), ("driver_exp", driver_exp), ("annual_km", annual_km)):
        lo, hi = LIMITS[name]
        if isinstance(val, bool) or not isinstance(val, int) or not (lo <= val <= hi):   # [12주차] True/False 차단
            raise ValueError(f"[{LABELS[name]}] {lo:,} ~ {hi:,} 범위로 입력해주세요. (입력값: {val:,})"
                             if isinstance(val, int) and not isinstance(val, bool) else f"[{LABELS[name]}] 정수로 입력해주세요.")
    if driver_exp > driver_age - 18:
        raise ValueError(f"운전 경력은 최대 {driver_age - 18}년까지 가능합니다. (만 18세 이후부터 계산)")

def calculate_total_cost(car_price, region, mileage, car_age,
                         driver_age, driver_exp, has_accident, car_category,
                         base_price=0, plan="표준", annual_km=0):
    validate_inputs(car_price, region, mileage, car_age,
                    driver_age, driver_exp, has_accident, car_category,
                    base_price=base_price, plan=plan, annual_km=annual_km)

    registration_tax = calc_registration_tax(car_price, car_category, base_price)
    dealer_fee = RATES["dealer_fee"][region]
    transfer_fee = RATES["transfer_misc_fee"]
    perf_ins = calc_perf_insurance(mileage, car_age)

    weight = get_insurance_weight(driver_age, driver_exp, has_accident, car_category)
    ins_items, ins_total = calc_insurance(car_price, weight, plan)
    m_factor = mileage_factor(annual_km)
    if m_factor != 1.0:                                   # 마일리지 할인을 담보별 금액에 똑같이 적용
        ins_items = {k: round(v * m_factor) for k, v in ins_items.items()}
        ins_total = sum(ins_items.values())
    ins_min = int(ins_total * (1 + INS_RANGE["low"]))     # 가장 싼 보험사 수준
    ins_max = int(ins_total * (1 + INS_RANGE["high"]))    # 가장 비싼 보험사 수준

    fixed_extra_cost = registration_tax + dealer_fee + transfer_fee + perf_ins
    total_min = car_price + fixed_extra_cost + ins_min
    total_max = car_price + fixed_extra_cost + ins_max

    extra_ratio_min = round((total_min - car_price) / car_price * 100, 1)  # car_price >= 1 보장됨
    extra_ratio_max = round((total_max - car_price) / car_price * 100, 1)

    return {
        "car_price": car_price, "registration_tax": registration_tax,
        "dealer_fee": dealer_fee, "transfer_fee": transfer_fee,
        "perf_ins": perf_ins, "ins_weight": weight, "plan": plan,
        "car_category_weight": CAR_WEIGHTS[car_category],
        "ins_items": ins_items, "ins_total": ins_total,
        "annual_km": annual_km, "mileage_factor": m_factor,
        "ins_min": ins_min, "ins_max": ins_max,
        "fixed_extra_cost": fixed_extra_cost,
        "total_cost_min": total_min, "total_cost_max": total_max,
        "extra_ratio_min": extra_ratio_min,
        "extra_ratio_max": extra_ratio_max,
    }
