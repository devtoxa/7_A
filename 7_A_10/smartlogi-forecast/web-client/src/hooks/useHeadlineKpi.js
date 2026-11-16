import { useEffect, useState } from "react";
import { fetchKpi, fetchSuggestions } from "../api/forecast.js";

const BASE_DATE = "2026-03-31";   // 발주 제안 탭과 같은 기준일

/** 10회차: 수요 예측 탭 상단 카드 3개에 실제 값을 채웁니다.
 *  - 예측 MAPE      : KPI 집계의 FORECAST_MAPE (운영 모델 · 1일 앞 · 최근 7일)
 *  - 결품 위험 SKU  : 발주 제안 중 가용재고 < 재주문점 × 0.5 (8회차 기준)
 *  - 오늘 발주 제안 : 아직 승인하지 않은 발주 제안 수
 *  하나가 실패해도 나머지는 표시하고, 실패한 칸만 "-" 로 둡니다. */
export function useHeadlineKpi() {
  const [data, setData] = useState({ baseDate: BASE_DATE });

  useEffect(() => {
    let alive = true;
    Promise.allSettled([fetchKpi(), fetchSuggestions(BASE_DATE, false)]).then(([k, s]) => {
      if (!alive) return;
      const next = { baseDate: BASE_DATE };
      if (k.status === "fulfilled") {
        const m = k.value.items.find((x) => x.kpi_code === "FORECAST_MAPE");
        if (m) {
          next.mape = Number(m.kpi_value).toFixed(1);
          next.mapeMiss = !m.achieved;
          next.mapeTarget = m.target_value;
        }
      }
      if (s.status === "fulfilled") {
        next.riskCount = s.value.summary.atRisk;
        next.orderCount = s.value.summary.needOrder;
      }
      setData(next);
    });
    return () => { alive = false; };
  }, []);

  return data;
}
