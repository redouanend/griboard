// B0e: an account from the first click: the e2e that start a lesson for real sign in first, with
// the simulated Google of the API (GOOGLE_OAUTH_PROVIDER=fake: no call to Google). Each call
// gets its own account (`email_simule`, honoured by the fake provider only): fresh offered minutes.
import type { Page } from "@playwright/test";

let n = 0;

/** Signs this page's browser in (cookies of the context); returns the e-mail of the account. */
export async function signIn(page: Page, email = `e2e-${Date.now()}-${++n}@exemple.fr`): Promise<string> {
  const q = new URLSearchParams({ age: "17", cgu: "1", next: "/", email_simule: email });
  const res = await page.request.get(`/api/auth/google?${q}`);
  if (!res.ok()) throw new Error(`connexion simulée : ${res.status()}`);
  const me = (await (await page.request.get("/api/auth/moi")).json()) as { connecte?: boolean };
  if (!me.connecte) throw new Error("connexion simulée : pas connecté");
  return email;
}
