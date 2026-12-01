# 14주차 최종 점검 스크립트 (Final Program v1.0): 통합 · 보안 · 배포 준비 · 유지보수 · 성능 · 회귀
# 실행(cha 폴더에서): python test_week14.py . fake_streamlit [12주차 코드 폴더(선택)] [결과.json(선택)]
# 새 기능을 점검하는 것이 아니라, 지금까지 만든 기능이 한 프로그램으로 이어져서 끝까지 동작하는지 확인한다.
# 각 Test Case의 '기대 결과'를 먼저 적고, 실제 실행 결과와 비교해 PASS/FAIL을 그대로 기록한다.
# 성능 항목의 기준(1초 등)은 근거 있는 규격이 아니라 이 프로젝트에서 내가 정한 임시 기준이다.
import sys, os, re, ast, json, time, runpy, subprocess, tracemalloc, py_compile

ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
CHA, HARNESS = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OLD12 = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 and os.path.isdir(sys.argv[3]) else None
OUT = sys.argv[4] if len(sys.argv) > 4 else None
sys.path[:0] = [HARNESS, CHA]
import checklist as cl, price_compare as pc, chagap_calculator as calc, korea_data as kd
import streamlit as st  # 가짜 모듈 (실제 streamlit이 아님)

RESULTS = []
def record(tid, group, desc, expected, actual, ok):
    RESULTS.append({"id": tid, "group": group, "desc": desc, "expected": expected,
                    "actual": str(actual)[:400], "result": "PASS" if ok else "FAIL"})

PY = sorted(f for f in os.listdir(CHA) if f.endswith(".py"))
APP_FILES = [f for f in PY if not f.startswith("test_")]       # 앱·도구 코드 (테스트 제외)
def read(f): return open(os.path.join(CHA, f), encoding="utf-8").read()

# ---------------- S. 보안 ----------------
SECRET_PAT = [r"""(?i)(api[_-]?key|secret|passw(or)?d|token|service[_-]?key)\s*[:=]\s*["'][^"'\s]{8,}["']""",
              r"sk-[A-Za-z0-9]{16,}", r"AIza[0-9A-Za-z_\-]{20,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"(?i)bearer\s+[A-Za-z0-9._\-]{20,}"]
hits = []
for root, _, files in os.walk(CHA):
    if "__pycache__" in root: continue
    for f in files:
        if f == "test_week14.py" or not f.endswith((".py", ".txt", ".md", ".json", ".toml", ".cfg", ".ini")): continue
        txt = open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
        for pat in SECRET_PAT:
            for m in re.finditer(pat, txt):
                hits.append(f"{os.path.relpath(os.path.join(root, f), CHA)}: {m.group(0)[:30]}")
record("S1", "보안", "모든 코드·문서에서 API Key·비밀번호·토큰 형태의 문자열 검색",
       "발견 0건 (비밀번호·키·토큰 형태 없음)", f"{len(hits)}건 {hits[:3]}", not hits)
bad = [f for root, _, files in os.walk(CHA) for f in files
       if f in (".env", "secrets.toml") or f.endswith((".pem", ".key", ".p12")) or f.lower().startswith("credential")]
record("S2", "보안", "비밀 파일(.env, secrets.toml, 인증서·키 파일) 포함 여부", "0개", f"{len(bad)}개 {bad}", not bad)
accesses = [f for f in APP_FILES if re.search(r"(?i)\brequests\b|\bhttpx\b|\baiohttp\b|urllib|http[s]?://|\bsocket\b", read(f))]
record("S3", "보안", "앱 코드가 외부 서버로 접속하는 코드를 쓰는가 (requests·httpx·urllib·socket·http 주소)",
       "없음 (모든 계산은 내려받아 둔 파일로만 하므로 입력값이 외부로 전송되지 않음)", f"{accesses}", not accesses)

# ---------------- D. 배포 준비 ----------------
tp = set()
for f in APP_FILES:
    for n in ast.walk(ast.parse(read(f))):
        mods = [a.name.split(".")[0] for a in n.names] if isinstance(n, ast.Import) else \
               [n.module.split(".")[0]] if isinstance(n, ast.ImportFrom) and n.module and n.level == 0 else []
        for m in mods:
            if m not in sys.stdlib_module_names and not os.path.exists(os.path.join(CHA, m + ".py")): tp.add(m)
req_path = os.path.join(CHA, "requirements.txt")
req = {re.split(r"[<>=\[ ]", l.strip())[0].lower() for l in open(req_path, encoding="utf-8")} - {""} if os.path.exists(req_path) else set()
record("D1", "배포", "requirements.txt에 앱이 쓰는 외부 패키지가 모두 적혀 있는가", f"외부 패키지 {sorted(tp)} 모두 포함",
       f"requirements={sorted(req)}, 빠진 것={sorted(tp - req)}", bool(tp) and not (tp - req))
fails = []
for f in PY:
    try: py_compile.compile(os.path.join(CHA, f), doraise=True)
    except Exception as e: fails.append(f"{f}: {e}")
record("D2", "배포", "모든 .py 파일 문법 점검(컴파일)", "오류 0개", f"{len(PY)}개 파일, 오류={fails}", not fails)
rows = {"used_cars.csv": len(pc.load_dataset()), "kr_car_specs.csv": len(kd.load_specs()), "kr_standard_price.csv": len(kd.load_prices())}
files_ok = all(os.path.exists(os.path.join(CHA, f)) for f in rows)
# (14주차 테스트 오류 수정) 처음에는 csv 파일의 줄 수(4,486)를 세어 기대값 4,444와 달라 FAIL로 나왔다.
# 같은 차명이 여러 줄 있는 파일을 앱은 차명 기준 4,444개로 읽으므로, 앱이 실제로 읽는 개수(로더 결과)로 비교하도록 고쳤다.
record("D3", "배포", "데이터 파일 3개가 함께 있고, 앱이 읽는 개수가 기대와 같은가", "파일 3개 존재 / 앱이 읽는 개수: used_cars 4,009 / kr_car_specs 2,573 / kr_standard_price 4,444",
       f"파일 존재={files_ok}, {rows}", files_ok and rows == {"used_cars.csv": 4009, "kr_car_specs.csv": 2573, "kr_standard_price.csv": 4444})
big = [(f, os.path.getsize(os.path.join(CHA, f))) for f in os.listdir(CHA) if os.path.getsize(os.path.join(CHA, f)) > 25 * 1024 * 1024]
record("D4", "배포", "GitHub 웹 업로드 한계(파일당 25MB, 안전하게)를 넘는 파일이 있는가", "없음", f"{big}", not big)

# ---------------- M. 유지보수 ----------------
unused = []
alltext = {f: read(f) for f in PY}
for f in APP_FILES:
    t = ast.parse(alltext[f])
    imported = {}
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names: imported[(a.asname or a.name).split(".")[0]] = n.lineno
        elif isinstance(n, ast.ImportFrom):
            for a in n.names: imported[a.asname or a.name] = n.lineno
    names = {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
    unused += [f"{f}: import {k}" for k in imported if k not in names]
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and sum(len(re.findall(r"\b" + n.name + r"\b", x)) for x in alltext.values()) <= 1:
            unused.append(f"{f}: {n.name}()")
record("M1", "유지보수", "쓰지 않는 import와 어디서도 호출되지 않는 함수 찾기", "0건", f"{len(unused)}건 {unused}", not unused)
head_missing = [f for f in PY if not read(f).lstrip().startswith("#")]
record("M2", "유지보수", "모든 .py 파일이 설명 주석으로 시작하는가", "0개 빠짐", f"{head_missing}", not head_missing)
long_fn = []
for f in APP_FILES:
    for n in ast.walk(ast.parse(alltext[f])):
        if isinstance(n, ast.FunctionDef) and n.end_lineno - n.lineno + 1 > 80: long_fn.append(f"{f}:{n.name}({n.end_lineno - n.lineno + 1}줄)")
record("M3", "유지보수", "80줄을 넘는 긴 함수가 있는가 (11주차에 263줄짜리 화면 코드를 함수로 나눈 기준 점검)", "없음", f"{long_fn}", not long_fn)

# ---------------- I. 통합 (웹 화면, 가짜 streamlit) ----------------
APP = os.path.join(CHA, "app.py")
def run_app(press=(), sel=None, num=None):
    st.PRESS.clear(); st.PRESS.update(press); st.LOG.clear()
    st.SEL.clear(); st.SEL.update(sel or {}); st.NUM.clear(); st.NUM.update(num or {})
    try: runpy.run_path(APP, run_name="app"); return "OK", list(st.LOG)
    except st.StopException: return "STOP", list(st.LOG)
    except Exception as e: return f"{type(e).__name__}: {e}", list(st.LOG)
    finally: st._end_run()
def texts(log, kinds): return [t for k, t in log if k in kinds]
def boxes(log): return [t for k, t in log if k == "checkbox"]
def flow(car, year, price, extra_sel=None, extra_num=None, domestic=0):
    """처음부터 끝까지: 차 고르기 → 채우기 → 광고가격 입력 → ④ 계산하기. (status, log) 반환"""
    st.session_state.clear()
    sel = {"차명": car, **(extra_sel or {})}; num = {"제작연도": year, **(extra_num or {})}
    run_app(sel=sel, num=num); run_app(press={"이 차 정보로 채우기"}, sel=sel, num=num)
    st.session_state["car_price"] = price
    return run_app(press={"④ 계산하기"}, sel=sel, num=num)
def has_total(log): return any("총 필요자금" in t for t in texts(log, {"metric"}))

status, log = flow("아반떼(AVANTE)", 2019, 12000000)
n17 = len(cl.build_checklist("dealer", car_category=st.session_state["car_category"]))
record("I1", "통합", "아반떼(해외 시세 연결 차): 채우기 → 광고가격 입력 → 계산 → 판정 → 총 필요자금 → 체크리스트 한 번에",
       f"{'오류 없이 끝까지, 광고가 판정과 총 필요자금과 체크리스트(' + str(n17) + '개)가 한 화면에'}",
       f"{status}, 총필요자금={has_total(log)}, 체크박스={len(boxes(log))}, 판정 문구={bool(texts(log, {'success', 'warning', 'info', 'error'}))}",
       status == "OK" and has_total(log) and len(boxes(log)) == n17)
status, log = flow("그랜저(GRANDEUR)", 2021, 30000000)
record("I2", "통합", "그랜저(해외 시세 없는 차): 채우기 → 광고가격 직접 입력 → 계산",
       "광고가 판정은 생략하되 총 필요자금과 체크리스트는 정상 표시",
       f"{status}, 총필요자금={has_total(log)}, 체크박스={len(boxes(log))}, 판정 생략 안내={any('판정은 생략' in t for t in texts(log, {'info', 'caption', 'warning', 'write', 'markdown'}))}",
       status == "OK" and has_total(log) and len(boxes(log)) > 0)
status, log = flow("아이오닉5(IONIQ5)", 2022, 40000000)
record("I3", "통합", "전기차(아이오닉5): 계산 → 체크리스트에 배터리 항목이 들어가는가", "'배터리' 항목 포함",
       f"{status}, 배터리 항목={any('배터리' in b for b in boxes(log))}", status == "OK" and any("배터리" in b for b in boxes(log)))
status, log = flow("레이", 2020, 9000000, extra_sel={"판매": "개인 직거래"})
n13 = len(cl.build_checklist("private", car_category=st.session_state["car_category"]))
record("I4", "통합", "레이 + 개인 직거래: 계산 → 체크리스트 구성", f"체크박스 {n13}개, 매매업자 전용 항목 없음",
       f"{status}, {len(boxes(log))}개", status == "OK" and len(boxes(log)) == n13 and not any("성능·상태점검기록부를 받고" in b for b in boxes(log)))
status, log = flow("아반떼(AVANTE)", 2019, 0)
record("I5", "통합", "광고가격을 입력하지 않고 계산(빈 입력)", "안내 문구만 나오고 체크리스트는 없음, 오류로 꺼지지 않음",
       f"{status}, 체크박스={len(boxes(log))}, 안내={texts(log, {'error'})[:1]}", status == "OK" and not boxes(log) and bool(texts(log, {"error"})))
status, log = flow("아반떼(AVANTE)", 2019, 12000000, extra_num={"만 나이": 17})
record("I6", "통합", "운전자 만 나이 17세(허용 범위 밖)로 계산", "오류 안내만 나오고 체크리스트는 없음, 오류로 꺼지지 않음",
       f"{status}, 체크박스={len(boxes(log))}, 안내={texts(log, {'error'})[:1]}",
       status == "OK" and not boxes(log))
# 같은 입력으로 계산엔진(chagap_calculator)을 직접 호출한 값과 웹 화면의 총 필요자금이 일치하는가
status, log = flow("아반떼(AVANTE)", 2019, 12000000)
ss = st.session_state
direct = calc.calculate_total_cost(car_price=ss["car_price"], region="수도권", mileage=ss["mileage"], car_age=ss["car_age"],
                                   car_category=ss["car_category"], base_price=ss["base_price"],
                                   driver_age=30, driver_exp=0, has_accident="N", plan="표준", annual_km=0)
shown = [t for t in texts(log, {"metric"}) if "총 필요자금" in t]
want = f"{direct['total_cost_min']:,} 원 ~ {direct['total_cost_max']:,} 원"
record("I7", "통합", "웹 화면의 총 필요자금과 계산 엔진(chagap_calculator)을 같은 입력으로 직접 호출한 값 비교",
       "화면에 표시된 범위 문구가 엔진 결과와 글자까지 같음", f"엔진={want}, 화면={shown[:1]}", bool(shown) and want in shown[0])

# ---------------- C. 콘솔 ----------------
def console(lines, timeout=15):
    pr = subprocess.run([sys.executable, os.path.join(CHA, "console_app.py")], input="\n".join(lines) + "\n",
                        capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=CHA, timeout=timeout)
    return pr.returncode, pr.stdout, pr.stderr
NORMAL = ["15000000", "3", "0", "수도권", "60000", "5", "30", "5", "N", "표준", "0"]
rc, out, err = console(NORMAL + ["Y", "매매업체"])
record("C1", "통합", "콘솔 버전 처음부터 끝까지(정상 입력 → 총 필요자금 → 체크리스트)", "종료코드 0, 총 필요자금과 체크리스트 3단계 출력",
       f"rc={rc}, 총필요자금={'예상 범위' in out}, 단계={[p for p in cl.PHASES if f'[{p}]' in out]}",
       rc == 0 and "예상 범위" in out and all(f"[{p}]" in out for p in cl.PHASES))
rc, out, err = console(["abc", "inf", "-5", "15000000", "3", "0", "수도권", "60000", "5", "30", "5", "N", "표준", "0", "N"])
record("C2", "신뢰성", "콘솔: 가격 칸에 'abc', 'inf', '-5'를 차례로 입력한 뒤 정상 입력", "영어 오류로 꺼지지 않고 안내 후 다시 입력받아 정상 종료",
       f"rc={rc}, 오류 안내 {out.count('[오류]')}회, Traceback={'Traceback' in err}", rc == 0 and out.count("[오류]") >= 3 and "Traceback" not in err)

# ---------------- P. 성능 (측정값을 기록. 기준은 내가 정한 임시 기준) ----------------
def timed(fn, n=1):
    t0 = time.perf_counter()
    for _ in range(n): r = fn()
    return (time.perf_counter() - t0) / n, r
t_load, recs = timed(pc.load_dataset)
t_spec, specs = timed(kd.load_specs)
t_price, prices = timed(kd.load_prices)
BASE = dict(car_price=15000000, region="수도권", mileage=60000, car_age=5, driver_age=30,
            driver_exp=5, has_accident="N", car_category="승용 / 1,600~2,000cc 미만")
t_calc, res = timed(lambda: calc.calculate_total_cost(**BASE), 50)
t_chk, _ = timed(lambda: cl.build_checklist("dealer", res=res), 50)
st.session_state.clear()
run_app(sel={"차명": "아반떼(AVANTE)"}, num={"제작연도": 2019}); run_app(press={"이 차 정보로 채우기"}, sel={"차명": "아반떼(AVANTE)"}, num={"제작연도": 2019})
st.session_state["car_price"] = 12000000
t_run, _ = timed(lambda: run_app(press={"④ 계산하기"}, sel={"차명": "아반떼(AVANTE)"}, num={"제작연도": 2019}), 5)
record("P1", "성능", "데이터 읽기 시간(해외 시세 4,009건 / 국내 제원 2,573개 / 시가표준액 4,444개)", "각각 1초 이내(내가 정한 임시 기준, 이 환경 측정)",
       f"{t_load*1000:.0f}ms / {t_spec*1000:.0f}ms / {t_price*1000:.0f}ms", max(t_load, t_spec, t_price) < 1.0)
record("P2", "성능", "계산 1회 시간(총 필요자금 계산 / 체크리스트 생성, 50회 평균)", "각각 0.1초 이내(임시 기준)",
       f"{t_calc*1000:.2f}ms / {t_chk*1000:.2f}ms", t_calc < 0.1 and t_chk < 0.1)
record("P3", "성능", "웹 화면 코드 한 번 다시 실행하는 시간(아반떼 계산 화면, 5회 평균, 데이터는 캐시된 상태)", "1초 이내(임시 기준). 실제 streamlit·배포 서버의 시간은 측정하지 못함(미확인)",
       f"{t_run*1000:.0f}ms", t_run < 1.0)
tracemalloc.start()
r2 = pc.load_dataset(); s2 = kd.load_specs(); p2 = kd.load_prices()
_, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
record("P4", "성능", "데이터 3개를 읽을 때 파이썬이 쓰는 최대 메모리(tracemalloc)", "50MB 이하(임시 기준). streamlit 자체가 쓰는 메모리는 측정하지 못함(미확인)",
       f"{peak/1024/1024:.1f}MB", peak < 50 * 1024 * 1024)

# ---------------- R. 회귀 (이전 주차 테스트를 최종 코드로 다시 실행) ----------------
def run(cmd): return subprocess.run(cmd, cwd=CHA, capture_output=True, text=True, encoding="utf-8", env=ENV, timeout=600)
pr = run([sys.executable, "-m", "unittest", "test_carcheck"])
last = (pr.stderr.strip().splitlines() or [""])[-1]
record("R1", "회귀", "단위 테스트 18개(test_carcheck.py) 다시 실행", "18개 모두 OK", f"{[l for l in pr.stderr.splitlines() if l.startswith('Ran')]} {last}",
       pr.returncode == 0 and "Ran 18 tests" in pr.stderr and last == "OK")
pr = run([sys.executable, "test_week12.py", ".", HARNESS] + ([OLD12] if False else []))
tot = next((l for l in pr.stdout.splitlines()[::-1] if l.startswith("총 ")), "")
failed = [l.split()[1] for l in pr.stdout.splitlines() if l.startswith("FAIL")]
record("R2", "회귀", "12주차 Test & Debug 74건(test_week12.py) 다시 실행", "PASS 73 / FAIL 1 (FAIL은 12주차부터 미해결인 E8b 1건만)", f"{tot}, FAIL={failed}",
       tot == "총 74건 / PASS 73 / FAIL 1" and failed == ["E8b"])
args = [sys.executable, "test_week13.py", ".", HARNESS] + ([OLD12] if OLD12 else [])
pr = run(args)
tot = next((l for l in pr.stdout.splitlines()[::-1] if l.startswith("총 ")), "")
record("R3", "회귀", "13주차 체크리스트 48건(test_week13.py) 다시 실행", "총 48건 / PASS 48 / FAIL 0", tot, tot == "총 48건 / PASS 48 / FAIL 0")
pr = run([sys.executable, "validate_market.py"])
m = re.findall(r"10주차.*?(\d+\.\d)%", pr.stdout)
record("R4", "회귀", "시세 정확도 검증(validate_market.py) 다시 실행", "오차 중앙값 14.4%(10주차 값 그대로)", f"{m[:1]}%", m[:1] == ["14.4"])

# ---------------- 출력 ----------------
for r in RESULTS:
    print(f"{r['result']} {r['id']:4}[{r['group']}] {r['desc']}\n       기대: {r['expected']}\n       실제: {r['actual']}")
n_pass = sum(r["result"] == "PASS" for r in RESULTS)
print(f"\n총 {len(RESULTS)}건 / PASS {n_pass} / FAIL {len(RESULTS) - n_pass}")
if OUT: json.dump(RESULTS, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
