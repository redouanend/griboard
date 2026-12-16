// SEC2 (review SEC1, point 17): the Content-Security-Policy of the site, computed by Next for
// each page (src/proxy.ts) with a nonce of its own; Caddy adds none. No 'unsafe-inline' for
// scripts: Next puts the nonce on its own scripts (it reads it from this header), and the
// chunks they load are trusted through 'strict-dynamic'. Styles keep 'unsafe-inline' (the
// board and React write `style=` attributes, which a nonce cannot cover).

export interface CspOptions {
  dev?: boolean;
}

/** A fresh nonce: 128 random bits, base64. */
export function newNonce(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  let raw = "";
  for (const b of bytes) raw += String.fromCharCode(b);
  return btoa(raw);
}

export function csp(nonce: string, { dev = false }: CspOptions = {}): string {
  return [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${dev ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    "media-src 'self' data: blob:",
    // the WebSockets of the speech recognition in a stream (STT1: Soniox, Voxtral Realtime; a
    // temporary token only); the dev server's own WebSocket (HMR) in development
    `connect-src 'self' wss://stt-rt.soniox.com wss://api.mistral.ai${dev ? " ws: wss:" : ""}`,
    "worker-src 'self' blob:",
    "frame-src 'none'",
    "frame-ancestors 'none'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    ...(dev ? [] : ["upgrade-insecure-requests"]),
  ].join("; ");
}
