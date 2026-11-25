# 13주차 자동 점검 스크립트: 최종 기능 '구매 전 체크리스트' (checklist.py + app.py + console_app.py)
# 실행(cha 폴더에서): python test_week13.py . fake_streamlit
# 12주차 test_week12.py와 같은 방식으로, 각 Test Case의 기대 동작과 실제 결과를 그대로 기록한다.
# (기존 74건 회귀 점검은 test_week12.py를 그대로 다시 돌려서 확인한다.)
import sys, os, subprocess, runpy, json, random

ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
CHA, HARNESS = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path[:0] = [HARNESS, CHA]
import checklist as cl, price_compare as pc, chagap_calculator as calc
import streamlit as st  # 가짜 모듈

RESULTS = []
def record(tid, group, desc, expected, actual, ok):
    RESULTS.append({"id": tid, "group": group, "desc": desc, "expected": expected,
                    "actual": str(actual)[:300], "result": "PASS" if ok else "FAIL"})

BASE = dict(car_price=15000000, region="수도권", mileage=60000, car_age=5, driver_age=30,
            driver_exp=5, has_accident="N", car_category="승용 / 1,600~2,000cc 미만")
RES = calc.calculate_total_cost(**BASE)
DEALER_ONLY = {"perf_record", "inspect_dealer", "contract_docs", "contract_place", "warranty_dates"}
def ids(items): return [it["id"] for it in items]
def by_id(items, i): return next((it for it in items if it["id"] == i), None)

# ---------------- F. checklist.py 로직 ----------------
d = cl.build_checklist("dealer", res=RES)
record("F1", "정상", "매매업체 체크리스트 생성", "3단계 모두 항목이 있고 id 중복 없음",
       f"{len(d)}개, 단계별 { {p: sum(i['phase']==p for i in d) for p in cl.PHASES} }",
       len(d) > 0 and len(set(ids(d))) == len(d) and all(any(i["phase"] == p for i in d) for p in cl.PHASES))
p = cl.build_checklist("private", res=RES)
record("F2", "정상", "개인 직거래 체크리스트", "매매업자 전용 항목 제외, 직접 점검 항목 포함",
       f"{len(p)}개, 전용 항목 남음={sorted(set(ids(p)) & DEALER_ONLY)}",
       not (set(ids(p)) & DEALER_ONLY) and "inspect_private" in ids(p))
record("F2b", "정상", "매매업체에는 '개인 전용' 항목이 없음", "inspect_private 없음, 전용 항목은 모두 있음",
       f"inspect_private={'inspect_private' in ids(d)}, 전용 누락={sorted(DEALER_ONLY - set(ids(d)))}",
       "inspect_private" not in ids(d) and DEALER_ONLY <= set(ids(d)))
ev = [("승용 전기/수소차", True), ("화물 전기차", True), ("승용 / 1,000~1,600cc 미만", False), ("", False)]
got = [(c, "ev_battery" in ids(cl.build_checklist("dealer", car_category=c))) for c, _ in ev]
record("F3", "정상", "전기차 항목은 전기차 차종에서만", "전기 2종만 배터리 항목 포함", got, all(g == w for (_, g), (_, w) in zip(got, ev)))
bad = [c for c in calc.CAR_WEIGHTS if ("ev_battery" in ids(cl.build_checklist("dealer", car_category=c))) != (c in cl.EV_CATEGORIES)]
record("F3b", "정상", "카체크의 모든 차종(CAR_WEIGHTS)에 대해 전기차 항목 규칙 적용", "예외 없음", f"어긋난 차종={bad}", not bad)
s = cl.build_checklist("dealer", level="suspect", diff_pct=-65.0)
first_pre = [i for i in s if i["phase"] == "계약 전"][0]
record("F4", "시세 판정 연결", "허위매물 의심(suspect) 판정", "'실제 판매 중' 항목에 이유가 붙고 계약 전 맨 위로 올라옴",
       f"맨 위={first_pre['id']}, 이유={by_id(s,'real_listing')['reason']}",
       first_pre["id"] == "real_listing" and "65" in by_id(s, "real_listing")["reason"])
q = cl.build_checklist("dealer", level="pricey", diff_pct=22.5)
record("F5", "시세 판정 연결", "다소 비쌈(pricey) 판정", "시세 재확인 항목에 이유, 허위매물 항목에는 이유 없음",
       f"{by_id(q,'price_recheck')['reason']} / 허위={by_id(q,'real_listing')['reason']!r}",
       "22.5" in by_id(q, "price_recheck")["reason"] and by_id(q, "real_listing")["reason"] == "")
f = cl.build_checklist("dealer", level="fair", diff_pct=0.0)
record("F5b", "시세 판정 연결", "적정가(fair) 판정", "가격 때문에 붙는 이유가 없음", [i["id"] for i in f if i["reason"]], not any(i["reason"] for i in f))
n = cl.build_checklist("dealer", level=None, diff_pct=None, mileage=0, car_age=0)
record("F6", "경계값", "시세 비교 없음 + 연식 0 + 주행거리 0", "오류 없이 생성, 이유 없음(0으로 나누지 않음)", f"{len(n)}개, 이유={[i['id'] for i in n if i['reason']]}",
       len(n) > 0 and not any(i["reason"] for i in n))
hi = cl.build_checklist("dealer", mileage=150000, car_age=5)
at = cl.build_checklist("dealer", mileage=75000, car_age=5)      # 연 15,000km 정확히 = 기준과 같음
over = cl.build_checklist("dealer", mileage=75005, car_age=5)    # 연 15,001km
record("F7", "경계값", "연평균 주행거리 기준(연 15,000km)", "15,000km는 해당 없음, 초과(150,000km/5년=30,000km·15,001km)는 이유 표시",
       f"15,000km→{bool(by_id(at,'mileage_check')['reason'])}, 15,001km→{bool(by_id(over,'mileage_check')['reason'])}, 30,000km→{bool(by_id(hi,'mileage_check')['reason'])}",
       not by_id(at, "mileage_check")["reason"] and bool(by_id(over, "mileage_check")["reason"]) and bool(by_id(hi, "mileage_check")["reason"]))
try:
    cl.build_checklist("online"); r = "오류 없음"
except ValueError as e:
    r = f"ValueError: {e}"
record("F8", "잘못된 입력", "판매자 유형에 'online'", "ValueError와 안내 문구", r, r.startswith("ValueError") and "dealer" in r)
for seller in ("dealer", "private"):
    items = cl.build_checklist(seller, res=RES)
    bad = [i["id"] for i in items if not (i["text"] and i["detail"] and i["source"] and i["level"] in ("필수", "권장") and i["phase"] in cl.PHASES)]
    record(f"F9-{seller}", "데이터 점검", f"{seller} 항목마다 문구·설명·출처·구분·단계가 채워져 있는가", "빈 칸 없음", f"빈 칸 있는 항목={bad}", not bad)
src = [(i["id"], cl.source_text(i)) for i in d]
record("F10", "출처 표시", "공식 출처 포함 여부를 문구로 표시", "official=False 항목은 '2차 자료', True는 '공식 출처 포함'",
       f"2차 자료 {sum('2차 자료' in t for _, t in src)}개 / 공식 포함 {sum('공식 출처 포함' in t for _, t in src)}개",
       all(("2차 자료" in t) == (not by_id(d, i)["official"]) and ("공식 출처 포함" in t) == by_id(d, i)["official"] for i, t in src))
cd, cp = by_id(cl.build_checklist("dealer", res=RES), "cost_compare")["detail"], by_id(cl.build_checklist("private", res=RES), "cost_compare")["detail"]
record("F11", "계산 결과 연결", "견적 비교 항목에 카체크 금액 표시(개인 직거래는 상사 매도비·성능책임보험 제외)",
       "매매업체: 취득세·매도비·성능책임보험 / 개인: 취득세·이전등록비만",
       f"업체={cd[:70]}… / 개인={cp[:55]}…",
       f"{RES['registration_tax']:,}" in cd and f"{RES['dealer_fee']:,}" in cd and f"{RES['perf_ins']:,}" in cd
       and f"{RES['registration_tax']:,}" in cp and "상사 매도비" not in cp and "성능책임보험" not in cp)
ins = by_id(cl.build_checklist("dealer", res=RES), "insurance")["detail"]
record("F12", "계산 결과 연결", "보험 항목에 카체크 예상 보험료 범위 표시", "ins_min~ins_max 금액 포함",
       ins[:60], f"{RES['ins_min']:,}" in ins and f"{RES['ins_max']:,}" in ins)
record("F13", "계산 결과 연결", "계산 결과 없이(res=None) 생성", "오류 없이 생성, 금액 문구 없음",
       "OK", "카체크 계산(추정)" not in by_id(cl.build_checklist("dealer"), "cost_compare")["detail"])
wd = by_id(cl.build_checklist("dealer"), "warranty_dates")["detail"]
record("F13b", "근거 최신성", "보증 기한 항목에 제도 변경 예정(2026.8.6 국토교통부 보호대책) 안내가 있는가", "'2026.8.6'과 '달라질 수 있습니다' 포함",
       wd[-110:], "2026.8.6" in wd and "달라질 수 있습니다" in wd)
# 판정 구간 통합(price_level)과 기존 문구(judge_price)가 어긋나지 않는지 -100%~+100%를 0.1%씩 전수 점검
mism = [x / 10 for x in range(-1000, 1001) if pc.judge_price(x / 10) != {c: t for _, c, t in pc.PRICE_LEVELS}.get(pc.price_level(x / 10), pc.VERY_PRICEY[1])]
record("F14", "회귀", "price_level과 judge_price가 모든 구간에서 같은 판정(-100~+100%, 0.1% 간격 2,001점)", "불일치 0건", f"불일치 {len(mism)}건 {mism[:3]}", not mism)
edges = {-50.1: "suspect", -50: "suspect", -49.9: "cheap", -10: "cheap", -9.9: "fair", 10: "fair", 10.1: "pricey", 30: "pricey", 30.1: "very_pricey"}
got = {k: pc.price_level(k) for k in edges}
record("F15", "경계값", "판정 경계값(12주차까지의 기준과 동일해야 함)", "≤-50 의심, ≤-10 저렴, ≤10 적정, ≤30 다소 비쌈, 초과 매우 비쌈", got, got == edges)

# summarize: 진행 상황과 안내
pre_req = [i["id"] for i in d if i["phase"] == "계약 전" and i["level"] == "필수"]
s0 = cl.summarize(d, [])
record("F16", "진행 상황", "아무것도 체크하지 않음", "hold + 계약 전 필수 전부 미확인", f"{s0['state']}, 미확인 {len(s0['missing_pre_required'])}/{s0['pre_required_total']}",
       s0["state"] == "hold" and len(s0["missing_pre_required"]) == len(pre_req) and s0["done"] == 0)
s1 = cl.summarize(d, pre_req[:-1])
record("F17", "진행 상황", "계약 전 필수 중 1개만 남김", "hold, 남은 개수 1", f"{s1['state']}, 남은 {len(s1['missing_pre_required'])}", s1["state"] == "hold" and len(s1["missing_pre_required"]) == 1)
s2 = cl.summarize(d, pre_req)
record("F18", "진행 상황", "계약 전 필수를 모두 체크(인수 후 항목은 비워 둠)", "ready (인수한 뒤 항목은 계약 전에 못 하므로 기준에서 제외)", f"{s2['state']}, 전체 {s2['done']}/{s2['total']}",
       s2["state"] == "ready" and s2["done"] < s2["total"])
s3 = cl.summarize(d, [i for i in pre_req if i != "real_listing"], level="suspect")
record("F19", "진행 상황", "허위매물 의심인데 '실제 판매 중' 확인 안 함", "danger (다른 필수를 다 해도 계약금 경고)", s3["state"], s3["state"] == "danger")
s4 = cl.summarize(d, pre_req, level="suspect")
record("F20", "진행 상황", "허위매물 의심 + '실제 판매 중' 확인 완료", "danger 해제(ready)", s4["state"], s4["state"] == "ready")
s5 = cl.summarize(p, ["perf_record", "contract_docs", "없는항목"])
record("F21", "예상 못한 행동", "매매업체로 체크하다 개인 직거래로 바꿈(없어진 항목·모르는 id가 체크 목록에 남음)", "현재 목록에 없는 id는 진행 수에 세지 않음",
       f"done={s5['done']}", s5["done"] == 0)
s6 = cl.summarize(d, ids(d))
record("F22", "경계값", "전부 체크", "done == total, ready", f"{s6['done']}/{s6['total']}, {s6['state']}", s6["done"] == s6["total"] and s6["state"] == "ready")

# ---------------- G. 콘솔(console_app.py) ----------------
def console(lines, timeout=10):
    pr = subprocess.run([sys.executable, os.path.join(CHA, "console_app.py")], input="\n".join(lines) + "\n",
                        capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=CHA, timeout=timeout)
    return pr.returncode, pr.stdout, pr.stderr
NORMAL = ["15000000", "3", "0", "수도권", "60000", "5", "30", "5", "N", "표준", "0"]
rc, out, err = console(NORMAL + ["N"])
record("G1", "정상", "결과를 본 뒤 체크리스트 'N'", "체크리스트 없이 정상 종료, 기존 결과는 그대로", f"rc={rc}, 체크리스트 출력={'[계약 전]' in out}, 총 필요자금={'예상 범위' in out}",
       rc == 0 and "[계약 전]" not in out and "예상 범위" in out)
rc, out, err = console(NORMAL + ["y", "매매업체"])
record("G2", "정상", "'y'(소문자) + 매매업체", "3단계와 매매업자 전용 항목 출력", f"rc={rc}, 단계={[p for p in cl.PHASES if f'[{p}]' in out]}",
       rc == 0 and all(f"[{p}]" in out for p in cl.PHASES) and "성능·상태점검기록부를 받고" in out
       and "정비소 등 전문가에게 차량을 직접 점검받기" not in out and "매매업체 구매 기준" not in out)
rc, out, err = console(NORMAL + ["Y", "개인"])
record("G3", "정상", "Y + 개인 직거래", "매매업자 전용 항목 없음 + 총 필요자금 안내 문구", f"rc={rc}",
       rc == 0 and "성능·상태점검기록부를 받고" not in out and "정비소 등 전문가에게 차량을 직접 점검받기" in out and "매매업체 구매 기준" in out)
rc, out, err = console(NORMAL + ["maybe", "Y", "중고차상", "개인"])
record("G4", "잘못된 입력", "Y/N 칸에 'maybe', 판매자 칸에 '중고차상' 입력 후 정정", "오류 안내 후 다시 입력받아 정상 출력",
       f"rc={rc}, 오류 {out.count('[오류]')}회", rc == 0 and out.count("[오류]") == 2 and "[계약 전]" in out)
rc, out, err = console(NORMAL)
record("G5", "예상 못한 행동", "체크리스트 질문에서 입력이 끊김(EOF)", "오류 없이 안내 후 종료 (영어 오류로 꺼지지 않음)",
       f"rc={rc}, stderr={err.strip().splitlines()[-1:] or '(없음)'}", rc == 0 and "Traceback" not in err)

# ---------------- H. 웹 화면(app.py) — 가짜 streamlit ----------------
APP = os.path.join(CHA, "app.py")
def run_app(press=(), sel=None, num=None):
    st.PRESS.clear(); st.PRESS.update(press); st.LOG.clear()
    st.SEL.clear(); st.SEL.update(sel or {}); st.NUM.clear(); st.NUM.update(num or {})
    try:
        runpy.run_path(APP, run_name="app"); return "OK", list(st.LOG)
    except st.StopException:
        return "STOP", list(st.LOG)
    except Exception as e:
        return f"{type(e).__name__}: {e}", list(st.LOG)
    finally:
        st._end_run()
def texts(log, kinds): return [t for k, t in log if k in kinds]
def boxes(log): return [t for k, t in log if k == "checkbox"]
CAR = {"차명": "아반떼(AVANTE)"}; YEAR = {"제작연도": 2019}
def prepare():
    st.session_state.clear(); run_app(sel=CAR, num=YEAR); run_app(press={"이 차 정보로 채우기"}, sel=CAR, num=YEAR)

prepare()
status, log = run_app(sel=CAR, num=YEAR)
record("H1", "정상", "채우기만 하고 ④ 계산하기를 누르기 전", "결과·체크리스트가 보이지 않음", f"{status}, 체크리스트={'체크리스트' in ' '.join(texts(log, {'subheader'}))}",
       status == "OK" and not any("체크리스트" in t for t in texts(log, {"subheader"})) and not boxes(log))
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR)
n_dealer = len(cl.build_checklist("dealer", car_category=st.session_state["car_category"]))
record("H2", "정상", "④ 계산하기 → 체크리스트 표시", f"체크박스 {n_dealer}개(매매업체 기본), 진행바, 총 필요자금과 같은 화면",
       f"{status}, 체크박스 {len(boxes(log))}개, 진행바={texts(log, {'progress'})[:1]}",
       status == "OK" and len(boxes(log)) == n_dealer and any("총 필요자금" in t for t in texts(log, {"metric"})) and len(texts(log, {"progress"})) == 1)
# 핵심: 체크박스를 눌러 화면이 다시 실행돼도(버튼은 이번 실행에서 False) 결과가 사라지지 않는가
st.session_state["chk_history_365"] = True       # 사용자가 체크박스를 누른 것과 같은 상태 변화
status, log = run_app(sel=CAR, num=YEAR)         # 버튼은 누르지 않은 다시 실행
prog = texts(log, {"progress"})
record("H3", "예상 못한 행동", "체크박스를 눌러 화면이 다시 실행됨(④ 버튼은 이번 실행에서 눌리지 않음)", "결과와 체크리스트가 그대로 남고, 진행바가 1개 확인으로 바뀜",
       f"{status}, 총 필요자금={any('총 필요자금' in t for t in texts(log, {'metric'}))}, 진행바={prog[:1]}",
       status == "OK" and any("총 필요자금" in t for t in texts(log, {"metric"})) and prog and "확인한 항목 1 /" in prog[0])
# 같은 시나리오를 13주차 변경 전(12주차) app.py로 돌려 이 기능 추가 때문에 생긴 문제를 직접 비교
if len(sys.argv) > 3 and os.path.isdir(sys.argv[3]):
    OLD = os.path.abspath(sys.argv[3])
    st.session_state.clear()
    def run_old(press=(), sel=None, num=None):
        st.PRESS.clear(); st.PRESS.update(press); st.LOG.clear(); st.SEL.clear(); st.SEL.update(sel or {}); st.NUM.clear(); st.NUM.update(num or {})
        runpy.run_path(os.path.join(OLD, "app.py"), run_name="app"); return list(st.LOG)
    run_old(sel=CAR, num=YEAR); run_old(press={"이 차 정보로 채우기"}, sel=CAR, num=YEAR)
    run_old(press={"④ 계산하기"}, sel=CAR, num=YEAR)
    log_old = run_old(sel=CAR, num=YEAR)   # 체크박스 같은 위젯을 눌러 다시 실행된 상황
    record("H3b", "비교", "(참고) 12주차 app.py에서 위젯을 눌러 다시 실행되면?", "결과가 사라짐 = 체크박스를 넣으려면 구조를 바꿔야 한다는 근거",
           f"총 필요자금 표시={any('총 필요자금' in t for t in texts(log_old, {'metric'}))}",
           not any("총 필요자금" in t for t in texts(log_old, {"metric"})))
    st.session_state.clear(); prepare(); run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR); st.session_state["chk_history_365"] = True
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR)
record("H4", "정상", "체크한 상태에서 ④ 계산하기를 다시 누름", "체크 상태 유지", f"진행바={texts(log, {'progress'})[:1]}", "확인한 항목 1 /" in (texts(log, {"progress"}) or [""])[0])
# 판매자 유형 전환
st.session_state["chk_perf_record"] = True       # 매매업체 전용 항목에 체크
status, log = run_app(sel={**CAR, "판매": "개인 직거래"}, num=YEAR)
n_priv = len(cl.build_checklist("private", car_category=st.session_state["car_category"]))
record("H5", "정상", "판매자 유형을 '개인 직거래'로 전환", f"체크박스 {n_priv}개, 매매업자 전용 항목 없음, 총 필요자금 안내 문구",
       f"{status}, {len(boxes(log))}개", len(boxes(log)) == n_priv and not any("성능·상태점검기록부를 받고" in b for b in boxes(log))
       and any("매매업체 구매를 가정" in t for t in texts(log, {"caption"})))
status, log = run_app(sel={**CAR, "판매": "매매업체(딜러)"}, num=YEAR)
record("H5b", "예상 못한 행동", "매매업체 전용 항목을 체크 → 개인 직거래로 전환 → 다시 매매업체로", "공통 항목 체크는 유지. (알려진 한계) 그 사이 그려지지 않은 매매업체 전용 항목의 체크는 streamlit이 지움",
       f"공통 chk_history_365={st.session_state.get('chk_history_365')}, 전용 chk_perf_record={st.session_state.get('chk_perf_record')}",
       st.session_state.get("chk_history_365") is True and st.session_state.get("chk_perf_record") in (None, False))
# 다른 차로 채우면 초기화
st.session_state["chk_registry"] = True
run_app(sel={"차명": "레이"}, num=YEAR)
status, log = run_app(press={"이 차 정보로 채우기"}, sel={"차명": "레이"}, num=YEAR)
left = [k for k in st.session_state if k.startswith("chk_")]
record("H6", "예상 못한 행동", "체크한 뒤 다른 차(레이)로 '이 차 정보로 채우기'", "이전 차의 결과와 체크 상태가 지워짐(다른 차의 체크가 남지 않음)",
       f"show_result={st.session_state['show_result']}, 남은 체크 키={left}", st.session_state["show_result"] is False and not left)
status, log = run_app(sel={"차명": "레이"}, num=YEAR)
record("H6b", "예상 못한 행동", "H6 다음 다시 실행", "체크리스트가 보이지 않음", f"체크박스 {len(boxes(log))}개", not boxes(log))
# 시세 비교 없는 경우
prepare(); run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR)
st.session_state["car_price"] = 32636145   # 채워진 시세 그대로 → 판정 생략 (E4b와 같은 상황)
status, log = run_app(sel=CAR, num=YEAR)
record("H7", "예상 못한 행동", "판정이 생략되는 경우(광고가격=채운 시세 그대로)에도 체크리스트 표시", "오류 없이 체크리스트 표시, '허위매물' 경고는 없음",
       f"{status}, 체크박스 {len(boxes(log))}개, 오류창={texts(log, {'error'})[:1]}", status == "OK" and len(boxes(log)) > 0 and not texts(log, {"error"}))
# 허위매물 의심: 국내 시세 1억, 광고 3천2백만 → -67%
prepare(); st.session_state["car_price"] = 32000000
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num={**YEAR, "국내 시": 100000000})
errs = texts(log, {"error"})
record("H8", "시세 판정 연결", "국내 시세 1억 대비 광고 3,200만원(-68%)", "허위매물 의심 판정 + 체크리스트 위 빨간 경고(계약금 보내지 말 것) + '이번 차에서 특히 확인' 표시",
       f"{status}, 오류창={[e[:40] for e in errs]}", status == "OK" and any("계약금" in e for e in errs)
       and any("이번 차에서 특히 확인" in t for t in texts(log, {"caption"})))
st.session_state["chk_real_listing"] = True
status, log = run_app(sel=CAR, num={**YEAR, "국내 시": 100000000})
errs2 = [e for e in texts(log, {"error"}) if "계약금" in e]
record("H8b", "시세 판정 연결", "H8에서 '실제 판매 중인 매물인지' 체크", "계약금 경고가 사라지고 '필수 항목 N개 미확인' 경고로 바뀜",
       f"계약금 경고={len(errs2)}개, 경고창={[w[:30] for w in texts(log, {'warning'}) if '필수' in w]}", not errs2 and any("필수 항목" in w for w in texts(log, {"warning"})))
# 전기차
prepare(); st.session_state["car_category"] = "승용 전기/수소차"
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR)
record("H9", "정상", "차종을 전기차로 바꾸고 계산", "배터리 항목이 체크리스트에 추가됨", f"배터리 항목={any('배터리' in b for b in boxes(log))}",
       status == "OK" and any("배터리" in b for b in boxes(log)))
# 광고가격 0 → 오류, 체크리스트 없음
prepare(); st.session_state["car_price"] = 0
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR)
record("H10", "빈 입력", "광고가격 0으로 계산", "광고가격 안내만 나오고 체크리스트는 없음", f"{status}, 체크박스 {len(boxes(log))}개, 오류={texts(log, {'error'})[:1]}",
       status == "OK" and not boxes(log) and any("광고가격" in e for e in texts(log, {"error"})))
# 전부 체크 → 진행바 1.0 범위 확인 (st.progress는 0~1을 벗어나면 오류)
prepare(); run_app(press={"④ 계산하기"}, sel=CAR, num=YEAR)
for i in cl.build_checklist("dealer", car_category=st.session_state["car_category"]):
    st.session_state[f"chk_{i['id']}"] = True
status, log = run_app(sel=CAR, num=YEAR)
record("H11", "경계값", "모든 항목 체크", "진행바 1.000, 초록색 안내(success)", f"{status}, {texts(log, {'progress'})[:1]}",
       status == "OK" and texts(log, {"progress"})[:1] and texts(log, {"progress"})[0].startswith("1.000")
       and any("모두 확인" in t for t in texts(log, {"success"})))
# 무작위 클릭 200회(체크·판매자 전환·계산 버튼·차 바꾸기)
random.seed(13); st.session_state.clear(); run_app(sel=CAR, num=YEAR); run_app(press={"이 차 정보로 채우기"}, sel=CAR, num=YEAR)
all_ids = [i["id"] for i in cl.ITEMS]; bad = []
for n in range(200):
    act = random.choice(["tick", "seller", "calc", "refill", "tick", "tick"])
    press = set(); sel = dict(CAR)
    if act == "tick": st.session_state[f"chk_{random.choice(all_ids)}"] = random.choice([True, False])
    elif act == "seller": sel["판매"] = random.choice(list(cl.SELLERS.values()))
    elif act == "calc": press = {"④ 계산하기"}
    else: press = {"이 차 정보로 채우기"}
    s_, _ = run_app(press=press, sel=sel, num=YEAR)
    if s_ != "OK": bad.append((n, act, s_))
record("H12", "반복 실행", "체크·판매자 전환·계산·다시 채우기를 무작위로 200회", "오류 0회", f"오류 {len(bad)}회 {bad[:2]}", not bad)

# ---------------- 출력 ----------------
out_path = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "week13_results.json")
json.dump(RESULTS, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in RESULTS:
    print(f"{r['result']:4} {r['id']:5} [{r['group']}] {r['desc']}\n       기대: {r['expected']}\n       실제: {r['actual']}")
print(f"\n총 {len(RESULTS)}건 / PASS {sum(r['result']=='PASS' for r in RESULTS)} / FAIL {sum(r['result']=='FAIL' for r in RESULTS)}")
