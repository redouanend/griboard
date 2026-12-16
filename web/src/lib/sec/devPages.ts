type Env = Record<string, string | undefined>;

// SEC1: the public site (the production image sets GRIBOARD_ENV=production, read by
// next.config.ts at build time): the development pages /dev/* answer 404 there. The local e2e
// (a production build without GRIBOARD_ENV) keep them.

export const devPagesClosed = (env: Env = process.env): boolean =>
  (env.GRIBOARD_ENV ?? "").trim().toLowerCase() === "production";

// a path no page answers: Next serves its 404 page with the status 404
export const CLOSED_DEV = "/_introuvable";

export const devRewrites = (env: Env = process.env) =>
  devPagesClosed(env)
    ? [
        { source: "/dev", destination: CLOSED_DEV },
        { source: "/dev/:path*", destination: CLOSED_DEV },
      ]
    : [];
