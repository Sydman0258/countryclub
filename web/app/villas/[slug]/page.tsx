import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { BookingPanel } from "@/components/BookingPanel";
import { Parallax } from "@/components/Parallax";
import { Rating, StarRow } from "@/components/Stars";
import { VillaPlate } from "@/components/VillaPlate";
import { getReviews, getVilla } from "@/lib/api";
import { money, prettyDate } from "@/lib/format";

export const revalidate = 60;

type P = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const { slug } = await params;
  const { villa } = await getVilla(slug);
  return villa ? { title: villa.name, description: villa.tagline } : { title: "Villa not found" };
}

export default async function VillaPage({ params }: P) {
  const { slug } = await params;
  const [{ villa, source }, reviews] = await Promise.all([getVilla(slug), getReviews(slug)]);
  if (!villa) notFound();

  const groups = villa.amenities.reduce<Record<string, string[]>>((acc, a) => {
    (acc[a.group] ||= []).push(a.name);
    return acc;
  }, {});
  const extra = villa.images.slice(1, 5);
  const notes = [...villa.highlights, ...villa.facts];

  const facts = [
    { k: "Sleeps", v: villa.maxGuests },
    { k: "Bedrooms", v: villa.bedrooms },
    { k: "Bathrooms", v: villa.bathrooms },
    { k: "Type", v: villa.type },
  ];

  return (
    <main id="main">
      <section className="vhero">
        <Parallax className="vhero__scene">
          <VillaPlate villa={villa} grain />
        </Parallax>
        <div className="hero__shade" aria-hidden="true" />
        <div className="wrap vhero__in">
          <Link href="/villas" className="back">
            All villas
          </Link>
          <h1 className="h1 h1--light">{villa.name}</h1>
          <p className="vhero__tag">{villa.tagline}</p>
          {villa.location && <p className="vhero__loc">{villa.location}</p>}
          <Rating value={villa.rating} count={villa.reviewCount} />
        </div>
      </section>

      <div className="wrap vbody">
        <article className="vmain">
          <dl className="facts">
            {facts.map((f) => (
              <div key={f.k}>
                <dt>{f.k}</dt>
                <dd>{f.v}</dd>
              </div>
            ))}
          </dl>

          <div className="prose">
            {villa.description.split(/\n{2,}/).map((p, i) => (
              <p key={i}>{p}</p>
            ))}
          </div>

          {notes.length > 0 && (
            <section aria-labelledby="know-title" className="know">
              <h2 id="know-title" className="h3">
                Good to know
              </h2>
              <ul>
                {notes.map((n) => (
                  <li key={n}>{n}</li>
                ))}
              </ul>
            </section>
          )}

          {extra.length > 0 && (
            <div className={`gallery${extra.length % 2 ? " gallery--odd" : ""}`}>
              {extra.map((img, i) => (
                <div key={img.url} className="gallery__item">
                  <VillaPlate villa={villa} index={i + 1} />
                </div>
              ))}
            </div>
          )}

          {Object.keys(groups).length > 0 && (
            <section aria-labelledby="am-title" className="amen">
              <h2 id="am-title" className="h3">
                What’s included
              </h2>
              <div className="amen__groups">
                {Object.entries(groups).map(([g, items]) => (
                  <div key={g}>
                    <h3 className="amen__h">{g}</h3>
                    <ul>
                      {items.map((i) => (
                        <li key={i}>{i}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </section>
          )}

          <section aria-labelledby="rev-title" className="revs">
            <h2 id="rev-title" className="h3">
              Guest reviews
            </h2>
            {reviews.length === 0 ? (
              <p className="muted">No reviews yet. Guests can review {villa.name} after a completed stay.</p>
            ) : (
              <ul className="revs__list">
                {reviews.map((r) => (
                  <li key={r.id}>
                    <StarRow value={r.rating} />
                    {r.title && <h3 className="revs__title">{r.title}</h3>}
                    <p>{r.comment}</p>
                    <p className="revs__by">
                      {r.author}
                      {r.createdAt ? `, ${prettyDate(r.createdAt, { month: "long", year: "numeric" })}` : ""}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </article>

        <aside className="vside" aria-label="Reserve">
          <Suspense fallback={<div className="book" />}>
            <BookingPanel villa={villa} live={source === "api"} />
          </Suspense>
        </aside>
      </div>

      {/* Thumb-reach reserve bar on phones (Fitts's Law) */}
      <div className="stickybar">
        <p>
          <strong>{money(villa.pricePerNight)}</strong> a night
        </p>
        <a href="#reserve" className="btn btn--primary">
          Check dates
        </a>
      </div>
    </main>
  );
}
