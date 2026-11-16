import { fetchForecast } from "../api/forecast.js";
import { useAsync } from "./useAsync.js";

export function useForecast(sku, days = 7) {
  return useAsync(() => fetchForecast(sku, days), [sku, days]);
}
