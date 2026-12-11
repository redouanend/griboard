// D4 (DECISIONS 11/12 03 h 35): « plein écran » said at the microphone asks for a click; a
// lesson stopped for the CGU just after its start (B0e) opens their window, then starts again.
import { describe, expect, it, vi } from "vitest";

import { lateTerms, lessonAgainUrl } from "@/lib/compte/terms";
import { lateCheck } from "@/lib/temps/temps";

import { CONFIRM_TEXT, FULLSCREEN_BLINK_MS, FULLSCREEN_CLICK, fullscreenNeedsClick, matchOrder } from "./orders";
import { SITUATIONS } from "./tutors";

describe("D4: « plein écran » at the microphone", () => {
  it("said to enter the full screen: a click is asked (the browser refuses without a gesture)", () => {
    expect(matchOrder("plein écran")?.ordre).toBe("plein_ecran");
    expect(fullscreenNeedsClick(true, false, false)).toBe(true);
  });

  it("typed then sent by Entrée (a gesture): carried out as before", () => {
    expect(fullscreenNeedsClick(true, false, true)).toBe(false);
  });

  it("leaving the full screen, or already in it: never a click asked", () => {
    expect(fullscreenNeedsClick(false, true, false)).toBe(false);
    expect(fullscreenNeedsClick(true, true, false)).toBe(false);
  });

  it("the tutor says a cached phrase « Clique ici… » and the button blinks 3 s", () => {
    expect(SITUATIONS).toContain(FULLSCREEN_CLICK.key);
    expect(FULLSCREEN_CLICK.text).toBe("Clique ici pour le plein écran.");
    expect(FULLSCREEN_CLICK.text).not.toBe(CONFIRM_TEXT.plein_ecran);
    expect(FULLSCREEN_BLINK_MS).toBe(3000);
  });
});

describe("D4: the CGU after a slow start", () => {
  it("the check after the start says `cgu` apart from the other refusals", async () => {
    const fetcher = vi.fn(async () => new Response(JSON.stringify({ pret: true, arret: { code: "cgu", detail: "Les CGU ont changé" } }))) as unknown as typeof fetch;
    expect(await lateCheck("t1", fetcher, async () => {})).toBe("cgu");
  });

  it("« J'accepte »: the lesson is asked again, without its stopped session", async () => {
    const again = vi.fn();
    expect(await lateTerms(again, async () => true)).toBe(true);
    expect(again).toHaveBeenCalledTimes(1);
    const url = lessonAgainUrl("https://griboard.fr/lecon/nouvelle?q=Calcule+2+%2B+2&mode=oral&session=abc123");
    expect(url).not.toContain("session=");
    expect(new URL(url).searchParams.get("q")).toBe("Calcule 2 + 2");
    expect(new URL(url).searchParams.get("mode")).toBe("oral");
  });

  it("no window, or not accepted: the lesson stays stopped, never asked again", async () => {
    const again = vi.fn();
    expect(await lateTerms(again, async () => false)).toBe(false);
    expect(await lateTerms(again)).toBe(false); // no TermsGate mounted
    expect(again).not.toHaveBeenCalled();
  });
});
