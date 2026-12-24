"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { Landscape } from "./Landscape";
import type { PlateVariant } from "@/lib/types";

type Item = {
  id: string;
  label: string;
  title: string;
  text: string;
  details: string[];
  variant: PlateVariant;
  seed: number;
};

const ITEMS: Item[] = [
  {
    id: "golf",
    label: "Golf",
    title: "Eighteen holes that follow the old orchard lines",
    text: "The course was cut around the trees rather than through them. Walk it with a caddie at dawn or take a cart after lunch. The first tee is a short stroll from most villas.",
    details: ["Tee times held for villa guests", "Short-game green beside the clubhouse", "Lessons with the head professional"],
    variant: "noon",
    seed: 14,
  },
  {
    id: "spa",
    label: "Spa",
    title: "A quiet building at the edge of the meadow",
    text: "Treatment rooms face the grass, and the heated pools stay open until the stars are out. Phones stay in a basket at the door.",
    details: ["Heated indoor and outdoor pools", "Treatments from 50 minutes", "Couples' suite with a private garden"],
    variant: "mist",
    seed: 33,
  },
  {
    id: "table",
    label: "Table",
    title: "Dinner starts in the kitchen garden",
    text: "The kitchen cooks from what the estate grows and raises. Eat in the dining room, at the chef's counter, or have the table set on your own porch.",
    details: ["Breakfast delivered to your villa", "Chef's counter, eight seats a night", "Cellar of small-producer wines"],
    variant: "dusk",
    seed: 52,
  },
  {
    id: "trails",
    label: "Trails",
    title: "Forty miles of paths, none of them crowded",
    text: "Marked routes run from short creek loops to a full day on the ridge. Borrow a trail map and a picnic from the stable, or ask a guide to join you.",
    details: ["Guided sunrise ridge walk", "Fly-fishing on the creek", "Bicycles and e-bikes at every villa"],
    variant: "dawn",
    seed: 71,
  },
];

/** Which activity photo stands for each tab. */
export type TabPhotos = Partial<Record<string, string | null>>;

export function EstateTabs({ photos = {} }: { photos?: TabPhotos }) {
  const [active, setActive] = useState(0);
  const refs = useRef<(HTMLButtonElement | null)[]>([]);

  const onKey = (e: React.KeyboardEvent, i: number) => {
    const n = ITEMS.length;
    const next = e.key === "ArrowRight" ? (i + 1) % n : e.key === "ArrowLeft" ? (i - 1 + n) % n : null;
    if (next == null) return;
    e.preventDefault();
    setActive(next);
    refs.current[next]?.focus();
  };

  const item = ITEMS[active];

  return (
    <div className="estate">
      <div className="estate__tabs" role="tablist" aria-label="On the estate">
        {ITEMS.map((t, i) => (
          <button
            key={t.id}
            ref={(el) => {
              refs.current[i] = el;
            }}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={i === active}
            aria-controls={`panel-${t.id}`}
            tabIndex={i === active ? 0 : -1}
            className="estate__tab"
            onClick={() => setActive(i)}
            onKeyDown={(e) => onKey(e, i)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div
        role="tabpanel"
        id={`panel-${item.id}`}
        aria-labelledby={`tab-${item.id}`}
        className="estate__panel"
        key={item.id}
      >
        <div className="estate__plate">
          {photos[item.id] ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={photos[item.id]!} alt={item.title} />
          ) : (
            <Landscape variant={item.variant} seed={item.seed} house={item.id !== "spa"} />
          )}
        </div>
        <div className="estate__copy">
          <h3 className="estate__title">{item.title}</h3>
          <p>{item.text}</p>
          <ul className="estate__list">
            {item.details.map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ul>
          <Link href={`/experiences#${item.id}`} className="btn btn--secondary estate__more">
            See every detail
          </Link>
        </div>
      </div>
    </div>
  );
}
