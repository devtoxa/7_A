import { fetchKpi } from "../api/forecast.js";
import ErrorBox from "../components/ErrorBox.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useAsync } from "../hooks/useAsync.js";

/** 10회차: KPI 대시보드. 목표 대비 달성률을 막대로 보여줍니다. */
export default function KpiPage() {
  const state = useAsync(() => fetchKpi(), []);

  if (state.status === "loading") return <Skeleton />;
  if (state.status === "error") return <ErrorBox message={state.error.message} />;

  const { kpi_date, items, missing = [] } = state.data;

  return (
    <section className="page">
      <h2>물류 KPI · {kpi_date}</h2>
      <div className="kpi-grid">
        {items.map((k) => {
          const ratio = k.higher_better
            ? k.kpi_value / k.target_value
            : k.target_value / k.kpi_value;
          return (
            <div key={k.kpi_code} className="kpi-card">
              <span className="label">{k.name}</span>
              <strong className={k.achieved ? "ok" : "miss"}>
                {Number(k.kpi_value).toFixed(1)}{k.unit}
              </strong>
              <span className="target">목표 {Number(k.target_value).toFixed(1)}{k.unit}</span>
              <div className="bar-bg">
                <div className={`bar-fill ${k.achieved ? "ok" : "miss"}`}
                     style={{ width: `${Math.min(ratio, 1.2) / 1.2 * 100}%` }} />
              </div>
            </div>
          );
        })}
        {missing.map((k) => (
          <div key={k.kpi_code} className="kpi-card empty">
            <span className="label">{k.name}</span>
            <strong>-</strong>
            <span className="target">목표 {Number(k.target_value).toFixed(1)}{k.unit}</span>
            <p className="reason">{k.reason}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
