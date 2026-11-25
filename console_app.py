# 파일명: console_app.py
# 프로젝트: 카체크(CarCheck) - 콘솔(터미널) 버전 (11주차에 chagap_calculator.py에서 분리, 13주차에 체크리스트 추가)
# 웹 화면(app.py)과 같은 계산 엔진을 쓰고, 입력·출력만 터미널 방식으로 처리한다.
# 실행: python console_app.py

import chagap_calculator as calc
import checklist

# ==================================================
# 1. 입력 예외 처리
# ==================================================
KOREAN_UNITS = (("억", 100000000), ("만", 10000))

def parse_amount(text):
    """'15000000', '1,500만원', '1억2000만' -> 정수. 숫자가 아니거나 소수·무한대면 ValueError
    [12주차] '1,500만원'처럼 만 단위를 쓰면 숫자로 인식하지 못하던 문제, 'inf' 입력 시 OverflowError로
    프로그램이 꺼지던 문제, '15000000.9'가 말없이 15000000으로 잘리던 문제를 수정"""
    cleaned = text.replace(",", "").replace(" ", "")
    for unit in ("원", "km", "KM", "년", "세"):
        cleaned = cleaned.replace(unit, "")
    total = 0
    for unit, size in KOREAN_UNITS:          # '1억2000만' -> 1억 + 2000만 + 나머지
        if unit in cleaned:
            head, cleaned = cleaned.split(unit, 1)
            total += _to_number(head) * size
    if cleaned:
        total += _to_number(cleaned)
    if total != int(total):
        raise ValueError("소수")
    return int(total)

def _to_number(part):
    if not part.replace(".", "", 1).isdigit():   # 'inf', 'nan', '-5', 'abc' 등은 여기서 걸러짐
        raise ValueError(part)
    return float(part)

def get_valid_integer(prompt, min_val=0, max_val=None):
    while True:
        text = input(prompt).strip()
        if text == "":
            print("[오류] 값을 입력해주세요.")
            continue
        if text.startswith("-"):
            print(f"[오류] {min_val:,} 이상의 값을 입력해주세요.")
            continue
        try:
            val = parse_amount(text)
        except ValueError:
            print("[오류] 정수 숫자로 입력해주세요. (예: 15000000 또는 1500만)")
            continue
        if val < min_val:
            print(f"[오류] {min_val:,} 이상의 값을 입력해주세요.")
            continue
        if max_val is not None and val > max_val:
            print(f"[오류] {max_val:,} 이하의 값을 입력해주세요.")
            continue
        return val

def get_valid_choice(prompt, options):
    normalized = {opt.upper(): opt for opt in options}
    while True:
        user_input = input(prompt).strip().upper()
        if user_input in normalized:
            return normalized[user_input]
        print(f"[오류] 다음 중 하나를 입력해주세요: {', '.join(options)}")

def get_valid_menu(title, options):
    """선택지가 긴 문자열일 때 번호로 고르게 하는 함수 (예: 차종 11종)"""
    print(title)
    for i, opt in enumerate(options, start=1):
        print(f"   {i:>2}. {opt}")
    while True:
        cleaned = input(f"   번호를 입력하세요 (1~{len(options)}): ").strip()
        if cleaned.isdigit() and 1 <= int(cleaned) <= len(options):
            return options[int(cleaned) - 1]
        print(f"[오류] 1부터 {len(options)} 사이의 번호를 입력해주세요.")

# ==================================================
# 4. 결과 출력
# ==================================================
def print_result(res, region):
    print("==================================================")
    print("💰 통장에서 나가야 하는 실제 총 필요자금")
    print(f"👉 예상 범위: {res['total_cost_min']:,} 원 ~ {res['total_cost_max']:,} 원")
    print(f"   (광고가 대비 +{res['extra_ratio_min']}% ~ +{res['extra_ratio_max']}%)")
    print("==================================================")
    print(" [상세 지출 내역]")
    print(f"  • 차량 표시가     : {res['car_price']:,} 원")
    print(f"  • 취득세          : {res['registration_tax']:,} 원")
    print(f"  • 상사 매도비     : {res['dealer_fee']:,} 원 ({region} 기준, 추정)")
    print(f"  • 이전등록 부대비 : {res['transfer_fee']:,} 원 (추정)")
    print(f"  • 성능책임보험    : {res['perf_ins']:,} 원 (주행거리/연식 반영)")
    print(f"  • 개인보험({res['plan']}) : {res['ins_min']:,} ~ {res['ins_max']:,} 원 "
          f"(통합 위험 가중치 x{res['ins_weight']}, 마일리지 배율 x{res['mileage_factor']})")
    for k, v in res["ins_items"].items():
        print(f"      - {k:<10}: {v:,} 원")
    print("--------------------------------------------------")
    print(f" 💡 순수 부대비용(세금+매도비+이전비+성능보험): {res['fixed_extra_cost']:,} 원")
    print(" ⚠️ 매도비·보험료는 추정치이며 실제 금액은 상사·보험사마다 다릅니다.")
    print("==================================================")

SELLER_CHOICES = {"매매업체": "dealer", "개인": "private"}


def print_checklist(items):
    """[13주차] 구매 전 체크리스트 출력 (콘솔은 체크 상태를 저장하지 않고 항목만 보여줌)"""
    phase = None
    for it in items:
        if it["phase"] != phase:
            phase = it["phase"]
            print(f"\n[{phase}]")
        print(f"  [ ] ({it['level']}) {it['text']}")
        if it["reason"]:
            print(f"      ★ {it['reason']}")
        print(f"      - {it['detail']} ({checklist.source_text(it)})")
    print("\n ⚠️ 카체크는 서류를 대신 확인해 주지 않습니다. 직접 확인한 뒤 계약하세요.")


def ask_checklist(res, car_category, car_age, mileage):
    """결과를 본 뒤 원할 때만 체크리스트를 보여줌 (기본 출력을 늘리지 않기 위해 Y/N으로 물어봄)"""
    if get_valid_choice("\n구매 전 체크리스트를 볼까요? (Y/N): ", ["Y", "N"]) == "N":
        return
    seller = SELLER_CHOICES[get_valid_choice("   판매자 유형 (매매업체/개인): ", list(SELLER_CHOICES))]
    if seller == "private":
        print("   ※ 위 총 필요자금은 매매업체 구매 기준입니다. 개인 직거래에서는 상사 매도비·성능책임보험이 없을 수 있어 "
              f"실제 지출이 더 적을 수 있습니다 (해당 항목 합계 {res['dealer_fee'] + res['perf_ins']:,}원, 추정).")
    print_checklist(checklist.build_checklist(seller, car_category=car_category, car_age=car_age,
                                              mileage=mileage, res=res))


def main():
    print("==================================================")
    print("🚗 카체크 - 중고차 실지출 총필요자금 구간 추정기 (v5.1)")
    print("==================================================\n")

    car_price = get_valid_integer("1. 차량 표시 가격을 입력하세요 (원): ", *calc.LIMITS["car_price"])
    car_category = get_valid_menu("2. 차종 및 용도를 선택하세요:", list(calc.CAR_WEIGHTS.keys()))
    base_price = get_valid_integer("   (선택) 시가표준액을 아시면 입력, 모르면 0: ", *calc.LIMITS["base_price"])
    region = get_valid_choice("3. 매매단지 지역을 선택하세요 (수도권/지방): ", ["수도권", "지방"])
    mileage = get_valid_integer("4. 차량 주행거리를 입력하세요 (km): ", *calc.LIMITS["mileage"])
    car_age = get_valid_integer("5. 차량 연식(경과 년수)을 입력하세요 (년): ", *calc.LIMITS["car_age"])

    print("\n--- 운전자 프로필 입력 ---")
    driver_age = get_valid_integer("6. 운전자의 만 나이를 입력하세요 (세): ", *calc.LIMITS["driver_age"])
    driver_exp = get_valid_integer("7. 운전 경력을 입력하세요 (년, 없으면 0): ", 0, max(0, driver_age - 18))
    has_accident = get_valid_choice("8. 최근 3년 내 사고 이력이 있습니까? (Y/N): ", ["Y", "N"])
    plan = get_valid_choice("9. 보험 가입 수준 (최소/표준/풀커버): ", ["최소", "표준", "풀커버"])
    annual_km = get_valid_integer("10. 연간 예상 주행거리 (km, 마일리지 특약 미가입이면 0): ", *calc.LIMITS["annual_km"])

    print("\n[분석 중] 세금, 매도비, 성능보험료 및 개인 보험료를 계산합니다...\n")
    try:
        res = calc.calculate_total_cost(car_price, region, mileage, car_age,
                                   driver_age, driver_exp, has_accident, car_category,
                                   base_price=base_price, plan=plan, annual_km=annual_km)
    except ValueError as e:
        print(f"[계산 오류] {e}")
        return
    print_result(res, region)
    ask_checklist(res, car_category, car_age, mileage)

if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):   # [12주차] 입력 도중 Ctrl+Z/Ctrl+D/Ctrl+C로 끊으면 오류 화면 대신 안내 후 종료
        print("\n입력이 중단되어 프로그램을 종료합니다.")