// 4회차: 서버 호출을 한 곳에 모읍니다.

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function get(url) {
  const res = await fetch(url);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body.message ?? "요청을 처리하지 못했습니다");
  }
  return res.json();
}

/** Spring 경유 (3 · 4회차) */
export const fetchForecast = (sku, days = 7) =>
  get(`/api/forecast?sku=${encodeURIComponent(sku)}&days=${days}`);

/** FastAPI 직접 호출 (5 · 6 · 8 · 10회차 실습용) */
export const fetchSkus = () => get(`/ai/skus`);
export const fetchMetrics = (from, to, horizon = 1, version = "") =>
  get(`/ai/metrics/accuracy?date_from=${from}&date_to=${to}&horizon=${horizon}` +
      (version ? `&model_version=${encodeURIComponent(version)}` : ""));
export const fetchModels = () => get(`/ai/model/list`);     // 7회차
export const fetchDrift = (scope = "ALL") =>
  get(`/ai/drift/report?scope=${encodeURIComponent(scope)}`);
export const fetchSuggestions = (baseDate, save = false) =>
  get(`/ai/inventory/suggest?base_date=${baseDate}&save=${save}`);

/** 9회차: 제안 승인 → 발주서 생성 */
export async function approveOrder(baseDate, skuCode, finalQty) {
  const res = await fetch(`/ai/orders/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ base_date: baseDate, sku_code: skuCode, final_qty: finalQty }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, body.message ?? "승인하지 못했습니다");
  return body;
}
export const fetchKpi = () => get(`/ai/kpi/daily`);
