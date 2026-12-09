"use client";
import { useState } from "react";

import { openMagicLink, refreshMe } from "@/lib/compte/account";

import "@/components/compte/compte.css";

export function MagicLink() {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const go = async () => {
    const token = new URLSearchParams(window.location.search).get("jeton") ?? "";
    if (!token) {
      setMessage("Ce lien de connexion n'est pas complet : demandes-en un autre.");
      return;
    }
    setBusy(true);
    const out = await openMagicLink(token);
    setBusy(false);
    if (!out.ok) {
      setMessage(out.message);
      return;
    }
    await refreshMe();
    window.location.replace(out.next);
  };
  return (
    <div className="compte" data-testid="magic-link">
      <p>Appuie sur le bouton pour te connecter sur cet appareil.</p>
      <button type="button" className="compte-btn main" data-action="magic-link" disabled={busy} onClick={() => void go()}>Me connecter</button>
      <p className="compte-note bad" role="status">{message}</p>
    </div>
  );
}
