"use client";
// Dev page (M1): the lessons of the content bench (`cli contenu`, docs/recette/contenu/<dossier>/)
// present on the PC, listed by the API (read only, controlled names), and one of them replayed
// by the normal player, without voice nor call. Out of production: the API answers 404 there.
// /dev/banc?dossier=visuel-haiku-2026-12-13&lecon=visuel-cone opens a lesson directly.
import { useEffect, useState } from "react";

import { LessonLoader } from "@/app/lecon/[exemple]/LessonLoader";
import { benchName, benchSource, visualLine, type BenchFolder } from "@/lib/dev/banc";

import "../../lecon/lecon.css";

type Open = { folder: string; lesson: string };

export default function Banc() {
  const [folders, setFolders] = useState<BenchFolder[] | null>(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<Open | null>(null);

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const folder = q.get("dossier") ?? "";
    const lesson = q.get("lecon") ?? "";
    if (benchSource(folder, lesson)) setOpen({ folder, lesson }); // eslint-disable-line react-hooks/set-state-in-effect -- browser only
    (async () => {
      const res = await fetch("/api/scenario/banc").catch(() => null);
      if (!res?.ok) {
        setError(res?.status === 404 ? "Page fermée en production." : "L'API ne répond pas.");
        return;
      }
      setFolders(((await res.json()) as { dossiers: BenchFolder[] }).dossiers);
    })();
  }, []);

  const choose = (next: Open | null) => {
    setOpen(next);
    const url = next ? `/dev/banc?dossier=${encodeURIComponent(next.folder)}&lecon=${encodeURIComponent(next.lesson)}` : "/dev/banc";
    window.history.replaceState(null, "", url);
  };

  if (open) {
    const source = benchSource(open.folder, open.lesson) ?? "";
    return (
      <>
        <button type="button" data-testid="banc-retour" onClick={() => choose(null)}
          style={{ position: "fixed", top: 8, left: "50%", transform: "translateX(-50%)", zIndex: 50, font: "13px system-ui", padding: "4px 10px" }}>
          ← Banc : {open.folder} / {open.lesson}
        </button>
        <LessonLoader key={source} name={benchName(open.folder, open.lesson)} source={source} />
      </>
    );
  }

  return (
    <main style={{ maxWidth: 1100, margin: "2rem auto", fontFamily: "system-ui", lineHeight: 1.45, fontSize: 14 }}>
      <h1>Banc de contenu : rejouer une leçon</h1>
      <p>
        Les dossiers de <code>docs/recette/contenu/</code> écrits par <code>cli contenu</code> (chaque leçon en entier :{" "}
        <code>&lt;id&gt;.scenario.json</code>). Une leçon se rejoue avec le lecteur normal, sans voix ni appel au modèle. Figure animée : une variable
        qui change au cours d&apos;un temps et dont dépendent au moins deux dessins.
      </p>
      {error && <p role="alert">{error}</p>}
      {folders === null && !error && <p>Chargement…</p>}
      {folders?.length === 0 && (
        <p data-testid="banc-vide">
          Aucun dossier rejouable. Lancer par exemple : <code>cd api; uv run python -m app.scenario.cli contenu --enonces docs/recette/contenu/ENONCES-VISUEL.md --modele haiku</code>
        </p>
      )}
      {folders?.map((f) => (
        <section key={f.nom} data-testid="banc-dossier">
          <h2 style={{ fontSize: 17, marginTop: 24 }}>{f.nom}</h2>
          <ul>
            {f.lecons.map((l) => (
              <li key={l.id} style={{ margin: "4px 0" }}>
                <button type="button" data-testid="banc-lecon" data-id={l.id} onClick={() => choose({ folder: f.nom, lesson: l.id })}>
                  {l.id}
                </button>{" "}
                <span style={{ color: "#5D6D7E" }}>
                  {l.modele && `${l.modele} · `}
                  {l.statut && `${l.statut} · `}
                  {visualLine(l.visuel)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
