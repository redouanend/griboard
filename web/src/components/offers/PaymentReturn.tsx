"use client";
// B0c: back from Stripe (`?paiement=ok` / `annule`): a note under the time pill; after a
// payment the balance is asked again until the offer shows (the webhook may come a moment
// after the return). Shown once per page, even with two pills.
import { useEffect, useState } from "react";

import { CANCELLED, LATE, PAID, paymentReturn, WAITING, waitFor, withoutPayment } from "@/lib/paiement/paiement";
import { fetchBalance } from "@/lib/temps/temps";

// read once per page load (React may run the effect twice in dev), shown by one pill only
let read: "ok" | "annule" | "" | null = null;
let owner: object | null = null;

export function PaymentReturn() {
  const [note, setNote] = useState("");
  useEffect(() => {
    if (read === null) {
      read = paymentReturn(window.location.search);
      if (read) window.history.replaceState(window.history.state, "", withoutPayment(window.location));
    }
    const back = read;
    if (!back || owner) return;
    const me = {};
    owner = me;
    let on = true;
    const show = (text: string) => on && setNote(text);
    if (back === "annule") {
      void Promise.resolve(CANCELLED).then(show);
    } else {
      void Promise.resolve(WAITING).then(show);
      void waitFor(async () => (await fetchBalance()).abonne).then((ok) => {
        if (!on) return;
        read = "";
        setNote(ok ? PAID : LATE);
      });
    }
    const hide = window.setTimeout(() => {
      read = ""; // a later page of this visit says nothing
      if (on) setNote("");
    }, 30_000);
    return () => {
      on = false;
      if (owner === me) owner = null;
      window.clearTimeout(hide);
    };
  }, []);
  if (!note) return null;
  return (
    <p className="payment-note" role="status" data-testid="payment-note">
      {note}
    </p>
  );
}
