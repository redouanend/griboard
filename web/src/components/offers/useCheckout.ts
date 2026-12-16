"use client";
// P2: paying an offer (B0c, unchanged): an account first (B0a), the CGV box (B0e), then the
// Stripe Checkout of the offer (same lookup keys). Shared by the window of the offers and the
// page /offres.
import { useState } from "react";

import { useMe } from "@/components/compte/useMe";
import { checkout, withoutPayment, type OfferId } from "@/lib/paiement/paiement";

export interface CheckoutState {
  terms: boolean;
  setTerms: (v: boolean) => void;
  note: string;
  setNote: (v: string) => void;
  /** An account is asked (AccountDialog « payer »). */
  account: boolean;
  setAccount: (v: boolean) => void;
  busy: boolean;
  choose: (offer: OfferId) => Promise<void>;
}

export function useCheckout(): CheckoutState {
  const [terms, setTerms] = useState(false);
  const [note, setNote] = useState("");
  const [account, setAccount] = useState(false);
  const [busy, setBusy] = useState(false);
  const me = useMe();
  const choose = async (offer: OfferId) => {
    if (!me?.comptes) {
      setNote("Le paiement n'est pas disponible ici.");
      return;
    }
    if (!me.connecte) {
      setAccount(true);
      return;
    }
    if (!terms) {
      setNote("Coche la case des conditions de vente (CGV) pour continuer.");
      return;
    }
    setBusy(true);
    setNote("");
    const out = await checkout(offer, withoutPayment(window.location));
    if (out.ok) {
      window.location.assign(out.url);
      return;
    }
    setBusy(false);
    setNote(out.message);
  };
  return { terms, setTerms, note, setNote, account, setAccount, busy, choose };
}
