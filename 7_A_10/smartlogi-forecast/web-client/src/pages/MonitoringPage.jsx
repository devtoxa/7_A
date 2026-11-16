import { useState } from "react";
import {
  CartesianGrid, Legend, Line, LineChart, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { fetchMetrics, fetchModels } from "../api/forecast.js";
import ErrorBox from "../components/ErrorBox.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useAsync } from "../hooks/useAsync.js";

const FROM = "2026-03-06";
const TO = "2026-03-31";
const THRESHOLD = 11;    // 5회차에서 정한 임계값 (화면용 기준선)

/** 운영 모델(active) 과 섀도 모델(standby) 의 지표를 날짜별로 한 줄에 합칩니다 (7회차). */
async function loadRows(horizon) {
  const models = await fetchModels();
  const active = models.find((m) => m.status === "active")?.version;
  const shadow = models.find((m) => m.status === "standby")?.version;
  const [main, sub] = await Promise.all([
    fetchMetrics(FROM, TO, horizon, active),
    shadow ? fetchMetrics(FROM, TO, horizon, shadow) : Promise.resolve([]),
  ]);
  const byDate = new Map();
  main.forEach((r) => byDate.set(r.metric_date, { date: String(r.metric_date).slice(5), mape: Number(r.mape), threshold: THRESHOLD }));
  sub.forEach((r) => {
    const row = byDate.get(r.metric_date) ?? { date: String(r.metric_date).slice(5), threshold: THRESHOLD };
    row.shadow = Number(r.mape);
    byDate.set(r.metric_date, row);
  });
  const rows = [...byDate.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([, v]) => v);
  return { rows, active, shadow };
}

/** 5회차: 정확도 추이 화면. horizon 을 바꿔 가며 봅니다.
 *  7회차: 섀도 평가 중이면 standby 모델을 점선으로 함께 그립니다. */
export default function MonitoringPage() {
  const [horizon, setHorizon] = useState(1);
  const state = useAsync(() => loadRows(horizon), [horizon]);

  if (state.status === "loading") return <Skeleton />;
  if (state.status === "error") return <ErrorBox message={state.error.message} />;

  const { rows, active, shadow } = state.data;

  return (
    <section className="page">
      <h2>예측 정확도 추이</h2>
      <div className="tabs">
        {[1, 3, 7].map((h) => (
          <button key={h} className={h === horizon ? "on" : ""}
                  onClick={() => setHorizon(h)}>
            {h}일 앞
          </button>
        ))}
      </div>

      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={rows}>
          <CartesianGrid stroke="#EDF3F6" vertical={false} />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} unit="%" />
          <Tooltip />
          <Legend />
          <ReferenceLine y={THRESHOLD} stroke="#D2603F" strokeDasharray="4 4"
                         label="경보 임계값" />
          <Line dataKey="mape" name={`MAPE · 운영 ${active ?? ""}`} stroke="#0B5D7A" strokeWidth={2} />
          {shadow && (
            <Line dataKey="shadow" name={`MAPE · 섀도 ${shadow}`} stroke="#2FAE8E"
                  strokeWidth={2} strokeDasharray="5 4" connectNulls />
          )}
        </LineChart>
      </ResponsiveContainer>
    </section>
  );
}
