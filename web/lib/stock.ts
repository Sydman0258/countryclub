/**
 * Local stock photography for homes that have no photo of their own yet.
 * Anything uploaded through the Django admin or the images API always wins; these only fill gaps,
 * and a photo that fails to load falls back to the illustrated plate (see VillaPlate).
 */
export type Photo = { url: string; alt: string };

const localPhoto = (id: number, alt: string): Photo => ({
  url: `/images/${id}.jpeg`,
  alt,
});

const SETS = {
  stone: [
    localPhoto(1, "Stone villa beside a garden and pool"),
    localPhoto(4, "Villa among the trees and vineyards"),
    localPhoto(8, "Stone cottage with a garden"),
  ],
  glass: [
    localPhoto(2, "White villa with a swimming pool"),
    localPhoto(5, "Villa overlooking the sea"),
    localPhoto(6, "Modern villa with a pool and mountain view"),
  ],
  creek: [
    localPhoto(7, "Wooden cottages beside a tropical pool"),
    localPhoto(3, "Lakefront cabin among the trees"),
    localPhoto(1, "Stone villa beside a garden and pool"),
  ],
  lodge: [
    localPhoto(9, "Grand lodge lit at dusk"),
    localPhoto(3, "Lakefront cabin among the trees"),
    localPhoto(2, "White villa with a swimming pool"),
  ],
  meadow: [
    localPhoto(4, "Villa among the trees and vineyards"),
    localPhoto(6, "Modern villa with a pool and mountain view"),
    localPhoto(1, "Stone villa beside a garden and pool"),
  ],
  barn: [
    localPhoto(8, "Stone cottage with a garden"),
    localPhoto(1, "Stone villa beside a garden and pool"),
    localPhoto(4, "Villa among the trees and vineyards"),
  ],
} satisfies Record<string, Photo[]>;

/** The sample collection, by slug. */
const BY_SLUG: Record<string, Photo[]> = {
  "orchard-house": SETS.stone,
  "the-ridge-villa": SETS.glass,
  fernhollow: SETS.creek,
  "bramble-lodge": SETS.lodge,
  meadowlight: SETS.meadow,
  stonecrop: SETS.barn,
};

/** Any other home the API returns without photos gets a set that suits its type. */
const BY_TYPE: Record<string, Photo[][]> = {
  villa: [SETS.stone, SETS.glass, SETS.meadow, SETS.lodge],
  cottage: [SETS.creek, SETS.barn],
  cabin: [SETS.creek, SETS.lodge],
  suite: [SETS.glass, SETS.stone],
  resort: [SETS.lodge, SETS.glass],
};

const hash = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);

export function stockPhotos(slug: string, type = "villa"): Photo[] {
  if (BY_SLUG[slug]) return BY_SLUG[slug];
  const pool = BY_TYPE[type.toLowerCase()] ?? BY_TYPE.villa;
  return pool[hash(slug) % pool.length];
}
