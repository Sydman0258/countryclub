import Link from "next/link";
import { EstateTabs } from "@/components/EstateTabs";
import { Landscape } from "@/components/Landscape";
import { HeroVideo } from "@/components/HeroVideo";
import { Parallax } from "@/components/Parallax";
import { SearchBar } from "@/components/SearchBar";
import { StarRow } from "@/components/Stars";
import { VillaCard } from "@/components/VillaCard";
import { getReviews, getVillas } from "@/lib/api";
import { photoFor } from "@/lib/photos";

export const revalidate = 60;

export default async function Home() {
  const [{ villas }, reviews] = await Promise.all([getVillas(), getReviews()]);
  const featured = (villas.some((v) => v.featured) ? villas.filter((v) => v.featured) : villas).slice(0, 3);
  const [lead, ...rest] = reviews.filter((r) => r.rating >= 4);
  const quotes = rest.slice(0, 2);

  return (
    <main id="main">
      {/* Hero: looping estate video, with the booking bar in the familiar place (Jakob's Law) */}
      <section className="hero" aria-labelledby="hero-title">
        <HeroVideo mp4="/video/hero.mp4" webm="/video/hero.webm">
          <Parallax className="hero__still">
            <Landscape variant="dusk" seed={19} grain sunAt={[1180, 430]} label="Illustrated view of villas on a hillside at dusk" />
          </Parallax>
        </HeroVideo>
        <div className="hero__shade" aria-hidden="true" />
        <div className="wrap hero__in">
          <h1 id="hero-title" className="hero__title">
            Find Your Own Extraordinary.
          </h1>
          <p className="hero__lede">
            Private villas on four hundred acres of orchard and ridge, each with its own porch, fireplace and view. Golf, spa and a kitchen garden are a short walk away.
          </p>
          <SearchBar />
        </div>
      </section>

      {/* Intro */}
      <section id="about" className="intro wrap">
        <p className="intro__big">
          Every villa has its own porch, its own fire and its own view of the land. Nothing is shared except the quiet.
        </p>
        <div className="intro__side">
          <p>
            Arrive to a lit fireplace and a full kitchen. Ask your host for anything else: a tee time, a trail guide, a table
            on the porch. Most requests are answered in minutes.
          </p>
          <Link href="/villas" className="textlink">
            Browse all villas
          </Link>
        </div>
      </section>

      {/* Featured: one lead villa and two supporting, so the eye has a place to start (Von Restorff) */}
      <section className="band wrap" aria-labelledby="stay-title">
        <div className="band__head">
          <h2 id="stay-title" className="h2">
            Where you’ll stay
          </h2>
          <Link href="/villas" className="btn btn--secondary">
            See all villas
          </Link>
        </div>
        <div className="featured">
          {featured[0] && <VillaCard villa={featured[0]} size="lg" />}
          <div className="featured__rest">
            {featured.slice(1).map((v) => (
              <VillaCard key={v.slug} villa={v} />
            ))}
          </div>
        </div>
      </section>

      {/* Collections: four clear choices, each opening a filtered catalogue (Hick's Law) */}
      <section className="band wrap" aria-labelledby="col-title">
        <div className="band__head">
          <h2 id="col-title" className="h2">Choose by what matters to you</h2>
        </div>
        <ul className="cols">
          {[
            ["pool", "A pool of your own", 5],
            ["fireplace", "Evenings by the fire", 8],
            ["chef", "A chef at your table", 2],
            ["trail", "Trails from the door", 3],
          ].map(([key, label, img]) => (
            <li key={key}>
              <Link href={`/villas?feature=${key}`} className="col">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={`/images/${img}.jpeg`} alt="" loading="lazy" />
                <span>{label}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      {/* The estate: chunked into four tabs rather than one long list (Miller's + Hick's) */}
      <section id="estate" className="estate-sec" aria-labelledby="estate-title">
        <div className="wrap">
          <h2 id="estate-title" className="h2 h2--light">
            Four reasons to leave the porch
          </h2>
          <EstateTabs
            photos={{ golf: photoFor("round"), spa: photoFor("pools"), table: photoFor("counter"), trails: photoFor("sunrise") }}
          />
        </div>
      </section>

      {/* Guests */}
      {lead && (
        <section id="guests" className="guests wrap" aria-labelledby="guests-title">
          <h2 id="guests-title" className="h2">
            What guests tell us afterwards
          </h2>
          <div className="guests__grid">
            <figure className="guests__lead">
              <StarRow value={lead.rating} />
              <blockquote>{lead.comment}</blockquote>
              <figcaption>
                {lead.author}, verified stay
              </figcaption>
            </figure>
            <div className="guests__more">
              {quotes.map((r) => (
                <figure key={r.id} className="guests__q">
                  <StarRow value={r.rating} />
                  <blockquote>{r.comment}</blockquote>
                  <figcaption>
                    {r.author}, verified stay
                  </figcaption>
                </figure>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Closing band */}
      <section className="closing" aria-labelledby="closing-title">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/images/villapageimage.jpeg" alt="" loading="lazy" className="closing__scene closing__photo" />
        <div className="wrap closing__in">
          <h2 id="closing-title" className="closing__title">
            Pick your dates and see which villas are open
          </h2>
          <Link href="/villas" className="btn btn--primary btn--lg">
            Check availability
          </Link>
        </div>
      </section>
    </main>
  );
}
