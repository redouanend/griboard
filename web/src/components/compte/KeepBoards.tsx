"use client";
// B0a: on « Mes tableaux » without an account: they are kept in this browser only; the
// account keeps them (the copy of this browser is sent at sign-in).
import { useEffect, useState } from "react";

import { returnMessage } from "@/lib/compte/account";

import { AccountDialog } from "./AccountDialog";
import { useMe } from "./useMe";
import "./compte.css";

export function KeepBoards() {
  const me = useMe();
  const [asking, setAsking] = useState(false);
  const [note, setNote] = useState("");
  useEffect(() => {
    const said = returnMessage(new URLSearchParams(window.location.search).get("compte"));
    if (said) void Promise.resolve().then(() => setNote(said));
  }, []);
  if (!me || !me.comptes) return null;
  if (me.connecte && me.eleve) return <p className="compte-line" data-testid="keep-boards" data-connecte="1">Tes tableaux sont gardés sur ton compte ({me.eleve.email}).</p>;
  return (
    <div className="compte-line" data-testid="keep-boards">
      <span>Tes tableaux sont gardés dans ce navigateur seulement.</span>
      <button type="button" className="main" data-action="keep-boards" onClick={() => setAsking(true)}>Créer mon compte pour les garder</button>
      {note && <span role="status">{note}</span>}
      {asking && <AccountDialog reason="tableaux" onClose={() => setAsking(false)} />}
    </div>
  );
}
