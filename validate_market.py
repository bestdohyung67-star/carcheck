# 파일명: validate_market.py
# [10주차] 시세 추정 방식별 정확도 비교 (leave-one-out 검증)
# 데이터의 매물 하나를 '정답'으로 빼 두고, 나머지 매물로 그 차의 시세를 추정해 실제 가격과 비교한다.
# 이걸 4,009건 전부에 반복해 오차(%)의 중앙값을 방식별로 비교한다.
import statistics
import price_compare as pc


def loo_errors(records, ranges, adjust, min_sample=3):
    slope = pc.estimate_year_slope(records) if adjust else 0.0
    groups = {}
    for r in records:
        groups.setdefault((r["brand"], pc.base_model_name(r["model"])), []).append(r)
    errors, expanded_errors = [], []
    for g in groups.values():
        for target in g:
            others = [r for r in g if r is not target]
            for yr in ranges:
                comps = [r for r in others if abs(r["model_year"] - target["model_year"]) <= yr]
                if len(comps) >= min_sample:
                    pred = pc.median_price_usd(comps, target["model_year"], slope, adjust)
                    err = abs(pred - target["price"]) / target["price"] * 100
                    errors.append(err)
                    if yr != ranges[0]:
                        expanded_errors.append(err)
                    break
    return errors, expanded_errors


if __name__ == "__main__":
    data = pc.load_dataset()
    print(f"데이터 {len(data)}건 / 추정 감가율 연 {(1 - 2.718281828 ** -pc.estimate_year_slope(data)) * 100:.1f}%\n")
    print(f"{'방식':<26}{'추정 가능':>10}{'오차 중앙값':>12}{'확대된 건 오차':>16}")
    for name, ranges, adjust in [("8주차: ±2년, 보정 없음", (2,), False),
                                 ("9주차: ±2→±4년, 보정 없음", (2, 4), False),
                                 ("10주차: ±2→±4년, 감가 보정", (2, 4), True)]:
        e, ex = loo_errors(data, ranges, adjust)
        exs = f"{statistics.median(ex):.1f}% ({len(ex)}건)" if ex else "-"
        print(f"{name:<26}{len(e):>8}건{statistics.median(e):>10.1f}%{exs:>18}")
