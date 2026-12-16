import { afterEach, describe, expect, it, vi } from "vitest";

import nextConfig from "../../../next.config";
import { CLOSED_DEV, devPagesClosed, devRewrites } from "./devPages";

type Rewrites = { beforeFiles: { source: string; destination: string }[] };

describe("SEC1: the /dev pages and the headers of the public site", () => {
  afterEach(() => vi.unstubAllEnvs());

  it("closes /dev/* only when GRIBOARD_ENV=production", () => {
    expect(devPagesClosed({ GRIBOARD_ENV: "production" } as NodeJS.ProcessEnv)).toBe(true);
    expect(devPagesClosed({ GRIBOARD_ENV: " Production " } as NodeJS.ProcessEnv)).toBe(true);
    expect(devPagesClosed({} as NodeJS.ProcessEnv)).toBe(false);
    expect(devPagesClosed({ GRIBOARD_ENV: "dev" } as NodeJS.ProcessEnv)).toBe(false);
    expect(devRewrites({} as NodeJS.ProcessEnv)).toEqual([]);
  });

  it("rewrites every /dev page to a path no page answers (404) in production", async () => {
    vi.stubEnv("GRIBOARD_ENV", "production");
    const found = (await nextConfig.rewrites!()) as unknown as Rewrites;
    const sources = found.beforeFiles.map((r) => r.source);
    expect(sources).toEqual(["/dev", "/dev/:path*"]);
    expect(found.beforeFiles.every((r) => r.destination === CLOSED_DEV)).toBe(true);
  });

  it("keeps the /dev pages for the local e2e (no GRIBOARD_ENV)", async () => {
    vi.stubEnv("GRIBOARD_ENV", "");
    const found = (await nextConfig.rewrites!()) as unknown as Rewrites;
    expect(found.beforeFiles).toEqual([]);
  });

  it("never sends X-Powered-By", () => {
    expect(nextConfig.poweredByHeader).toBe(false);
  });
});
