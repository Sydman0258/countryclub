import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { BookingPanel } from "@/components/BookingPanel";
import { Gallery } from "@/components/Gallery";
import { Icon } from "@/components/Icon";
import { Amenities, PhotoList, RatingChart, StatTiles } from "@/components/VillaDetails";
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

  const img = (n: number) => villa.images[n % villa.images.length].url;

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
          <ul className="badges">
            {villa.location && <li><Icon name="pin" size={16} />{villa.location}</li>}
            <li><Icon name="home" size={16} />{villa.type}</li>
            {villa.featured && <li><Icon name="star" size={16} />Featured</li>}
            <li><Icon name={villa.bookable ? "check" : "service"} size={16} />{villa.bookable ? "Taking bookings" : "Bookings paused"}</li>
          </ul>
          <Rating value={villa.rating} count={villa.reviewCount} />
        </div>
      </section>

      <div className="wrap vbody">
        <article className="vmain">
          <StatTiles villa={villa} />

          <div className="prose">
            {villa.description.split(/\n{2,}/).map((p, i) => (
              <p key={i}>{p}</p>
            ))}
          </div>

          <Gallery images={villa.images} />
          <PhotoList title="Features" items={villa.highlights} image={img(1)} />
          <PhotoList title="Key facts" items={villa.facts} image={img(2)} />
          <Amenities items={villa.amenities} />

          <section aria-labelledby="rev-title" className="revs">
            <h2 id="rev-title" className="h3">
              Guest reviews
            </h2>
            <RatingChart reviews={reviews} />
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
