"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, createBooking, getQuote } from "@/lib/api";
import { defaultStay, money, nightsBetween } from "@/lib/format";
import type { Quote, Villa } from "@/lib/types";
import { useAuth } from "./AuthProvider";
import { StayFields, type Stay } from "./StayFields";

/** `live` is false when the reservation system is offline and we are showing the sample collection. */
export function BookingPanel({ villa, live = true }: { villa: Villa; live?: boolean }) {
  const router = useRouter();
  const params = useSearchParams();
  const { user, ready } = useAuth();

  const [stay, setStay] = useState<Stay>({ checkIn: "", checkOut: "", guests: Math.min(2, villa.maxGuests) });
  const [quote, setQuote] = useState<Quote | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showNote, setShowNote] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  // Dates from the search the guest just made, or a sensible default.
  useEffect(() => {
    const ci = params.get("check_in");
    const co = params.get("check_out");
    const g = Number(params.get("guests"));
    const d = defaultStay();
    setStay({
      checkIn: ci || d.checkIn,
      checkOut: co || (ci ? "" : d.checkOut),
      guests: Math.min(g || 2, villa.maxGuests),
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const valid = stay.checkIn && stay.checkOut && stay.checkOut > stay.checkIn;
  const nights = valid ? nightsBetween(stay.checkIn, stay.checkOut) : 0;

  useEffect(() => {
    if (!valid) return setQuote(null);
    if (!live) {
      // Nothing to ask the server about: show the plain estimate.
      setQuote({ available: null, nights, total: villa.pricePerNight * nights });
      return;
    }
    setLoading(true);
    setError("");
    let current = true;
    const t = setTimeout(() => {
      getQuote(villa, stay.checkIn, stay.checkOut, stay.guests)
        .then((q) => current && setQuote(q))
        .catch((e) => current && (setQuote(null), setError(e instanceof ApiError ? e.message : "We couldn’t check those dates.")))
        .finally(() => current && setLoading(false));
    }, 300);
    return () => {
      current = false;
      clearTimeout(t);
    };
  }, [stay, valid, villa, live, nights]);

  const taken = quote?.available === false;

  const reserve = async () => {
    if (!live) return;
    if (!user) {
      const next = `/villas/${villa.slug}?check_in=${stay.checkIn}&check_out=${stay.checkOut}&guests=${stay.guests}`;
      return router.push(`/signin?next=${encodeURIComponent(next)}`);
    }
    setBusy(true);
    setError("");
    try {
      const b = await createBooking({ slug: villa.slug, ...stay, requests: note });
      router.push(`/stays?new=${b.id}`);
    } catch (e) {
      setError(
        e instanceof ApiError && e.status === 409
          ? "Someone just reserved those dates. Pick another night and try again."
          : e instanceof Error
            ? e.message
            : "Something went wrong. Please try again.",
      );
      setBusy(false);
    }
  };

  return (
    <section className="book" id="reserve" aria-labelledby="book-title">
      <h2 id="book-title" className="book__price">
        <strong>{money(villa.pricePerNight)}</strong> a night
      </h2>

      <div className="book__fields">
        <StayFields value={stay} onChange={setStay} maxGuests={villa.maxGuests} idPrefix="book" />
      </div>

      <div className="book__quote" aria-live="polite">
        {!valid && <p className="book__hint">Choose your dates to see the total.</p>}
        {valid && loading && (
          <div aria-hidden="true">
            <div className="sk sk--w60" />
            <div className="sk sk--w40" />
          </div>
        )}
        {valid && !loading && quote && !taken && (
          <dl className="book__sum">
            <div>
              <dt>
                {money(villa.pricePerNight)} × {quote.nights || nights} {(quote.nights || nights) === 1 ? "night" : "nights"}
              </dt>
              <dd>{money(villa.pricePerNight * (quote.nights || nights))}</dd>
            </div>
            {quote.total != null && (
              <div className="book__total">
                <dt>Total</dt>
                <dd>{money(quote.total)}</dd>
              </div>
            )}
          </dl>
        )}
        {valid && !loading && taken && (
          <p className="book__taken">
            {villa.name} isn’t free on those dates. Try moving by a night or <Link href="/villas">see other villas</Link>.
          </p>
        )}
      </div>

      {showNote ? (
        <label className="fld fld--block" htmlFor="note">
          <span className="fld__l">Special requests</span>
          <textarea id="note" rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Late arrival, celebrations, dietary needs" />
        </label>
      ) : (
        <button type="button" className="textlink textlink--btn" onClick={() => setShowNote(true)}>
          Add a special request
        </button>
      )}

      {error && (
        <p className="form__error" role="alert">
          {error}
        </p>
      )}

      <button
        type="button"
        className="btn btn--primary btn--block btn--lg"
        disabled={!live || !valid || taken || busy || loading}
        onClick={reserve}
      >
        {busy ? "Reserving…" : !live ? "Reservations are paused" : ready && !user ? "Sign in to reserve" : "Reserve these dates"}
      </button>
      <p className="book__fine">
        {live
          ? "Our team confirms each reservation before it’s final. You can cancel before check-in."
          : "We can’t take reservations right now. Check back shortly, or write to stay@countryclub.example."}
      </p>
    </section>
  );
}
