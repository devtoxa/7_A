const CARDS = [
  { key: "mape", label: "예측 MAPE", unit: "%", tone: "good" },
  { key: "riskCount", label: "결품 위험 SKU", unit: "건", tone: "warn" },
  { key: "orderCount", label: "오늘 발주 제안", unit: "건", tone: "info" },
];

export default function KpiCards({ data = {} }) {
  return (
    <div className="kpi-row">
      {CARDS.map((c) => (
        <div key={c.key} className={`kpi ${c.tone}`}>
          <span className="label">{c.label}</span>
          {/* 값이 없을 때 undefined 가 그대로 뜨지 않게 막습니다 */}
          <strong>
            {data[c.key] ?? "-"}
            {c.unit}
          </strong>
        </div>
      ))}
    </div>
  );
}
