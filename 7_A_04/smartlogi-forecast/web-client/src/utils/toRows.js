/**
 * 4회차: 서버 응답을 차트 데이터로 바꿉니다.
 *  - 날짜 하나에 객체 하나
 *  - 숫자는 반드시 Number (문자열이면 선이 그려지지 않습니다)
 *  - 마지막 실적일에 예측값을 같이 넣어야 선이 이어집니다
 */
const fmt = (d) => String(d).slice(5).replace("-", "/");

export function toRows(data, actuals = []) {
  const rows = actuals.map((a) => ({ date: fmt(a.date), actual: Number(a.qty) }));

  const last = rows.at(-1);
  if (last) last.forecast = last.actual;           // 선을 잇는 한 줄

  (data.predictions ?? []).forEach((p) =>
    rows.push({
      date: fmt(p.targetDate ?? p.target_date),
      forecast: Number(p.predictedQty ?? p.predicted_qty),
    })
  );
  return rows;
}
