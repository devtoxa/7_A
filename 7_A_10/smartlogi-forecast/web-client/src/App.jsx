import { useState } from "react";
import ForecastPage from "./pages/ForecastPage.jsx";
import KpiPage from "./pages/KpiPage.jsx";
import MonitoringPage from "./pages/MonitoringPage.jsx";
import OrdersPage from "./pages/OrdersPage.jsx";

const TABS = [
  { key: "forecast", label: "수요 예측", el: <ForecastPage />, session: "4회차" },
  { key: "monitoring", label: "모니터링", el: <MonitoringPage />, session: "5회차" },
  { key: "orders", label: "발주 제안", el: <OrdersPage />, session: "8 · 9회차" },
  { key: "kpi", label: "KPI", el: <KpiPage />, session: "10회차" },
];

export default function App() {
  const [tab, setTab] = useState("forecast");
  const current = TABS.find((t) => t.key === tab);

  return (
    <div className="app">
      <nav className="topnav">
        {TABS.map((t) => (
          <button key={t.key} className={t.key === tab ? "on" : ""}
                  onClick={() => setTab(t.key)}>
            {t.label}
            <small>{t.session}</small>
          </button>
        ))}
      </nav>
      {current.el}
    </div>
  );
}
