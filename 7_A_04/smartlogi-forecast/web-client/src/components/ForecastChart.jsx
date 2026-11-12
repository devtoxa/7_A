import {
  CartesianGrid, Legend, Line, LineChart, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

/** 4회차: 실적은 실선, 예측은 점선. 실측과 추정을 눈으로 구분할 수 있어야 합니다. */
export default function ForecastChart({ rows, safetyStock }) {
  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={rows}>
        <CartesianGrid stroke="#EDF3F6" vertical={false} />
        <XAxis dataKey="date" tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
        <Legend />
        {safetyStock > 0 && (
          <ReferenceLine y={safetyStock} stroke="#E0982B"
                         strokeDasharray="4 4" label="안전재고선" />
        )}
        <Line dataKey="actual" name="실적" stroke="#0B5D7A" strokeWidth={2} />
        <Line dataKey="forecast" name="예측" stroke="#D2603F" strokeWidth={2}
              strokeDasharray="5 5" />
      </LineChart>
    </ResponsiveContainer>
  );
}
