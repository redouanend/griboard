"use client";
// B0a: the account in the settings: who is signed in, export of the data (JSON), sign out,
// erase the account and its data (now: within 24 h at the latest, as promised).
import { useState } from "react";

import { eraseAccount, EXPORT_HREF, refreshMe, signOut } from "@/lib/compte/account";
import { forgetLocal } from "@/lib/tableaux/store";

import { AccountDialog } from "./AccountDialog";
import { useMe } from "./useMe";
import "./compte.css";

export function AccountSection() {
  const me = useMe();
  const [asking, setAsking] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [message, setMessage] = useState("");
  if (!me || !me.comptes) return null;
  const leave = async (erase: boolean) => {
    const out = erase ? await eraseAccount() : await signOut();
    if (!out.ok) {
      setMessage(out.message);
      return;
    }
    forgetLocal(window.localStorage);
    setConfirm(false);
    setMessage(erase ? "Ton compte et ses données sont effacés." : "Tu es déconnecté.");
    void refreshMe();
  };
  return (
    <section className="compte-section" data-testid="account-section">
      <h3>Compte</h3>
      {me.connecte && me.eleve ? (
        <>
          <span data-testid="account-email">Connecté : {me.eleve.email}</span>
          <div className="row">
            <a href={EXPORT_HREF} download="griboard-mes-donnees.json" data-action="account-export">Exporter mes données</a>
            <button type="button" data-action="account-signout" onClick={() => void leave(false)}>Se déconnecter</button>
          </div>
          {!confirm ? (
            <div className="row">
              <button type="button" className="danger" data-action="account-erase" onClick={() => setConfirm(true)}>Effacer mon compte</button>
            </div>
          ) : (
            <div className="row" role="group" aria-label="Confirmer l'effacement">
              <span>Tes tableaux et ton compte seront effacés pour de bon.</span>
              <button type="button" className="danger" data-action="account-erase-confirm" onClick={() => void leave(true)}>Oui, tout effacer</button>
              <button type="button" onClick={() => setConfirm(false)}>Annuler</button>
            </div>
          )}
        </>
      ) : (
        <div className="row">
          <span>Pas encore de compte : tes tableaux restent dans ce navigateur.</span>
          <button type="button" data-action="account-open" onClick={() => setAsking(true)}>Se connecter</button>
        </div>
      )}
      {message && <span role="status">{message}</span>}
      {asking && <AccountDialog reason="reglages" onClose={() => setAsking(false)} />}
    </section>
  );
}
