import { useState } from "react";
import { approveOrder, fetchSuggestions } from "../api/forecast.js";
import ErrorBox from "../components/ErrorBox.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useAsync } from "../hooks/useAsync.js";

const BASE_DATE = "2026-03-31";

/** 8 · 9회차: 발주 제안 목록. 제안은 제안일 뿐, 승인은 사람이 합니다.
 *  9회차: 승인 버튼 → POST /orders/approve → 발주서 생성. 승인하려면 제안이 저장돼 있어야 하므로 save=true 로 조회합니다. */
export default function OrdersPage() {
  const state = useAsync(() => fetchSuggestions(BASE_DATE, true), [BASE_DATE]);
  const [done, setDone] = useState({});        // sku → 발주서 결과
  const [error, setError] = useState(null);

  if (state.status === "loading") return <Skeleton />;
  if (state.status === "error") return <ErrorBox message={state.error.message} />;

  const { suggestions, summary } = state.data;
  const approvedCount = Object.keys(done).length;

  async function onApprove(r) {
    setError(null);
    try {
      const po = await approveOrder(BASE_DATE, r.sku_code, r.suggest_qty);
      setDone((d) => ({ ...d, [r.sku_code]: po }));
    } catch (e) {
      setError(`${r.sku_code}: ${e.message}`);
    }
  }

  return (
    <section className="page">
      <h2>
        발주 제안 · {BASE_DATE}
        <span className="badge warn">
          발주 필요 {summary.needOrder - approvedCount}건 · 위험 {summary.atRisk}건
        </span>
      </h2>
      {error && <ErrorBox message={error} />}

      <table>
        <thead>
          <tr>
            <th>SKU</th><th>가용재고</th><th>ROP</th>
            <th>안전재고</th><th>제안 수량</th><th></th>
          </tr>
        </thead>
        <tbody>
          {suggestions.slice(0, 20).map((r) => {
            const po = done[r.sku_code];
            return (
              <tr key={r.sku_code}>
                <td>{r.sku_code}</td>
                <td>{r.available.toLocaleString()}</td>
                <td>{Math.round(r.rop).toLocaleString()}</td>
                <td>{Math.round(r.safety_stock).toLocaleString()}</td>
                <td><strong>{r.suggest_qty.toLocaleString()}</strong></td>
                <td>
                  {po
                    ? <span className="hint">{po.poNo} · 입고 {po.expectedDate}</span>
                    : <button className="approve" onClick={() => onApprove(r)}>승인</button>}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="hint">제안은 제안일 뿐입니다 — 승인하면 발주서가 만들어지고, 다시 조회하면 그 품목은 목록에서 빠집니다.</p>
    </section>
  );
}
