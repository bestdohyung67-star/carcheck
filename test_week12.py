# 12주차 Test & Debug 자동 점검 스크립트
# 실행(cha 폴더에서): python test_week12.py . fake_streamlit
# 각 Test Case를 실제 코드로 실행하고, 기대 동작과 실제 결과를 그대로 기록한다.
import sys, os, shutil, subprocess, tempfile, runpy, json, time

ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}  # 윈도우에서도 자식 프로세스 출력(한글·이모지)을 UTF-8로 주고받기

CHA, HARNESS = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path[:0] = [HARNESS, CHA]
import chagap_calculator as calc, price_compare as pc, korea_data as kd, car_names_ko as ko
import streamlit as st  # 가짜 모듈

RESULTS = []
def record(tid, group, desc, expected, actual, ok):
    RESULTS.append({"id": tid, "group": group, "desc": desc, "expected": expected,
                    "actual": str(actual)[:300], "result": "PASS" if ok else "FAIL"})

BASE = dict(car_price=15000000, region="수도권", mileage=60000, car_age=5, driver_age=30,
            driver_exp=5, has_accident="N", car_category="승용 / 1,600~2,000cc 미만")

def calc_try(**over):
    try:
        return "OK", calc.calculate_total_cost(**{**BASE, **over})
    except ValueError as e:
        return "ValueError", str(e)
    except Exception as e:
        return type(e).__name__, str(e)

# ---------------- A. 계산 엔진: 정상·경계·비정상 ----------------
kind, r = calc_try()
record("A1", "정상", "아반떼급 1,500만원 기본 입력", "계산 성공, 총액 > 광고가",
       f"{r['total_cost_min']:,}~{r['total_cost_max']:,}" if kind == "OK" else r,
       kind == "OK" and r["total_cost_min"] > 15000000)
for tid, field, val, should_ok in [
        ("A2", "car_price", 1, True), ("A3", "car_price", 500000000, True), ("A4", "car_price", 500000001, False),
        ("A5", "car_price", 0, False), ("A6", "driver_age", 18, True), ("A7", "driver_age", 17, False),
        ("A8", "driver_age", 100, True), ("A9", "mileage", 1000000, True), ("A10", "mileage", -1, False),
        ("A11", "car_age", 41, False), ("A12", "annual_km", 100001, False)]:
    over = {field: val}
    if field == "driver_age":
        over["driver_exp"] = 0
    kind, r = calc_try(**over)
    record(tid, "경계값", f"{field}={val:,}", "계산 성공" if should_ok else "ValueError(범위 안내)",
           f"{kind}: {r if kind != 'OK' else format(r['total_cost_min'], ',')}", (kind == "OK") == should_ok)
kind, r = calc_try(driver_age=30, driver_exp=12)
record("A13", "경계값", "경력 = 나이-18 (30세, 12년)", "계산 성공", kind, kind == "OK")
kind, r = calc_try(driver_age=30, driver_exp=13)
record("A14", "비정상", "경력 > 나이-18 (30세, 13년)", "ValueError", f"{kind}: {r}", kind == "ValueError")
kind, r = calc_try(car_price="15000000")
record("A15", "비정상", "가격을 문자열 '15000000'로 전달", "ValueError(정수 안내)", f"{kind}: {r}", kind == "ValueError")
kind, r = calc_try(car_price=15000000.5)
record("A16", "비정상", "가격을 실수 15000000.5로 전달", "ValueError(정수 안내)", f"{kind}: {r}", kind == "ValueError")
kind, r = calc_try(car_price=True)
record("A17", "비정상", "가격에 True(불리언) 전달", "ValueError", f"{kind}: {r if kind!='OK' else r['car_price']}", kind == "ValueError")
kind, r = calc_try(region="서울")
record("A18", "비정상", "지역 '서울'", "ValueError", f"{kind}: {r}", kind == "ValueError")
kind, r = calc_try(car_category="트럭")
record("A19", "비정상", "없는 차종 '트럭'", "ValueError", f"{kind}: {r}", kind == "ValueError")
kind, r = calc_try(has_accident="y")
record("A20", "비정상", "사고이력 소문자 'y'", "ValueError(엔진은 대문자만)", f"{kind}: {r}", kind == "ValueError")
kind, r = calc_try(car_price=500000000, base_price=500000000, car_category="승용 / 2,000cc 이상")
record("A21", "극단값", "5억 차량 + 시가표준액 5억", "계산 성공·음수/오버플로 없음",
       f"{kind}: 취득세 {r['registration_tax']:,}" if kind == "OK" else r, kind == "OK" and r["registration_tax"] == 35000000)
kind, r = calc_try(car_price=1, car_category="경차 / 1,000cc 미만")
record("A22", "극단값", "1원 경차 (경차 감면 75만원 > 세금)", "취득세가 음수가 되지 않음(0원)",
       f"취득세 {r['registration_tax']:,}" if kind == "OK" else r, kind == "OK" and r["registration_tax"] >= 0)
kind, r = calc_try(car_price=1, car_category="승용 전기/수소차")
record("A23", "극단값", "1원 전기차 (감면 140만원 > 세금)", "취득세가 음수가 되지 않음(0원)",
       f"취득세 {r['registration_tax']:,}" if kind == "OK" else r, kind == "OK" and r["registration_tax"] >= 0)
kind, r = calc_try(car_price=1)
record("A24", "극단값", "1원 승용차 총액 증가율", "오류 없이 출력(증가율이 비정상적으로 큼)",
       f"+{r['extra_ratio_min']}% ~ +{r['extra_ratio_max']}%" if kind == "OK" else r, kind == "OK")
# 반복 실행 일관성
outs = {json.dumps(calc.calculate_total_cost(**BASE), sort_keys=True, ensure_ascii=False) for _ in range(1000)}
record("A25", "반복 실행", "같은 입력 1,000회 계산", "결과 1종류", f"서로 다른 결과 {len(outs)}종류", len(outs) == 1)

# ---------------- B. 콘솔 버전 입력 (실제 프로세스에 키보드 입력을 흘려보냄) ----------------
def console(lines, timeout=10):
    p = subprocess.run([sys.executable, os.path.join(CHA, "console_app.py")], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=CHA, timeout=timeout)
    return p.returncode, p.stdout, p.stderr

NORMAL = ["15000000", "3", "0", "수도권", "60000", "5", "30", "5", "N", "표준", "0"]
rc, out, err = console(NORMAL)
record("B1", "정상", "콘솔 정상 입력 11개", "총 필요자금 출력, 종료코드 0",
       f"rc={rc}, '총 필요자금' 출력={'예상 범위' in out}", rc == 0 and "예상 범위" in out)
rc, out, err = console(["1,500만원"] + NORMAL[1:])
shown = [l.strip() for l in out.splitlines() if "차량 표시가" in l]
record("B2", "잘못된 입력", "가격에 '1,500만원' 입력", "15,000,000으로 인식",
       shown or [l for l in out.splitlines() if "[오류]" in l][:1], any("15,000,000" in l for l in shown))
rc, out, err = console(["abc"] + NORMAL)
record("B3", "잘못된 입력", "가격에 'abc'", "오류 안내 후 다시 입력", f"rc={rc}, {[l for l in out.splitlines() if '[오류]' in l][:1]}",
       rc == 0 and "[오류]" in out)
rc, out, err = console([""] + NORMAL)
record("B4", "빈 입력", "가격에 Enter만", "'값을 입력해주세요' 후 다시 입력", f"rc={rc}, {'값을 입력해주세요' in out}",
       rc == 0 and "값을 입력해주세요" in out)
rc, out, err = console(["-5"] + NORMAL)
record("B5", "잘못된 입력", "가격 -5", "범위 오류 후 다시 입력", [l for l in out.splitlines() if "[오류]" in l][:1], "[오류]" in out and rc == 0)
rc, out, err = console(["0"] + NORMAL)
line = [l for l in out.splitlines() if "[오류]" in l][:1]
record("B6", "경계값", "가격 0", "오류 문구에 1 이상 안내", line, bool(line) and "1 이상" in line[0])
rc, out, err = console(["inf"] + NORMAL)
record("B7", "예상 못한 입력", "가격에 'inf'", "오류 안내 후 다시 입력(프로그램 유지)",
       f"rc={rc}, stderr 마지막 줄: {err.strip().splitlines()[-1] if err.strip() else '(없음)'}", rc == 0)
rc, out, err = console(["nan"] + NORMAL)
record("B8", "예상 못한 입력", "가격에 'nan'", "오류 안내 후 다시 입력", f"rc={rc}, {err.strip().splitlines()[-1] if err.strip() else '오류 안내'}", rc == 0)
rc, out, err = console(["15000000.9"] + NORMAL)
record("B9", "예상 못한 입력", "가격에 소수 '15000000.9'", "정수 안내 또는 반올림 명시",
       f"rc={rc}, 결과에 표시된 가격: {[l.strip() for l in out.splitlines() if '차량 표시가' in l]}",
       "15,000,001" in out or "정수" in out)
rc, out, err = console(["15000000", "12"] + NORMAL[1:])
record("B10", "잘못된 입력", "차종 메뉴에 12(범위 밖)", "번호 오류 후 다시 입력", f"rc={rc}, {'1부터 11' in out}", rc == 0 and "1부터 11" in out)
rc, out, err = console(NORMAL[:7] + ["13"] + NORMAL[7:])
record("B11", "경계값", "30세에 경력 13년", "최대 12년 안내 후 다시 입력", [l for l in out.splitlines() if "[오류]" in l][:1], "12 이하" in out)
rc, out, err = console(NORMAL[:8] + ["y"] + NORMAL[9:])
record("B12", "잘못된 입력", "사고이력 소문자 'y'", "Y로 인식", f"rc={rc}, 결과 출력={'예상 범위' in out}", rc == 0 and "예상 범위" in out)
rc, out, err = console(["15000000", "3"])
record("B13", "예상 못한 행동", "입력 도중 입력이 끊김(EOF, Ctrl+D·Ctrl+Z)", "안내 후 정상 종료",
       f"rc={rc}, stderr 마지막 줄: {err.strip().splitlines()[-1] if err.strip() else '(없음)'}", rc == 0 and not err.strip())
line = [l for l in console(["600000000"] + NORMAL)[1].splitlines() if "[오류]" in l][:1]
record("B14", "경계값", "가격 6억(상한 초과)", "5억 이하 안내", line, bool(line) and "500,000,000 이하" in line[0])

rc, out, err = console(["1억2000만"] + NORMAL[1:])
record("B15", "잘못된 입력", "가격에 '1억2000만' (억·만 단위)", "120,000,000으로 인식",
       [l.strip() for l in out.splitlines() if "차량 표시가" in l] or [l for l in out.splitlines() if "[오류]" in l][:1], "120,000,000" in out)
rc, out, err = console(["1만5천"] + NORMAL)
record("B16", "잘못된 입력", "가격에 '1만5천' (천 단위)", "15,000으로 인식하거나 오류 안내 후 다시 입력(종료되지 않음)",
       f"rc={rc}, {[l for l in out.splitlines() if '[오류]' in l][:1]}", rc == 0)

# ---------------- C. 데이터·차명 처리 ----------------
specs, prices = kd.load_specs(), kd.load_prices()
data = pc.load_dataset()
try:
    kd.lookup("없는차", 2020, specs, prices); r = "예외 없음"
except ValueError as e:
    r = f"ValueError: {e}"
record("C1", "데이터 없음", "목록에 없는 차명 조회", "ValueError로 안내", r, r.startswith("ValueError"))
r = kd.lookup("동해고소작업차", 2020, specs, prices)
record("C2", "데이터 없음", "특수차(고소작업차) 차종 판별", "차종 None + 이유 안내", f"{r['category']} / {r['reason']}", r["category"] is None)
info = pc.get_market_info(data, "Hyundai", "Elantra", 1990)
record("C3", "데이터 없음", "아반떼(Elantra) 1990년식 시세", "insufficient_data", info["status"], info["status"] == "insufficient_data")
info = pc.get_market_info(data, "Hyundai", "Elantra", 2026)
record("C4", "데이터 없음", "아반떼(Elantra) 2026년식 시세", "insufficient_data 또는 참고용(확대)",
       f"{info['status']}, 확대={info.get('expanded')}, {info.get('sample_count')}건", info["status"] != "ok" or info.get("expanded"))
r = kd.lookup("아반떼(AVANTE)", 1990, specs, prices)
record("C5", "극단값", "아반떼 1990년식 시가표준액", "잔가율 하한(20년) 적용, 0 이상",
       f"{r['standard_price']['median']:,}원, 경과 {r['standard_price']['elapsed']}년" if r["standard_price"] else None,
       bool(r["standard_price"]) and r["standard_price"]["median"] >= 0)
try:
    pc.usd_to_krw(10000, 0); r = "예외 없음"
except ValueError as e:
    r = f"ValueError: {e}"
record("C6", "비정상", "환율 0으로 환산", "ValueError", r, r.startswith("ValueError"))
try:
    r = pc.price_diff_pct(15000000, 0)
except Exception as e:
    r = f"{type(e).__name__}: {e}"
record("C7", "비정상", "기준 시세 0원으로 가격차 계산", "오류 대신 안내(앱은 시세 0이면 판정 생략)", r, not str(r).startswith("ZeroDivision"))
# 차명 연결 검사: 해외 모델과 연결된 국내 차명 전체에 대해, 브랜드가 맞는지 확인
BRAND_KO = {"Hyundai": "현대", "Kia": "기아", "Genesis": "제네시스"}
linked = []
for s in specs:
    m = pc.find_us_model(data, s["차명"], ko.model_ko)
    if m:
        linked.append((s["차명"], m))
record("C8", "정상", "국내 차명 → 해외 모델 연결 수", "0보다 큼", f"{len(linked)}개 연결", len(linked) > 0)

# ---------------- D. 파일 문제 ----------------
tmp = tempfile.mkdtemp()
for f in [x for x in os.listdir(CHA) if os.path.isfile(os.path.join(CHA, x))]:
    shutil.copy(os.path.join(CHA, f), tmp)
os.remove(os.path.join(tmp, "used_cars.csv"))
p = subprocess.run([sys.executable, "-c", "import price_compare as pc; pc.load_dataset()"], cwd=tmp, capture_output=True, text=True, encoding="utf-8", env=ENV)
record("D1", "데이터 없음", "used_cars.csv 파일이 없을 때", "알아볼 수 있는 안내 메시지",
       p.stderr.strip().splitlines()[-1] if p.stderr.strip() else "정상", "FileNotFoundError" not in p.stderr)
shutil.copy(os.path.join(CHA, "used_cars.csv"), tmp)
raw = open(os.path.join(CHA, "used_cars.csv"), encoding="utf-8").read()
open(os.path.join(tmp, "used_cars.csv"), "w", encoding="utf-8-sig").write(raw)  # 엑셀 'CSV UTF-8' 저장 형식(BOM)
p = subprocess.run([sys.executable, "-c", "import price_compare as pc; print(len(pc.load_dataset()))"], cwd=tmp, capture_output=True, text=True, encoding="utf-8", env=ENV)
record("D2", "다른 환경", "used_cars.csv를 엑셀 'CSV UTF-8'(BOM)로 다시 저장", "4,009건 그대로 읽힘",
       p.stdout.strip() or p.stderr.strip().splitlines()[-1], p.stdout.strip() == str(len(data)))
open(os.path.join(tmp, "used_cars.csv"), "w", encoding="cp949", errors="replace").write(raw)  # 한국어 윈도우 엑셀 기본 'CSV'
p = subprocess.run([sys.executable, "-c", "import price_compare as pc; print(len(pc.load_dataset()))"], cwd=tmp, capture_output=True, text=True, encoding="utf-8", env=ENV)
record("D3", "다른 환경", "used_cars.csv를 엑셀 기본 'CSV'(cp949)로 다시 저장", "4,009건 그대로 읽힘",
       p.stdout.strip() or p.stderr.strip().splitlines()[-1], p.stdout.strip() == str(len(data)))
shutil.copy(os.path.join(CHA, "used_cars.csv"), tmp)
raw = open(os.path.join(CHA, "kr_car_specs.csv"), encoding="utf-8-sig").read()
open(os.path.join(tmp, "kr_car_specs.csv"), "w", encoding="cp949", errors="replace").write(raw)
p = subprocess.run([sys.executable, "-c", "import korea_data as kd; print(len(kd.load_specs()))"], cwd=tmp, capture_output=True, text=True, encoding="utf-8", env=ENV)
record("D4", "다른 환경", "kr_car_specs.csv를 엑셀 기본 'CSV'(cp949)로 다시 저장", "2,573개 그대로 읽힘",
       p.stdout.strip() or p.stderr.strip().splitlines()[-1], p.stdout.strip() == str(len(specs)))
shutil.copy(os.path.join(CHA, "kr_car_specs.csv"), tmp)
# 다른 폴더에서 실행 (명령 프롬프트 위치가 cha 폴더가 아닐 때)
p = subprocess.run([sys.executable, os.path.join(tmp, "korea_data.py")], cwd=tempfile.gettempdir(), capture_output=True, text=True, encoding="utf-8", env=ENV)
record("D5", "다른 환경", "cha 폴더 밖에서 korea_data.py 실행", "데이터를 찾아 정상 실행", f"rc={p.returncode}", p.returncode == 0)
shutil.rmtree(tmp)

# ---------------- E. 웹 화면(app.py) — 가짜 streamlit으로 화면 흐름 재현 ----------------
APP = os.path.join(CHA, "app.py")
def run_app(press=(), sel=None, num=None):
    st.PRESS.clear(); st.PRESS.update(press); st.LOG.clear()
    st.SEL.clear(); st.SEL.update(sel or {}); st.NUM.clear(); st.NUM.update(num or {})
    try:
        runpy.run_path(APP, run_name="app")
        return "OK", list(st.LOG)
    except st.StopException:
        return "STOP(화면 멈춤)", list(st.LOG)
    except Exception as e:
        return f"{type(e).__name__}: {e}", list(st.LOG)
    finally:
        st._end_run()   # 13주차: 그려지지 않은 체크박스 상태 정리(실제 streamlit 동작)
def texts(log, kinds):
    return [t for k, t in log if k in kinds]

st.session_state.clear()
status, log = run_app()
record("E1", "정상", "앱 첫 실행(아무것도 안 누름)", "오류 없이 화면 그림", status, status == "OK")
status, log = run_app(press={"④ 계산하기"})
record("E2", "빈 입력", "아무것도 안 넣고 ④ 계산하기", "광고가격을 넣으라는 안내", texts(log, {"error"}), status == "OK")
err = texts(log, {"error"})
record("E2b", "빈 입력", "E2의 오류 문구가 이해하기 쉬운가", "'광고가격을 입력' 같은 안내",
       err, bool(err) and "광고가격" in err[0] and "입력값: 0" not in err[0])
# 아반떼 채우기 → 계산
st.session_state.clear()
CAR = {"차명": "아반떼(AVANTE)"}
run_app(sel=CAR, num={"제작연도": 2019})
status, log = run_app(press={"이 차 정보로 채우기"}, sel=CAR, num={"제작연도": 2019})
ss = dict(st.session_state)
record("E3", "정상", "아반떼 2019 → 이 차 정보로 채우기", "차종·연식·시가표준액·시세 채워짐",
       f"차종={ss['car_category']}, 연식={ss['car_age']}, 시가표준액={ss['base_price']:,}, 가격={ss['car_price']:,}",
       ss["car_price"] > 0 and ss["base_price"] > 0)
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num={"제작연도": 2019})
record("E4", "정상", "채운 뒤 ④ 계산하기", "판정 + 총 필요자금", f"{status}, 판정={texts(log, {'success','warning','error'})[-1:]}",
       status == "OK" and any("총 필요자금" in t for t in texts(log, {"metric"})))
# E4b: 채운 시세를 광고가격으로 그대로 두고 계산 (1차 실행의 E4 결과를 보고 추가한 케이스)
verdicts = [t for t in texts(log, {"success", "warning", "error"}) if "—" in t]
record("E4b", "예상 못한 행동", "채운 시세를 광고가격으로 그대로 두고 계산", "자기 자신과 비교한 '+0.0%' 판정을 내지 않음",
       verdicts or texts(log, {"info"})[:1], not any("+0.0%" in t for t in verdicts))
avante_price = st.session_state["car_price"]
# 아반떼 → 레이 (해외 데이터 없음)로 바꿔서 채우기
RAY = {"차명": "레이"}
run_app(sel=RAY, num={"제작연도": 2019})
status, log = run_app(press={"이 차 정보로 채우기"}, sel=RAY, num={"제작연도": 2019})
ss = dict(st.session_state)
record("E5", "예상 못한 행동", "아반떼 채운 뒤 레이(해외 시세 없음)로 바꿔 채우기", "광고가격·주행거리가 아반떼 값으로 남지 않음",
       f"광고가격={ss['car_price']:,} (아반떼 시세 {avante_price:,}), 주행거리={ss['mileage']:,}, 안내={texts(log, {'success'})[-1:]}",
       ss["car_price"] != avante_price)
status, log = run_app(press={"④ 계산하기"}, sel=RAY, num={"제작연도": 2019})
record("E5b", "빈 입력", "E5 다음, 레이에서 광고가격을 안 고치고 계산", "광고가격을 넣으라는 안내(아반떼 가격으로 계산하지 않음)",
       texts(log, {"error"})[:1] or [t for t in texts(log, {"metric"}) if "총 필요자금" in t][:1],
       any("광고가격" in t for t in texts(log, {"error"})))
# 레이 → 특수차로 바꿔 채우기
SP = {"차명": "동해고소작업차"}
run_app(sel=SP, num={"제작연도": 2019})
status, log = run_app(press={"이 차 정보로 채우기"}, sel=SP, num={"제작연도": 2019})
ss = dict(st.session_state)
record("E6", "예상 못한 행동", "레이(경차) 채운 뒤 고소작업차(특수차)로 바꿔 채우기", "차종이 레이의 '경차'로 남지 않거나 경고 표시",
       f"차종칸={ss['car_category']}, 안내={texts(log, {'success','warning'})[-1:]}",
       ss["car_category"] != "경차 / 1,000cc 미만" or any("직접 선택" in t for t in texts(log, {"success","warning"})))
# 차명을 바꾸고 버튼을 안 누름
st.session_state.clear()
run_app(sel=CAR, num={"제작연도": 2019}); run_app(press={"이 차 정보로 채우기"}, sel=CAR, num={"제작연도": 2019})
status, log = run_app(sel={"차명": "그랜저(GRANDEUR)"}, num={"제작연도": 2019})
record("E7", "예상 못한 행동", "아반떼 채운 뒤 그랜저로 바꾸고 버튼 안 누름", "'다시 눌러야' 경고",
       texts(log, {"warning"}), any("바뀌었습니다" in t for t in texts(log, {"warning"})))
# 국내 시세 극단값
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num={"제작연도": 2019, "국내 시": 1})
verdicts = [t for t in texts(log, {"success", "warning", "error"}) if "—" in t]
record("E8", "극단값", "국내 시세 1원 입력 후 계산", "프로그램이 멈추지 않음", f"{status}, {verdicts[:1]}", status == "OK")
# 13주차: 체크리스트 경고문("…확인한 뒤 계약하세요")의 '확인'이 이 검사를 우연히 통과시켜 가짜 PASS가 되는 것을 발견 →
# 체크리스트 영역 앞(= 광고가 판정 구역)의 문구만 보도록 범위를 좁힘
_cut = next((i for i, (k, t) in enumerate(log) if k == "subheader" and "체크리스트" in t), len(log))
record("E8b", "극단값", "국내 시세 1원 입력 후 계산", "말이 안 되는 시세라는 안내", verdicts[:1],
       any("확인" in t or "비현실" in t for t in texts(log[:_cut], {"warning", "error", "info"})))
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num={"제작연도": 2019, "원/달러": 500})
record("E9", "극단값", "환율 500원(최소)으로 계산", "오류 없이 판정", f"{status}, {texts(log, {'error','warning','success'})[:1]}", status == "OK")
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num={"제작연도": 1990})
record("E10", "데이터 없음", "아반떼 1990년식 선택 후 계산", "오류 없이, 시세 없음 안내",
       f"{status}, {texts(log, {'info','warning'})[:2]}", status == "OK")
status, log = run_app(press={"④ 계산하기"}, sel=CAR, num={"제작연도": 2019, "만 나이": 18, "운전 경": 0})
record("E11", "경계값", "만 18세(경력 칸 최대 0)", "오류 없이 계산", status, status == "OK")
# 같은 화면을 50번 다시 그리기(반복 실행)
st.session_state.clear()
t = time.time(); bad = 0
for i in range(50):
    s_, _ = run_app(press={"④ 계산하기"} if i % 2 else set(), sel=CAR, num={"제작연도": 2019})
    bad += s_ != "OK"
record("E12", "반복 실행", "화면 50회 다시 그리기(계산 버튼 번갈아)", "오류 0회", f"오류 {bad}회, {time.time()-t:.1f}초", bad == 0)
# 프로그램 재시작 = 상태 초기화
st.session_state.clear(); run_app()
record("E13", "재시작", "종료 후 다시 실행(세션 초기화)", "기본값으로 시작", {k: st.session_state[k] for k in ("car_price", "filled_key")},
       st.session_state["car_price"] == 0 and st.session_state["filled_key"] is None)

# E14~E16: 데이터 파일에 문제가 있을 때 웹 화면 (cha 복사본에서 실행)
APP_RUNNER = """
import sys, runpy
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import streamlit as st
try:
    runpy.run_path(sys.argv[2] + '/app.py', run_name='app'); status = 'OK'
except st.StopException:
    status = 'STOP(화면 멈춤)'
except Exception as e:
    status = type(e).__name__ + ': ' + str(e)[:120]
try:
    import price_compare as pc; n = len(pc.load_dataset())
except Exception as e:
    n = type(e).__name__
print(status, '| 해외 데이터', n, '건 |', [t for k, t in st.LOG if k == 'error'][:1])
"""
def app_in_copy(mutate):
    d = tempfile.mkdtemp()
    for f in [x for x in os.listdir(CHA) if os.path.isfile(os.path.join(CHA, x))]:
        shutil.copy(os.path.join(CHA, f), d)
    mutate(d)
    p = subprocess.run([sys.executable, "-c", APP_RUNNER, HARNESS, d], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=d)
    shutil.rmtree(d)
    return (p.stdout.strip() or p.stderr.strip().splitlines()[-1])
def rm_used(d): os.remove(os.path.join(d, "used_cars.csv"))
def bom_used(d):
    raw = open(os.path.join(d, "used_cars.csv"), encoding="utf-8").read()
    open(os.path.join(d, "used_cars.csv"), "w", encoding="utf-8-sig").write(raw)
def cp949_specs(d):
    raw = open(os.path.join(d, "kr_car_specs.csv"), encoding="utf-8-sig").read()
    open(os.path.join(d, "kr_car_specs.csv"), "w", encoding="cp949", errors="replace").write(raw)
r = app_in_copy(rm_used)
record("E14", "데이터 없음", "used_cars.csv 없이 웹 앱 실행", "한국어 안내 후 화면 멈춤(영어 오류로 꺼지지 않음)", r, r.startswith("STOP") and "찾을 수 없습니다" in r)
r = app_in_copy(bom_used)
record("E15", "다른 환경", "엑셀 'CSV UTF-8'로 저장한 used_cars.csv로 웹 앱 실행", "정상 실행, 해외 데이터 4,009건", r, r.startswith("OK") and "4009 건" in r)
r = app_in_copy(cp949_specs)
record("E16", "다른 환경", "엑셀 기본 'CSV'로 저장한 kr_car_specs.csv로 웹 앱 실행", "정상 실행", r, r.startswith("OK"))

# ---------------- 출력 ----------------
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "week12_results.json")
json.dump(RESULTS, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in RESULTS:
    print(f"{r['result']:4} {r['id']:4} [{r['group']}] {r['desc']}\n       기대: {r['expected']}\n       실제: {r['actual']}")
print(f"\n총 {len(RESULTS)}건 / PASS {sum(r['result']=='PASS' for r in RESULTS)} / FAIL {sum(r['result']=='FAIL' for r in RESULTS)}")
