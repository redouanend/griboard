// SEO1: the images of the site, made from the drawings and fonts of the repository (no online tool):
//   petit.svg -> src/app/icon.svg (the tab), src/app/favicon.ico (16 and 32 px)
//   grand.svg -> src/app/apple-icon.png (180 px, square: iOS rounds it), public/icon-192.png,
//                public/icon-512.png, public/icon-maskable-512.png (Gribou inside the safe zone)
//   the shared image  -> src/app/opengraph-image.png (1200 × 630: Gribou, the name, the promise)
//                        and its alt text (next/og draws it here once, never on the server)
// Run from web/: `node scripts/images-site.mjs` (sharp and next/og come with Next.js), then
// commit the images.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

let sharp;
try {
  sharp = (await import("sharp")).default;
} catch {
  console.error("sharp is missing: run `npm ci` in web/ first (it is installed with next).");
  process.exit(1);
}

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const small = readFileSync(join(web, "scripts/icones/petit.svg"), "utf8");
const large = readFileSync(join(web, "scripts/icones/grand.svg"), "utf8");

/** The square without its rounded corners (apple-touch-icon, maskable). */
const square = (svg) => svg.replace(/<rect width="64" height="64" rx="14"/, '<rect width="64" height="64"');
/** Maskable: the drawing at 80 % around the centre (the safe zone is a circle of 80 %). */
const inSafeZone = (svg) => {
  const open = svg.indexOf("<g ");
  const close = svg.lastIndexOf("</g>") + "</g>".length;
  return `${svg.slice(0, open)}<g transform="translate(32 32) scale(0.8) translate(-32 -32)">${svg.slice(open, close)}</g>${svg.slice(close)}`;
};

/** One PNG of `size` px (the drawing is 64 units wide). */
async function png(svg, size) {
  return sharp(Buffer.from(svg), { density: (72 * size) / 64 }).resize(size, size).png({ compressionLevel: 9 }).toBuffer();
}

/** A .ico holding PNG images (read by every browser since IE Vista). */
function ico(images) {
  const head = Buffer.alloc(6 + 16 * images.length);
  head.writeUInt16LE(0, 0);
  head.writeUInt16LE(1, 2); // icon
  head.writeUInt16LE(images.length, 4);
  let offset = head.length;
  images.forEach(({ size, data }, i) => {
    const at = 6 + 16 * i;
    head.writeUInt8(size >= 256 ? 0 : size, at);
    head.writeUInt8(size >= 256 ? 0 : size, at + 1);
    head.writeUInt8(0, at + 2); // no palette
    head.writeUInt8(0, at + 3);
    head.writeUInt16LE(1, at + 4); // planes
    head.writeUInt16LE(32, at + 6); // bits per pixel
    head.writeUInt32LE(data.length, at + 8);
    head.writeUInt32LE(offset, at + 12);
    offset += data.length;
  });
  return Buffer.concat([head, ...images.map((i) => i.data)]);
}

const out = (path, data) => {
  writeFileSync(join(web, path), data);
  console.log(`${path} (${data.length} octets)`);
};

out("src/app/icon.svg", small);
out("src/app/favicon.ico", ico(await Promise.all([16, 32].map(async (size) => ({ size, data: await png(small, size) })))));
out("src/app/apple-icon.png", await png(square(large), 180));
out("public/icon-192.png", await png(large, 192));
out("public/icon-512.png", await png(large, 512));
out("public/icon-maskable-512.png", await png(inSafeZone(square(large)), 512));

// The shared image: Gribou, « Griboard » and the promise in Kalam (next/og cannot read the
// variable font Caveat of the logo).
const { ImageResponse } = await import("next/og.js");
const font = (f) => readFileSync(join(web, "public/fonts", f));
const gribou = `data:image/svg+xml;base64,${readFileSync(join(web, "public/gribou.svg")).toString("base64")}`;
const h = (type, style, children, extra = {}) => ({ type, props: { style, children, ...extra } });
const card = h("div", { width: "100%", height: "100%", display: "flex", alignItems: "center", background: "#FBFAF6", padding: "0 70px", gap: 50 }, [
  h("img", {}, undefined, { src: gribou, width: 300, height: 321 }),
  h("div", { display: "flex", flexDirection: "column", width: 710 }, [
    h("div", { fontFamily: "Kalam", fontSize: 140, color: "#1F2A2B", lineHeight: 1 }, "Griboard"),
    h("div", { width: 420, height: 10, background: "#0E8C96", borderRadius: 6, margin: "8px 0 34px" }),
    h("div", { fontFamily: "Kalam", fontSize: 46, color: "#1F2A2B", lineHeight: 1.2 }, "Ton prof particulier, à tout moment."),
    h("div", { fontFamily: "Kalam", fontSize: 36, color: "#0A6C74", marginTop: 18, lineHeight: 1.3, maxWidth: 640 }, "Il explique au tableau, à voix haute, et attend tes réponses."),
  ]),
]);
const shared = new ImageResponse(card, {
  width: 1200,
  height: 630,
  fonts: [
    { name: "Kalam", data: font("Kalam-Regular.ttf"), style: "normal" },
  ],
});
out("src/app/opengraph-image.png", await sharp(Buffer.from(await shared.arrayBuffer())).png({ compressionLevel: 9, palette: true }).toBuffer());
out("src/app/opengraph-image.alt.txt", "Griboard : un tuteur qui explique au tableau, à voix haute");
