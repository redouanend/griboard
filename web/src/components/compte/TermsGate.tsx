"use client";
// D2 (DECISIONS 10/12 21 h 50): the CGU changed (version 3). An account that accepted an older
// version sees once a short window « Les CGU ont changé », with the link and « J'accepte »; the
// version and its date are kept on the account (POST /compte/cgu). Mounted by AccountButton
// (home, offers, Mes tableaux, Mon examen), before « Ton prénom »; nothing without an account.
// D3: also by the lesson pages (app/lecon/layout.tsx), for a lesson opened by a direct link.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { acceptTerms, refreshMe, type Me } from "@/lib/compte/account";
import { onTermsAsked } from "@/lib/compte/terms";
import { LEGAL_DATE, LEGAL_NUMBER, LEGAL_VERSION } from "@/lib/legal/texts";

import { useMe } from "./useMe";
import "./compte.css";

/** True while this account still has to accept the CGU of this version. */
export const termsToAccept = (me: Me | null): boolean => !!(me?.connecte && me.eleve?.cgu_a_accepter);

export function TermsDialog({ onDone }: { onDone: () => void }) {
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const button = useRef<HTMLButtonElement | null>(null);
  useEffect(() => button.current?.focus(), []);
  const accept = async () => {
    setSending(true);
    const out = await acceptTerms(LEGAL_VERSION);
    setSending(false);
    if (!out.ok) {
      setMessage(out.message);
      return;
    }
    onDone();
  };
  return createPortal(
    <div className="compte-back" data-testid="terms-dialog">
      <section className="compte" role="dialog" aria-modal="true" aria-labelledby="cgu-title">
        <div className="compte-head">
          <h2 id="cgu-title">Les CGU ont changé</h2>
        </div>
        <p>
          Les conditions d&apos;utilisation ont une nouvelle version (version {LEGAL_NUMBER} du {LEGAL_DATE}).{" "}
          <a href="/cgu" target="_blank" rel="noopener" data-action="terms-read">Lire les CGU</a>
        </p>
        <button ref={button} type="button" className="compte-btn main" data-action="terms-accept" disabled={sending}
          onClick={() => void accept()}>
          J&apos;accepte
        </button>
        <p className={`compte-note${message ? " bad" : ""}`} role="status" data-testid="terms-note">{message}</p>
      </section>
    </div>,
    document.body,
  );
}

/** Asks once for the new CGU (nothing when they are accepted, or without an account). D3:
 * also mounted on the lesson pages (`/lecon/…`), and opened when the API refuses a start or
 * « Mon examen » for CGU not accepted (`askTerms`): the call is tried again after « J'accepte ». */
export function TermsGate() {
  const me = useMe();
  const [done, setDone] = useState(false);
  const waiting = useRef<((ok: boolean) => void)[]>([]);
  const [asked, setAsked] = useState(false);
  useEffect(
    () =>
      onTermsAsked(() => new Promise<boolean>((resolve) => {
        waiting.current.push(resolve);
        setAsked(true);
      })),
    [],
  );
  const accepted = () => {
    setDone(true);
    setAsked(false);
    for (const resolve of waiting.current.splice(0)) resolve(true);
    void refreshMe();
  };
  if (!asked && (done || !termsToAccept(me))) return null;
  return <TermsDialog onDone={accepted} />;
}
