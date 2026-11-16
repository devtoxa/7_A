import { useState } from "react";
import ForecastPage from "./pages/ForecastPage.jsx";
import MonitoringPage from "./pages/MonitoringPage.jsx";

// 5회차까지 만든 화면만 탭에 올립니다.
const TABS = [
  { key: "forecast", label: "수요 예측", el: <ForecastPage />, session: "4회차" },
  { key: "monitoring", label: "모니터링", el: <MonitoringPage />, session: "5회차" },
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
