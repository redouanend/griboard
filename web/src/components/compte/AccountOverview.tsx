"use client";
// P1 (mock-up of 15/12, docs/design/compte-maquette.png): « Mon compte » in cards. The avatar and
// « Salut <prénom> ! », then Mes minutes, Mon offre, Mon tuteur préféré, Ma façon d'apprendre,
// Mes tableaux, Mes données; « Se déconnecter » and the contact at the bottom. The settings are
// the lesson's own (griboard.reglages, the account's writing): nothing new is stored elsewhere.
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { MajorDialog } from "@/components/offers/MajorDialog";
import { useGrid } from "@/components/offers/useGrid";
import { eraseAccount, EXPORT_HREF, refreshMe, saveReminders, signOut } from "@/lib/compte/account";
import { greeting, initialOf, minutesCard, offerCard } from "@/lib/compte/overview";
import { NO_FACTS } from "@/lib/legal/texts";
import { MODE_NAMES } from "@/lib/lesson/modes";
import { loadSettings, saveSettings, WRITINGS, writingOf, type Settings } from "@/lib/lesson/settings";
import { TutorCards, useTutors } from "@/lib/lesson/TutorCards";
import { portraitUrl } from "@/lib/lesson/tutor-choice";
import { chosenTutor } from "@/lib/lesson/tutors";
import { useBoardWriting } from "@/lib/lesson/writing";
import { DEFAULT_GRID, featuredOf } from "@/lib/offers/offers";
import { portal, withoutPayment } from "@/lib/paiement/paiement";
import { boardHref, byDate, forgetLocal } from "@/lib/tableaux/store";
import { useBoards } from "@/lib/tableaux/useBoards";
import { currentBalance, fetchBalance, onBalance, type Balance } from "@/lib/temps/temps";

import { AccountDialog } from "./AccountDialog";
import { useMe } from "./useMe";
import "./compte-page.css";

// T1: « Plus annuel », « Pass révision » (the grid's names, app/grille.py)
const OFFER_NAMES: Record<string, string> = Object.fromEntries(
  DEFAULT_GRID.offres.map((o) => [o.id, `${o.nom}${o.periode ? ` ${o.periode}` : ""}`]),
);

function useBalance(): Balance | null {
  const [b, setB] = useState<Balance | null>(null);
  useEffect(() => {
    let on = true;
    void currentBalance().then((x) => on && setB(x));
    const off = onBalance((x) => on && setB(x));
    return () => {
      on = false;
      off();
    };
  }, []);
  return b;
}

/** The lesson's settings, read in the browser, each change saved at once (only that key). */
function useSettings(): [Settings | null, <K extends keyof Settings>(k: K, v: Settings[K]) => void] {
  const [s, setS] = useState<Settings | null>(null);
  useEffect(() => {
    void Promise.resolve(loadSettings(window.localStorage)).then(setS);
  }, []);
  const set = useCallback(<K extends keyof Settings>(k: K, v: Settings[K]) => {
    saveSettings(window.localStorage, { ...loadSettings(window.localStorage), [k]: v });
    setS((x) => (x ? { ...x, [k]: v } : x));
  }, []);
  return [s, set];
}

export function AccountOverview() {
  const me = useMe();
  const balance = useBalance();
  const grid = useGrid();
  const [settings, set] = useSettings();
  const chooseWriting = useBoardWriting(!!settings, settings ?? loadSettingsSafe(), set);
  const [asking, setAsking] = useState(false);
  const [major, setMajor] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [message, setMessage] = useState("");
  if (!me) return <p className="cp-loading" role="status">Un instant…</p>;
  const signed = me.comptes && me.connecte && !!me.eleve;
  const admin = !!me.eleve?.admin;

  const manage = async () => {
    const out = await portal(withoutPayment(window.location));
    if (out.ok) window.location.assign(out.url);
    else setMessage(out.message);
  };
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
    void fetchBalance(); // B0g: the time pill reads the balance again
  };

  const minutes = minutesCard(balance, grid, me.paiement, admin);
  const offer = offerCard(me.paiement, grid, OFFER_NAMES);

  return (
    <div className="cp" data-testid="account-page" data-connecte={signed ? "1" : "0"}>
      <div className="cp-hero">
        <span className="cp-avatar" aria-hidden="true">{signed ? initialOf(me) : "?"}</span>
        <div>
          <h1>{signed ? greeting(me) : "Mon compte"}</h1>
          {signed ? (
            <p data-testid="account-email">{me.eleve?.email}{admin ? " · administrateur" : ""}</p>
          ) : (
            <p>{me.comptes ? "Pas encore de compte : tes tableaux restent dans ce navigateur." : "Tes tableaux et tes réglages restent dans ce navigateur."}</p>
          )}
        </div>
      </div>

      <div className="cp-grid">
        {signed && (
          <section className="cp-card" data-testid="account-minutes" data-admin={admin ? "1" : "0"} aria-labelledby="cp-minutes">
            <h2 id="cp-minutes">Mes minutes de tableau</h2>
            <p className="cp-big">{minutes.big} <small>{minutes.small}</small></p>
            {minutes.ratio !== null && (
              <div className="cp-bar" role="progressbar" aria-label="Minutes restantes" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(minutes.ratio * 100)}>
                <i style={{ width: `${Math.round(minutes.ratio * 100)}%` }} />
              </div>
            )}
            <p className="cp-muted">{minutes.rule}</p>
            {minutes.more && (
              <div className="cp-actions">
                <button type="button" className="cp-btn primary" data-action="account-more" aria-haspopup="dialog" onClick={() => setMajor(true)}>Avoir plus de minutes</button>
              </div>
            )}
          </section>
        )}

        {signed && (
          <section className="cp-card" aria-labelledby="cp-offer">
            <h2 id="cp-offer">Mon offre</h2>
            <div data-testid="account-offer">
              <span className="cp-plan">{offer.badge}</span>
              <p className="cp-muted">{admin && offer.free ? "Compte administrateur : aucune limite de minutes." : offer.line}</p>
            </div>
            <div className="cp-actions">
              {offer.free && !admin && (
                <>
                  <button type="button" className="cp-btn primary" data-action="account-major" aria-haspopup="dialog" onClick={() => setMajor(true)}>Passer à {featuredOf(grid).nom}</button>
                  <Link className="cp-btn" href="/offres" data-action="account-offers">Voir les offres</Link>
                </>
              )}
              {offer.manage && <button type="button" className="cp-btn" data-action="account-portal" onClick={() => void manage()}>Gérer mon abonnement</button>}
            </div>
          </section>
        )}

        <TutorCard settings={settings} set={set} />
        <WayCard settings={settings} set={set} writing={me.eleve?.ecriture} chooseWriting={chooseWriting} />
        <BoardsCard />

        {signed && <RemindersCard key={String(me.eleve?.rappels !== false)} on={me.eleve?.rappels !== false} />}

        {signed ? (
          <section className="cp-card cp-wide" aria-labelledby="cp-data">
            <div>
              <h2 id="cp-data">Mes données</h2>
              <p className="cp-muted">Tes tableaux et tes réglages t&apos;appartiennent.</p>
            </div>
            <div className="cp-actions">
              <a className="cp-btn" href={EXPORT_HREF} download="griboard-mes-donnees.json" data-action="account-export">Exporter mes données</a>
              {!confirm ? (
                <button type="button" className="cp-btn danger" data-action="account-erase" onClick={() => setConfirm(true)}>Effacer mon compte</button>
              ) : (
                <div className="cp-confirm" role="group" aria-label="Confirmer l'effacement">
                  <span>Tes tableaux et ton compte seront effacés pour de bon.</span>
                  <button type="button" className="cp-btn danger" data-action="account-erase-confirm" onClick={() => void leave(true)}>Oui, tout effacer</button>
                  <button type="button" className="cp-btn" onClick={() => setConfirm(false)}>Annuler</button>
                </div>
              )}
            </div>
          </section>
        ) : me.comptes ? (
          <section className="cp-card cp-wide" aria-labelledby="cp-sign">
            <div>
              <h2 id="cp-sign">Mon compte</h2>
              <p className="cp-muted">Avec un compte, tu retrouves tes tableaux sur tous tes appareils.</p>
            </div>
            <div className="cp-actions">
              <button type="button" className="cp-btn primary" data-action="account-open" onClick={() => setAsking(true)}>Se connecter</button>
            </div>
          </section>
        ) : null}
      </div>

      <div className="cp-foot">
        {signed ? <button type="button" className="cp-btn" data-action="account-signout" onClick={() => void leave(false)}>Se déconnecter</button> : <span />}
        <span className="cp-muted">Une question ? <a href={`mailto:${NO_FACTS.contact}`}>{NO_FACTS.contact}</a></span>
      </div>
      {message && <p className="cp-message" role="status">{message}</p>}
      {asking && <AccountDialog reason="reglages" onClose={() => setAsking(false)} />}
      {major && <MajorDialog onClose={() => setMajor(false)} />}
    </div>
  );
}

function loadSettingsSafe(): Settings {
  return loadSettings(typeof window === "undefined" ? null : window.localStorage);
}

type SetSetting = <K extends keyof Settings>(k: K, v: Settings[K]) => void;

function TutorCard({ settings, set }: { settings: Settings | null; set: SetSetting }) {
  const list = useTutors();
  const [open, setOpen] = useState(false);
  const tutor = list && settings ? chosenTutor(list, settings.tutor) : null;
  return (
    <section className="cp-card" data-testid="account-tutor" aria-labelledby="cp-tutor">
      <h2 id="cp-tutor">Mon tuteur préféré</h2>
      {tutor ? (
        <div className="cp-tutor" data-tutor={tutor.id}>
          {/* eslint-disable-next-line @next/next/no-img-element -- a small static SVG portrait */}
          <img src={portraitUrl(tutor.id)} alt="" width={48} height={48} style={{ background: tutor.color }} />
          <div>
            <b>{tutor.name}</b>
            <p className="cp-muted">{tutor.summary}</p>
          </div>
        </div>
      ) : (
        <p className="cp-muted">{list === null ? "…" : "Choisis-le au début de ta prochaine leçon."}</p>
      )}
      {open && settings && (
        <TutorCards compact value={settings.tutor} onChange={(id) => set("tutor", id)} />
      )}
      {list && (
        <div className="cp-actions">
          <button type="button" className="cp-btn" data-action="account-tutor" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
            {open ? "C'est bon" : "Changer de tuteur"}
          </button>
        </div>
      )}
    </section>
  );
}

function WayCard({ settings, set, writing, chooseWriting }: {
  settings: Settings | null; set: SetSetting; writing?: "manuscrite" | "imprimee"; chooseWriting: (w: "manuscrite" | "imprimee") => void;
}) {
  const [edit, setEdit] = useState(false);
  if (!settings) return <section className="cp-card" aria-label="Ma façon d'apprendre" />;
  const w = writing ?? writingOf(settings);
  const wLabel = WRITINGS.find((x) => x.key === w)?.label.toLowerCase() ?? w;
  return (
    <section className="cp-card" data-testid="account-way" data-mode={settings.deroule} aria-labelledby="cp-way">
      <h2 id="cp-way">Ma façon d&apos;apprendre</h2>
      <div className="cp-seg" role="radiogroup" aria-label="Déroulé des leçons">
        {(["interactif", "expose"] as const).map((m) => (
          <button key={m} type="button" role="radio" aria-checked={settings.deroule === m} className={settings.deroule === m ? "on" : ""}
            disabled={!edit} data-mode={m} onClick={() => set("deroule", m)}>
            {MODE_NAMES[m]}
          </button>
        ))}
      </div>
      {edit ? (
        <div className="cp-seg" role="radiogroup" aria-label="Écriture du tableau">
          {WRITINGS.map((x) => (
            <button key={x.key} type="button" role="radio" aria-checked={w === x.key} className={w === x.key ? "on" : ""}
              data-writing={x.key} onClick={() => chooseWriting(x.key)}>
              {x.label}
            </button>
          ))}
        </div>
      ) : (
        <p className="cp-muted">Écriture du tableau : {wLabel}</p>
      )}
      <div className="cp-actions">
        <button type="button" className="cp-btn" data-action="account-way" aria-expanded={edit} onClick={() => setEdit((e) => !e)}>
          {edit ? "C'est bon" : "Modifier"}
        </button>
      </div>
    </section>
  );
}

function BoardsCard() {
  const boards = useBoards();
  const last = boards ? byDate(boards).slice(0, 3) : [];
  return (
    <section className="cp-card cp-wide" data-testid="account-boards" aria-labelledby="cp-boards">
      <div className="cp-boards-left">
        <h2 id="cp-boards">Mes tableaux</h2>
        {last.length ? (
          <ul className="cp-boards">
            {last.map((b) => (
              <li key={b.id}>
                <Link href={boardHref(b)} data-board={b.id}>{b.title}</Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="cp-muted">{boards === null ? "…" : "Pas encore de tableau : lance ta première leçon depuis l'accueil."}</p>
        )}
      </div>
      <div className="cp-actions">
        <Link className="cp-btn" href="/tableaux" data-action="account-boards">Tout voir →</Link>
      </div>
    </section>
  );
}

/** A2: « Recevoir des rappels » (on by default). Only the two reminders stop: the sign-in
 * links, the payments and the important news of the account always come. */
function RemindersCard({ on }: { on: boolean }) {
  // a new value from /auth/moi remounts the card (its `key`): no state copied in an effect
  const [value, setValue] = useState(on);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const flip = async () => {
    if (busy) return;
    const next = !value;
    setBusy(true);
    setError("");
    setValue(next);
    const out = await saveReminders(next);
    setBusy(false);
    if (!out.ok) {
      setValue(!next);
      setError(out.message);
    }
  };
  return (
    <section className="cp-card cp-wide" aria-labelledby="cp-mails" data-testid="account-reminders">
      <div>
        <h2 id="cp-mails">E-mails</h2>
        <p className="cp-muted">
          Au plus un rappel tous les 3 jours : quand tes minutes de la semaine reviennent, ou quand une leçon est restée en plein milieu. Les e-mails de connexion et de paiement arrivent toujours.
        </p>
        {error && <p className="cp-error" role="alert">{error}</p>}
      </div>
      <label className="cp-switch">
        <input
          type="checkbox"
          role="switch"
          checked={value}
          aria-checked={value}
          disabled={busy}
          data-action="account-reminders"
          onChange={() => void flip()}
        />
        <span aria-hidden="true" />
        Recevoir des rappels
      </label>
    </section>
  );
}
