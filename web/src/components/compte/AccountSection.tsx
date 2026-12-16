"use client";
// B0a: the account in the settings: who is signed in, export of the data (JSON), sign out,
// erase the account and its data (now: within 24 h at the latest, as promised).
// B0c: the offer running and « Gérer mon abonnement » (the Stripe portal: cancel, card, bills).
import { useState } from "react";

import { eraseAccount, EXPORT_HREF, refreshMe, signOut } from "@/lib/compte/account";
import { DEFAULT_GRID } from "@/lib/offers/offers";
import { portal, withoutPayment } from "@/lib/paiement/paiement";
import { fetchBalance } from "@/lib/temps/temps";
import { forgetLocal } from "@/lib/tableaux/store";

import { AccountDialog } from "./AccountDialog";
import { useMe } from "./useMe";
import "./compte.css";

// T1: « Plus annuel », « Pass révision » (the grid's names, app/grille.py)
const OFFER_NAMES: Record<string, string> = Object.fromEntries(
  DEFAULT_GRID.offres.map((o) => [o.id, `${o.nom}${o.periode ? ` ${o.periode}` : ""}`]),
);

export function AccountSection() {
  const me = useMe();
  const [asking, setAsking] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [message, setMessage] = useState("");
  if (!me || !me.comptes) return null;
  const manage = async () => {
    const out = await portal(withoutPayment(window.location));
    if (out.ok) window.location.assign(out.url);
    else setMessage(out.message);
  };
  const paid = me.paiement;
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
    void fetchBalance(); // B0g: the time pill reads the balance again (« 30 min de tableau offertes… »)
  };
  return (
    <section className="compte-section" data-testid="account-section">
      <h3>Compte</h3>
      {me.connecte && me.eleve ? (
        <>
          <span data-testid="account-email">Connecté : {me.eleve.email}</span>
          {paid?.offre && (
            <span data-testid="account-offer">
              Offre : {OFFER_NAMES[paid.offre] ?? paid.offre}
              {paid.fin && (paid.resiliation ? ` · résiliée, prend fin le ${new Date(paid.fin).toLocaleDateString("fr-FR")}` : ` · payée jusqu'au ${new Date(paid.fin).toLocaleDateString("fr-FR")}`)}
            </span>
          )}
          {paid?.gerer && (
            <div className="row">
              <button type="button" data-action="account-portal" onClick={() => void manage()}>Gérer mon abonnement</button>
            </div>
          )}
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
