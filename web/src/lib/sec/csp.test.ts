import { describe, expect, it } from "vitest";

import { csp, newNonce } from "./csp";

// SEC2 (review SEC1, point 17): the CSP of each page, with its nonce, without 'unsafe-inline'
// for scripts
describe("csp", () => {
  it("allows scripts by nonce only, never inline ones", () => {
    const policy = csp("abc123==");
    const script = policy.split("; ").find((d) => d.startsWith("script-src"))!;
    expect(script).toBe("script-src 'self' 'nonce-abc123==' 'strict-dynamic'");
    expect(script).not.toContain("unsafe-inline");
    expect(policy).not.toContain("unsafe-eval");
  });

  it("keeps the rest of the policy of SEC1", () => {
    const policy = csp("n");
    for (const part of [
      "default-src 'self'",
      "connect-src 'self' wss://stt-rt.soniox.com wss://api.mistral.ai",
      "worker-src 'self' blob:",
      "frame-ancestors 'none'",
      "object-src 'none'",
      "form-action 'self'",
      "upgrade-insecure-requests",
    ]) expect(policy).toContain(part);
  });

  it("allows eval and the dev server's socket in development only", () => {
    const dev = csp("n", { dev: true });
    expect(dev).toContain("'unsafe-eval'");
    expect(dev).not.toContain("upgrade-insecure-requests");
    const script = dev.split("; ").find((d) => d.startsWith("script-src"))!;
    expect(script).not.toContain("unsafe-inline"); // scripts still without it
  });

  it("draws a new nonce each time", () => {
    const a = newNonce();
    expect(a).toMatch(/^[A-Za-z0-9+/]{22}==$/);
    expect(newNonce()).not.toBe(a);
  });
});
