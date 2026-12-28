import { defineConfig } from "vite";

// Preserve Host so Django can validate the browser's Origin.
const proxy = {
  "^/api(-auth)?/": {
    target: process.env.DJANGO_URL || "http://127.0.0.1:8000",
    changeOrigin: false,
  },
};
export default defineConfig({ server: { proxy }, preview: { proxy } });
