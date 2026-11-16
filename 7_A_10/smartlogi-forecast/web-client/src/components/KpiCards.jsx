const CARDS = [
  { key: "mape", label: "예측 MAPE", unit: "%", tone: "good" },
  { key: "riskCount", label: "결품 위험 SKU", unit: "건", tone: "warn" },
  { key: "orderCount", label: "오늘 발주 제안", unit: "건", tone: "info" },
];

/** 4회차에 만든 카드 3개. 10회차에서 useHeadlineKpi() 로 실제 값을 연결합니다. */
export default function KpiCards({ data = {} }) {
  const note = {
    mape: data.mapeTarget != null ? `목표 ${data.mapeTarget}% · 운영 모델 1일 앞` : null,
    riskCount: data.baseDate ? `가용재고 < 재주문점 50% · ${data.baseDate}` : null,
    orderCount: data.baseDate ? `미승인 제안 · ${data.baseDate}` : null,
  };
  return (
    <div className="kpi-row">
      {CARDS.map((c) => {
        const v = data[c.key];
        const has = v !== undefined && v !== null && v !== "-";
        const tone = c.key === "mape" && data.mapeMiss ? "warn" : c.tone;
        return (
          <div key={c.key} className={`kpi ${has ? tone : "empty"}`}>
            <span className="label">{c.label}</span>
            {/* 값이 없으면 단위 없이 "-" 만 (예: "-%" 처럼 보이지 않게) */}
            <strong>{has ? `${v}${c.unit}` : "-"}</strong>
            {has && note[c.key] && <span className="note">{note[c.key]}</span>}
          </div>
        );
      })}
    </div>
  );
}
