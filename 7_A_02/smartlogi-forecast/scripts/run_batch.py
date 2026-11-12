
"""
배치 예측 생성 (2회차 실습 · 5회차 데이터 준비)
------------------------------------------------
지정한 기간의 각 날짜에 대해
'그날 새벽에 예측했다면'을 재현합니다.

predicted_at을 base_date로 넣기 때문에
horizon 1 · 3 · 7이 정확히 계산됩니다.

실행 예시:
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30
"""

import sys
import argparse

from pathlib import Path
from datetime import date, timedelta


# ==================================================
# 1. 프로젝트 경로 설정
# ==================================================

# smartlogi-forecast 경로
PROJECT_DIR = Path(__file__).resolve().parent.parent

# ai-server 경로
AI_SERVER_DIR = PROJECT_DIR / "ai-server"

# app 폴더 경로
APP_DIR = AI_SERVER_DIR / "app"

print("=" * 60)
print("SmartLogi Batch Prediction")
print("=" * 60)

print(f"프로젝트 경로 : {PROJECT_DIR}")
print(f"AI 서버 경로  : {AI_SERVER_DIR}")
print(f"APP 경로      : {APP_DIR}")


# ==================================================
# 2. 경로 검증
# ==================================================

if not AI_SERVER_DIR.exists():
    raise FileNotFoundError(
        f"ai-server 폴더를 찾을 수 없습니다: {AI_SERVER_DIR}"
    )

if not APP_DIR.is_dir():
    raise FileNotFoundError(
        f"app 폴더를 찾을 수 없습니다: {APP_DIR}"
    )

# Python 모듈 검색 경로 추가
sys.path.insert(0, str(AI_SERVER_DIR))


# ==================================================
# 3. 프로젝트 모듈 import
# ==================================================

from app.db import fetch_all, session_scope, upsert
from app.loader import load_history_bulk
from app.predictor import Predictor


# ==================================================
# 4. 배치 예측 실행
# ==================================================

def run(
    date_from: date,
    date_to: date,
    versions: list[str] | None = None
) -> int:

    if date_from > date_to:
        raise ValueError(
            "시작 날짜가 종료 날짜보다 클 수 없습니다."
        )

    print("\n[1] 배치 예측 시작")
    print(f"기간: {date_from} ~ {date_to}")

    total = 0

    # DB 세션 시작
    with session_scope() as db:

        # ------------------------------------------
        # 4-1. 모델 버전 조회
        # ------------------------------------------

        if versions is None:

            model_rows = fetch_all(
                db,
                """
                SELECT version
                FROM model_version
                WHERE status IN ('active', 'standby')
                """
            )

            versions = [
                row["version"]
                for row in model_rows
            ]

        if not versions:
            raise SystemExit(
                "등록된 모델이 없습니다.\n"
                "scripts.train을 먼저 실행하세요."
            )

        print("\n[2] 사용할 모델")

        for version in versions:
            print(f"  - {version}")

        # ------------------------------------------
        # 4-2. Predictor 생성
        # ------------------------------------------

        predictors = {}

        print("\n[3] 모델 로딩")

        for version in versions:

            try:
                predictors[version] = Predictor(version)

                print(f"  로딩 성공: {version}")

            except FileNotFoundError:
                print(f"  건너뜀 (아티팩트 없음): {version}")

        if not predictors:
            raise SystemExit(
                "사용 가능한 모델이 없습니다. "
                "모델 아티팩트를 확인하세요."
            )

        # ------------------------------------------
        # 4-3. 날짜별 예측
        # ------------------------------------------

        print("\n[4] 날짜별 예측 시작")

        current_date = date_from

        while current_date <= date_to:

            print(f"\n예측 날짜: {current_date}")

            # 해당 날짜 기준 과거 데이터 조회
            histories = load_history_bulk(
                db,
                current_date
            )

            rows = []

            # --------------------------------------
            # 모델별 예측
            # --------------------------------------

            for version, predictor in predictors.items():

                predictions = predictor.predict_many(
                    histories
                )

                # SKU별 예측 결과 저장
                for sku, quantities in predictions.items():

                    for i, quantity in enumerate(quantities):

                        target_date = (
                            current_date +
                            timedelta(days=i + 1)
                        )

                        rows.append({
                            "predicted_at":
                                f"{current_date}T03:00:00",

                            "target_date":
                                str(target_date),

                            "sku_code":
                                sku,

                            "predicted_qty":
                                round(float(quantity), 2),

                            "model_version":
                                version
                        })

            # --------------------------------------
            # DB 저장
            # --------------------------------------

            if rows:

                upsert(
                    db,
                    "prediction_result",
                    rows,
                    [
                        "predicted_at",
                        "target_date",
                        "sku_code",
                        "model_version"
                    ]
                )

            total += len(rows)

            print(
                f"  저장 완료: {len(rows):,}행"
            )

            # 다음 날짜
            current_date += timedelta(days=1)

        # DB 세션 종료 시 트랜잭션 처리

    return total


# ==================================================
# 5. 메인 함수
# ==================================================

def main():

    parser = argparse.ArgumentParser(
        description="SmartLogi 배치 예측 생성"
    )

    parser.add_argument(
        "--from",
        dest="date_from",
        required=True,
        help="예측 시작 날짜 (YYYY-MM-DD)"
    )

    parser.add_argument(
        "--to",
        dest="date_to",
        required=True,
        help="예측 종료 날짜 (YYYY-MM-DD)"
    )

    parser.add_argument(
        "--version",
        action="append",
        default=None,
        help="실행할 모델 버전 (여러 번 지정 가능)"
    )

    args = parser.parse_args()

    # 문자열을 날짜 객체로 변환
    start_date = date.fromisoformat(
        args.date_from
    )

    end_date = date.fromisoformat(
        args.date_to
    )

    # 배치 실행
    total = run(
        start_date,
        end_date,
        args.version
    )

    print("\n" + "=" * 60)
    print("배치 예측 완료")
    print(f"전체 저장 건수: {total:,}행")
    print("=" * 60)


# ==================================================
# 6. 프로그램 시작
# ==================================================

if __name__ == "__main__":
    main()
