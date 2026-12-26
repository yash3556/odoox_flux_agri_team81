import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const localesDir = path.resolve(here, "../src/i18n/locales");

function flatten(obj, prefix = "") {
  const out = new Map();
  for (const [key, val] of Object.entries(obj)) {
    const full = prefix ? `${prefix}.${key}` : key;
    if (val && typeof val === "object" && !Array.isArray(val)) {
      for (const [k, v] of flatten(val, full)) out.set(k, v);
    } else {
      out.set(full, val);
    }
  }
  return out;
}

const en = flatten(JSON.parse(fs.readFileSync(path.join(localesDir, "en.json"), "utf8")));
const files = fs.readdirSync(localesDir).filter((f) => f.endsWith(".json") && f !== "en.json");

let failed = false;
console.log(`Reference: en.json (${en.size} keys)`);
for (const file of files) {
  const loc = flatten(JSON.parse(fs.readFileSync(path.join(localesDir, file), "utf8")));
  const missing = [...en.keys()].filter((k) => !loc.has(k));
  const extra = [...loc.keys()].filter((k) => !en.has(k));
  console.log(`\n${file}: ${loc.size} keys | missing: ${missing.length} | extra: ${extra.length}`);
  if (missing.length) console.log("  Missing:", missing.join(", "));
  if (extra.length) console.log("  Extra:", extra.join(", "));
  if (missing.length || extra.length) failed = true;
}

if (failed) process.exit(1);
console.log("\nAll locale files match en.json.");
