"use client";
// A2: the page of the one-click unsubscribe (/rappels?jeton=…): the click in the e-mail is
// enough (the page sends it at once, a POST: opening the link is the click), « Annuler » takes
// the reminders back. The service e-mails (sign-in, payment) never stop.
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { remindersByToken } from "@/lib/compte/account";

import "./compte-page.css";

type View = "wait" | "off" | "on" | "error";

export const REMINDERS_OFF = "Tu ne recevras plus de rappels";
export const REMINDERS_ON = "C'est noté : les rappels reviennent";
const NO_TOKEN = "Ce lien n'est pas valide. Tu peux couper les rappels dans la page Mon compte.";

export function RemindersPage() {
  const token = useSearchParams().get("jeton") ?? "";
  const [view, setView] = useState<View>(token ? "wait" : "error");
  const [error, setError] = useState(token ? "" : NO_TOKEN);
  const [busy, setBusy] = useState(false);
  const sent = useRef(false);

  const change = async (on: boolean) => {
    setBusy(true);
    const out = await remindersByToken(token, on);
    setBusy(false);
    if (out.ok) {
      setView(on ? "on" : "off");
      setError("");
    } else {
      setError(out.message || NO_TOKEN);
      if (!on) setView("error");
    }
  };

  useEffect(() => {
    if (!token || sent.current) return;
    sent.current = true; // once, even when React runs the effect twice
    void change(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  return (
    <section className="cp-card cp-reminders" data-testid="reminders-page" data-state={view} aria-live="polite">
      {view === "wait" && <p className="cp-muted" aria-busy="true">Un instant…</p>}
      {view === "off" && (
        <>
          <h1>{REMINDERS_OFF}</h1>
          <p className="cp-muted">Gribou ne t&apos;écrira plus pour te rappeler tes minutes ou une leçon en cours. Les e-mails de connexion et de paiement arrivent toujours.</p>
          <div className="cp-actions">
            <button type="button" className="cp-btn" data-action="reminders-cancel" disabled={busy} onClick={() => void change(true)}>Annuler</button>
            <Link className="cp-btn" href="/">Aller à l&apos;accueil</Link>
          </div>
        </>
      )}
      {view === "on" && (
        <>
          <h1>{REMINDERS_ON}</h1>
          <p className="cp-muted">Au plus un rappel tous les 3 jours. Tu peux les couper ici ou dans la page Mon compte.</p>
          <div className="cp-actions">
            <button type="button" className="cp-btn" data-action="reminders-stop" disabled={busy} onClick={() => void change(false)}>Me désinscrire</button>
            <Link className="cp-btn primary" href="/">Aller à l&apos;accueil</Link>
          </div>
        </>
      )}
      {view === "error" && (
        <>
          <h1>Lien non valide</h1>
          <p className="cp-muted">{error || NO_TOKEN}</p>
          <div className="cp-actions">
            <Link className="cp-btn" href="/compte">Mon compte</Link>
          </div>
        </>
      )}
      {view !== "error" && error && <p className="cp-error" role="alert">{error}</p>}
    </section>
  );
}
