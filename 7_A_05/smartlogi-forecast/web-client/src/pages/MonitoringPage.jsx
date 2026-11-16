import { useState } from "react";
import {
  CartesianGrid, Legend, Line, LineChart, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { fetchMetrics } from "../api/forecast.js";
import ErrorBox from "../components/ErrorBox.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useAsync } from "../hooks/useAsync.js";

const FROM = "2026-03-06";
const TO = "2026-03-31";
const THRESHOLD = 11;    // 5회차에서 정한 임계값

/** 5회차: 정확도 추이 화면. horizon 을 바꿔 가며 봅니다. */
export default function MonitoringPage() {
  const [horizon, setHorizon] = useState(1);
  const state = useAsync(() => fetchMetrics(FROM, TO, horizon), [horizon]);

  if (state.status === "loading") return <Skeleton />;
  if (state.status === "error") return <ErrorBox message={state.error.message} />;

  const rows = state.data.map((r) => ({
    date: String(r.metric_date).slice(5),
    mape: Number(r.mape),
    threshold: THRESHOLD,
  }));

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
          <Line dataKey="mape" name="MAPE" stroke="#0B5D7A" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </section>
  );
}
