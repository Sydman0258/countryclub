"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, cancelBooking, getMyBookings } from "@/lib/api";
import { money, nightsBetween, prettyDate, today } from "@/lib/format";
import type { Booking } from "@/lib/types";
import { ReviewForm } from "./ReviewForm";
import { useAuth } from "./AuthProvider";
import { Landscape } from "./Landscape";

const STATUS: Record<string, string> = {
  pending: "Awaiting confirmation",
  confirmed: "Confirmed",
  completed: "Completed",
  cancelled: "Cancelled",
  canceled: "Cancelled",
};

const STEPS = ["Requested", "Confirmed", "Completed"];
const STAGE: Record<string, number> = { pending: 0, confirmed: 1, completed: 2 };

/** One plain sentence saying what happens next, so nobody has to work it out. */
function nextStep(b: Booking, now: string) {
  if (b.status.startsWith("cancel")) return "This stay is cancelled. Nothing else to do.";
  if (b.status === "completed") return "Hope you had a lovely time. Tell others how it went.";
  if (b.checkOut < now) return "These dates have passed. Contact us if something looks wrong.";
  if (b.status === "pending") return "Nothing to do. We’re checking your dates and will confirm.";
  if (b.checkIn > now) {
    const days = nightsBetween(now, b.checkIn);
    return `You’re all set. ${days} ${days === 1 ? "day" : "days"} to go.`;
  }
  return "Enjoy your stay.";
}

const isLive = (b: Booking) => b.status === "pending" || b.status === "confirmed";

export function StaysView() {
  const { user, ready } = useAuth();
  const fresh = useSearchParams().get("new");
  const [list, setList] = useState<Booking[] | null>(null);
  const [error, setError] = useState("");
  const [asking, setAsking] = useState<Booking["id"] | null>(null);
  const [busy, setBusy] = useState<Booking["id"] | null>(null);

  useEffect(() => {
    if (!user) return;
    getMyBookings()
      .then(setList)
      .catch(() => setError("We couldn’t load your stays. Refresh to try again."));
  }, [user]);

  const cancel = async (b: Booking) => {
    setBusy(b.id);
    setError("");
    try {
      await cancelBooking(b.id);
      setList((l) => l?.map((x) => (x.id === b.id ? { ...x, status: "cancelled" } : x)) ?? l);
      setAsking(null);
    } catch (e) {
      // The server's own reason is the useful one ("cannot be cancelled once the stay has started").
      setError(e instanceof ApiError && e.message ? e.message : "That reservation can’t be cancelled online. Please contact us.");
    } finally {
      setBusy(null);
    }
  };

  if (!ready) return <div className="wrap stays"><div className="sk sk--w60" /></div>;

  if (!user)
    return (
      <div className="wrap stays">
        <div className="empty">
          <h1 className="h3">Sign in to see your stays</h1>
          <p>Your reservations live in your account.</p>
          <Link className="btn btn--primary" href="/signin?next=/stays">
            Sign in
          </Link>
        </div>
      </div>
    );

  const justBooked = fresh ? list?.find((b) => String(b.id) === fresh) : undefined;

  // Chunk the list: what is coming first, what is over second (Miller's Law).
  const now = today();
  const upcoming = (list ?? []).filter((b) => isLive(b) && b.checkOut >= now).sort((a, c) => a.checkIn.localeCompare(c.checkIn));
  const past = (list ?? []).filter((b) => !upcoming.includes(b)).sort((a, c) => c.checkIn.localeCompare(a.checkIn));

  const row = (b: Booking) => {
    // The server refuses a guest's cancellation once check-in day has arrived, so only offer it before then.
    const canCancel = isLive(b) && b.checkIn > now;
    const nights = nightsBetween(b.checkIn, b.checkOut);
    const stage = STAGE[b.status];
    return (
      <li key={b.id} className="trip">
        <Link href={`/villas/${b.villaSlug}`} className="trip__photo" tabIndex={-1} aria-hidden="true">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={b.image} alt="" loading="lazy" onError={(e) => (e.currentTarget.style.visibility = "hidden")} />
        </Link>
        <div className="trip__body">
          <div className="trip__head">
            <h3 className="stay__name">
              <Link href={`/villas/${b.villaSlug}`}>{b.villaName}</Link>
            </h3>
            <span className={`pill pill--${b.status}`}>{STATUS[b.status] ?? b.status}</span>
          </div>
          <p className="trip__next">{nextStep(b, now)}</p>

          {stage !== undefined && (
            <ol className="trip__steps">
              {STEPS.map((label, n) => (
                <li key={label} data-done={n <= stage} aria-current={n === stage ? "step" : undefined}>
                  {label}
                </li>
              ))}
            </ol>
          )}

          <dl className="trip__facts">
            <div>
              <dt>Arrive</dt>
              <dd>{prettyDate(b.checkIn)}</dd>
            </div>
            <div>
              <dt>Leave</dt>
              <dd>{prettyDate(b.checkOut)}</dd>
            </div>
            <div>
              <dt>Stay</dt>
              <dd>
                {nights} {nights === 1 ? "night" : "nights"}, {b.guests} {b.guests === 1 ? "guest" : "guests"}
              </dd>
            </div>
            {b.total != null && (
              <div>
                <dt>Total</dt>
                <dd>{money(b.total)}</dd>
              </div>
            )}
          </dl>
          {b.requests && <p className="stays__extra">Your request: {b.requests}</p>}

          <div className="trip__actions">
            {isLive(b) && b.checkOut >= now ? (
              <Link href="/experiences" className="btn btn--primary">
                See things to do
              </Link>
            ) : (
              <Link href={`/villas/${b.villaSlug}`} className="btn btn--primary">
                Book this villa again
              </Link>
            )}
            {isLive(b) && b.checkOut >= now && (
              <Link href={`/villas/${b.villaSlug}`} className="btn btn--secondary">
                View villa
              </Link>
            )}
            {canCancel &&
              (asking === b.id ? (
                <span className="stay__confirm">
                  Cancel this stay?
                  <button type="button" className="btn btn--danger btn--sm" disabled={busy === b.id} onClick={() => cancel(b)}>
                    {busy === b.id ? "Cancelling…" : "Yes, cancel it"}
                  </button>
                  <button type="button" className="btn btn--secondary btn--sm" onClick={() => setAsking(null)}>
                    Keep it
                  </button>
                </span>
              ) : (
                <button type="button" className="textlink textlink--btn" onClick={() => setAsking(b.id)}>
                  Cancel stay
                </button>
              ))}
          </div>
          {b.status === "completed" && <ReviewForm slug={b.villaSlug} />}
        </div>
      </li>
    );
  };

  return (
    <div className="stays">
      {justBooked && (
        <section className="celebrate" aria-labelledby="cel-title">
          <Landscape variant="dawn" seed={justBooked.villaSlug.length + 20} grain />
          <div className="wrap celebrate__in">
            <h1 id="cel-title" className="celebrate__title">
              See you at {justBooked.villaName}
            </h1>
            <p className="celebrate__lede">
              {prettyDate(justBooked.checkIn, { weekday: "long", month: "long", day: "numeric" })} to{" "}
              {prettyDate(justBooked.checkOut, { weekday: "long", month: "long", day: "numeric" })}.
              Our team will confirm your reservation shortly, and we’ll email you at {user.email}.
            </p>
            <Link href="/experiences" className="btn btn--primary">
              Plan your days on the estate
            </Link>
          </div>
        </section>
      )}

      <div className="wrap stays__in">
        {!justBooked && <h1 className="h1">Your stays</h1>}
        {justBooked && <h2 className="h2">All your stays</h2>}
        {error && (
          <p className="form__error" role="alert">
            {error}
          </p>
        )}

        {list == null && !error && <div className="sk sk--w60" />}

        {list && list.length === 0 && (
          <div className="empty">
            <h2 className="h3">No stays yet</h2>
            <p>When you reserve a villa it will appear here.</p>
            <Link className="btn btn--primary" href="/villas">
              Choose a villa
            </Link>
          </div>
        )}

        {upcoming.length > 0 && (
          <section aria-labelledby="up-title">
            <h2 id="up-title" className="h3 stays__h">
              Coming up
            </h2>
            <ul className="stays__list">{upcoming.map(row)}</ul>
          </section>
        )}

        {past.length > 0 && (
          <section aria-labelledby="past-title">
            <h2 id="past-title" className="h3 stays__h">
              Past and cancelled
            </h2>
            <ul className="stays__list">{past.map(row)}</ul>
          </section>
        )}
      </div>
    </div>
  );
}
