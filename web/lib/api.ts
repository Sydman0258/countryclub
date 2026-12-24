import { seedReviews, seedVillas } from "./seed";
import { nightsBetween } from "./format";
import { stockPhotos } from "./stock";
import type { Booking, PlateVariant, Quote, Review, User, Villa } from "./types";

/* ------------------------------------------------------------------ */
/* Low-level request helper (browser + server)                         */
/* ------------------------------------------------------------------ */

const isServer = typeof window === "undefined";
const BASE = isServer ? process.env.API_URL || "http://127.0.0.1:8000" : "";

export class ApiError extends Error {
  status: number;
  data: unknown;
  /** Field-level messages (email, password, check_in...) so forms can show each one beside its field. */
  fields: Record<string, string>;
  constructor(status: number, data: unknown) {
    super(flattenErrors(data) || `Request failed (${status})`);
    this.status = status;
    this.data = data;
    this.fields = {};
    if (data && typeof data === "object" && !Array.isArray(data)) {
      for (const [k, v] of Object.entries(data as Record<string, unknown>)) {
        if (k === "detail" || k === "non_field_errors") continue;
        const msg = flattenErrors(v);
        if (msg) this.fields[k] = msg;
      }
    }
  }
}

/* The CSRF cookie is HttpOnly, so the token is fetched once and kept in memory. Django rotates it on
   login and logout, so those calls reset it; a stale token is also refreshed once, automatically. */
let csrfToken: string | null = null;

export const resetCsrf = () => {
  csrfToken = null;
};

async function ensureCsrf() {
  if (csrfToken) return csrfToken;
  const res = await fetch(`${BASE}/api/accounts/csrf/`, { credentials: "include" });
  const json = await res.json();
  csrfToken = json.csrfToken;
  return csrfToken;
}

export async function request<T>(
  path: string,
  init: RequestInit & { json?: unknown; revalidate?: number } = {},
  retried = false,
): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (init.json !== undefined) headers["Content-Type"] = "application/json";
  if (!isServer && method !== "GET") headers["X-CSRFToken"] = (await ensureCsrf()) || "";

  const res = await fetch(`${BASE}${path}`, {
    ...init,
    method,
    headers: { ...headers, ...(init.headers as Record<string, string>) },
    body: init.json !== undefined ? JSON.stringify(init.json) : init.body,
    credentials: "include",
    ...(isServer ? { next: { revalidate: init.revalidate ?? 60 }, signal: AbortSignal.timeout(2500) } : {}),
  });

  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);

  if (res.status === 403 && !retried && !isServer && method !== "GET" && /csrf/i.test(JSON.stringify(data) ?? "")) {
    resetCsrf();
    return request<T>(path, init, true);
  }
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

/** DRF errors come as {field: ["msg"]}, {detail: "msg"} or ["msg"]: flatten to one readable sentence. */
export function flattenErrors(data: unknown): string {
  if (!data) return "";
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return data.map(flattenErrors).filter(Boolean).join(" ");
  if (typeof data === "object") {
    return Object.entries(data as Record<string, unknown>)
      .map(([k, v]) => {
        const msg = flattenErrors(v);
        return k === "detail" || k === "non_field_errors" ? msg : `${labelFor(k)}: ${msg}`;
      })
      .filter(Boolean)
      .join(" ");
  }
  return "";
}
const labelFor = (k: string) => k.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

/* ------------------------------------------------------------------ */
/* Normalisers: accept the API's shape liberally (Postel's Law)        */
/* ------------------------------------------------------------------ */

type Raw = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const hash = (s: string) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
const VARIANTS: PlateVariant[] = ["dawn", "dusk", "mist", "noon", "night"];
const num = (v: unknown, d = 0) => (v == null || v === "" || isNaN(Number(v)) ? d : Number(v));
const titleCase = (s: string) => s.replace(/[_-]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

/** Django builds absolute media URLs from the host it was called on (127.0.0.1:8000), which a visitor's
 *  browser cannot reach. Keep only the path: /media/... is proxied through this site. */
export function mediaPath(url: unknown): string {
  if (typeof url !== "string" || !url) return "";
  try {
    const u = new URL(url);
    return u.pathname.startsWith("/media/") ? u.pathname + u.search : url;
  } catch {
    return url;
  }
}

/** The API has no amenity categories, so group them for scanning (Miller's Law). */
function groupFor(name: string): string {
  if (/pool|terrace|porch|fire pit|garden|outdoor|patio|hammock|trail|fairway|barn|view|deck|shower/i.test(name)) return "Outside";
  if (/housekeeping|chef|breakfast|host|concierge|cart|shuttle|butler|basket|service/i.test(name)) return "Service";
  return "In the home";
}

export function normalizeVilla(p: Raw): Villa {
  const slug = String(p.slug ?? p.id);
  const h = hash(slug);
  const type = titleCase(p.property_type ?? p.type ?? "Villa");

  // Cover image first, then the gallery in the host's order, with no duplicates.
  const images: Villa["images"] = [];
  const add = (url: unknown, alt: unknown) => {
    const u = mediaPath(typeof url === "object" && url ? (url as Raw).image ?? (url as Raw).url : url);
    if (u && !images.some((i) => i.url === u)) images.push({ url: u, alt: String(alt || p.name || ""), caption: alt && alt !== p.name ? String(alt) : undefined });
  };
  add(p.cover_image ?? p.primary_image ?? p.image, p.name);
  for (const g of (p.gallery ?? p.images ?? []) as Raw[]) add(g.image ?? g.url ?? g.src, g.caption ?? g.alt_text ?? g.alt);

  const amenities = ((p.amenities ?? []) as (Raw | string)[]).map((a) => {
    const name = typeof a === "string" ? a : String(a.name ?? a.title ?? "");
    const o: Raw = typeof a === "string" ? {} : a;
    return { name, group: o.category ?? o.group ?? groupFor(name), icon: String(o.icon ?? ""), description: String(o.description ?? "") };
  });

  const description = String(p.about ?? p.description ?? "");
  const highlights: string[] = Array.isArray(p.features) ? p.features.map(String).filter(Boolean) : [];
  const facts: string[] = Array.isArray(p.key_facts) ? p.key_facts.map(String).filter(Boolean) : [];

  return {
    slug,
    name: p.name ?? p.title ?? "Villa",
    type,
    location: String(p.location ?? ""),
    tagline: p.tagline ?? highlights[0] ?? p.short_description ?? description.split(/(?<=[.!?])\s/)[0] ?? "",
    description,
    pricePerNight: num(p.price_per_night ?? p.nightly_price ?? p.price),
    maxGuests: num(p.max_guests ?? p.guests ?? p.capacity, 2),
    bedrooms: num(p.bedrooms ?? p.bedroom_count, 1),
    bathrooms: num(p.bathrooms ?? p.bathroom_count, 1),
    highlights,
    facts,
    amenities,
    // A home without photos gets stock photography that suits it, so no card is ever blank.
    images: images.length ? images : stockPhotos(slug, type),
    rating: p.average_rating != null ? num(p.average_rating) : null,
    reviewCount: num(p.review_count),
    featured: Boolean(p.is_featured ?? p.featured),
    bookable: p.is_available !== false,
    plate: { variant: VARIANTS[h % VARIANTS.length], seed: (h % 90) + 1 },
  };
}

export function normalizeReview(r: Raw): Review {
  return {
    id: r.id,
    villa: typeof r.property === "object" ? r.property?.slug : String(r.property ?? ""),
    author: r.author ?? "Guest",
    rating: num(r.rating, 5),
    title: r.title ?? "",
    comment: r.comment ?? "",
    createdAt: String(r.created_at ?? "").slice(0, 10),
  };
}

export function normalizeBooking(b: Raw): Booking {
  const prop = b.property;
  const slug = typeof prop === "object" ? String(prop?.slug ?? "") : String(prop ?? "");
  return {
    id: b.id,
    villaSlug: slug,
    villaName: b.property_name ?? (typeof prop === "object" ? prop?.name : undefined) ?? titleCase(slug || "Villa"),
    checkIn: String(b.check_in).slice(0, 10),
    checkOut: String(b.check_out).slice(0, 10),
    guests: num(b.guests, 1),
    total: b.total_price != null ? num(b.total_price) : null,
    status: String(b.status ?? "pending").toLowerCase(),
    location: typeof prop === "object" ? String(prop?.location ?? "") : "",
    nights: num(b.nights, nightsBetween(String(b.check_in).slice(0, 10), String(b.check_out).slice(0, 10))),
    requests: String(b.special_requests ?? ""),
    createdAt: String(b.created_at ?? "").slice(0, 10),
    image: mediaPath(typeof prop === "object" ? prop?.cover_image : "") || stockPhotos(slug)[0].url,
  };
}

const results = (d: Raw | Raw[]): Raw[] => (Array.isArray(d) ? d : d?.results ?? []);

/** DRF's `next` link is absolute (and names the backend's own host): keep only path and query. */
const localLink = (u: unknown): string | null => {
  if (typeof u !== "string" || !u) return null;
  try {
    const x = new URL(u, "http://local");
    return x.pathname + x.search;
  } catch {
    return null;
  }
};

/** Follow DRF pagination (20 a page) so a long list is never silently cut off. */
async function listAll(path: string, maxPages = 5): Promise<Raw[]> {
  const out: Raw[] = [];
  let next: string | null = path;
  for (let i = 0; next && i < maxPages; i++) {
    const data: Raw = await request<Raw>(next);
    out.push(...results(data));
    next = Array.isArray(data) ? null : localLink(data?.next);
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* Public data, with graceful fallback to the sample collection        */
/* ------------------------------------------------------------------ */

export type Source = "api" | "sample";

export async function getVillas(query = ""): Promise<{ villas: Villa[]; source: Source; error?: string }> {
  try {
    const villas = (await listAll(`/api/properties/${query ? `?${query}` : ""}`)).map(normalizeVilla);
    if (villas.length) return { villas, source: "api" };
    if (query) return { villas: [], source: "api" };
  } catch (e) {
    // The server understood the request and said no (for example, a check-in date in the past):
    // that is feedback for the guest, not an outage, so say so instead of showing sample villas.
    if (e instanceof ApiError && e.status >= 400 && e.status < 500 && e.status !== 404 && e.status !== 429) {
      return { villas: [], source: "api", error: e.message };
    }
  }
  return { villas: seedVillas, source: "sample" };
}

/** Slugs come from the address bar and are put into server-side request URLs: allow nothing that
 *  could change the path or query ("..", "?", "/", "%"). Matches the backend's slug pattern. */
const isSlug = (s: string) => /^[-\w]+$/.test(s);

export async function getVilla(slug: string): Promise<{ villa: Villa | null; source: Source }> {
  if (!isSlug(slug)) return { villa: null, source: "api" };
  try {
    const data = await request<Raw>(`/api/properties/${slug}/`);
    return { villa: normalizeVilla(data), source: "api" };
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) {
      // An empty database falls back to the sample collection, so a sample slug is still valid there.
      const sample = seedVillas.find((v) => v.slug === slug) ?? null;
      const live = await getVillas().then((r) => r.source === "api").catch(() => false);
      return live ? { villa: null, source: "api" } : { villa: sample, source: "sample" };
    }
  }
  return { villa: seedVillas.find((v) => v.slug === slug) ?? null, source: "sample" };
}

export async function getReviews(villaSlug?: string): Promise<Review[]> {
  if (villaSlug !== undefined && !isSlug(villaSlug)) return [];
  try {
    const list = (await listAll(`/api/reviews/${villaSlug ? `?property=${villaSlug}` : ""}`, 2)).map(normalizeReview);
    if (list.length || villaSlug) return list;
  } catch {
    /* fall through */
  }
  return villaSlug ? seedReviews.filter((r) => r.villa === villaSlug) : seedReviews;
}

/* ------------------------------------------------------------------ */
/* Availability, bookings, accounts (browser)                          */
/* ------------------------------------------------------------------ */

export async function getQuote(v: Villa, checkIn: string, checkOut: string, guests: number): Promise<Quote> {
  const nights = nightsBetween(checkIn, checkOut);
  const estimate = v.pricePerNight ? v.pricePerNight * nights : null;
  try {
    const q = new URLSearchParams({ property: v.slug, check_in: checkIn, check_out: checkOut, guests: String(guests) });
    const r = await request<Raw>(`/api/bookings/availability/?${q}`);
    const total = r.total_price ?? r.total;
    return {
      available: r.available ?? null,
      nights: num(r.nights, nights),
      total: total != null ? num(total) : estimate,
      message: r.detail ?? r.message,
    };
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) throw e;
    return { available: null, nights, total: estimate }; // advisory only; the server decides on booking
  }
}

export async function createBooking(input: {
  slug: string;
  checkIn: string;
  checkOut: string;
  guests: number;
  requests: string;
}) {
  const b = await request<Raw>("/api/bookings/", {
    method: "POST",
    json: {
      property: input.slug,
      check_in: input.checkIn,
      check_out: input.checkOut,
      guests: input.guests,
      special_requests: input.requests.trim(),
    },
  });
  return normalizeBooking(b);
}

export const getMyBookings = async () => (await listAll("/api/bookings/")).map(normalizeBooking);
export const cancelBooking = (id: Booking["id"]) => request(`/api/bookings/${id}/cancel/`, { method: "POST" });

const toUser = (u: Raw): User => ({
  email: u.email,
  firstName: u.first_name ?? "",
  lastName: u.last_name ?? "",
  phone: u.phone_number ?? "",
  birthday: u.date_of_birth ?? "",
  photo: mediaPath(u.profile_image),
});

export const fetchProfile = async () => toUser(await request<Raw>("/api/accounts/profile/"));

export async function login(email: string, password: string) {
  await request("/api/accounts/login/", { method: "POST", json: { email: email.trim().toLowerCase(), password } });
  resetCsrf(); // Django rotates the token when a session starts
  return fetchProfile();
}

export async function register(f: { email: string; password: string; firstName: string; lastName: string }) {
  await request("/api/accounts/register/", {
    method: "POST",
    json: {
      email: f.email.trim().toLowerCase(),
      password: f.password,
      confirm_password: f.password, // the form has a Show button instead of asking twice (Tesler's Law)
      first_name: f.firstName.trim(),
      last_name: f.lastName.trim(),
    },
  });
  return login(f.email, f.password);
}

export async function logout() {
  await request("/api/accounts/logout/", { method: "POST" });
  resetCsrf();
}

/** Multipart, so the photo can travel with the text fields. */
export const updateProfile = async (body: FormData) =>
  toUser(await request<Raw>("/api/accounts/profile/", { method: "PATCH", body }));

export const changePassword = (oldPassword: string, newPassword: string, confirm: string) =>
  request("/api/accounts/change-password/", {
    method: "POST",
    json: { old_password: oldPassword, new_password: newPassword, confirm_password: confirm },
  });

export const createReview = (property: string, rating: number, title: string, comment: string) =>
  request("/api/reviews/", { method: "POST", json: { property, rating, title, comment } });
