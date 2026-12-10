"use client";
// B0g (test of 10/12): « Ton prénom », asked once after the first sign-in, prefilled with the
// first name Google gives (changeable, or none). Kept on the account and in the settings of the
// lesson (« Bonjour Léa ! » at the start of each lesson). Shown on the home page and « Mes
// tableaux » (mounted by AccountButton); the lesson kept during the sign-in waits for it.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { saveFirstName, type Me } from "@/lib/compte/account";
import { checkName, NAME_REFUSED } from "@/lib/lesson/names";
import { cleanName, loadSettings, NAME_MAX, saveSettings } from "@/lib/lesson/settings";

import { useMe } from "./useMe";
import "./compte.css";

/** The first name of the account written in the settings of the lesson (the account wins). */
export function keepNameLocally(name: string): void {
  try {
    const settings = loadSettings(window.localStorage);
    if (settings.name !== name) saveSettings(window.localStorage, { ...settings, name });
  } catch {
    // storage refused: the API still says it (LiveLoader asks the account)
  }
}

/** True while the first name of this account is still to ask. */
// D2: after the new CGU (TermsGate), never two windows at once
export const nameToAsk = (me: Me | null): boolean => !!(me?.connecte && me.eleve?.prenom_a_demander && !me.eleve?.cgu_a_accepter);

export function FirstNameDialog({ initial, onDone }: { initial: string; onDone: (name: string) => void }) {
  const [name, setName] = useState(initial);
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const input = useRef<HTMLInputElement | null>(null);
  useEffect(() => input.current?.focus(), []);
  const save = async (raw: string) => {
    const checked = checkName(raw);
    if (checked.refused) {
      setMessage(NAME_REFUSED);
      return;
    }
    setSending(true);
    const out = await saveFirstName(cleanName(checked.name));
    setSending(false);
    if (!out.ok) {
      setMessage(out.message);
      return;
    }
    keepNameLocally(out.name);
    onDone(out.name);
  };
  return createPortal(
    <div className="compte-back" data-testid="first-name-dialog">
      <section className="compte" role="dialog" aria-modal="true" aria-labelledby="prenom-title">
        <div className="compte-head">
          <h2 id="prenom-title">Comment tu t&apos;appelles ?</h2>
        </div>
        <p>Ton tuteur te dira bonjour par ton prénom. Tu pourras le changer dans les réglages de la leçon.</p>
        <form onSubmit={(e) => { e.preventDefault(); void save(name); }}>
          <label>Ton prénom
            <input ref={input} type="text" data-field="prenom" maxLength={NAME_MAX} autoComplete="given-name" value={name}
              onChange={(e) => { setName(e.target.value); setMessage(""); }} />
          </label>
          <button type="submit" className="compte-btn main" data-action="first-name-save" disabled={sending}>C&apos;est moi !</button>
        </form>
        <button type="button" className="compte-btn" data-action="first-name-skip" disabled={sending} onClick={() => void save("")}>
          Je préfère ne pas le dire
        </button>
        <p className={`compte-note${message ? " bad" : ""}`} role="status" data-testid="first-name-note">{message}</p>
      </section>
    </div>,
    document.body,
  );
}

/** Asks the first name once (nothing when it was asked, or without an account). */
export function FirstNameGate() {
  const me = useMe();
  const [done, setDone] = useState(false);
  useEffect(() => {
    // the account wins over the browser: « Bonjour Léa ! » everywhere this account goes
    if (me?.connecte && me.eleve && !me.eleve.prenom_a_demander && me.eleve.nom) keepNameLocally(me.eleve.nom);
  }, [me]);
  if (done || !nameToAsk(me) || !me?.eleve) return null;
  return <FirstNameDialog initial={me.eleve.nom ?? ""} onDone={() => setDone(true)} />;
}
