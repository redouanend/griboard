// B0a: the account of the student, asked « au dernier moment »: the first lesson starts
// without one; the account is asked to go on beyond 10 minutes of lesson, to keep the boards,
// or to pay. The API keeps the session in an HttpOnly cookie; the page only reads `gb_csrf`
// and sends it back in `X-CSRF-Token` on every call that writes.
import { apiPath } from "@/lib/api";

export interface Student {
  id: string;
  email: string;
  nom: string | null;
  age: number;
}

export interface Me {
  /** The API has accounts (a database). False: everything stays in this browser. */
  comptes: boolean;
  connecte: boolean;
  eleve: Student | null;
  essai_disponible?: boolean;
  /** B0c: the offer running and whether the Stripe portal can open (signed in only). */
  paiement?: PaymentState;
}

export interface PaymentState {
  offre: string | null;
  /** ISO date of the end of the period paid. */
  fin: string | null;
  abonnement: boolean;
  gerer: boolean;
}

export function readPayment(raw: unknown): PaymentState | undefined {
  if (!raw || typeof raw !== "object") return undefined;
  const p = raw as Record<string, unknown>;
  return {
    offre: typeof p.offre === "string" ? p.offre : null,
    fin: typeof p.fin === "string" ? p.fin : null,
    abonnement: p.abonnement === true,
    gerer: p.gerer === true,
  };
}

export const NOBODY: Me = { comptes: false, connecte: false, eleve: null };

/** Why the account is asked (the title of the window). */
export type AccountReason = "temps" | "tableaux" | "payer" | "reglages";

export const REASON_TITLES: Record<AccountReason, string> = {
  temps: "Crée ton compte pour continuer la leçon",
  tableaux: "Crée ton compte pour garder tes tableaux",
  payer: "Crée ton compte pour t'abonner",
  reglages: "Se connecter à Griboard",
};

export const REASON_LINES: Record<AccountReason, string> = {
  temps: "Tu as fait 10 minutes de leçon sans compte. C'est gratuit : ta leçon et ton tableau t'attendent.",
  tableaux: "Tes tableaux sont gardés dans ce navigateur seulement. Avec un compte, tu les retrouves partout.",
  payer: "Ton abonnement est rattaché à ton compte.",
  reglages: "Pour retrouver tes tableaux sur tous tes appareils.",
};

/** Minutes of lesson without an account before it is asked. */
export const FREE_LESSON_MS = 10 * 60_000;
export const ANON_TIME_KEY = "griboard.temps-sans-compte";
export const MIN_AGE = 15;

export const CSRF_COOKIE = "gb_csrf";

/** The value of `gb_csrf` in `cookies` (document.cookie). */
export function csrfFrom(cookies: string): string {
  for (const part of cookies.split(";")) {
    const [name, ...rest] = part.trim().split("=");
    if (name === CSRF_COOKIE) return decodeURIComponent(rest.join("="));
  }
  return "";
}

function csrfHeader(): Record<string, string> {
  return { "X-CSRF-Token": typeof document === "undefined" ? "" : csrfFrom(document.cookie) };
}

/** A call that writes: JSON body, the CSRF token, the cookies of this site. */
export function writeInit(method: string, body?: unknown): RequestInit {
  return {
    method,
    credentials: "same-origin",
    cache: "no-store",
    headers: { ...csrfHeader(), ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
    body: body === undefined ? undefined : JSON.stringify(body),
  };
}

export function readMe(raw: unknown): Me {
  const b = (raw ?? {}) as Record<string, unknown>;
  const e = (b.eleve ?? null) as Record<string, unknown> | null;
  const eleve = b.connecte === true && e && typeof e.id === "string" && typeof e.email === "string"
    ? { id: e.id, email: e.email, nom: typeof e.nom === "string" ? e.nom : null, age: typeof e.age === "number" ? e.age : 0 }
    : null;
  return {
    comptes: b.comptes === true,
    connecte: !!eleve,
    eleve,
    ...(typeof b.essai_disponible === "boolean" ? { essai_disponible: b.essai_disponible } : {}),
    ...(eleve && readPayment(b.paiement) ? { paiement: readPayment(b.paiement) } : {}),
  };
}

/** Who is there. Never throws: an API without accounts or out of reach is « nobody ». */
export async function fetchMe(fetcher: typeof fetch = fetch): Promise<Me> {
  try {
    const res = await fetcher(apiPath("auth/moi"), { credentials: "same-origin", cache: "no-store" });
    if (!res.ok) return NOBODY;
    return readMe(await res.json());
  } catch {
    return NOBODY;
  }
}

// one question per page: the components share it (`refreshMe` after a change)
let mePromise: Promise<Me> | null = null;
const listeners = new Set<(me: Me) => void>();

export function currentMe(): Promise<Me> {
  mePromise ??= fetchMe();
  return mePromise;
}

export function refreshMe(): Promise<Me> {
  mePromise = fetchMe();
  void mePromise.then((me) => listeners.forEach((f) => f(me)));
  return mePromise;
}

export function onMe(listener: (me: Me) => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** The age typed: a whole number of at least 15 (else the message to show). */
export function ageProblem(raw: string): string {
  const age = Number(raw.trim());
  if (!raw.trim() || !Number.isInteger(age)) return "Indique ton âge.";
  if (age < MIN_AGE) return "Griboard est réservé aux élèves de 15 ans et plus.";
  if (age > 120) return "Cet âge n'est pas valide.";
  return "";
}

/** The address that starts the sign-in with Google, back to `next` (this page). */
export function googleHref(age: number, next: string): string {
  return `${apiPath("auth/google")}?${new URLSearchParams({ age: String(age), next })}`;
}

/** The page to come back to: this one, without what the sign-in added. */
export function hereWithout(location: Pick<Location, "pathname" | "search">): string {
  const q = new URLSearchParams(location.search);
  q.delete("compte");
  const s = q.toString();
  return `${location.pathname}${s ? `?${s}` : ""}`;
}

export interface Answer {
  ok: boolean;
  message: string;
}

async function answer(res: Response, fallback: string): Promise<Answer> {
  if (res.ok) return { ok: true, message: "" };
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return { ok: false, message: body.detail };
  } catch {
    // no JSON
  }
  return { ok: false, message: fallback };
}

const UNREACHABLE = "Griboard ne répond pas : réessaie dans un instant.";

export async function askMagicLink(email: string, age: number, next: string, fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    const res = await fetcher(apiPath("auth/email"), writeInit("POST", { email, age, next }));
    return answer(res, UNREACHABLE);
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

/** The magic link opened: signs in, says where to go next. */
export async function openMagicLink(token: string, fetcher: typeof fetch = fetch): Promise<Answer & { next: string }> {
  try {
    await fetchMe(fetcher); // the CSRF cookie, if this browser has none yet
    const res = await fetcher(apiPath("auth/email/lien"), writeInit("POST", { jeton: token }));
    const out = await answer(res.clone(), UNREACHABLE);
    if (!out.ok) return { ...out, next: "/" };
    const body = (await res.json()) as { suite?: unknown };
    return { ...out, next: typeof body.suite === "string" && body.suite.startsWith("/") && !body.suite.startsWith("//") ? body.suite : "/" };
  } catch {
    return { ok: false, message: UNREACHABLE, next: "/" };
  }
}

export async function signOut(fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    return answer(await fetcher(apiPath("auth/deconnexion"), writeInit("POST")), UNREACHABLE);
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

export async function eraseAccount(fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    return answer(await fetcher(apiPath("compte/effacer"), writeInit("POST", { confirmer: true })), UNREACHABLE);
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

export const EXPORT_HREF = apiPath("compte/export");

/** What `?compte=` says after a return from Google. */
export function returnMessage(code: string | null): string {
  switch (code) {
    case null:
    case "":
    case "ok":
      return "";
    case "annule":
      return "Connexion annulée.";
    case "age":
      return "Griboard est réservé aux élèves de 15 ans et plus : indique ton âge pour créer ton compte.";
    default:
      return "La connexion avec Google n'a pas abouti : réessaie, ou reçois un lien par e-mail.";
  }
}

// --- lesson time without an account ----------------------------------------------------------

type Store = Pick<Storage, "getItem" | "setItem">;

export function anonTime(store: Store | null | undefined): number {
  try {
    const n = Number(store?.getItem(ANON_TIME_KEY) ?? 0);
    return Number.isFinite(n) && n > 0 ? n : 0;
  } catch {
    return 0;
  }
}

export function addAnonTime(store: Store | null | undefined, ms: number): number {
  const total = anonTime(store) + Math.max(0, ms);
  try {
    store?.setItem(ANON_TIME_KEY, String(Math.round(total)));
  } catch {
    // storage refused: counted for this page only
  }
  return total;
}

/** The account must be asked now: accounts exist, nobody is signed in, 10 minutes are used. */
export function mustAsk(me: Me, usedMs: number): boolean {
  return me.comptes && !me.connecte && usedMs >= FREE_LESSON_MS;
}
