import { useState } from "react";

export default function SkuPicker({ skus, value, onChange }) {
  const [keyword, setKeyword] = useState("");
  const shown = skus.filter((s) => s.code.includes(keyword.toUpperCase()));

  return (
    <aside className="sku-picker">
      <div className="brand">BSP 물류센터</div>
      <input
        value={keyword}
        placeholder="SKU 검색"
        onChange={(e) => setKeyword(e.target.value)}
      />
      <ul>
        {shown.map((s) => (
          <li
            key={s.code}                         /* key 를 빠뜨리면 목록이 어긋납니다 */
            className={s.code === value ? "on" : ""}
            onClick={() => onChange(s.code)}
          >
            {s.code} <span>{s.name}</span>
          </li>
        ))}
      </ul>
    </aside>
  );
}
