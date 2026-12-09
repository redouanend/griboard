// B0a: where « Mes tableaux » are kept: the server once signed in (with the browser's copy as a
// backup, sent once at the first sign-in), else the browser only.
import { localBoards, sendLocalOnce, serverBoards, withBackup, type BoardStore } from "@/lib/tableaux/store";

import { currentMe, type Me } from "./account";

export async function storeFor(me: Me, storage: Storage, fetcher: typeof fetch = fetch): Promise<BoardStore> {
  const local = localBoards(storage);
  if (!me.connecte || !me.eleve) return local;
  await sendLocalOnce(me.eleve.id, storage, fetcher);
  return withBackup(serverBoards(fetcher), local);
}

/** The store of this page (browser only). */
export async function boardStore(): Promise<BoardStore> {
  return storeFor(await currentMe(), window.localStorage);
}
