# 파일명: build_korea_data.py
# [10주차] 원본 공공데이터 → 카체크용 작은 CSV 2개를 만드는 전처리 스크립트 (한 번만 실행)
#   입력 1: 제주특별자치도_차량별자동차등록대수정보_20240531.csv (공공데이터포털, cp949, 42만여 행)
#   입력 2: _2026_차량_시가표준액표1_합본_서울_.pdf (서울시, 1,125쪽)
#   출력  : kr_car_specs.csv (차명별 제원 2,573개), kr_standard_price.csv (차명별 기준가격 4,444개)
# 필요: pandas, poppler의 pdftotext 명령 (PDF 표를 글자로 뽑기 위해 사용)
import csv, re, statistics, subprocess, sys
import pandas as pd

JEJU = "제주특별자치도_차량별자동차등록대수정보_20240531.csv"
PDF = "_2026_차량_시가표준액표1_합본_서울_.pdf"
# 시가표준액표 목차 기준 쪽 범위 (형식분류 표만 사용)
SECTIONS = [("승용", "국산", 23, 300), ("승용", "외산", 301, 386), ("친환경", "국산", 727, 770),
            ("친환경", "외산", 771, 782), ("승합", "국산", 797, 982), ("승합", "외산", 983, 1026)]
ROW = re.compile(r"^\s*(\d+)\s+(승용|승합)\s+(\S+)\s+(.+?)\s{2,}(\S+)\s+([\d,]+)\s*$")
ECO = re.compile(r"^\s*(\d+)\s+(\S+)\s+(.+?)\s{2,}(\S+)\s+(전기|수소|하이브리드\S*|플러그인\S*)\s+([\d,]+)\s*$")
BRANDS = ["MERCEDES-BENZ", "MERCEDES BENZ", "BMW", "AUDI", "LEXUS", "렉서스", "CHEVROLET", "VOLVO", "PORSCHE", "TOYOTA",
          "HONDA", "VOLKSWAGEN", "FORD", "JEEP", "LAND ROVER", "MINI", "TESLA", "POLESTAR", "CADILLAC", "LINCOLN",
          "PEUGEOT", "NISSAN", "INFINITI"]


def key(name):
    return re.sub(r"\s+", "", re.sub(r"\(.*?\)", "", str(name))).upper()


def key_without_brand(name):
    k = str(name).upper()
    for b in BRANDS:
        k = k.replace(b, "")
    return key(k.replace("HYBRID", "하이브리드"))


def build_prices():
    rows, seen = [], set()
    for kind, origin, first, last in SECTIONS:
        text = subprocess.run(["pdftotext", "-f", str(first), "-l", str(last), "-layout", PDF, "-"],
                              capture_output=True, text=True).stdout
        for line in text.splitlines():
            m = ECO.match(line) if kind == "친환경" else ROW.match(line)
            if not m:
                continue
            if kind == "친환경":
                _, maker, name, form, _fuel, price = m.groups(); car_kind = "승용"
            else:
                _, car_kind, maker, name, form, price = m.groups()
            if (name, form) in seen:
                continue
            seen.add((name, form))
            rows.append((key(name), name.strip(), maker, car_kind, origin, int(price.replace(",", ""))))
    groups = {}
    for k, name, maker, car_kind, origin, price in rows:
        groups.setdefault((k, car_kind), {"키": k, "차명": name, "제작사": maker, "차종": car_kind,
                                          "국산여부": origin, "p": []})["p"].append(price)
    out = [{**{c: g[c] for c in ("키", "차명", "제작사", "차종", "국산여부")}, "형식수": len(g["p"]),
            "기준가격_최소_천원": min(g["p"]), "기준가격_중앙_천원": int(statistics.median(g["p"])),
            "기준가격_최대_천원": max(g["p"])} for g in groups.values()]
    pd.DataFrame(out).to_csv("kr_standard_price.csv", index=False, encoding="utf-8-sig")
    print(f"형식 {len(rows):,}개 → 차명 {len(out):,}개")
    return {o["키"] for o in out}


def build_specs(price_keys):
    df = pd.read_csv(JEJU, encoding="cp949")
    df["차명"] = df["차명"].astype(str).str.strip()
    df["연도"] = pd.to_datetime(df["최초등록일"], errors="coerce").dt.year
    mode = lambda s: s.mode().iloc[0] if len(s.mode()) else None
    g = df.groupby("차명").agg(등록대수=("차명", "size"), 대표배기량=("배기량", mode), 대표연료=("연료", mode),
                              차종종별=("차종종별", mode), 차종분류=("차종분류", mode), 차종유형=("차종유형", mode),
                              대표등록현황=("등록현황", mode), 최초연도=("연도", "min"), 최근연도=("연도", "max"))
    g = g.reset_index().sort_values("등록대수", ascending=False)
    g["시가표준액키"] = g["차명"].map(lambda n: next((k for k in (key(n), key_without_brand(n)) if k in price_keys), ""))
    g.to_csv("kr_car_specs.csv", index=False, encoding="utf-8-sig")
    matched = (g["등록대수"] * (g["시가표준액키"] != "")).sum() / g["등록대수"].sum()
    print(f"차명 {len(g):,}개, 시가표준액 매칭률(등록대수 기준) {matched:.1%}")


if __name__ == "__main__":
    build_specs(build_prices())
