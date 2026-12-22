"use client";

import { addDays, today } from "@/lib/format";

export type Stay = { checkIn: string; checkOut: string; guests: number };

/** Dates and guests. Native date inputs keep the familiar OS picker (Jakob's Law) and the
 *  check-out follows the check-in automatically (Tesler's Law). */
export function StayFields({
  value,
  onChange,
  maxGuests = 12,
  idPrefix,
}: {
  value: Stay;
  onChange: (s: Stay) => void;
  maxGuests?: number;
  idPrefix: string;
}) {
  const set = (patch: Partial<Stay>) => {
    const next = { ...value, ...patch };
    if (next.checkIn && (!next.checkOut || next.checkOut <= next.checkIn)) next.checkOut = addDays(next.checkIn, 1);
    onChange(next);
  };

  return (
    <>
      <label className="fld" htmlFor={`${idPrefix}-in`}>
        <span className="fld__l">Check in</span>
        <input
          id={`${idPrefix}-in`}
          type="date"
          min={today()}
          value={value.checkIn}
          onChange={(e) => set({ checkIn: e.target.value })}
        />
      </label>
      <label className="fld" htmlFor={`${idPrefix}-out`}>
        <span className="fld__l">Check out</span>
        <input
          id={`${idPrefix}-out`}
          type="date"
          min={value.checkIn ? addDays(value.checkIn, 1) : today()}
          value={value.checkOut}
          onChange={(e) => set({ checkOut: e.target.value })}
        />
      </label>
      <div className="fld" role="group" aria-labelledby={`${idPrefix}-g`}>
        <span className="fld__l" id={`${idPrefix}-g`}>
          Guests
        </span>
        <div className="stepper">
          <button
            type="button"
            aria-label="Fewer guests"
            disabled={value.guests <= 1}
            onClick={() => set({ guests: Math.max(1, value.guests - 1) })}
          >
            −
          </button>
          <output aria-live="polite">{value.guests}</output>
          <button
            type="button"
            aria-label="More guests"
            disabled={value.guests >= maxGuests}
            onClick={() => set({ guests: Math.min(maxGuests, value.guests + 1) })}
          >
            +
          </button>
        </div>
      </div>
    </>
  );
}
