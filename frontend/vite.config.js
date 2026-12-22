import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// `npm run build` writes the app into hakimlink/web/dist, which Flask serves.
// `npm run dev` serves it with hot reload and forwards /api to Flask on :5000.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { outDir: "../hakimlink/web/dist", emptyOutDir: true },
  server: { proxy: { "/api": "http://127.0.0.1:5000" } },
});
