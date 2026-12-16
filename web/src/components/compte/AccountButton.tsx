"use client";
// B0e: the round « Compte » button at the top right of the home page and of « Mes tableaux »:
// signed in, a small menu (the e-mail, « Réglages du compte », « Se déconnecter »); otherwise
// the account window. Without accounts on this API (no database): inactive, as before.
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { refreshMe, signOut } from "@/lib/compte/account";
import { fetchBalance } from "@/lib/temps/temps";
import { forgetLocal } from "@/lib/tableaux/store";

import { AccountDialog } from "./AccountDialog";
import { FirstNameGate } from "./FirstNameDialog";
import { TermsGate } from "./TermsGate";
import { useMe } from "./useMe";
import "./compte.css";

export function AccountButton() {
  const me = useMe();
  const [open, setOpen] = useState(false);
  const [asking, setAsking] = useState(false);
  const [message, setMessage] = useState("");
  const box = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: MouseEvent) => {
      if (box.current && !box.current.contains(e.target as Node)) setOpen(false);
    };
    const key = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("mousedown", away);
    window.addEventListener("keydown", key);
    return () => {
      window.removeEventListener("mousedown", away);
      window.removeEventListener("keydown", key);
    };
  }, [open]);
  const on = !!me?.comptes;
  const signed = !!(me?.connecte && me.eleve);
  const leave = async () => {
    const out = await signOut();
    if (!out.ok) {
      setMessage(out.message);
      return;
    }
    forgetLocal(window.localStorage);
    setOpen(false);
    void refreshMe();
    void fetchBalance(); // B0g: the time pill reads the balance again (« 30 min de tableau offertes… »)
  };
  return (
    <div className="account-button" ref={box}>
      <button type="button" className="home-account" data-slot="compte" data-action="account-button" data-connecte={signed ? "1" : "0"}
        aria-label={signed ? "Mon compte" : "Se connecter"} title={on ? (signed ? "Mon compte" : "Se connecter") : "Bientôt"} disabled={!on}
        aria-haspopup={signed ? "menu" : "dialog"} aria-expanded={signed ? open : undefined}
        onClick={() => (signed ? setOpen(!open) : setAsking(true))}>
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
          <circle cx="12" cy="8.5" r="3.8" />
          <path d="M4.5 20 C5.5 15.5 9 14.2 12 14.2 C15 14.2 18.5 15.5 19.5 20" />
        </svg>
      </button>
      {open && signed && me?.eleve && (
        <div className="account-menu" role="menu" data-testid="account-menu">
          <span className="account-menu-email" data-testid="account-menu-email">{me.eleve.email}</span>
          <Link role="menuitem" href="/compte" data-action="account-settings">Réglages du compte</Link>
          <button type="button" role="menuitem" data-action="account-menu-signout" onClick={() => void leave()}>Se déconnecter</button>
          {message && <span role="status">{message}</span>}
        </div>
      )}
      {asking && <AccountDialog reason="reglages" onClose={() => setAsking(false)} />}
      <TermsGate />
      <FirstNameGate />
    </div>
  );
}
