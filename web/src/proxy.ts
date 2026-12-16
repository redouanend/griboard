// SEC2 (review SEC1, point 17): a nonce per request and the Content-Security-Policy that holds
// it (src/lib/sec/csp.ts). The header goes on the request too: Next reads the nonce from it and
// puts it on its own scripts. Caddy adds no second CSP (deploiement/caddy/griboard.caddy).
import { NextResponse, type NextRequest } from "next/server";

import { csp, newNonce } from "@/lib/sec/csp";

export function proxy(request: NextRequest) {
  const nonce = newNonce();
  const policy = csp(nonce, { dev: process.env.NODE_ENV === "development" });
  const headers = new Headers(request.headers);
  headers.set("x-nonce", nonce);
  headers.set("Content-Security-Policy", policy);
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", policy);
  return response;
}

export const config = {
  matcher: [
    // the pages only: not the API (Caddy sends /api/* to FastAPI), nor the static files
    {
      source: "/((?!api/|_next/static|_next/image|favicon\\.ico|fonts/|mails/|filigrane/|.*\\.(?:png|jpg|jpeg|svg|webp|ico|woff2?|ttf|mp3|wav|json|txt|xml)$).*)",
      missing: [
        { type: "header", key: "next-router-prefetch" },
        { type: "header", key: "purpose", value: "prefetch" },
      ],
    },
  ],
};
