// R22 (B3, DECISIONS 11/12 12 h 45): how many pages a PDF dropped on the home page has, read
// in the browser without a library and without any call: a course of several pages opens « Un
// cours ». The page objects (`/Type /Page`) are counted in the file, and in its compressed
// object streams (`/Type /ObjStm`, PDF 1.5 and later) when none is found outside them. Unknown
// (null) when the file cannot be read: the guess stays « Une notion ».

/** A PDF read up to this size only (a bigger course is counted as unknown). */
export const PAGES_READ_MAX = 40 * 1024 * 1024;
const PAGE = /\/Type\s*\/Page(?![A-Za-z])/g;
const OBJ_STM = /\/Type\s*\/ObjStm(?![A-Za-z])/g;

const latin1 = (bytes: Uint8Array) => new TextDecoder("latin1").decode(bytes);
const count = (text: string) => text.match(PAGE)?.length ?? 0;

async function inflate(bytes: Uint8Array): Promise<string | null> {
  if (typeof DecompressionStream === "undefined") return null;
  try {
    const copy = new Uint8Array(bytes); // a plain ArrayBuffer for the Blob
    const stream = new Blob([copy]).stream().pipeThrough(new DecompressionStream("deflate"));
    return latin1(new Uint8Array(await new Response(stream).arrayBuffer()));
  } catch {
    return null; // not deflate (or damaged): not counted
  }
}

/** The pages of the PDF in `bytes`, or null when none is found. */
export async function pdfPageCount(bytes: Uint8Array): Promise<number | null> {
  const text = latin1(bytes);
  if (!text.startsWith("%PDF")) return null;
  const plain = count(text);
  if (plain > 0) return plain;
  let pages = 0;
  for (const m of text.matchAll(OBJ_STM)) {
    const at = text.indexOf("stream", m.index);
    if (at < 0) continue;
    let start = at + "stream".length;
    if (text[start] === "\r") start += 1;
    if (text[start] === "\n") start += 1;
    const stop = text.indexOf("endstream", start);
    if (stop < 0) continue;
    let end = stop;
    while (end > start && (text[end - 1] === "\n" || text[end - 1] === "\r")) end -= 1; // the EOL before it
    // without the EOL first; the whole slice when the last byte of the data was such a byte
    const inner = (await inflate(bytes.subarray(start, end))) ?? (await inflate(bytes.subarray(start, stop)));
    if (inner) pages += count(inner);
  }
  return pages > 0 ? pages : null;
}

/** The pages of a PDF file (null: not a PDF, too big or unreadable). */
export async function filePageCount(file: Blob & { name?: string }): Promise<number | null> {
  if (!/\.pdf$/i.test(file.name ?? "") && file.type !== "application/pdf") return null;
  if (file.size > PAGES_READ_MAX) return null;
  try {
    return await pdfPageCount(new Uint8Array(await file.arrayBuffer()));
  } catch {
    return null;
  }
}
