# 파일명: app.py
# 프로젝트: 카체크(CarCheck) - 14주차 Final Program v1.0 (13주차 최종 기능: 구매 전 체크리스트)
#
# [14주차 Final v1.0] 새 기능 없이 통합·정리: 쓰지 않는 코드 삭제(korea_data.name_key, build_korea_data의 미사용 import), 최종 점검(test_week14.py)
#
# [13주차 변경]
#  - 계산 결과 아래에 '✅ 구매 전 체크리스트' 추가 (checklist.py): 판매자 유형(매매업체/개인)과 광고가 판정,
#    주행거리·연식, 차종(전기차), 계산된 취득세·보험료에 맞춰 계약 전·계약할 때·인수한 뒤 확인 항목을 보여줌
#  - 체크박스를 누르면 화면이 다시 실행되는데, 기존에는 ④ 계산하기 버튼이 False가 되어 결과가 통째로 사라졌음
#    → '계산했다'는 상태(show_result)를 session_state에 저장해 결과와 체크 상태가 유지되도록 변경
#  - '이 차 정보로 채우기'를 누르면 다른 차이므로 결과와 체크 상태를 초기화
#
# [11주차 변경]
#  - 10주차까지는 차를 두 번 골라야 했다 (0. 영어 데이터로 시세 / 0-2. 국내 차명으로 차종·시가표준액).
#    → 국내 차명 한 번만 고르면 차종·시가표준액·연식과 해외 시세(같은 모델이 있을 때)를 함께 채우도록 통합
#  - 화면을 위에서 아래로 이어진 한 덩어리 코드 → 단계별 함수(①차 고르기 ②가격 ③운전자 ④결과)로 분리
#  - 시세 판정은 버튼을 누른 시점이 아니라 '지금 선택된 차·환율'로 매번 다시 계산 → 이전 차 시세가 남는 문제 자체를 없앰
#  - 국내 시세를 직접 입력하면(자동차365 평균 매매가 등) 해외 데이터보다 우선해서 판정
#
# [12주차 Test & Debug 수정] (test_week12.py 테스트 번호)
#  - E5 : 해외 시세가 없는 차로 바꿔 채우면 이전 차의 광고가격·주행거리가 남던 문제 → 0으로 비움
#  - E6 : 차종을 판별할 수 없는 특수차를 채우면 이전 차의 차종이 남던 문제 → 경고로 알림
#  - E2b: 광고가격 없이 계산하면 '[차량 가격] ... (입력값: 0)'이 나오던 문제 → 광고가격 입력 안내
#  - E4 : 채운 시세를 광고가격으로 그대로 두면 자기 자신과 비교해 항상 '적정가 0%' → 판정 대신 안내
#  - D1·D2·D4: 데이터 파일이 없거나 형식이 바뀌면 앱이 영어 오류로 꺼지거나 0건이 되던 문제 → 한국어 안내 후 멈춤

import datetime
import streamlit as st
import chagap_calculator as calc
import price_compare as pc
import car_names_ko as ko
import korea_data as kd
import checklist
from data_files import DataFileError

CURRENT_YEAR = datetime.date.today().year
DEFAULTS = {"car_price": 0, "mileage": 0, "car_age": 0, "base_price": 0,
            "car_category": list(calc.CAR_WEIGHTS.keys())[2], "filled_key": None, "show_result": False}


@st.cache_data
def get_price_data():
    return pc.load_dataset()


@st.cache_data
def get_kr_data():
    return kd.load_specs(), kd.load_prices()


def init_state():
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)


@st.cache_data
def describe_vehicle(kr_name, year, rate):
    """지금 선택된 국내 차명·연식·환율로 차종, 시가표준액, 해외 시세를 계산 (화면이 다시 그려질 때마다 최신값)"""
    specs, prices = get_kr_data()
    data = get_price_data()
    kr = kd.lookup(kr_name, year, specs, prices, base_year=CURRENT_YEAR)
    us_model = pc.find_us_model(data, kr_name, ko.model_ko)
    market = None
    if us_model:
        info = pc.get_market_info(data, us_model[0], us_model[1], year, rate=rate)
        if info["status"] == "ok":
            market = {**info, "label": f"{ko.brand_ko(us_model[0])} {ko.model_ko(*us_model)}"}
    return {"kr": kr, "us_model": us_model, "market": market}


# ------------------------------------------------------------
# ① 차 고르기
# ------------------------------------------------------------
def render_step_car():
    specs, _ = get_kr_data()
    with st.container(border=True):
        st.header("① 차 고르기")
        c1, c2 = st.columns([2, 1])
        with c1:
            kr_name = st.selectbox(
                "차명 (입력해서 검색)", [x["차명"] for x in specs],
                format_func=lambda n: next((f"{n} · {x['대표배기량']:,}cc · {x['대표연료']}"
                                            for x in specs if x["차명"] == n), n))
        with c2:
            year = int(st.number_input("제작연도", min_value=1990, max_value=CURRENT_YEAR, value=2021, step=1))
        with st.expander("해외 시세 환율 설정"):
            rate = int(st.number_input("원/달러 환율 (원)", min_value=500, max_value=3000,
                                       value=pc.DEFAULT_USD_TO_KRW, step=10,
                                       help="해외 시세 데이터가 달러 기준이라 원화로 환산합니다."))
        vehicle = describe_vehicle(kr_name, year, rate)

        if st.button("이 차 정보로 채우기", type="primary", use_container_width=True):
            fill_inputs(vehicle, year)
            st.session_state.filled_key = (kr_name, year)

        if st.session_state.filled_key == (kr_name, year):
            show_vehicle_summary(vehicle)
        elif st.session_state.filled_key:
            st.warning("선택한 차가 바뀌었습니다. '이 차 정보로 채우기'를 다시 눌러야 아래 칸이 새 차 기준으로 바뀝니다.")
    return vehicle


def fill_inputs(vehicle, year):
    """버튼을 눌렀을 때만 입력칸을 채움 (사용자가 고친 값을 함부로 덮어쓰지 않도록)"""
    kr, market = vehicle["kr"], vehicle["market"]
    st.session_state.show_result = False   # [13주차] 다른 차를 채우면 이전 결과·체크 상태를 지움
    for key in list(st.session_state.keys()):
        if key.startswith("chk_"):
            del st.session_state[key]
    if kr["category"] in calc.CAR_WEIGHTS:
        st.session_state.car_category = kr["category"]
    st.session_state.car_age = min(max(0, CURRENT_YEAR - year), calc.LIMITS["car_age"][1])
    st.session_state.base_price = kr["standard_price"]["median"] if kr["standard_price"] else 0
    if market:
        st.session_state.car_price = market["median_price_krw"]
        st.session_state.mileage = min(market["median_mileage_km"], calc.LIMITS["mileage"][1])
    else:   # [12주차 E5] 시세가 없는 차면 이전 차의 가격·주행거리를 남기지 않고 비움
        st.session_state.car_price = 0
        st.session_state.mileage = 0


def show_vehicle_summary(vehicle):
    kr, market = vehicle["kr"], vehicle["market"]
    lines = [f"차종: **{kr['category'] or '직접 선택 필요'}** ({kr['reason']})"]
    std = kr["standard_price"]
    lines.append(f"시가표준액: 약 {std['median']:,}원 (형식에 따라 {std['min']:,}~{std['max']:,}원)" if std
                 else "시가표준액: 시가표준액표에 없는 차명 → 모르면 0으로 두세요")
    if market:
        lines.append(f"해외 데이터 시세(참고): {market['median_price_krw']:,}원 · {market['label']} {market['sample_count']}건")
    else:
        lines.append("해외 데이터에 같은 모델이 없어 시세는 ②에서 직접 입력하세요")
    if kr["category"] is None:   # [12주차 E6] 특수차 등: 차종 칸이 이전 차 값으로 남아 있음을 알림
        lines.append(f"⚠️ 이 차는 카체크 차종에 없어 차종 칸이 '{st.session_state.car_category}' 그대로입니다. ②에서 직접 고르세요.")
        st.warning("  \n".join(lines))
    else:
        st.success("  \n".join(lines))


# ------------------------------------------------------------
# ② 가격과 차량 상태
# ------------------------------------------------------------
def render_step_price(vehicle):
    with st.container(border=True):
        st.header("② 가격과 차량 상태")
        c1, c2 = st.columns(2)
        with c1:
            car_price = st.number_input("광고가격 (원)", min_value=0, max_value=500000000, step=100000, key="car_price",
                                        help="'이 차 정보로 채우기'를 누르면 시세가 먼저 들어갑니다. 실제 광고가격으로 고쳐 주세요.")
            domestic = st.number_input("국내 시세 직접 입력 (선택, 원)", min_value=0, max_value=500000000, value=0,
                                       step=100000, help="자동차365 등에서 확인한 평균 매매가를 넣으면 해외 데이터 대신 이 값으로 판정합니다.")
            mileage = st.number_input("주행거리 (km)", min_value=0, max_value=1000000, step=1000, key="mileage")
        with c2:
            car_category = st.selectbox("차종 (자동 판별, 다르면 수정)", list(calc.CAR_WEIGHTS.keys()), key="car_category")
            base_price = st.number_input("시가표준액 (모르면 0)", min_value=0, max_value=500000000, step=100000,
                                         key="base_price", help="취득세는 광고가격과 시가표준액 중 큰 금액 기준으로 계산합니다.")
            car_age = st.number_input("연식 (경과 년수)", min_value=0, max_value=40, step=1, key="car_age")
        region = st.radio("매매단지 지역", ["수도권", "지방"], horizontal=True)
    return {"car_price": int(car_price), "domestic": int(domestic), "mileage": int(mileage),
            "car_category": car_category, "base_price": int(base_price), "car_age": int(car_age), "region": region}


# ------------------------------------------------------------
# ③ 운전자 정보
# ------------------------------------------------------------
def render_step_driver():
    with st.container(border=True):
        st.header("③ 운전자 정보")
        c1, c2 = st.columns(2)
        with c1:
            age = st.number_input("만 나이 (세)", min_value=calc.LIMITS["driver_age"][0],
                                  max_value=calc.LIMITS["driver_age"][1], value=30, step=1)
            accident = st.radio("최근 3년 사고 이력", ["N", "Y"], horizontal=True)
            annual_km = st.number_input("연간 예상 주행거리 (km, 마일리지 특약 미가입이면 0)", min_value=0,
                                        max_value=calc.LIMITS["annual_km"][1], value=0, step=1000)
        with c2:
            exp = st.number_input("운전 경력 (년)", min_value=0, max_value=max(0, int(age) - 18), value=0, step=1)
            plan = st.select_slider("보험 가입 수준", options=["최소", "표준", "풀커버"], value="표준")
    return {"driver_age": int(age), "driver_exp": int(exp), "has_accident": accident,
            "plan": plan, "annual_km": int(annual_km)}


# ------------------------------------------------------------
# ④ 결과
# ------------------------------------------------------------
def reference_price(vehicle, price_in):
    """판정 기준 시세: 직접 입력한 국내 시세가 있으면 그것, 없으면 해외 데이터 시세"""
    if price_in["domestic"] > 0:
        return price_in["domestic"], "직접 입력한 국내 시세", False
    m = vehicle["market"]
    if m:
        return m["median_price_krw"], f"해외 데이터 시세({m['label']}, 원화 환산 참고값)", m.get("expanded", False)
    return None, None, False


def show_price_verdict(vehicle, price_in):
    ref, source, expanded = reference_price(vehicle, price_in)
    if not ref or price_in["car_price"] <= 0:
        st.info("비교할 시세가 없어 광고가 판정은 생략했습니다. ②에서 국내 시세를 입력하면 판정할 수 있습니다.")
        return None
    if not price_in["domestic"] and price_in["car_price"] == ref:   # [12주차 E4] 채운 시세를 그대로 비교하는 경우
        st.info("광고가격 칸이 '이 차 정보로 채우기'로 넣은 시세 그대로라 판정하지 않았습니다. "
                "실제 광고가격으로 고친 뒤 다시 계산하세요.")
        return None
    diff = pc.price_diff_pct(price_in["car_price"], ref)
    verdict = pc.judge_price(diff)
    msg = f"{verdict} — {source} {ref:,}원 대비 {diff:+}%"
    st.subheader("🔎 광고가격 판정")
    if expanded:
        st.warning(f"(참고용) {msg}\n\n비교 매물이 적어 연식 범위를 넓혀 비교했습니다. 트림 차이로 부정확할 수 있습니다.")
    elif "의심" in verdict:
        st.error(msg)
    elif verdict == "적정가":
        st.success(msg)
    else:
        st.warning(msg)
    return diff   # [13주차] 체크리스트가 판정 결과(시세 대비 %)를 쓰도록 돌려줌


def show_cost(res):
    st.metric("💰 통장에서 나가야 하는 실제 총 필요자금 (예상 범위)",
              f"{res['total_cost_min']:,} 원 ~ {res['total_cost_max']:,} 원",
              delta=f"광고가 대비 +{res['extra_ratio_min']}% ~ +{res['extra_ratio_max']}%")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("취득세", f"{res['registration_tax']:,} 원")
    m2.metric("상사 매도비", f"{res['dealer_fee']:,} 원")
    m3.metric("이전등록비", f"{res['transfer_fee']:,} 원")
    m4.metric("성능책임보험", f"{res['perf_ins']:,} 원")
    with st.expander(f"🛡️ 개인 자동차보험 {res['ins_min']:,} ~ {res['ins_max']:,} 원 (담보별 내역)"):
        st.table([{"담보 항목": k, "예상 금액": f"{v:,} 원"} for k, v in res["ins_items"].items()])
        km_note = f"연 {res['annual_km']:,}km 마일리지 할인 적용(x{res['mileage_factor']}). " if res["annual_km"] else ""
        st.caption(f"{km_note}범위는 보험다모아 실제 조회에서 가장 싼 보험사(-16%)~가장 비싼 보험사(+56%) 수준입니다. "
                   "나이·경력 가중치는 검증하지 못한 추정치입니다.")


def render_checklist(res, price_in, diff):
    """[13주차] 계산 결과에 맞춘 구매 전 체크리스트. 체크 상태는 chk_<항목 id> 키로 session_state에 저장"""
    level = pc.price_level(diff) if diff is not None else None
    st.subheader("✅ 구매 전 체크리스트")
    st.caption("계약하기 전에 확인할 항목입니다. 직접 확인한 항목에 체크하세요. 카체크는 서류를 대신 확인해 주지 않습니다.")
    seller_label = st.radio("판매자 유형", list(checklist.SELLERS.values()), horizontal=True, key="seller_type")
    seller = next(k for k, v in checklist.SELLERS.items() if v == seller_label)
    items = checklist.build_checklist(seller, level, diff, price_in["car_category"],
                                      price_in["car_age"], price_in["mileage"], res)
    checked = {it["id"] for it in items if st.session_state.get(f"chk_{it['id']}")}
    summary = checklist.summarize(items, checked, level)
    st.progress(summary["done"] / summary["total"],
                text=f"확인한 항목 {summary['done']} / {summary['total']} "
                     f"(계약 전 필수 {summary['pre_required_done']} / {summary['pre_required_total']})")
    {"danger": st.error, "hold": st.warning, "ready": st.success}[summary["state"]](summary["message"])
    if seller == "private":
        st.caption("위 총 필요자금은 매매업체 구매를 가정한 계산입니다. 개인 직거래에서는 상사 매도비·성능책임보험이 없을 수 있어 "
                   f"실제 지출이 더 적을 수 있습니다(해당 항목 합계 {res['dealer_fee'] + res['perf_ins']:,}원, 추정).")
    for phase in checklist.PHASES:
        with st.expander(phase, expanded=(phase == "계약 전")):
            for it in (i for i in items if i["phase"] == phase):
                st.checkbox(f"[{it['level']}] {it['text']}", key=f"chk_{it['id']}")
                if it["reason"]:
                    st.caption(f"⭐ 이번 차에서 특히 확인: {it['reason']}")
                st.caption(f"{it['detail']} ({checklist.source_text(it)})")


def render_result(vehicle, price_in, driver):
    if st.button("④ 계산하기", type="primary", use_container_width=True):
        st.session_state.show_result = True   # [13주차] 체크박스를 눌러 화면이 다시 실행돼도 결과가 사라지지 않게 저장
    if not st.session_state.show_result:
        return
    if price_in["car_price"] <= 0:   # [12주차 E2b] 엔진의 범위 오류 문구 대신 화면 칸 이름으로 안내
        st.error("광고가격을 입력해주세요. ②의 '광고가격 (원)' 칸에 판매 광고에 적힌 가격을 넣으면 계산할 수 있습니다.")
        return
    try:
        res = calc.calculate_total_cost(
            car_price=price_in["car_price"], region=price_in["region"], mileage=price_in["mileage"],
            car_age=price_in["car_age"], car_category=price_in["car_category"],
            base_price=price_in["base_price"], **driver)
    except ValueError as e:
        st.error(f"입력 오류: {e}")
        return
    diff = show_price_verdict(vehicle, price_in)
    show_cost(res)
    render_checklist(res, price_in, diff)


def render_guide():
    st.markdown("""
    ### ℹ️ 카체크(CarCheck) 사용 순서
    1. **차 고르기**: 국내 차명과 제작연도를 고르고 '이 차 정보로 채우기'를 누르면 차종·시가표준액·연식(그리고 해외 데이터에 같은 모델이 있으면 시세·주행거리)이 채워집니다.
    2. **가격 확인**: 광고가격을 실제 값으로 고치고, 자동차365 등에서 본 국내 시세가 있으면 함께 입력합니다.
    3. **운전자 정보**를 넣고 **계산하기**를 누르면 광고가 판정과 총 필요자금이 나옵니다.
    4. 결과 아래의 **구매 전 체크리스트**에서 판매자 유형을 고르고, 계약 전에 직접 확인한 항목을 체크합니다.

    ### 데이터와 계산 근거
    * **차종·시가표준액**: 제주특별자치도 차량별 등록 정보(42만여 대)와 「2026년 차량 시가표준액표」(기준가격 × 경과연수별 잔가율). 같은 차명도 형식마다 시가표준액이 다릅니다.
    * **해외 시세**: Kaggle 공개 데이터(미국 시장)를 원/달러 환율로 환산하고 연식 차이를 감가 보정한 참고값입니다. 국내 시세를 직접 입력하면 그 값을 우선 사용합니다.
    * **세금**: 승용 7%, 승합·화물 5%, 경차 4% 세율과 경차·전기/수소차 감면을 적용합니다.
    * **체크리스트**: 국토교통부·자동차365·수원시 안내와 법령 해설 자료에서 확인한 항목입니다. 항목마다 출처와 '2차 자료' 여부를 표시했고, 법률 자문이 아닙니다.
    * **보험료**: 실제 견적 1건을 기준으로 나이·경력·사고이력·차종 가중치를 곱한 추정치입니다. 기준 보험료·보험사 간 차이(-16%~+56%)·마일리지 할인은 보험다모아 실제 조회로 검증했고, 나이·경력·사고·차종 가중치는 검증하지 못했습니다.
    """)


def main():
    st.set_page_config(page_title="카체크 - 중고차 실지출 총비용", page_icon="🚗", layout="centered")
    st.caption("중고차를 사기 전에, 광고가격 뒤에 숨은 정보를 확인하세요")
    init_state()
    try:   # [12주차 D1·D2·D4] 데이터 파일 문제는 한국어로 안내하고 화면을 멈춤
        get_kr_data()
        get_price_data()
    except DataFileError as e:
        st.error(f"데이터 파일 오류: {e}")
        st.stop()
    tab1, tab2 = st.tabs(["💰 구매비용 계산", "ℹ️ 안내"])
    with tab1:
        vehicle = render_step_car()
        price_in = render_step_price(vehicle)
        driver = render_step_driver()
        render_result(vehicle, price_in, driver)
    with tab2:
        render_guide()


main()
