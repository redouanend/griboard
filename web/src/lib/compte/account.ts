// B0a: the account of the student. B0e (DECISIONS 09/12 22 h 15): asked from the first click on
// « Allons au tableau » (no lesson without one), and to keep the boards or to pay. The API keeps the session in an HttpOnly cookie; the page only reads `gb_csrf`
// and sends it back in `X-CSRF-Token` on every call that writes.
import { apiPath } from "@/lib/api";

export interface Student {
  id: string;
  email: string;
  /** The first name the tutor says (B0g: asked once, prefilled by Google). */
  nom: string | null;
  /** B0g: no longer typed (the box « J'ai 15 ans ou plus »): null for the new accounts. */
  age: number | null;
  /** B0g: the first name is still to ask (the window « Ton prénom », once). */
  prenom_a_demander?: boolean;
  ecriture?: "manuscrite" | "imprimee"; // B1: the writing of the board chosen on the account
  /** D2: the CGU changed since this account accepted them (« Les CGU ont changé », once). */
  cgu_a_accepter?: boolean;
  /** P1: an e-mail of ADMIN_EMAILS (« ∞ admin » on the account page). */
  admin?: boolean;
  /** A2: « Recevoir des rappels » (on by default; false once unsubscribed). */
  rappels?: boolean;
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
  /** B0h: canceled in the portal: the offer ends at `fin`. */
  resiliation: boolean;
}

export function readPayment(raw: unknown): PaymentState | undefined {
  if (!raw || typeof raw !== "object") return undefined;
  const p = raw as Record<string, unknown>;
  return {
    offre: typeof p.offre === "string" ? p.offre : null,
    fin: typeof p.fin === "string" ? p.fin : null,
    abonnement: p.abonnement === true,
    gerer: p.gerer === true,
    resiliation: p.resiliation === true,
  };
}

export const NOBODY: Me = { comptes: false, connecte: false, eleve: null };

/** Why the account is asked (the title of the window). */
export type AccountReason = "depart" | "tableaux" | "payer" | "reglages";

export const REASON_TITLES: Record<AccountReason, string> = {
  depart: "Crée ton compte pour aller au tableau",
  tableaux: "Crée ton compte pour garder tes tableaux",
  payer: "Crée ton compte pour t'abonner",
  reglages: "Se connecter à Griboard",
};

export const REASON_LINES: Record<AccountReason, string> = {
  depart: "C'est gratuit, avec 30 minutes de tableau offertes pour commencer, une fois par personne. Ta demande est gardée : la leçon part dès que tu es connecté.",
  tableaux: "Tes tableaux sont gardés dans ce navigateur seulement. Avec un compte, tu les retrouves partout.",
  payer: "Ton abonnement est rattaché à ton compte.",
  reglages: "Pour retrouver tes tableaux sur tous tes appareils.",
};

/** B0e: the box of the account window (CGU + privacy policy), kept by the API with its version. */
export const TERMS_MISSING = "Coche la case des conditions d'utilisation pour continuer.";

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
    ? {
      id: e.id, email: e.email, nom: typeof e.nom === "string" ? e.nom : null, age: typeof e.age === "number" ? e.age : null,
      ...(e.prenom_a_demander === true ? { prenom_a_demander: true } : {}),
      ...(e.cgu_a_accepter === true ? { cgu_a_accepter: true } : {}),
      ...(e.admin === true ? { admin: true } : {}),
      ...(typeof e.rappels === "boolean" ? { rappels: e.rappels } : {}),
      ...(e.ecriture === "manuscrite" || e.ecriture === "imprimee" ? { ecriture: e.ecriture as "manuscrite" | "imprimee" } : {}),
    }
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

/** B0g: resolves once the first name of the account was asked (the window « Ton prénom »);
 * D2: and the new CGU accepted (the window « Les CGU ont changé »). */
export function whenNamed(): Promise<Me> {
  return new Promise((resolve) => {
    const off = onMe((me) => {
      if (me.eleve?.prenom_a_demander || me.eleve?.cgu_a_accepter) return;
      off();
      resolve(me);
    });
  });
}

/** The address that starts the sign-in with Google, back to `next` (this page), the box ticked
 * (B0g: « J'ai 15 ans ou plus et j'accepte les CGU… », no age typed any more). */
export function googleHref(next: string): string {
  return `${apiPath("auth/google")}?${new URLSearchParams({ next, cgu: "1" })}`;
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

export async function askMagicLink(email: string, next: string, fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    await fetchMe(fetcher); // the CSRF cookie, if this browser has none yet (/connexion)
    const res = await fetcher(apiPath("auth/email"), writeInit("POST", { email, next, cgu: true }));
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

/** B0g: « Ton prénom » kept on the account (empty: none); the name kept, or the refusal. */
export async function saveFirstName(name: string, fetcher: typeof fetch = fetch): Promise<Answer & { name: string }> {
  try {
    const res = await fetcher(apiPath("compte/prenom"), writeInit("POST", { prenom: name }));
    const out = await answer(res.clone(), UNREACHABLE);
    if (!out.ok) return { ...out, name: "" };
    const body = (await res.json()) as { prenom?: unknown };
    void refreshMe(); // the pages of this visit see the new name (and the window closes)
    return { ...out, name: typeof body.prenom === "string" ? body.prenom : "" };
  } catch {
    return { ok: false, message: UNREACHABLE, name: "" };
  }
}

/** B1: « Écriture du tableau » kept on the account (every device shows the same board). */
export async function saveBoardWriting(writing: "manuscrite" | "imprimee", fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    const out = await answer(await fetcher(apiPath("compte/ecriture"), writeInit("POST", { ecriture: writing })), UNREACHABLE);
    if (out.ok) void refreshMe();
    return out;
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

/** A2: the switch « Recevoir des rappels » of the account page (the service e-mails never
 * stop). */
export async function saveReminders(on: boolean, fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    const out = await answer(await fetcher(apiPath("compte/rappels"), writeInit("POST", { actif: on })), UNREACHABLE);
    if (out.ok) void refreshMe();
    return out;
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

/** A2: the one-click unsubscribe of a reminder (`off`), or « Annuler » (`on`): the signed
 * token of the link, no sign-in. */
export async function remindersByToken(token: string, on: boolean, fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    const path = `rappels/${on ? "reinscription" : "desinscription"}?jeton=${encodeURIComponent(token)}`;
    return await answer(await fetcher(apiPath(path), { method: "POST", cache: "no-store", credentials: "omit" }), UNREACHABLE);
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

/** D2: « J'accepte » the version of the CGU shown (kept on the account with its date). */
export async function acceptTerms(version: string, fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    const out = await answer(await fetcher(apiPath("compte/cgu"), writeInit("POST", { version })), UNREACHABLE);
    if (out.ok) void refreshMe(); // the window closes, a lesson kept during the sign-in goes
    return out;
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
    case "cgu":
      return "Accepte les conditions d'utilisation pour créer ton compte.";
    default:
      return "La connexion avec Google n'a pas abouti : réessaie, ou reçois un lien par e-mail.";
  }
}
