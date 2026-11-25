# 파일명: test_carcheck.py
# [10주차] 카체크 단위 테스트 - 실행: python -m unittest test_carcheck -v
# 수정할 때마다 실행해서, 이전에 맞던 결과가 깨지지 않았는지 확인한다.
import unittest
import chagap_calculator as calc
import price_compare as pc
import korea_data as kd
import car_names_ko as ko
from validate_market import loo_errors

DATA = pc.load_dataset()
LIGHT = "경차 / 1,000cc 미만"


class TestCostEngine(unittest.TestCase):
    def test_hand_calculated_case(self):
        """9주차에 직접 손계산한 경우와 프로그램 결과가 같아야 함"""
        r = calc.calculate_total_cost(5000000, "수도권", 0, 0, 19, 0, "N", LIGHT, plan="최소")
        self.assertEqual(r["registration_tax"], 0)          # 4% 세금 20만 < 감면 75만
        self.assertEqual(r["fixed_extra_cost"], 540000)
        self.assertAlmostEqual(r["ins_weight"], 1.944)
        self.assertEqual(r["ins_total"], 2851857)                   # 9주차 손계산과 같은 값
        # 10주차: 보험료 범위를 ±10% → 실제 시장 분포(-16% ~ +56%)로 변경
        self.assertEqual((r["ins_min"], r["ins_max"]), (2395559, 4448896))
        self.assertEqual((r["total_cost_min"], r["total_cost_max"]), (7935559, 9988896))

    def test_base_price_raises_tax(self):
        """시가표준액이 차량가보다 크면 시가표준액 기준으로 과세"""
        car = "승용 / 1,600~2,000cc 미만"
        low = calc.calculate_total_cost(10000000, "수도권", 0, 0, 30, 5, "N", car)
        high = calc.calculate_total_cost(10000000, "수도권", 0, 0, 30, 5, "N", car, base_price=15000000)
        self.assertEqual(low["registration_tax"], 700000)
        self.assertEqual(high["registration_tax"], 1050000)

    def test_invalid_inputs_rejected(self):
        for kwargs in ({"car_price": 0}, {"driver_age": 17}, {"driver_age": 25, "driver_exp": 10}):
            args = {"car_price": 5000000, "region": "수도권", "mileage": 0, "car_age": 0,
                    "driver_age": 30, "driver_exp": 0, "has_accident": "N", "car_category": LIGHT}
            args.update(kwargs)
            with self.subTest(**kwargs):
                with self.assertRaises(ValueError):
                    calc.calculate_total_cost(**args)


class TestMileage(unittest.TestCase):
    """[10주차] 보험다모아 조회로 만든 마일리지 할인"""
    def test_table_points(self):
        self.assertEqual(calc.mileage_factor(0), 1.0)            # 미가입
        self.assertEqual(calc.mileage_factor(3000), 0.700)
        self.assertEqual(calc.mileage_factor(10000), 0.876)
        self.assertEqual(calc.mileage_factor(20000), 1.0)        # 15,000km 이상은 할인 없음

    def test_5000km_matches_separate_query(self):
        """3k·10k·15k 조회로 만든 표에서 5,000km를 보간한 값이,
        따로 조회한 5,000km 결과(9개사 중간 26.1% 할인)와 2%p 이내로 맞아야 함"""
        self.assertAlmostEqual(calc.mileage_factor(5000), 1 - 0.261, delta=0.02)

    def test_mileage_lowers_premium(self):
        base = dict(car_price=20000000, region="수도권", mileage=50000, car_age=5, driver_age=19,
                    driver_exp=0, has_accident="N", car_category="승용 / 1,600~2,000cc 미만", plan="최소")
        no = calc.calculate_total_cost(**base)
        yes = calc.calculate_total_cost(**base, annual_km=3000)
        self.assertAlmostEqual(yes["ins_total"] / no["ins_total"], 0.70, places=2)


class TestMarketPrice(unittest.TestCase):
    def test_data_cleaned(self):
        brands = {r["brand"] for r in DATA}
        self.assertEqual(len(DATA), 4009)
        self.assertIn("Land Rover", brands)
        self.assertNotIn("Land", brands)                    # 잘린 브랜드명이 복원되어야 함

    def test_same_year_not_adjusted(self):
        rec = {"price": 30000, "model_year": 2020}
        self.assertAlmostEqual(pc.adjusted_price(rec, 2020, 0.09), 30000)
        self.assertLess(pc.adjusted_price(rec, 2017, 0.09), 30000)   # 내 차가 더 오래됐으면 낮춰야 함

    def test_slope_reasonable(self):
        pct = (1 - 2.718281828 ** -pc.estimate_year_slope(DATA)) * 100
        self.assertTrue(3 < pct < 20, pct)                  # 연 감가율이 상식적인 범위인지

    def test_expanded_market_adjusted_down(self):
        """아반떼 2019: 신형이 섞인 ±4년 비교에서 감가 보정 후 시세가 낮아져야 함"""
        raw = pc.get_market_info(DATA, "Hyundai", "Elantra", 2019, adjust_year=False)
        adj = pc.get_market_info(DATA, "Hyundai", "Elantra", 2019)
        self.assertTrue(adj["expanded"])
        self.assertLess(adj["median_price_krw"], raw["median_price_krw"])

    def test_adjustment_improves_accuracy(self):
        """전체 매물 leave-one-out: 감가 보정이 확대 검색의 오차를 줄여야 함"""
        import statistics
        _, ex_raw = loo_errors(DATA, (2, 4), adjust=False)
        _, ex_adj = loo_errors(DATA, (2, 4), adjust=True)
        self.assertLess(statistics.median(ex_adj), statistics.median(ex_raw))

    def test_palisade_market(self):
        info = pc.get_market_info(DATA, "Hyundai", "Palisade", 2021)
        self.assertEqual(info["status"], "ok")
        self.assertEqual(info["sample_count"], 5)
        self.assertFalse(info["expanded"])


class TestUsModelMatch(unittest.TestCase):
    """[11주차] 국내 차명 하나로 해외 시세 데이터의 같은 모델 찾기"""
    def match(self, name):
        return pc.find_us_model(DATA, name, ko.model_ko)

    def test_domestic_names(self):
        self.assertEqual(self.match("팰리세이드(PALISADE)"), ("Hyundai", "Palisade"))
        self.assertEqual(self.match("아반떼(AVANTE)"), ("Hyundai", "Elantra"))     # 한국명 → 미국명
        self.assertEqual(self.match("K5"), ("Kia", "K5"))                          # 영문 모델명 우선
        self.assertEqual(self.match("쏘렌토 하이브리드"), ("Kia", "Sorento"))      # 하이브리드도 같은 모델로

    def test_no_wrong_brand(self):
        self.assertIsNone(self.match("그랜저(GRANDEUR)"))                          # 해외 데이터에 없음
        self.assertIsNone(self.match("Mercedes-Benz E250"))                        # Ford E250으로 잘못 연결되면 안 됨


class TestKoreaData(unittest.TestCase):
    """[10주차] 국내 공공데이터 연동"""
    SPECS, PRICES = kd.load_specs(), kd.load_prices()

    def cat(self, name):
        return kd.lookup(name, 2021, self.SPECS, self.PRICES, base_year=2026)["category"]

    def test_categories(self):
        self.assertEqual(self.cat("레이"), "경차 / 1,000cc 미만")
        self.assertEqual(self.cat("아반떼(AVANTE)"), "승용 / 1,000~1,600cc 미만")      # 1,598cc
        self.assertEqual(self.cat("아이오닉5 (IONIQ5)"), "승용 전기/수소차")
        self.assertEqual(self.cat("포터Ⅱ (PORTERⅡ)"), "화물차")
        self.assertEqual(self.cat("유니버스(UNIVERSE)"), "승합 / 대형 36인승 이상")
        self.assertEqual(self.cat("카니발"), "승용 / 소형 7~10인승 미만")

    def test_residual_rate_from_table(self):
        self.assertEqual(kd.residual_rate("승용", "국산", 2021, 2026), (0.368, 5))   # 표의 5년 값
        self.assertEqual(kd.residual_rate("승용", "외산", 2026, 2026), (0.842, 0))   # 1년 미만
        self.assertEqual(kd.residual_rate("승용", "국산", 1990, 2026)[0], 0.050)     # 20년 이후는 20년 값

    def test_standard_price_truncated(self):
        info = {"차종": "승용", "국산여부": "외산", "형식수": 1, "기준가격_최소_천원": 35400,
                "기준가격_중앙_천원": 35400, "기준가격_최대_천원": 35400}
        # 시가표준액표의 산출 예시: 35,400,000원 × 0.412(2022년, 외산) = 14,584,000원 (천원 이하 절사)
        self.assertEqual(kd.estimate_standard_price(info, 2022, 2026)["median"], 14584000)

    def test_unknown_name(self):
        with self.assertRaises(ValueError):
            kd.lookup("없는차", 2021, self.SPECS, self.PRICES)


if __name__ == "__main__":
    unittest.main(verbosity=2)
