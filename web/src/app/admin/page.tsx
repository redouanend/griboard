// B0b: the minimal admin page (the e-mails of ADMIN_EMAILS only, checked by the API). B0e: the
// reports. B0h: the full page (revenue, subscribers, cost per minute counted, margin, the
// students with sort and search), read only.
import type { Metadata } from "next";

import { HeaderStart } from "@/components/nav/BackLink";
import { NOINDEX } from "@/lib/seo/site";

import { AdminBoard } from "./AdminBoard";
import { AdminDuplicates } from "./AdminDuplicates";
import { AdminRatings } from "./AdminRatings";
import { AdminRemarks } from "./AdminRemarks";
import { AdminReports } from "./AdminReports";

import "@/lib/board/fonts.css";
import "../home.css";
import "../connexion/connexion.css";
import "./admin.css";

export const metadata: Metadata = { title: "Admin · Griboard", robots: NOINDEX };

export default function AdminPage() {
  return (
    <div className="home-page">
      <header className="home-header">
        <HeaderStart />
      </header>
      <main className="connexion-main admin-main">
        <AdminBoard />
        {/* A3: the stars given at the end of the lessons */}
        <AdminRatings />
        {/* BETA1: the remarks noted during the lessons */}
        <AdminRemarks />
        {/* SEC2: the accounts of one real address created before SEC2 */}
        <AdminDuplicates />
        {/* B0e: « Signaler un problème » */}
        <AdminReports />
      </main>
    </div>
  );
}
