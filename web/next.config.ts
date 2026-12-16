import type { NextConfig } from "next";

import { devRewrites } from "./src/lib/sec/devPages";

// Where Next forwards /api/* in dev (docker compose: http://api:8000).
// In production, Caddy routes /api/* to FastAPI before Next is reached.
const apiInternalUrl = process.env.API_INTERNAL_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  // B0d: the production image (web/Dockerfile) runs the self-contained server of
  // `.next/standalone` (no node_modules on the VPS); dev and `next start` are unchanged
  output: process.env.NEXT_STANDALONE === "1" ? "standalone" : undefined,
  // SEC2 (review SEC1, point 17): a nonce per request in the CSP (src/proxy.ts) needs every
  // page rendered at the request (app/layout.tsx awaits `connection()`): no static shell, so no
  // cacheComponents / partial prefetching (their prerendered scripts would carry no nonce)
  // the dev indicator sat over the lesson controls (bottom left); errors are still shown
  devIndicators: false,
  // SEC1: no « X-Powered-By: Next.js »
  poweredByHeader: false,
  // S13z: the dev proxy of /api/* gave up after 30 s (its default) with a bare 500 while a
  // step was still being written; production (Caddy) does not go through it
  experimental: { proxyTimeout: 180_000 },
  // phone on the same Wi-Fi (docs/LECTEUR.md): the PC's address, e.g. DEV_ORIGINS=192.168.1.20
  allowedDevOrigins: (process.env.DEV_ORIGINS ?? "").split(",").map((s) => s.trim()).filter(Boolean),
  async rewrites() {
    return {
      beforeFiles: devRewrites(), // SEC1: /dev/* is 404 on the public site
      afterFiles: [{ source: "/api/:path*", destination: `${apiInternalUrl}/:path*` }],
      fallback: [],
    };
  },
};

export default nextConfig;
