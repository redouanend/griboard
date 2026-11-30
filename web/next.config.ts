import type { NextConfig } from "next";

// Where Next forwards /api/* in dev (docker compose: http://api:8000).
// In production, Caddy routes /api/* to FastAPI before Next is reached.
const apiInternalUrl = process.env.API_INTERNAL_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // the dev indicator sat over the lesson controls (bottom left); errors are still shown
  devIndicators: false,
  // phone on the same Wi-Fi (docs/LECTEUR.md): the PC's address, e.g. DEV_ORIGINS=192.168.1.20
  allowedDevOrigins: (process.env.DEV_ORIGINS ?? "").split(",").map((s) => s.trim()).filter(Boolean),
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiInternalUrl}/:path*` }];
  },
};

export default nextConfig;
