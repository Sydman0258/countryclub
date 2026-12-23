"use client";

import { useState } from "react";
import { createReview } from "@/lib/api";
import { Icon } from "./Icon";

export function ReviewForm({ slug }: { slug: string }) {
  const [rating, setRating] = useState(5);
  const [msg, setMsg] = useState("");
  const [sent, setSent] = useState(false);

  if (sent) return <p role="status">Thank you. Your review will appear once our team approves it.</p>;

  return (
    <details className="rform">
      <summary>Write a review</summary>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          try {
            await createReview(slug, rating, String(f.get("title")), String(f.get("comment")));
            setSent(true);
          } catch (err) {
            setMsg(err instanceof Error ? err.message : "Your review wasn’t sent. Try again.");
          }
        }}
      >
        <div className="rform__stars">
          {[1, 2, 3, 4, 5].map((n) => (
            <button key={n} type="button" aria-label={`${n} stars`} aria-pressed={n <= rating} onClick={() => setRating(n)}>
              <Icon name="star" size={28} />
            </button>
          ))}
        </div>
        <label className="fld fld--block"><span className="fld__l">Title</span><input name="title" required maxLength={200} /></label>
        <label className="fld fld--block"><span className="fld__l">Your stay</span><textarea name="comment" rows={4} required /></label>
        {msg && <p className="form__error" role="alert">{msg}</p>}
        <button className="btn btn--primary">Send review</button>
      </form>
    </details>
  );
}
