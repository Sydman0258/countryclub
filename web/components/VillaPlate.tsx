"use client";

import { useEffect, useRef, useState } from "react";
import type { Villa } from "@/lib/types";
import { Landscape } from "./Landscape";

/** A home's photograph. If the photo cannot load (offline, blocked, removed), the illustrated plate
 *  takes its place, so a card is never an empty box. */
export function VillaPlate({ villa, grain = false, index = 0 }: { villa: Villa; grain?: boolean; index?: number }) {
  const photo = villa.images[index];
  const [failed, setFailed] = useState(false);
  const ref = useRef<HTMLImageElement>(null);

  // The image may have failed before React attached onError (server-rendered HTML), so check once on mount too.
  useEffect(() => {
    const img = ref.current;
    if (img && img.complete && img.naturalWidth === 0) setFailed(true);
  }, []);

  if (photo && !failed) {
    return (
      // eslint-disable-next-line @next/next/no-img-element
      <img
        ref={ref}
        className="plate__img"
        src={photo.url}
        alt={photo.alt || villa.name}
        loading={index === 0 && grain ? "eager" : "lazy"}
        decoding="async"
        onError={() => setFailed(true)}
      />
    );
  }
  return <Landscape variant={villa.plate.variant} seed={villa.plate.seed} grain={grain} />;
}
