import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// 开发模式把 /api 代理到本机后端（fin-audit serve）
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
