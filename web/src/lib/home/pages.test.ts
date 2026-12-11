// R22 (B3): the pages of a PDF counted in the browser (no library, no call).
import { deflateSync } from "node:zlib";

import { describe, expect, it } from "vitest";

import { filePageCount, pdfPageCount } from "./pages";

const bytes = (s: string) => new Uint8Array(Buffer.from(s, "latin1"));
const pdf = (pages: number) =>
  `%PDF-1.4\n1 0 obj << /Type /Pages /Count ${pages} >> endobj\n` +
  Array.from({ length: pages }, (_, i) => `${i + 2} 0 obj << /Type /Page /Parent 1 0 R >> endobj\n`).join("") +
  "%%EOF";

describe("R22: pages of a PDF", () => {
  it("counts the page objects, not the page tree", async () => {
    expect(await pdfPageCount(bytes(pdf(5)))).toBe(5);
    expect(await pdfPageCount(bytes(pdf(1)))).toBe(1);
  });

  it("reads the compressed object streams (PDF 1.5)", async () => {
    const inner = deflateSync(Buffer.from("<< /Type /Page >> << /Type /Page >> << /Type /Pages /Count 2 >> << /Type /Page >>", "latin1"));
    const head = Buffer.from("%PDF-1.5\n4 0 obj << /Type /ObjStm /N 4 /Filter /FlateDecode >>\nstream\n", "latin1");
    const tail = Buffer.from("\nendstream\nendobj\n%%EOF", "latin1");
    expect(await pdfPageCount(new Uint8Array(Buffer.concat([head, inner, tail])))).toBe(3);
  });

  it("is unknown for what is not a PDF, or a PDF without pages found", async () => {
    expect(await pdfPageCount(bytes("hello"))).toBeNull();
    expect(await pdfPageCount(bytes("%PDF-1.7\n%%EOF"))).toBeNull();
    expect(await filePageCount(new File(["x"], "photo.jpg", { type: "image/jpeg" }))).toBeNull();
    expect(await filePageCount(new File([pdf(6)], "cours.pdf", { type: "application/pdf" }))).toBe(6);
  });
});
