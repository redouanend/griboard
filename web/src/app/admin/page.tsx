// B0b: the minimal admin page (the e-mails of ADMIN_EMAILS only, checked by the API): the cost
// of the day, the cost per student, the minutes used. B0e: the reports.
import type { Metadata } from "next";

import { AdminReports } from "./AdminReports";
import { AdminSummary } from "./AdminSummary";

import "../home.css";
import "../connexion/connexion.css";

export const metadata: Metadata = { title: "Admin · Griboard", robots: { index: false } };

export default function AdminPage() {
  return (
    <div className="home-page">
      <main className="connexion-main">
        <AdminSummary />
        {/* B0e: « Signaler un problème » */}
        <AdminReports />
      </main>
    </div>
  );
}
