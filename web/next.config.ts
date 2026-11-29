import type { NextConfig } from "next";

// Where Next forwards /api/* in dev (docker compose: http://api:8000).
// In production, Caddy routes /api/* to FastAPI before Next is reached.
const apiInternalUrl = process.env.API_INTERNAL_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiInternalUrl}/:path*` }];
  },
};

export default nextConfig;
