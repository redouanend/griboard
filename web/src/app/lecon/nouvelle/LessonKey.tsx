"use client";
// S13i: « Une notion » then « Mon exercice » with the same statement gave the same plan. Cause:
// back to the form then sent again is a client-side navigation: the loader stayed mounted, its
// lesson already started (`started`), so the new request (another mode) was never sent and the
// old lesson stayed on screen. Now a new request is a new loader (key = the request; the
// `session` the loader writes in the URL, and the test speed, are not part of it).
import { useSearchParams } from "next/navigation";

import { lessonKey } from "@/lib/lesson/live";

import { LiveLoader } from "./LiveLoader";

export function LessonKey() {
  const params = useSearchParams();
  return <LiveLoader key={lessonKey(new URLSearchParams(params.toString()))} />;
}
