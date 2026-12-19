// P1: the privacy policy says where the voice goes (the browser's recognition, else Mistral),
// has its own version (no acceptance asked again), and the lesson links to the paragraph once.
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { MicPrivacy, MIC_PRIVACY_SENTENCE } from "@/lib/lesson/mic-privacy";

import { LEGAL_NUMBER, LEGAL_VERSION, legalBody, MIC_ANCHOR, MIC_PRIVACY_HREF, NO_FACTS, versionLine } from "./texts";

const html = renderToStaticMarkup(<>{legalBody("confidentialite", NO_FACTS)}</>);
const text = html.replace(/<[^>]+>/g, " ").replace(/&#x27;|&#39;/g, "'").replace(/\s+/g, " ");

describe("P1: the microphone in the privacy policy", () => {
  it("names the provider of each browser, and Mistral when the browser cannot", () => {
    expect(html).toContain(`id="${MIC_ANCHOR}"`);
    for (const s of ["Google pour Chrome", "Microsoft pour Edge", "Apple pour Safari", "Griboard ne reçoit que le texte", "Firefox, Brave, et tous les navigateurs sur iPhone et iPad", "Mistral AI"]) {
      expect(text).toContain(s);
    }
  });

  it("is a new version of the policy, the CGU unchanged (nothing accepted again)", () => {
    expect(versionLine("confidentialite")).toBe("Version 7 du 19 décembre 2026");
    expect(versionLine("cgu")).toBe(`Version ${LEGAL_NUMBER} du 11 décembre 2026`);
    expect(LEGAL_VERSION).toBe("2026-12-11-v4");
  });

  it("is linked from the lesson, in another tab", () => {
    const note = renderToStaticMarkup(<MicPrivacy />);
    expect(note).toContain(`href="${MIC_PRIVACY_HREF}"`);
    expect(MIC_PRIVACY_HREF).toBe("/confidentialite#micro");
    expect(note).toContain('target="_blank"');
    expect(note.replace(/&#x27;|&#39;/g, "'")).toContain(MIC_PRIVACY_SENTENCE);
  });
});
