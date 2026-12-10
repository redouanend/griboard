// B0e: an account from the first click: the e2e that start a lesson for real sign in first, with
// the simulated Google of the API (GOOGLE_OAUTH_PROVIDER=fake: no call to Google). Each call
// gets its own account (`email_simule`, honoured by the fake provider only): fresh offered minutes.
import type { Page } from "@playwright/test";

let n = 0;

/** Signs this page's browser in (cookies of the context); returns the e-mail of the account. */
export async function signIn(page: Page, email = `e2e-${Date.now()}-${++n}@exemple.fr`, name = true): Promise<string> {
  const q = new URLSearchParams({ cgu: "1", next: "/", email_simule: email });
  const res = await page.request.get(`/api/auth/google?${q}`);
  if (!res.ok()) throw new Error(`connexion simulée : ${res.status()}`);
  const me = (await (await page.request.get("/api/auth/moi")).json()) as { connecte?: boolean };
  if (!me.connecte) throw new Error("connexion simulée : pas connecté");
  // B0g: the first name asked once after the first sign-in (the window « Ton prénom »): said
  // here, unless the test looks at the window itself (`name` false)
  if (name) {
    const csrf = (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";
    const set = await page.request.post("/api/compte/prenom", { data: { prenom: "Léa" }, headers: { "X-CSRF-Token": csrf } });
    if (!set.ok()) throw new Error(`prénom : ${set.status()}`);
  }
  return email;
}

/** B0g: erases the account of `email` (the fixed account of the simulated Google), so that a
 * test sees a first sign-in again (the window « Ton prénom »); signs out. */
export async function eraseAccount(page: Page, email: string): Promise<void> {
  await signIn(page, email, false);
  const csrf = (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";
  const res = await page.request.post("/api/compte/effacer", { data: { confirmer: true }, headers: { "X-CSRF-Token": csrf } });
  if (!res.ok()) throw new Error(`effacement : ${res.status()}`);
  await page.context().clearCookies();
}
