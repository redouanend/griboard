import { describe, expect, it } from "vitest";
import { SPEECH_END_MS, speechEndMs } from "./interrupt";

describe("R38: an answer said with an operation not finished waits for its end", () => {
  it("« racine de 5 fois » goes on; « racine de 5 fois 5 » is over", () => {
    for (const heard of ["racine de 5 fois", "5 racine", "10 divisé par", "2 puissance", "11 virgule", "5 moins"])
      expect(speechEndMs(heard), heard).toBeGreaterThan(SPEECH_END_MS);
    for (const heard of ["racine de 5 fois 5", "11,18", "5 racine de 5"])
      expect(speechEndMs(heard), heard).toBe(SPEECH_END_MS);
  });
});
