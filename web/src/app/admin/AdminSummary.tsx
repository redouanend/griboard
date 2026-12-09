"use client";
import { useEffect, useState } from "react";

import { apiPath } from "@/lib/api";

interface Row {
  eleve: string;
  lecons: number;
  minutes: number;
  cout_usd: number;
}

interface Summary {
  jour: string;
  cout_jour_usd: number;
  cout_hors_lecons_usd: number;
  plafond_jour_usd: number;
  minutes_jour: number;
  lecons_jour: number;
  eleves: Row[];
}

const usd = (v: number) => `${v.toFixed(2)} $`;

export function AdminSummary() {
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    void fetch(apiPath("admin/resume"), { credentials: "same-origin", cache: "no-store" })
      .then(async (res) => {
        if (res.ok) setData((await res.json()) as Summary);
        else setError(res.status === 401 || res.status === 403 ? "Page réservée." : `Erreur ${res.status}.`);
      })
      .catch(() => setError("L'API ne répond pas."));
  }, []);
  if (error) return <p className="connexion-card" role="alert" data-testid="admin-refused">{error}</p>;
  if (!data) return <p className="connexion-card">Chargement…</p>;
  return (
    <section className="connexion-card admin-card" data-testid="admin-summary" style={{ width: "min(760px, 100%)", textAlign: "left" }}>
      <h1>Admin · {data.jour}</h1>
      <p>
        Coût du jour : <b data-testid="admin-cost">{usd(data.cout_jour_usd)}</b> (plafond {usd(data.plafond_jour_usd)}, hors leçons {usd(data.cout_hors_lecons_usd)}) ·{" "}
        {data.lecons_jour} leçons · {data.minutes_jour} min
      </p>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
        <thead>
          <tr><th align="left">Élève</th><th align="right">Leçons</th><th align="right">Minutes</th><th align="right">Coût</th></tr>
        </thead>
        <tbody>
          {data.eleves.map((r) => (
            <tr key={r.eleve}><td>{r.eleve}</td><td align="right">{r.lecons}</td><td align="right">{r.minutes}</td><td align="right">{usd(r.cout_usd)}</td></tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
