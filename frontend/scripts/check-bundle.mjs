// Check the production build against bundle-budget.json: gzipped size of the entry chunk
// (what every page loads), of each lazy chunk, and of all JS and CSS together.
// Run after `pnpm build`. Prints a table; exits 1 if any limit is exceeded.
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { gzipSync } from "node:zlib";

const root = path.resolve(import.meta.dirname, "..");
const dist = path.join(root, "dist");
const budget = JSON.parse(
  readFileSync(path.join(root, "bundle-budget.json"), "utf8")
);
const kB = (bytes) => bytes / 1000;

let html;
try {
  html = readFileSync(path.join(dist, "index.html"), "utf8");
} catch {
  process.stderr.write("No dist/index.html: run `pnpm build` first.\n");
  process.exit(1);
}
const entries = new Set(
  [...html.matchAll(/(?:src|href)="\/assets\/([^"]+)"/g)].map((m) => m[1])
);

const files = readdirSync(path.join(dist, "assets"))
  .filter((name) => /\.(js|css)$/.test(name))
  .map((name) => {
    const content = readFileSync(path.join(dist, "assets", name));
    const entry = entries.has(name);
    return {
      name,
      raw: kB(content.length),
      gzip: kB(gzipSync(content).length),
      limit: entry ? budget.entry : budget.chunk,
      kind: entry ? "entry" : "chunk",
    };
  })
  .sort((a, b) => b.gzip - a.gzip);

const total = files.reduce((sum, f) => sum + f.gzip, 0);
const rows = [
  ...files.map((f) => [f.name, f.kind, f.raw, f.gzip, f.limit]),
  [
    "all JS + CSS",
    "total",
    files.reduce((sum, f) => sum + f.raw, 0),
    total,
    budget.total,
  ],
];

const over = rows.filter(([, , , gzip, limit]) => gzip > limit);
const width = Math.max(...rows.map(([name]) => name.length));
const lines = rows.map(([name, kind, raw, gzip, limit]) =>
  [
    name.padEnd(width),
    kind.padEnd(5),
    `${raw.toFixed(1).padStart(8)} kB`,
    `${gzip.toFixed(1).padStart(7)} kB gzip`,
    `limit ${limit} kB`,
    gzip > limit ? "OVER" : "ok",
  ].join("  ")
);
process.stdout.write(`${lines.join("\n")}\n`);

if (over.length > 0) {
  process.stderr.write(
    `\nBundle budget exceeded (${over.map(([name]) => name).join(", ")}).\n` +
      "Shrink the bundle (lazy-load a route, drop or replace a heavy dependency, import less) " +
      "or raise the limit in bundle-budget.json on purpose.\n"
  );
  process.exit(1);
}
