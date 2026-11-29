import Image from "next/image";

import { ApiStatusLine } from "@/components/ApiStatusLine";

export default function Home() {
  return (
    <main className="home">
      <h1 className="brand">
        <Image src="/gribou.svg" alt="" width={56} height={60} priority />
        Griboard
      </h1>
      <ApiStatusLine />
    </main>
  );
}
