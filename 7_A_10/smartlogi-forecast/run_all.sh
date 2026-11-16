#!/usr/bin/env bash
# 1~10회차 데이터를 한 번에 준비하는 스크립트 (강사용)
# 7회차 방식: v2 는 03/12 까지만 학습하고 03/13~03/30 을 섀도 평가에 남겨 둡니다.
set -e
export PYTHONPATH=ai-server

echo "==> 1) 합성 데이터 생성"
python -m scripts.generate_data

echo "==> 2) DB 생성과 적재"
python -m scripts.init_db

echo "==> 3) v1 학습 (드리프트 이전까지)"
python -m scripts.train --from 2023-04-01 --to 2026-03-04 --version v1 --activate

echo "==> 4) 배치 예측"
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30

echo "==> 5) 지표 · 드리프트 · KPI 백필"
python -m scripts.backfill_metrics --from 2026-03-06 --to 2026-03-31

echo "==> 6) v2 학습 (03/12 까지, standby)"
python -m scripts.train --from 2023-04-01 --to 2026-03-12 --version v2 --recent-months 1 --recent-factor 25

echo "==> 7) 섀도 평가 (v1 · v2 함께 예측) 와 교체 판정"
python -m scripts.run_batch --from 2026-03-12 --to 2026-03-30
python -m scripts.backfill_metrics --from 2026-03-13 --to 2026-03-30 --skip-drift --skip-kpi
python -m scripts.compare_models --from 2026-03-13 --to 2026-03-30

echo "==> 8) 전체 점검"
python -m scripts.smoke_test
