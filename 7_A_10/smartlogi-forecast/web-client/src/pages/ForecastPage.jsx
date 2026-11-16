import { useState } from "react";
import CachedBanner from "../components/CachedBanner.jsx";
import ErrorBox from "../components/ErrorBox.jsx";
import ForecastChart from "../components/ForecastChart.jsx";
import KpiCards from "../components/KpiCards.jsx";
import Skeleton from "../components/Skeleton.jsx";
import SkuPicker from "../components/SkuPicker.jsx";
import { useForecast } from "../hooks/useForecast.js";
import { useHeadlineKpi } from "../hooks/useHeadlineKpi.js";
import { toRows } from "../utils/toRows.js";

const SKUS = [
  { code: "A-100", name: "생활용품 상품01" },
  { code: "A-110", name: "생활용품 상품11" },
  { code: "B-100", name: "음료 상품01" },
  { code: "F-100", name: "식품 상품01" },
  { code: "C-100", name: "기획상품 01" },
];

export default function ForecastPage() {
  const [sku, setSku] = useState("A-100");
  const state = useForecast(sku);
  const kpi = useHeadlineKpi();          // 10회차: 상단 카드에 실제 값 연결

  return (
    <div className="layout">
      <SkuPicker skus={SKUS} value={sku} onChange={setSku} />
      <main>
        <h2>수요 예측 · {sku}</h2>

        {state.status === "loading" && <Skeleton />}
        {state.status === "error" && <ErrorBox message={state.error.message} />}
        {state.status === "success" && (
          <>
            <KpiCards data={kpi} />
            {state.data.source === "CACHED" && (
              <CachedBanner basedOn={state.data.basedOn} />
            )}
            <ForecastChart
              rows={toRows(state.data, state.data.actuals ?? [])}   // 4회차: 실적 + 예측
              safetyStock={Number(state.data.safetyStock ?? 0)}
            />
          </>
        )}
      </main>
    </div>
  );
}
