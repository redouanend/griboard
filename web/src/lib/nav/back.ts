// P1: the way back of every page (« ← Retour »). The pages seen in this tab are kept in
// sessionStorage (the previous one and the current one): the back link goes to the previous
// page of the site; reached directly (no previous page), it goes to the home page. Its label says
// where it goes when the page is known (« Retour au tableau »), otherwise « Retour ».

export const TRAIL_KEY = "griboard.trail";

export interface Trail {
  prev: string | null;
  here: string;
}

export interface BackTarget {
  href: string;
  label: string;
  /** The previous page of this tab: `history.back()` keeps its state (scroll, lesson). */
  history: boolean;
}

/** A path of this site (`/…`, never `//host`), or null. */
export function sitePath(raw: unknown): string | null {
  if (typeof raw !== "string" || !raw.startsWith("/") || raw.startsWith("//")) return null;
  return raw.slice(0, 2000);
}

export function readTrail(text: string | null): Trail | null {
  if (!text) return null;
  try {
    const t = JSON.parse(text) as Record<string, unknown>;
    const here = sitePath(t.here);
    if (!here) return null;
    return { prev: sitePath(t.prev), here };
  } catch {
    return null;
  }
}

/** The trail once `path` is shown (a reload of the same page changes nothing). */
export function withPage(trail: Trail | null, path: string): Trail {
  if (trail && trail.here === path) return trail;
  return { prev: trail?.here ?? null, here: path };
}

const pathOnly = (p: string): string => p.split(/[?#]/)[0].replace(/\/+$/, "") || "/";

/** What a page is called after « Retour » (« Retour au tableau »), or "" when not known. */
export function placeOf(path: string): string {
  const p = pathOnly(path);
  if (p === "/") return "à l'accueil";
  if (p.startsWith("/lecon/") && !p.endsWith("/recap")) return "au tableau";
  if (p.startsWith("/replay/")) return "au replay";
  if (p === "/tableaux") return "à mes tableaux";
  if (p === "/offres") return "aux offres";
  if (p === "/compte") return "à mon compte";
  if (p === "/examen") return "à mon cours";
  return "";
}

/** Where « Retour » goes from `here`. `trail` may not hold `here` yet (read before it is
 * written): then its current page is the previous one. `referrer`: the page that opened this
 * one when the tab kept nothing (a path of this site, or ""). */
export function backTarget(trail: Trail | null, here: string, referrer = ""): BackTarget {
  const known = trail ? (pathOnly(trail.here) === pathOnly(here) ? trail.prev : trail.here) : sitePath(referrer);
  if (known && pathOnly(known) !== pathOnly(here)) {
    const place = placeOf(known);
    return { href: known, label: place ? `Retour ${place}` : "Retour", history: true };
  }
  return { href: "/", label: "Retour à l'accueil", history: false };
}

type Store = Pick<Storage, "getItem" | "setItem">;

/** Writes `path` in the trail of this tab (never throws: storage refused). */
export function recordPage(store: Store | null | undefined, path: string): Trail | null {
  try {
    const next = withPage(readTrail(store?.getItem(TRAIL_KEY) ?? null), path);
    store?.setItem(TRAIL_KEY, JSON.stringify(next));
    return next;
  } catch {
    return null;
  }
}

export function loadTrail(store: Pick<Storage, "getItem"> | null | undefined): Trail | null {
  try {
    return readTrail(store?.getItem(TRAIL_KEY) ?? null);
  } catch {
    return null;
  }
}
