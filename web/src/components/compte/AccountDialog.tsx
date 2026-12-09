"use client";
// B0a: the account window: the age (15 and more), « Continuer avec Google », or a link by
// e-mail. Opened at the last moment: 10 minutes of lesson, keeping the boards, paying.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { ageProblem, askMagicLink, googleHref, hereWithout, REASON_LINES, REASON_TITLES, type AccountReason } from "@/lib/compte/account";

import "./compte.css";

export function AccountDialog({ reason, onClose, note = "" }: { reason: AccountReason; onClose: () => void; note?: string }) {
  const [age, setAge] = useState("");
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState(note);
  const [bad, setBad] = useState(!!note);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const first = useRef<HTMLInputElement | null>(null);
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    first.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      onClose();
    };
    window.addEventListener("keydown", onKey, true);
    return () => {
      window.removeEventListener("keydown", onKey, true);
      before?.focus?.();
    };
  }, [onClose]);
  const checkAge = (): number | null => {
    const problem = ageProblem(age);
    if (problem) {
      setMessage(problem);
      setBad(true);
      return null;
    }
    return Number(age);
  };
  const google = () => {
    const years = checkAge();
    if (years !== null) window.location.assign(googleHref(years, hereWithout(window.location)));
  };
  const link = async (e: React.FormEvent) => {
    e.preventDefault();
    const years = checkAge();
    if (years === null) return;
    if (!email.trim()) {
      setMessage("Indique ton adresse e-mail.");
      setBad(true);
      return;
    }
    setSending(true);
    const out = await askMagicLink(email.trim(), years, hereWithout(window.location));
    setSending(false);
    setSent(out.ok);
    setBad(!out.ok);
    setMessage(out.ok ? `C'est parti : ouvre le lien reçu à ${email.trim()} (valable 15 minutes).` : out.message);
  };
  return createPortal(
    <div className="compte-back" data-testid="account-dialog" data-reason={reason} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="compte" role="dialog" aria-modal="true" aria-labelledby="compte-title">
        <div className="compte-head">
          <h2 id="compte-title">{REASON_TITLES[reason]}</h2>
          <button type="button" className="compte-close" aria-label="Fermer" data-action="account-close" onClick={onClose}>×</button>
        </div>
        <p>{REASON_LINES[reason]}</p>
        <label className="compte-age">Ton âge
          <input ref={first} type="number" inputMode="numeric" min={15} max={120} value={age} data-field="age"
            onChange={(e) => setAge(e.target.value)} aria-describedby="compte-age-note" />
        </label>
        <p className="compte-small" id="compte-age-note">Griboard est réservé aux élèves de 15 ans et plus.</p>
        <button type="button" className="compte-btn main" data-action="account-google" onClick={google}>Continuer avec Google</button>
        <p className="compte-or">ou</p>
        <form onSubmit={link}>
          <label>Ton adresse e-mail
            <input type="email" autoComplete="email" value={email} data-field="email" onChange={(e) => setEmail(e.target.value)} />
          </label>
          <button type="submit" className="compte-btn" data-action="account-email" disabled={sending || sent}>Recevoir un lien de connexion</button>
        </form>
        <p className={`compte-note${bad ? " bad" : ""}`} role="status" data-testid="account-note">{message}</p>
      </section>
    </div>,
    document.body,
  );
}
