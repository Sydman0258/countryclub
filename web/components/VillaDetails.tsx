import type { Review, Villa } from "@/lib/types";
import { Icon, iconFor } from "./Icon";
import { StarRow } from "./Stars";

const BANNERS: Record<string, string> = { Outside: "/images/6.jpeg", Service: "/images/9.jpeg", "In the home": "/images/8.jpeg" };

export function StatTiles({ villa }: { villa: Villa }) {
  const stats = [
    ["guests", "Sleeps", villa.maxGuests],
    ["bed", "Bedrooms", villa.bedrooms],
    ["bath", "Bathrooms", villa.bathrooms],
    ["home", "Type", villa.type],
  ] as const;
  return (
    <dl className="stats">
      {stats.map(([icon, k, v]) => (
        <div key={k}>
          <Icon name={icon} size={30} />
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

export function PhotoList({ title, items, image }: { title: string; items: string[]; image: string }) {
  if (!items.length) return null;
  return (
    <section className="plist">
      <img src={image} alt="" loading="lazy" />
      <div>
        <h2 className="h3">{title}</h2>
        <ul>
          {items.map((t) => (
            <li key={t}>
              <Icon name={iconFor(t)} />
              {t}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

export function Amenities({ items }: { items: Villa["amenities"] }) {
  if (!items.length) return null;
  const groups = [...new Set(items.map((a) => a.group))];
  return (
    <section className="amen" aria-labelledby="am-title">
      <h2 id="am-title" className="h3">What’s included</h2>
      {groups.map((g) => (
        <div key={g} className="amen__group">
          <div className="amen__banner">
            <img src={BANNERS[g] ?? "/images/4.jpeg"} alt="" loading="lazy" />
            <h3>{g}</h3>
          </div>
          <ul className="amen__cards">
            {items.filter((a) => a.group === g).map((a) => (
              <li key={a.name}>
                <Icon name={iconFor(a.name, a.icon)} size={28} />
                <strong>{a.name}</strong>
                {a.description && <p>{a.description}</p>}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}

export function RatingChart({ reviews }: { reviews: Review[] }) {
  if (!reviews.length) return null;
  const avg = reviews.reduce((a, r) => a + r.rating, 0) / reviews.length;
  return (
    <div className="chart">
      <div className="chart__score">
        <strong>{avg.toFixed(1)}</strong>
        <StarRow value={Math.round(avg)} />
        <span>{reviews.length} {reviews.length === 1 ? "review" : "reviews"}</span>
      </div>
      <ul>
        {[5, 4, 3, 2, 1].map((n) => {
          const c = reviews.filter((r) => r.rating === n).length;
          return (
            <li key={n}>
              <span>{n} star</span>
              <meter min={0} max={reviews.length} value={c} aria-label={`${c} reviews with ${n} stars`} />
              <span>{c}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
