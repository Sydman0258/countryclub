# Country Club Villas: frontend

Next.js 15 (App Router) + TypeScript. Talks to the Django API in `countryclub/`.

## Run it

```bash
# 1. backend (in the Django project)
poetry run python manage.py runserver        # http://127.0.0.1:8000

# 2. frontend (this folder)
cp .env.example .env.local                   # API_URL=http://127.0.0.1:8000
npm install
npm run dev                                  # http://localhost:3000
```

`next.config.mjs` proxies `/api/*` and `/media/*` to Django, so the browser stays on one origin and
the session + CSRF cookies work with no CORS setup (as the backend README recommends).

If the API is unreachable, the site falls back to a built-in sample collection (`lib/seed.ts`) so
you can design and demo without the backend. A small notice appears on the villas page when this happens.

## Pages

| Route | What it does |
| --- | --- |
| `/` | Looping video hero with booking bar, featured villas, estate tabs, guest reviews |
| `/villas` | Catalogue with dates, guests, price and sort; URL-driven and shareable |
| `/villas/[slug]` | Detail, amenities, reviews, live availability + price quote, reserve |
| `/signin`, `/register` | Session auth with CSRF handled in `lib/api.ts` |
| `/stays` | Your bookings, cancel with inline confirmation, celebration after booking |

## Where to adjust if your API differs

The README documents endpoints but not every field name, and the `properties`, `bookings` and
`accounts` apps weren't in the zip. All field mapping lives in **`lib/api.ts`** (`normalizeVilla`,
`normalizeBooking`, `getQuote`, `register`) and accepts several likely names for each field.
If something renders blank, that is the one file to edit.

## Laws of UX, where they show up

- **Jakob's Law**: logo left, nav right, dates + guests + search in the hero, native date pickers, a
  price/date/Reserve panel on the detail page.
- **Fitts's Law**: 44px+ targets everywhere, a sticky thumb-reach "Check dates" bar on phones.
- **Miller's Law**: amenities grouped under headings; the estate is four tabs, not one long list.
- **Hick's Law**: three featured villas on the home page, five filters in the catalogue, special requests hidden until asked for.
- **Postel's Law**: API fields read liberally, emails trimmed and lower-cased, DRF errors flattened into plain sentences, `?next=` redirects sanitised.
- **Tesler's Law**: default dates pre-filled, check-out follows check-in, price and availability calculated for you.
- **Aesthetic-Usability + Von Restorff**: one illustrated visual language, and brass is reserved for the primary action only.
- **Doherty Threshold**: skeletons appear instantly, searches debounce at 250ms, stale responses are discarded.
- **Peak-End Rule**: a full-bleed confirmation moment after booking; errors say what happened and what to do next.

## Hero video

`components/HeroVideo.tsx` plays `public/video/hero.webm` / `hero.mp4` full-bleed, muted and looped. The two files
shipped here are a 10-second placeholder; **replace them with your own footage, keeping the same names**.

- Aim for 1920x1080, 8 to 15 seconds, no audio, under 3 MB (H.264 `.mp4`, plus a VP9 `.webm` if you can).
- Slow, steady shots work best (a walk-up to the villa, light moving across the ridge). Text sits on top of it.
- Export a clean loop: the last frame should flow into the first.
- The illustrated landscape paints first and the video fades in once it is really playing. People who ask for
  reduced motion or Save-Data keep the still scene.

## Buttons and colour

One button system in `globals.css`: `btn--primary` (brass, the single main action on a screen), `btn--secondary`
(outline) and `btn--danger` (confirmed, irreversible steps only). Brass is used for nothing else. The same action
has the same label everywhere: header, hero search and closing band all say "Check availability".

## Photos

Villas without photos show generated landscape plates (`components/Landscape.tsx`). As soon as the
API returns images for a property, the real photograph replaces the plate automatically.
