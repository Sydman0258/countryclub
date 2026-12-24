/* Server only. Activity photos are optional files (see scripts/fetch-photos.mjs): anything missing
   falls back to the illustration, so there is never a broken image. */
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

const DIR = join(process.cwd(), "public", "images", "experiences");

export const photoFor = (id: string) => (existsSync(join(DIR, `${id}.jpg`)) ? `/images/experiences/${id}.jpg` : null);

export function photographers(): string[] {
  try {
    const credits: Record<string, string> = JSON.parse(readFileSync(join(DIR, "credits.json"), "utf8"));
    return [...new Set(Object.values(credits))];
  } catch {
    return [];
  }
}
