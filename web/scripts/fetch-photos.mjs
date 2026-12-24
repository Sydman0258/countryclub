// Downloads one photo per activity from Pexels (free licence) into public/images/experiences/.
//   PEXELS_API_KEY=your-key node scripts/fetch-photos.mjs              fetch whatever is missing
//   PEXELS_API_KEY=your-key node scripts/fetch-photos.mjs massage 2    swap one for the 2nd result
// Get a free key at https://www.pexels.com/api/
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const SEARCH = {
  breakfast: "breakfast basket tray outdoor terrace",
  counter: "chef plating fine dining counter",
  cellar: "wine bottle two glasses tray",
  pools: "luxury heated spa pool",
  massage: "spa back massage",
  couples: "couples massage spa",
  round: "golf cart on golf course",
  short: "golf putting green ball",
  lesson: "golf lesson coach driving range",
  sunrise: "hikers mountain ridge sunrise",
  fishing: "fly fishing in creek",
  bikes: "bicycles countryside path",
};

const key = process.env.PEXELS_API_KEY;
if (!key) {
  console.error("Set PEXELS_API_KEY first. Free key: https://www.pexels.com/api/");
  process.exit(1);
}

const [only, pick = "1"] = process.argv.slice(2);
if (only && !SEARCH[only]) {
  console.error(`Unknown name. Choose one of: ${Object.keys(SEARCH).join(", ")}`);
  process.exit(1);
}

const dir = join(dirname(fileURLToPath(import.meta.url)), "..", "public", "images", "experiences");
mkdirSync(dir, { recursive: true });
const creditsFile = join(dir, "credits.json");
const credits = existsSync(creditsFile) ? JSON.parse(readFileSync(creditsFile, "utf8")) : {};

for (const id of only ? [only] : Object.keys(SEARCH)) {
  const file = join(dir, `${id}.jpg`);
  if (!only && existsSync(file)) continue;
  try {
    const query = new URLSearchParams({ query: SEARCH[id], orientation: "landscape", per_page: "1", page: pick });
    const res = await fetch(`https://api.pexels.com/v1/search?${query}`, { headers: { Authorization: key } });
    if (!res.ok) throw new Error(`Pexels answered ${res.status}`);
    const photo = (await res.json()).photos?.[0];
    if (!photo) throw new Error("no photo found");
    const image = await fetch(photo.src.large);
    if (!image.ok) throw new Error(`download failed (${image.status})`);
    writeFileSync(file, Buffer.from(await image.arrayBuffer()));
    credits[id] = photo.photographer;
    writeFileSync(creditsFile, `${JSON.stringify(credits, null, 2)}\n`);
    console.log(`saved ${id}.jpg (check it: ${photo.url})`);
  } catch (error) {
    console.error(`${id}: ${error.message}`);
    process.exitCode = 1;
  }
}
