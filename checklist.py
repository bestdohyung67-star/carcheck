# 파일명: checklist.py
# 프로젝트: 카체크(CarCheck) - 13주차 최종 기능: 구매 전 체크리스트
#
# 카체크의 목적은 '광고가격'과 '실제로 드는 돈'의 차이를 알려주는 것이다. 그런데 가격이 적정해 보여도
# 사고·침수·압류·주행거리 조작 같은 문제가 있으면 소용이 없으므로, 계약 전에 확인할 항목을
# 계산 결과(광고가 판정, 차종, 주행거리, 취득세·보험료)에 맞춰 보여준다.
#
# [항목 근거] 모든 항목은 공식 기관 안내(국토교통부·자동차365·수원시)나 법령 해설 자료에서 확인한 내용만 넣었다.
#   official=True  : 정부·지자체 공식 사이트(국토교통부·정책브리핑·자동차365·수원시·금천구)의 안내를 근거로 포함한 항목
#   official=False : 블로그·언론·법령 해설 사이트 같은 2차 자료로만 확인한 항목 (화면에도 '2차 자료'로 표시)
# [한계] 이 목록은 법률 자문이 아니며, 서류를 대신 확인해 주지도 않는다. 체크는 사용자가 직접 한다.

import chagap_calculator as calc

PHASES = ("계약 전", "계약할 때", "인수한 뒤")
SELLERS = {"dealer": "매매업체(딜러)", "private": "개인 직거래"}
EV_CATEGORIES = ("승용 전기/수소차", "화물 전기차")
# 연평균 주행거리가 이 값을 넘으면 '주행이 많은 차'로 본다. 새 기준을 만들지 않고,
# 마일리지 할인 계산에 이미 쓰는 기준점(연 15,000km = 할인 없음)을 그대로 쓴다.
HIGH_ANNUAL_KM = calc.MILEAGE_POINTS[-1][0]


def _item(item_id, phase, level, text, detail, source, official, sellers=("dealer", "private")):
    return {"id": item_id, "phase": phase, "level": level, "text": text, "detail": detail,
            "source": source, "official": official, "sellers": sellers}


ITEMS = [
    # ---------------- 계약 전 ----------------
    _item("real_listing", "계약 전", "필수",
          "실제로 판매 중인 매물인지 확인하고, 차를 직접 보기 전에는 계약금을 보내지 않기",
          "시세에 비해 현저히 낮은 가격이면 허위·미끼 매물일 가능성이 높습니다. 자동차매매사업조합연합회가 매달 공개하는 "
          "평균시세와 실제 상품용으로 등록된 차량인지 확인하세요.",
          "국토교통부 중고차 소비자 행동요령(정책브리핑 korea.kr)", True),
    _item("price_recheck", "계약 전", "권장",
          "자동차365 중고차 시세로 광고가격을 한 번 더 확인하기",
          "자동차365의 중고차 시세는 금융회사의 중고차 대출한도 산정 검증 자료로도 쓰이는 참고 자료로 안내됩니다.",
          "자동차365 서비스 안내(정책브리핑 korea.kr)", True),
    _item("history_insurance", "계약 전", "필수",
          "보험 사고·침수·렌트(용도) 이력 조회하기 (보험개발원 카히스토리)",
          "보험 처리를 하지 않은 사고는 조회되지 않으므로 아래 정비·점검 이력, 성능점검기록부와 함께 대조하세요.",
          "수원시 중고차 구매가이드(suwon.go.kr), 국토교통부 소비자 행동요령", True),
    _item("history_365", "계약 전", "필수",
          "자동차365 통합이력(정비·검사·성능점검 이력) 조회하고 성능점검기록부와 대조하기",
          "내용이 서로 다르면 정비이력에 나온 정비업체에 직접 문의해 볼 수 있습니다.",
          "수원시 중고차 구매가이드(suwon.go.kr), 자동차365 서비스 안내", True),
    _item("registry", "계약 전", "필수",
          "압류·저당·세금 체납 여부 확인하기 (자동차365 / 자동차등록원부 을부)",
          "저당·압류가 있는 채로 이전하는 경우에는 양도증명서 특약사항에 적도록 안내되며, 해지하고 이전하는 것이 가장 바람직하다고 합니다. "
          "등록원부는 공식 사이트에서만 조회·발급하세요.",
          "자동차365 서비스 안내(압류·저당 이력 조회), 금천구 자동차 등록 안내(geumcheon.go.kr)", True),
    _item("recall", "계약 전", "권장",
          "리콜 대상인지, 시정조치를 마쳤는지 조회하기 (자동차리콜센터 car.go.kr)",
          "차량번호 또는 차대번호로 조회할 수 있습니다.",
          "수원시 중고차 구매가이드(suwon.go.kr), 자동차리콜센터 조회 안내", True),
    _item("mileage_check", "계약 전", "필수",
          "계기판 주행거리가 성능점검기록부·이력 기록의 주행거리와 같은지 대조하기",
          "주행거리 상이, 사고·침수 이력 미고지, 허위·미끼 매물이 대표적인 중고차 피해 유형입니다.",
          "국토교통부 중고차 소비자 행동요령(정책브리핑 korea.kr)", True),
    _item("perf_record", "계약 전", "필수",
          "성능·상태점검기록부를 받고, 점검자와 고지자의 서명이 모두 있는지 확인하기",
          "서명이 빠지면 보증을 받을 수 없다고 안내됩니다. 계약서에 도장을 찍기 전에 받아서 확인하세요.",
          "국토교통부 중고자동차 성능·상태점검 Q&A(molit.go.kr)", True, sellers=("dealer",)),
    _item("inspect_dealer", "계약 전", "권장",
          "전문가(정비소 등)에게 차량을 점검받아 보기",
          "점검기록부와 이력 조회 결과만으로 보이지 않는 상태가 있을 수 있습니다.",
          "엔카 구매 체크리스트 등 민간 안내", False, sellers=("dealer",)),
    _item("inspect_private", "계약 전", "필수",
          "정비소 등 전문가에게 차량을 직접 점검받기",
          "개인 직거래는 매매업자가 하는 성능·상태점검기록부 교부와 점검 보증 제도가 적용되지 않을 수 있어, "
          "이력 조회와 직접 점검이 더 중요합니다.",
          "중고차 구매 안내 기사·블로그(머니룩 등)", False, sellers=("private",)),
    _item("ev_battery", "계약 전", "권장",
          "배터리 상태(SOH)와 제조사 배터리 보증이 얼마나 남았는지 확인하기",
          "전기차는 배터리 교체비용이 커서 구매 전에 상태를 확인하는 것이 중요하다고 알려져 있습니다. "
          "제조사 공식 앱이나 서비스센터에서 진단서를 받을 수 있는지 판매자에게 물어보세요.",
          "중고 전기차 구매 안내 기사·블로그", False),

    # ---------------- 계약할 때 ----------------
    _item("contract_docs", "계약할 때", "필수",
          "계약서·성능점검기록부·인허가보증보험 증서·성능책임보증보험 증서를 요구하기",
          "서류를 보여주지 않거나 미루면 계약을 서두르지 마세요.",
          "수원시 중고차 구매가이드(suwon.go.kr)", True, sellers=("dealer",)),
    _item("special_clause", "계약할 때", "필수",
          "특약란에 환불 조건 적기: 주행거리 조작·침수·고지하지 않은 사고, 계약금 환급 조건",
          "계약금을 보내기 전에도 계약서를 쓰고 특약란에 계약금 환급 조건을 적어 두라고 안내됩니다.",
          "수원시 중고차 구매가이드(suwon.go.kr), 언론 보도(오토뷰 등)", True),
    _item("contract_place", "계약할 때", "권장",
          "신분이 확실하지 않은 매매업자와는 사무실이 아닌 곳(카페 등)에서 계약서를 쓰지 않기",
          "매매상사나 매매업자의 신분이 확실한지 먼저 확인하세요.",
          "수원시 중고차 구매가이드(suwon.go.kr)", True, sellers=("dealer",)),
    _item("cost_compare", "계약할 때", "권장",
          "견적서의 취득세·이전 비용·부대비용을 항목별로 카체크 총 필요자금과 비교하기",
          "명의이전 대행비를 과다 청구하는 사례가 있어, 항목별 금액을 물어보는 것이 좋습니다.",
          "언론 보도(오토뷰 등), 카체크 계산 결과", False),

    # ---------------- 인수한 뒤 ----------------
    _item("transfer_15", "인수한 뒤", "필수",
          "매수한 날부터 15일 안에 이전등록 신청하기",
          "매매는 매수한 날부터 15일 이내(자동차등록령 제26조)이며 늦으면 과태료가 붙을 수 있습니다. "
          "계약일과 잔금일이 다르면 기산일을 등록 담당 기관에 확인하세요.",
          "금천구 자동차 등록 안내(geumcheon.go.kr), 자동차등록령 제26조(법령 해설)", True),
    _item("insurance", "인수한 뒤", "필수",
          "자동차보험(의무보험) 가입하고 카체크 예상 보험료와 실제 견적 비교하기",
          "이전등록 때 매수인 명의의 의무보험 가입 증명이 필요하다고 안내됩니다.",
          "중고차 이전등록 안내 블로그(미소 등), 카체크 계산 결과", False),
    _item("warranty_dates", "인수한 뒤", "권장",
          "보증·해제 기한을 달력에 적어 두기",
          "성능·상태점검 보증은 인도일부터 30일 이상 또는 2,000km 이상(먼저 도래하는 쪽)입니다. 주행거리·사고 사실이 "
          "고지와 다르면 인도일부터 30일, 침수는 90일 안에 계약 해제를 요구할 수 있습니다(자동차관리법 제58조의6). "
          "※ 국토교통부가 2026.8.6 「중고차 소비자 보호대책」을 발표해 보증책임·환불 기준이 바뀔 예정이므로(보도 기준 시행 목표 2027년 하반기), "
          "시행된 뒤에는 위 기간이 달라질 수 있습니다.",
          "국토교통부 중고자동차 성능·상태점검 Q&A(molit.go.kr, 2014 등록), 국토교통부 「중고차 소비자 보호대책」 자료(2026.8.6, KDI 경제교육·정보센터 게재), "
          "자동차관리법 제58조의6(법령 해설)", True, sellers=("dealer",)),
    _item("consumables", "인수한 뒤", "권장",
          "벨트·오일·필터 같은 소모품 교체 이력을 확인하고, 인수 후 점검받기",
          "중고차는 대표적인 소모품을 구입 후 점검하고 필요하면 교체하라고 안내됩니다. "
          "다만 필요 없는 정비를 권하는 경우도 있으니 견적을 확인하세요.",
          "언론 보도(오토뷰·아이뉴스24)", False),
]


def source_text(item):
    """화면·콘솔에 쓰는 출처 문구. 공식 기관 안내가 포함됐는지 함께 표시"""
    return f"출처: {item['source']} · {'공식 출처 포함' if item['official'] else '2차 자료'}"


def _reason(item_id, level, diff_pct, annual_km):
    """이번 차의 계산 결과 때문에 특히 확인해야 하는 이유. 해당 없으면 빈 문자열"""
    if item_id == "real_listing" and level in ("suspect", "cheap") and diff_pct is not None:
        return f"광고가격이 시세보다 {abs(diff_pct)}% 낮게 나왔습니다. 허위·미끼 매물인지 먼저 확인하세요."
    if item_id == "price_recheck" and level in ("pricey", "very_pricey") and diff_pct is not None:
        return f"광고가격이 시세보다 {diff_pct}% 높게 나왔습니다. 다른 시세로도 확인해 보세요."
    if item_id in ("mileage_check", "consumables") and annual_km is not None and annual_km > HIGH_ANNUAL_KM:
        return f"연평균 약 {annual_km:,}km로 주행이 많은 편입니다(기준 연 {HIGH_ANNUAL_KM:,}km)."
    return ""


def _detail(item, seller, res):
    """계산 결과가 있으면 그 금액을 항목 설명에 덧붙임 (카체크 결과와 체크리스트를 연결)"""
    detail = item["detail"]
    if res is None:
        return detail
    if item["id"] == "cost_compare":
        parts = [f"취득세 {res['registration_tax']:,}원", f"이전등록비 {res['transfer_fee']:,}원"]
        if seller == "dealer":
            parts[1:1] = [f"상사 매도비 {res['dealer_fee']:,}원"]
            parts.append(f"성능책임보험 {res['perf_ins']:,}원")
        return f"카체크 계산(추정): {', '.join(parts)}. " + detail
    if item["id"] == "insurance":
        return f"카체크 예상 개인보험료: {res['ins_min']:,} ~ {res['ins_max']:,}원. " + detail
    return detail


def build_checklist(seller="dealer", level=None, diff_pct=None, car_category="", car_age=0, mileage=0, res=None):
    """계산 결과에 맞는 체크리스트를 만든다.
    seller   : 'dealer'(매매업체) 또는 'private'(개인 직거래)
    level    : price_compare.price_level() 결과 (시세 비교가 없으면 None)
    반환     : 항목 dict 목록 (phase 순서, 같은 phase 안에서는 '이번 차에서 특히 확인할 항목'이 먼저)"""
    if seller not in SELLERS:
        raise ValueError(f"판매자 유형은 {', '.join(SELLERS)} 중 하나여야 합니다. (입력값: {seller})")
    annual_km = round(mileage / car_age) if car_age and car_age > 0 and mileage else None
    built = []
    for order, item in enumerate(ITEMS):
        if seller not in item["sellers"]:
            continue
        if item["id"] == "ev_battery" and car_category not in EV_CATEGORIES:
            continue
        reason = _reason(item["id"], level, diff_pct, annual_km)
        built.append({**item, "detail": _detail(item, seller, res), "reason": reason, "order": order})
    built.sort(key=lambda it: (PHASES.index(it["phase"]), not it["reason"], it["order"]))
    return built


def summarize(items, checked_ids, level=None):
    """체크한 항목을 바탕으로 진행 상황과 안내 문구를 만든다.
    계약 전 필수 항목을 모두 확인했는지가 기준이다. 인수한 뒤 항목은 계약 전에 할 수 없으므로 기준에 넣지 않는다."""
    checked = set(checked_ids)
    ids = {it["id"] for it in items}
    done = len(checked & ids)
    pre_required = [it for it in items if it["phase"] == "계약 전" and it["level"] == "필수"]
    missing = [it["id"] for it in pre_required if it["id"] not in checked]
    if level == "suspect" and "real_listing" in ids and "real_listing" not in checked:
        state = "danger"
        message = "허위매물 의심 구간입니다. 실제 판매 중인 차인지 확인하기 전에는 계약금을 보내지 마세요."
    elif missing:
        state = "hold"
        message = f"계약 전 필수 항목 {len(missing)}개를 아직 확인하지 않았습니다. 확인한 뒤 계약하세요."
    else:
        state = "ready"
        message = ("계약 전 필수 항목을 모두 확인했습니다. 카체크는 서류를 대신 확인해 주지 않으니 "
                   "계약서와 특약 내용을 꼼꼼히 읽어 보세요.")
    return {"total": len(items), "done": done, "pre_required_total": len(pre_required),
            "pre_required_done": len(pre_required) - len(missing), "missing_pre_required": missing,
            "state": state, "message": message}
