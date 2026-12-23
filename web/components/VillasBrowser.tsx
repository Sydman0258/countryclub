"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { getVillas, type Source } from "@/lib/api";
import { money } from "@/lib/format";
import type { Villa } from "@/lib/types";
import { StayFields, type Stay } from "./StayFields";
import { VillaCard, VillaCardSkeleton } from "./VillaCard";

const PRICES = [
  { v: "", label: "Any price" },
  { v: "1000", label: "Up to $1,000 a night" },
  { v: "1500", label: "Up to $1,500 a night" },
  { v: "2500", label: "Up to $2,500 a night" },
];
const FEATURES = [
  { v: "", label: "Anything" },
  { v: "pool", label: "Pool" },
  { v: "fireplace", label: "Fireplace" },
  { v: "chef", label: "Private chef" },
  { v: "trail", label: "Trails" },
];
const hasFeature = (v: Villa, f: string) => !f || v.amenities.some((a) => a.name.toLowerCase().includes(f));
const SORTS = [
  { v: "recommended", label: "Recommended" },
  { v: "price_asc", label: "Price, low to high" },
  { v: "price_desc", label: "Price, high to low" },
  { v: "rating", label: "Highest rated" },
];

function applyLocal(list: Villa[], guests: number, max: number | null, sort: string, filter: boolean) {
  let out = list;
  if (filter) out = out.filter((v) => v.maxGuests >= guests && (max == null || v.pricePerNight <= max));
  const by: Record<string, (a: Villa, b: Villa) => number> = {
    price_asc: (a, b) => a.pricePerNight - b.pricePerNight,
    price_desc: (a, b) => b.pricePerNight - a.pricePerNight,
    rating: (a, b) => (b.rating ?? 0) - (a.rating ?? 0),
    recommended: (a, b) => Number(b.featured) - Number(a.featured),
  };
  return [...out].sort(by[sort] ?? by.recommended);
}

export function VillasBrowser() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const [stay, setStay] = useState<Stay>({
    checkIn: params.get("check_in") ?? "",
    checkOut: params.get("check_out") ?? "",
    guests: Number(params.get("guests")) || 2,
  });
  const [maxPrice, setMaxPrice] = useState(params.get("max_price") ?? "");
  const [feature, setFeature] = useState(params.get("feature") ?? "");
  const [sort, setSort] = useState(params.get("sort") ?? "recommended");

  const [villas, setVillas] = useState<Villa[] | null>(null);
  const [source, setSource] = useState<Source>("api");
  const [error, setError] = useState("");
  const seq = useRef(0);

  const hasDates = Boolean(stay.checkIn && stay.checkOut);

  useEffect(() => {
    const id = ++seq.current;
    setVillas(null); // skeletons appear instantly (Doherty Threshold)

    const t = setTimeout(async () => {
      const q = new URLSearchParams();
      q.set("guests", String(stay.guests));
      if (hasDates) {
        q.set("check_in", stay.checkIn);
        q.set("check_out", stay.checkOut);
      }
      if (maxPrice) q.set("max_price", maxPrice);

      const url = new URLSearchParams(q);
      if (feature) url.set("feature", feature);
      if (sort !== "recommended") url.set("sort", sort);
      router.replace(`${pathname}?${url}`, { scroll: false });

      const res = await getVillas(q.toString());
      if (id !== seq.current) return; // a newer search superseded this one
      setSource(res.source);
      setError(res.error ?? "");
      setVillas(applyLocal(res.villas.filter((v) => hasFeature(v, feature)), stay.guests, maxPrice ? Number(maxPrice) : null, sort, res.source === "sample"));
    }, 250);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stay, maxPrice, sort, feature]);

  const carry = hasDates ? `?check_in=${stay.checkIn}&check_out=${stay.checkOut}&guests=${stay.guests}` : "";

  const clear = () => {
    setStay({ checkIn: "", checkOut: "", guests: 2 });
    setMaxPrice("");
    setFeature("");
  };

  return (
    <>
      <form className="filters" onSubmit={(e) => e.preventDefault()} aria-label="Filter villas">
        <StayFields value={stay} onChange={setStay} idPrefix="cat" />
        <label className="fld" htmlFor="price">
          <span className="fld__l">Price</span>
          <select id="price" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)}>
            {PRICES.map((p) => (
              <option key={p.v} value={p.v}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
        <label className="fld" htmlFor="feature">
          <span className="fld__l">Must have</span>
          <select id="feature" value={feature} onChange={(e) => setFeature(e.target.value)}>
            {FEATURES.map((f) => (
              <option key={f.v} value={f.v}>{f.label}</option>
            ))}
          </select>
        </label>
        <label className="fld" htmlFor="sort">
          <span className="fld__l">Sort by</span>
          <select id="sort" value={sort} onChange={(e) => setSort(e.target.value)}>
            {SORTS.map((s) => (
              <option key={s.v} value={s.v}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
      </form>

      <div className="results__bar" aria-live="polite">
        {villas == null ? (
          <span>Finding villas…</span>
        ) : (
          <span>
            {villas.length} {villas.length === 1 ? "villa" : "villas"}
            {hasDates ? " free for your dates" : ""}
          </span>
        )}
        {(hasDates || maxPrice) && (
          <button type="button" className="textlink textlink--btn" onClick={clear}>
            Clear filters
          </button>
        )}
      </div>

      {villas == null && (
        <div className="grid">
          {[0, 1, 2].map((i) => (
            <VillaCardSkeleton key={i} />
          ))}
        </div>
      )}

      {villas && villas.length > 0 && (
        <div className="grid">
          {villas.map((v) => (
            <VillaCard key={v.slug} villa={v} query={carry} />
          ))}
        </div>
      )}

      {villas && villas.length === 0 && (
        <div className="empty">
          <h2 className="h3">{error ? "We couldn’t search those dates" : hasDates ? "No villas are free for those dates" : "No villas match those filters"}</h2>
          <p>
            {error ||
              `Try moving your stay by a night or two, lowering the guest count${
                maxPrice ? `, or raising the price limit above ${money(Number(maxPrice))}` : ""
              }.`}
          </p>
          <button type="button" className="btn btn--primary" onClick={clear}>
            Show all villas
          </button>
        </div>
      )}

      {source === "sample" && villas && (
        <p className="note">
          Showing our sample collection because the reservation system isn’t reachable, so dates and prices here are not live. <Link href="/">Back to the home page</Link>
        </p>
      )}
    </>
  );
}
