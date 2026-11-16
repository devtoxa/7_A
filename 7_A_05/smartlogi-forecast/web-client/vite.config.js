import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// 4회차: CORS 를 피하는 가장 쉬운 방법 — 개발 서버가 대신 요청을 전달합니다.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://localhost:8080", changeOrigin: true },   // Spring
      "/ai": { target: "http://localhost:8000", changeOrigin: true,      // FastAPI 직접 호출용
               rewrite: (p) => p.replace(/^\/ai/, "") },
    },
  },
});
