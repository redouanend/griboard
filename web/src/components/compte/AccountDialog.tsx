"use client";
// B0a: the account window: the age (15 and more), « Continuer avec Google », or a link by
// e-mail. B0e: opened from the first click on « Allons au tableau » (no lesson without an
// account), to keep the boards, to pay; the box « 15 ans et plus, CGU, confidentialité » (kept by
// the API with the version of the texts); the same form on /connexion opened without a link.
import Link from "next/link";
import { useEffect, useRef, useState, type RefObject } from "react";
import { createPortal } from "react-dom";

import { ageProblem, askMagicLink, googleHref, hereWithout, REASON_LINES, REASON_TITLES, TERMS_MISSING, type AccountReason } from "@/lib/compte/account";

import "./compte.css";

/** `next`: where the sign-in comes back (default: this page). */
export function AccountForm({ note = "", next, first }: { note?: string; next?: string; first?: RefObject<HTMLInputElement | null> }) {
  const [age, setAge] = useState("");
  const [terms, setTerms] = useState(false);
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState(note);
  const [bad, setBad] = useState(!!note);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const back = () => next ?? hereWithout(window.location);
  const check = (): number | null => {
    const problem = ageProblem(age) || (terms ? "" : TERMS_MISSING);
    if (problem) {
      setMessage(problem);
      setBad(true);
      return null;
    }
    return Number(age);
  };
  const google = () => {
    const years = check();
    if (years !== null) window.location.assign(googleHref(years, back()));
  };
  const link = async (e: React.FormEvent) => {
    e.preventDefault();
    const years = check();
    if (years === null) return;
    if (!email.trim()) {
      setMessage("Indique ton adresse e-mail.");
      setBad(true);
      return;
    }
    setSending(true);
    const out = await askMagicLink(email.trim(), years, back());
    setSending(false);
    setSent(out.ok);
    setBad(!out.ok);
    setMessage(out.ok ? `C'est parti : ouvre le lien reçu à ${email.trim()} (valable 15 minutes).` : out.message);
  };
  return (
    <>
      <label className="compte-age">Ton âge
        <input ref={first} type="number" inputMode="numeric" min={15} max={120} value={age} data-field="age"
          onChange={(e) => setAge(e.target.value)} aria-describedby="compte-age-note" />
      </label>
      <p className="compte-small" id="compte-age-note">Griboard est réservé aux élèves de 15 ans et plus.</p>
      <label className="compte-terms">
        <input type="checkbox" data-field="cgu" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
        <span>
          J&apos;ai 15 ans ou plus et j&apos;accepte les <Link href="/cgu" target="_blank">conditions d&apos;utilisation</Link> et
          la <Link href="/confidentialite" target="_blank">politique de confidentialité</Link>.
        </span>
      </label>
      <button type="button" className="compte-btn main" data-action="account-google" onClick={google}>Continuer avec Google</button>
      <p className="compte-or">ou</p>
      <form onSubmit={link}>
        <label>Ton adresse e-mail
          <input type="email" autoComplete="email" value={email} data-field="email" onChange={(e) => setEmail(e.target.value)} />
        </label>
        <button type="submit" className="compte-btn" data-action="account-email" disabled={sending || sent}>Recevoir un lien de connexion</button>
      </form>
      <p className={`compte-note${bad ? " bad" : ""}`} role="status" data-testid="account-note">{message}</p>
    </>
  );
}

export function AccountDialog({ reason, onClose, note = "", next }: { reason: AccountReason; onClose: () => void; note?: string; next?: string }) {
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
  return createPortal(
    <div className="compte-back" data-testid="account-dialog" data-reason={reason} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="compte" role="dialog" aria-modal="true" aria-labelledby="compte-title">
        <div className="compte-head">
          <h2 id="compte-title">{REASON_TITLES[reason]}</h2>
          <button type="button" className="compte-close" aria-label="Fermer" data-action="account-close" onClick={onClose}>×</button>
        </div>
        <p>{REASON_LINES[reason]}</p>
        <AccountForm note={note} next={next} first={first} />
      </section>
    </div>,
    document.body,
  );
}
