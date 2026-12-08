// S13k2: run once before the tests, after the web servers are up (see guard.ts).
import { assertSimulatedApi } from "./guard";

export default async function globalSetup(): Promise<void> {
  await assertSimulatedApi();
}
