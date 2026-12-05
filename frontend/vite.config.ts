import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv, type Plugin } from "vite";

/**
 * Link previews (WhatsApp, Telegram…) need absolute URLs. Use PUBLIC_URL (set on Vercel),
 * else Vercel's production domain, else stay relative for local builds.
 */
function siteUrl(env: Record<string, string>): Plugin {
  const fromVercel = env.VERCEL_PROJECT_PRODUCTION_URL;
  const url = (env.PUBLIC_URL || (fromVercel ? `https://${fromVercel}` : "")).replace(/\/$/, "");
  return { name: "site-url", transformIndexHtml: (html) => html.replaceAll("%SITE_URL%", url) };
}

export default defineConfig(({ mode }) => ({
  // "" prefix: read every variable (PUBLIC_URL, VERCEL_*), not only VITE_*; used at build time only.
  plugins: [react(), tailwindcss(), siteUrl(loadEnv(mode, ".", ""))],
  server: {
    // In development, forward API calls to the local FastAPI server.
    proxy: { "/api": "http://localhost:8000" },
  },
}));
