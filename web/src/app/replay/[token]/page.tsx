// B2 (DECISIONS 11/12 03 h 10): the public page of a replay (/replay/<token>): the board played
// again with its voice, without any call; a title and a preview (the board) for the social
// networks, « Essayer Griboard ». Never indexed: a link shared by a student, not a page of the
// site. The token is read inside <Suspense> (cacheComponents: the shell stays instant).
import type { Metadata, Viewport } from "next";
import { Suspense } from "react";

import { NOINDEX, SHARED_IMAGE, SITE_NAME, SITE_URL } from "@/lib/seo/site";

import { ReplayPlayer } from "./ReplayPlayer";
import "../../lecon/lecon.css";

type Params = Promise<{ token: string }>;

export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover" };

const API = process.env.API_INTERNAL_URL ?? "http://localhost:8000";
const DESCRIPTION = "Un tableau expliqué à voix haute par un tuteur Griboard, à revoir en entier.";

async function replayHead(token: string): Promise<{ titre?: string; apercu?: string | null } | null> {
  if (!/^[A-Za-z0-9_-]{16,32}$/.test(token)) return null;
  try {
    const res = await fetch(`${API}/replay/${encodeURIComponent(token)}`, { cache: "no-store", signal: AbortSignal.timeout(4000) });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { token } = await params;
  const head = await replayHead(token);
  const title = head?.titre ? `${head.titre} · replay ${SITE_NAME}` : `Replay · ${SITE_NAME}`;
  const image = head?.apercu
    ? { url: `${SITE_URL}${head.apercu}`, width: 1200, height: 630, alt: `Le tableau « ${head.titre ?? ""} »` }
    : SHARED_IMAGE;
  const url = `${SITE_URL}/replay/${token}`;
  return {
    title,
    description: DESCRIPTION,
    robots: NOINDEX,
    openGraph: { type: "video.other", title, description: DESCRIPTION, url, siteName: SITE_NAME, locale: "fr_FR", images: [image] },
    twitter: { card: "summary_large_image", title, description: DESCRIPTION, images: [image.url] },
  };
}

export default function ReplayPage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<p className="lesson-loading">Préparation du replay…</p>}>
      <Replay params={params} />
    </Suspense>
  );
}

async function Replay({ params }: { params: Params }) {
  const { token } = await params;
  return <ReplayPlayer token={token} />;
}
