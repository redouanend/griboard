"use client";
// B0a: « Me connecter » for a magic link. B0e: /connexion opened without a link (no `jeton`):
// « Continuer avec Google » and the link by e-mail instead (the form of the account window).
import { useEffect, useState } from "react";

import { AccountForm } from "@/components/compte/AccountDialog";
import { openMagicLink, refreshMe, returnMessage } from "@/lib/compte/account";

import "@/components/compte/compte.css";

export function MagicLink() {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  // read in the browser only, after the first render (null: not read yet)
  const [withLink, setWithLink] = useState<boolean | null>(null);
  const [note, setNote] = useState("");
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    void Promise.resolve().then(() => {
      setWithLink(!!q.get("jeton"));
      setNote(returnMessage(q.get("compte")));
    });
  }, []);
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
  if (withLink === null) return null;
  if (!withLink) {
    return (
      <div className="compte" data-testid="connexion-form">
        <p>Connecte-toi avec Google ou reçois un lien de connexion par e-mail.</p>
        <AccountForm next="/" note={note} />
      </div>
    );
  }
  return (
    <div className="compte" data-testid="magic-link">
      <p>Appuie sur le bouton pour te connecter sur cet appareil.</p>
      <button type="button" className="compte-btn main" data-action="magic-link" disabled={busy} onClick={() => void go()}>Me connecter</button>
      <p className="compte-note bad" role="status">{message}</p>
    </div>
  );
}
