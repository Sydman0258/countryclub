import type { Metadata } from "next";
import Link from "next/link";
import { Landscape } from "@/components/Landscape";
import { EFFORT, GROUPS, SAMPLE_DETAILS, type Activity } from "@/lib/experiences";
import { money } from "@/lib/format";
import { photoFor, photographers } from "@/lib/photos";

export const metadata: Metadata = {
  title: "Experiences",
  description: "Everything to do on the estate: times, prices, effort and how to ask.",
};

const price = (a: Activity) => (a.price ? money(a.price) : "Included");

function Card({ a }: { a: Activity }) {
  const facts = [
    ["Effort", EFFORT[a.effort]],
    ["Price", price(a)],
    ["When", a.when],
    ["How long", a.takes],
    ["Where", a.where],
  ];

  const photo = photoFor(a.id);

  return (
    <article id={a.id} className="act">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {photo && <img className="act__photo" src={photo} alt={a.name} loading="lazy" />}
      <h3 className="act__name">{a.name}</h3>
      <p>{a.summary}</p>
      <dl className="act__facts">
        {facts.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <h4>What happens</h4>
      <ol className="act__steps">
        {a.happens.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ol>
      <h4>Bring</h4>
      <p>{a.bring}</p>
      <h4>Good to know</h4>
      <p>{a.know}</p>
      <p className="act__ask">
        <strong>To get it:</strong> {a.ask}
      </p>
    </article>
  );
}

export default function Experiences() {
  const lazy = GROUPS.flatMap((g) => g.items).filter((a) => a.effort === 1);

  const credits = photographers();

  return (
    <main id="main" className="page">
      <div className="wrap xp">
        <h1 className="h1">Everything to do here</h1>
        <p className="xp__lede">It’s all on this one page. Tap a button to jump, or just keep scrolling.</p>
        {SAMPLE_DETAILS && (
          <p className="xp__note">Times and prices are examples. Please confirm them with your host.</p>
        )}

        <section aria-labelledby="lazy-title" className="xp__lazy">
          <h2 id="lazy-title" className="h3">
            Feeling lazy? Start here
          </h2>
          <ul className="xp__chips">
            {lazy.map((a) => (
              <li key={a.id}>
                <a className="btn btn--secondary btn--sm" href={`#${a.id}`}>
                  {a.name}
                </a>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <nav className="xp__jump" aria-label="Jump to a section">
        <ul className="wrap">
          {GROUPS.map((g) => (
            <li key={g.id}>
              <a href={`#${g.id}`}>{g.label}</a>
            </li>
          ))}
          <li>
            <Link href="/stays">My stays</Link>
          </li>
        </ul>
      </nav>

      <div className="wrap xp">
        {GROUPS.map((g) => (
          <section key={g.id} id={g.id} aria-labelledby={`${g.id}-title`} className="xp__group">
            {!g.items.some((a) => photoFor(a.id)) && (
              <div className="xp__banner">
                <Landscape variant={g.variant} seed={g.seed} />
              </div>
            )}
            <h2 id={`${g.id}-title`} className="h2">
              {g.title}
            </h2>
            <div className="xp__grid">
              {g.items.map((a) => (
                <Card key={a.id} a={a} />
              ))}
            </div>
          </section>
        ))}
        {credits.length > 0 && (
          <p className="muted">
            Photos by {credits.join(", ")} on <a href="https://www.pexels.com">Pexels</a>.
          </p>
        )}
      </div>
    </main>
  );
}
