"use client";

import { useRef, useState } from "react";
import type { Villa } from "@/lib/types";

/** Every photo the API returns, with a full-screen viewer. */
export function Gallery({ images }: { images: Villa["images"] }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [i, setI] = useState(0);
  const step = (d: number) => setI((n) => (n + d + images.length) % images.length);
  const img = images[i];

  return (
    <section className="shots" aria-labelledby="shots-title">
      <h2 id="shots-title" className="h3">Photos ({images.length})</h2>
      <div className="shots__grid">
        {images.map((m, n) => (
          <button key={m.url} type="button" onClick={() => (setI(n), ref.current?.showModal())} aria-label={`Open photo ${n + 1}: ${m.alt}`}>
            <img src={m.url} alt={m.alt} loading="lazy" />
            {m.caption && <span>{m.caption}</span>}
          </button>
        ))}
      </div>
      <dialog
        ref={ref}
        className="viewer"
        aria-label="Photo viewer"
        onKeyDown={(e) => (e.key === "ArrowRight" ? step(1) : e.key === "ArrowLeft" ? step(-1) : undefined)}
      >
        {img && <img src={img.url} alt={img.alt} />}
        <p>{img?.caption ?? img?.alt} ({i + 1} of {images.length})</p>
        <div>
          <button type="button" onClick={() => step(-1)}>Previous</button>
          <button type="button" onClick={() => step(1)}>Next</button>
          <button type="button" onClick={() => ref.current?.close()}>Close</button>
        </div>
      </dialog>
    </section>
  );
}
