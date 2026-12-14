"use client";
// Dev page (S11): blind listening of the voice samples of `cli voix echantillons`.
// Samples in their shuffled order (random codes), three notes from 1 to 5 kept in the
// browser, JSON export, and « Révéler » to show the key and the ranking per voice.
// ?simule=1 reads the samples of `--simule`.
import { useEffect, useMemo, useRef, useState } from "react";

import {
  LECON2_SERIES,
  TUTEURS_INWORLD_SERIES,
  TUTEURS2_SERIES,
  criteriaFor,
  exportJson,
  isComplete,
  priceText,
  parseNotes,
  scores,
  setNote,
  storageKey,
  timingsText,
  type Criterion,
  type KeyEntry,
  type Notes,
  type Sample,
} from "@/lib/voix";

export default function Voix() {
  const [simulated, setSimulated] = useState(false);
  const [samples, setSamples] = useState<Sample[] | null>(null);
  const [notes, setNotes] = useState<Notes>({});
  const [key, setKey] = useState<Record<string, KeyEntry> | null>(null);
  const [series, setSeries] = useState("phrases");
  const [chain, setChain] = useState(false);
  const [error, setError] = useState("");
  const audios = useRef<Record<string, HTMLAudioElement | null>>({});
  const q = simulated ? "?simule=1" : "";

  useEffect(() => {
    const sim = new URLSearchParams(window.location.search).get("simule") === "1";
    fetch(`/api/voix/echantillons${sim ? "?simule=1" : ""}`)
      .then(async (r) => {
        setSimulated(sim);
        setNotes(parseNotes(window.localStorage.getItem(storageKey(sim))));
        const d = await r.json();
        if (!r.ok) throw new Error(d.detail ?? r.statusText);
        setSamples(d.echantillons);
      })
      .catch((e) => setError(String(e.message ?? e)));
  }, []);

  const allSeries = useMemo(() => [...new Set((samples ?? []).map((s) => s.serie))], [samples]);
  const shown = useMemo(() => (samples ?? []).filter((s) => s.serie === series), [samples, series]);
  const criteria = criteriaFor(series); // SV2: « lecon-2 » has its own three notes
  const done = shown.filter((s) => isComplete(notes[s.code], criteria)).length;

  function rate(code: string, c: Criterion, v: number | null) {
    const next = setNote(notes, code, c, v);
    setNotes(next);
    window.localStorage.setItem(storageKey(simulated), JSON.stringify(next));
  }

  function reveal() {
    if (key) return setKey(null);
    fetch(`/api/voix/cle${q}`)
      .then((r) => r.json())
      .then((d) => setKey(d.echantillons))
      .catch((e) => setError(String(e)));
  }

  function download() {
    const blob = new Blob([exportJson(samples ?? [], notes, key)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `notes-voix${simulated ? "-simule" : ""}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  function ended(index: number) {
    if (!chain) return;
    const next = shown[index + 1];
    if (next) void audios.current[next.code]?.play();
  }

  const ranking = key && samples ? scores(shown, notes, key, criteria) : [];

  return (
    <main style={{ padding: 16, fontFamily: "system-ui", maxWidth: 1100, margin: "0 auto" }}>
      <h1>Voix : écoute à l&apos;aveugle (dev){simulated ? " — simulé" : ""}</h1>
      {series === TUTEURS2_SERIES ? (
        <p style={{ color: "#555" }} data-testid="consigne">
          Les voix des tuteurs avec une consigne de ton : le même court extrait de leçon, puis quatre réactions adaptées à la réponse de l&apos;élève, jouées avec une émotion quand la voix le permet. L&apos;élève a dit, dans l&apos;ordre : « Le cœur fabrique les globules rouges. », « dh sur dt égale un sur h au carré. », « Le volume du cône, c&apos;est pi r carré h. », puis la bonne réponse « zéro virgule cinq sur pi ». Note chaque échantillon de 1 à 5 : <b>naturel</b>, <b>clarté</b>, <b>maths bien lues</b>, <b>réactions vivantes</b> (drôles, jouées, jamais moqueuses). Après « Révéler » : aussi le premier son d&apos;une réaction (dite en direct après la réponse). La voix, le modèle, le prix, le coût par minute de parole et l&apos;attente avant le premier son s&apos;affichent après « Révéler ». Les notes restent dans ce navigateur.
        </p>
      ) : series === TUTEURS_INWORLD_SERIES ? (
        <p style={{ color: "#555" }} data-testid="consigne">
          Les voix des tuteurs sur Inworld : un court extrait de leçon, le même pour chaque voix (4 hommes, 4 femmes, chacune en deux modèles). Note chaque échantillon de 1 à 5 : <b>naturel</b>, <b>clarté</b>, <b>maths bien lues</b> (nombres, unités, formules dites). La voix, le modèle, le prix, le coût par minute de parole et l&apos;attente avant le premier son s&apos;affichent après « Révéler ». Les notes restent dans ce navigateur.
        </p>
      ) : series === LECON2_SERIES ? (
        <p style={{ color: "#555" }} data-testid="consigne">
          Une leçon entière, la même pour chaque voix. Note chaque échantillon de 1 à 5 : <b>naturel</b>, <b>clarté</b> (on comprend tout du premier coup), <b>maths bien lues</b> (nombres, unités, formules dites). Le prix, le coût par minute de parole et l&apos;attente avant le premier son s&apos;affichent après « Révéler ». Les notes restent dans ce navigateur.
        </p>
      ) : (
        <p style={{ color: "#555" }} data-testid="consigne">
          Note chaque échantillon de 1 à 5 sur trois critères : <b>naturel</b>, <b>prononciation</b> (français, termes anglais, nombres, formules dites), <b>envie d&apos;écouter 5 minutes</b>. Les notes restent dans ce navigateur.
        </p>
      )}
      {error && <p role="alert" style={{ color: "#b00" }}>Erreur : {error}</p>}
      {samples && (
        <p style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
          <label>
            Série{" "}
            <select value={series} onChange={(e) => setSeries(e.target.value)} aria-label="Série">
              {allSeries.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <label>
            <input type="checkbox" checked={chain} onChange={(e) => setChain(e.target.checked)} /> Enchaîner la lecture
          </label>
          <span data-testid="progress">
            {done} / {shown.length} notés
          </span>
          <button onClick={download}>Exporter les notes (JSON)</button>
          <button onClick={reveal}>{key ? "Masquer la clé" : "Révéler"}</button>
        </p>
      )}
      {samples && samples.length === 0 && <p>Aucun échantillon.</p>}
      <ol style={{ listStyle: "none", padding: 0 }}>
        {shown.map((s, i) => (
          <li key={s.code} data-testid="sample" style={{ borderTop: "1px solid #ddd", padding: "10px 0" }}>
            <div style={{ display: "flex", gap: 12, alignItems: "baseline", flexWrap: "wrap" }}>
              <b style={{ fontFamily: "monospace" }}>#{i + 1} · {s.code}</b>
              <span style={{ color: "#555", flex: 1, minWidth: 300 }}>
                [{s.phrase}] {s.texte.length > 160 ? s.texte.slice(0, 160) + "…" : s.texte}
              </span>
              {key?.[s.code] && (
                <span data-testid="revealed" style={{ color: "#06705f" }}>
                  {key[s.code].libelle} · {key[s.code].duree_s.toFixed(1)} s · {timingsText(key[s.code])}
                  {priceText(key[s.code]) && <> · {priceText(key[s.code])}</>}
                </span>
              )}
            </div>
            <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap", marginTop: 6 }}>
              <audio
                ref={(el) => {
                  audios.current[s.code] = el;
                }}
                controls
                preload="none"
                src={`/api/voix/audio/${s.fichier}${q}`}
                onEnded={() => ended(i)}
              />
              {criteria.map(({ key: c, label }) => (
                <label key={c}>
                  {label}{" "}
                  <select
                    aria-label={`${label} ${s.code}`}
                    value={notes[s.code]?.[c] ?? ""}
                    onChange={(e) => rate(s.code, c, e.target.value ? Number(e.target.value) : null)}
                  >
                    <option value="">–</option>
                    {[1, 2, 3, 4, 5].map((v) => (
                      <option key={v} value={v}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
          </li>
        ))}
      </ol>
      {key && (
        <section>
          <h2>Classement ({series})</h2>
          <table data-testid="ranking" style={{ borderCollapse: "collapse" }}>
            <thead>
              <tr>
                {["Voix", "Notés", ...criteria.map((c) => c.label), "Moyenne", ...(ranking.some((r) => r.cout) ? ["Coût"] : [])].map((h) => (
                  <th key={h} style={{ textAlign: "left", padding: "4px 10px", borderBottom: "1px solid #999" }}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ranking.map((r) => (
                <tr key={r.voix}>
                  <td style={{ padding: "4px 10px" }}>{r.libelle}</td>
                  <td style={{ padding: "4px 10px" }}>
                    {r.notes} / {r.echantillons}
                  </td>
                  {criteria.map(({ key: c }) => (
                    <td key={c} style={{ padding: "4px 10px" }}>
                      {r.moyennes[c]?.toFixed(2) ?? "–"}
                    </td>
                  ))}
                  <td style={{ padding: "4px 10px", fontWeight: 600 }}>{r.total?.toFixed(2) ?? "–"}</td>
                  {ranking.some((x) => x.cout) && <td style={{ padding: "4px 10px" }}>{r.cout ?? "–"}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </main>
  );
}
