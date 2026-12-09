// B0e: « Signaler un problème »: a category, a free text, the lesson, its board and its step
// joined automatically; kept by the API (POST /signalements), e-mailed to the team.
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";

export type Category = "erreur" | "choquant" | "bug" | "paiement";

export const CATEGORIES: readonly { value: Category; label: string }[] = [
  { value: "erreur", label: "Erreur dans la leçon" },
  { value: "choquant", label: "Contenu choquant" },
  { value: "bug", label: "Bug" },
  { value: "paiement", label: "Paiement" },
];

export interface ReportContext {
  lesson: string; // the session id
  board: string; // the title of the board
  step: string; // the step id
}

export interface ReportAnswer {
  ok: boolean;
  message: string;
  /** "compte": nobody signed in; "trop": the limit per hour. */
  code?: string;
}

export const REPORT_SENT = "Merci ! Ton signalement est envoyé à l'équipe de Griboard.";
const UNREACHABLE = "Le signalement n'a pas pu partir : réessaie dans un instant.";
const NEED_ACCOUNT = "Connecte-toi pour envoyer un signalement.";

export function reportBody(category: Category, text: string, ctx: ReportContext, page: string) {
  return {
    categorie: category,
    texte: text.trim().slice(0, 2000),
    lecon: ctx.lesson.slice(0, 40),
    tableau: ctx.board.slice(0, 120),
    etape: ctx.step.slice(0, 40),
    page: page.slice(0, 200),
  };
}

export async function sendReport(category: Category, text: string, ctx: ReportContext, page: string, fetcher: typeof fetch = fetch): Promise<ReportAnswer> {
  try {
    const res = await fetcher(apiPath("signalements"), writeInit("POST", reportBody(category, text, ctx, page)));
    if (res.ok) return { ok: true, message: REPORT_SENT };
    if (res.status === 401) return { ok: false, message: NEED_ACCOUNT, code: "compte" };
    const body = (await res.json().catch(() => ({}))) as { detail?: unknown; code?: unknown };
    return {
      ok: false,
      message: typeof body.detail === "string" ? body.detail : UNREACHABLE,
      ...(typeof body.code === "string" ? { code: body.code } : {}),
    };
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}
