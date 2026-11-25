# 파일명: data_files.py
# 프로젝트: 카체크(CarCheck) - CSV 읽기 공통 함수 (12주차 Test & Debug에서 추가)
#
# [12주차] 테스트에서 발견한 문제
#  - used_cars.csv를 엑셀 'CSV UTF-8'로 다시 저장하면 첫 열 이름 앞에 BOM(﻿)이 붙어
#    'brand' 열을 못 찾고 4,009건이 전부 건너뛰어져 0건이 되었다 (오류 메시지도 없음)
#  - kr_car_specs.csv를 엑셀 기본 'CSV'(cp949)로 저장하면 UnicodeDecodeError로 앱이 꺼졌다
#  - CSV 파일이 없으면 영어 FileNotFoundError만 나왔다
#  → 두 모듈(price_compare, korea_data)이 이 함수 하나로 CSV를 읽도록 통일

import csv
import os

ENCODINGS = ("utf-8-sig", "cp949")   # BOM 있는/없는 UTF-8 → 한국어 윈도우 엑셀 기본(cp949) 순서로 시도


class DataFileError(Exception):
    """데이터 파일 문제를 사용자에게 한국어로 알려주기 위한 예외"""


def read_csv_rows(path, required_columns):
    """CSV를 읽어 행 목록으로 반환. 파일이 없거나, 인코딩·열 이름이 맞지 않으면 DataFileError"""
    name = os.path.basename(path)
    if not os.path.exists(path):
        raise DataFileError(f"데이터 파일 {name}을(를) 찾을 수 없습니다. app.py와 같은 폴더(cha)에 있는지 확인해주세요.")
    for enc in ENCODINGS:
        try:
            with open(path, encoding=enc, newline="") as f:
                rows = list(csv.DictReader(f))
            break
        except UnicodeDecodeError:
            continue
    else:
        raise DataFileError(f"{name}의 글자 형식(인코딩)을 읽을 수 없습니다. UTF-8 형식의 CSV로 다시 저장해주세요.")
    columns = set(rows[0].keys()) if rows else set()
    missing = [c for c in required_columns if c not in columns]
    if missing:
        raise DataFileError(f"{name}에 필요한 열이 없습니다: {', '.join(missing)} (파일이 비었거나 다른 형식으로 저장됨)")
    return rows
