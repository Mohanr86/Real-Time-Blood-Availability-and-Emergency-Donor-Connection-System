import { defineConfig } from "vite";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [tailwind()],
  server: {
    proxy: {
      "/api": process.env.API_URL || "http://127.0.0.1:8000",
      "/ws": {
        target: (process.env.API_URL || "http://127.0.0.1:8000").replace(
          "http",
          "ws",
        ),
        ws: true,
      },
    },
  },
});
