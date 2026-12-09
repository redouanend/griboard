// B0c: payment. The API opens a Stripe Checkout (or, with STRIPE_PROVIDER=fake, its simulated
// Checkout) and the browser goes there; Stripe sends it back with `?paiement=ok` (or `annule`).
// The minutes arrive with the webhook, a moment later: the balance is asked again until the
// offer shows. The customer portal (cancel, card, bills) opens from the settings.
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";

export type OfferId = "pass" | "mensuel" | "trimestriel" | "annuel" | "etudiant";

export const PAYMENT_PARAM = "paiement";
export const VAT_LINE = "TVA non applicable, art. 293 B du CGI";
export const PAID = "Merci ! Ton offre Major est active.";
export const WAITING = "Paiement reçu : tes minutes arrivent…";
export const LATE = "Paiement reçu : tes minutes arrivent dans un instant (recharge la page).";
export const CANCELLED = "Paiement annulé : rien n'a été débité.";
const UNREACHABLE = "Le paiement ne répond pas : réessaie dans un instant.";

export interface Link {
  ok: boolean;
  url: string;
  message: string;
  /** "abonne", "pass"… when the API refuses (409). */
  code?: string;
}

async function link(path: string, body: unknown, fetcher: typeof fetch): Promise<Link> {
  try {
    const res = await fetcher(apiPath(path), writeInit("POST", body));
    const out = (await res.json().catch(() => ({}))) as { url?: unknown; detail?: unknown; code?: unknown };
    if (res.ok && typeof out.url === "string" && /^https?:\/\//.test(out.url)) return { ok: true, url: out.url, message: "" };
    return {
      ok: false,
      url: "",
      message: typeof out.detail === "string" ? out.detail : UNREACHABLE,
      ...(typeof out.code === "string" ? { code: out.code } : {}),
    };
  } catch {
    return { ok: false, url: "", message: UNREACHABLE };
  }
}

/** The Checkout of `offer`, back to `next` (a path of this site). */
/** B0e: called once the box « 15 ans et plus, CGV, service tout de suite » is ticked (`cgv`). */
export function checkout(offer: OfferId, next: string, student = false, fetcher: typeof fetch = fetch): Promise<Link> {
  return link("paiement/checkout", { offre: offer, etudiant: student, suite: next, cgv: true }, fetcher);
}

/** The Stripe customer portal, back to `next`. */
export function portal(next: string, fetcher: typeof fetch = fetch): Promise<Link> {
  return link("paiement/portail", { suite: next }, fetcher);
}

/** What the address says after Stripe: "ok", "annule" or "". */
export function paymentReturn(search: string): "ok" | "annule" | "" {
  const v = new URLSearchParams(search).get(PAYMENT_PARAM);
  return v === "ok" || v === "annule" ? v : "";
}

/** This page without `?paiement=` (kept in the history once read). */
export function withoutPayment(location: Pick<Location, "pathname" | "search" | "hash">): string {
  const q = new URLSearchParams(location.search);
  q.delete(PAYMENT_PARAM);
  const s = q.toString();
  return `${location.pathname}${s ? `?${s}` : ""}${location.hash}`;
}

/** Asks `check` until it says yes, every `everyMs`, at most `tries` times. */
export async function waitFor(check: () => Promise<boolean>, tries = 15, everyMs = 2000, sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))): Promise<boolean> {
  for (let i = 0; i < tries; i++) {
    if (await check()) return true;
    if (i < tries - 1) await sleep(everyMs);
  }
  return false;
}
