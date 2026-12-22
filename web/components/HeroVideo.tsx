"use client";

import { useEffect, useRef, useState } from "react";

type Props = {
  /** Path under /public, e.g. "/video/hero.mp4". A .webm with the same name is offered first when `webm` is set. */
  mp4: string;
  webm?: string;
  /** Painted instantly underneath the video, so the hero is never empty (Doherty Threshold). */
  children: React.ReactNode;
};

/**
 * Full-bleed looping background video, the way Weave Living does it.
 * - The illustrated scene (children) is always painted first; the video fades in once it is actually playing.
 * - Muted, inline and looped, so every browser allows autoplay.
 * - Skipped entirely for people who ask for reduced motion or Save-Data, who keep the still scene.
 */
export function HeroVideo({ mp4, webm, children }: Props) {
  const ref = useRef<HTMLVideoElement>(null);
  const [allowed, setAllowed] = useState(true);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const saveData = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;
    if (reduced || saveData) setAllowed(false);
  }, []);

  useEffect(() => {
    const v = ref.current;
    if (!v || !allowed) return;
    v.muted = true;
    // The browser can start the video from the server HTML before React attaches onPlaying, so check state directly too.
    const sync = () => {
      if (!v.paused && v.readyState >= 3) setReady(true);
    };
    sync();
    v.addEventListener("playing", sync);
    v.play().then(sync, () => undefined); // autoplay blocked (e.g. low-power mode): the still scene stays
    return () => v.removeEventListener("playing", sync);
  }, [allowed]);

  return (
    <>
      <div className="hero__scene">{children}</div>
      {allowed && (
        <video
          ref={ref}
          className={`hero__video${ready ? " is-ready" : ""}`}
          autoPlay
          muted
          loop
          playsInline
          preload="auto"
          aria-hidden="true"
          tabIndex={-1}
          onPlaying={() => setReady(true)}
          onError={() => setAllowed(false)}
        >
          {webm && <source src={webm} type="video/webm" />}
          <source src={mp4} type="video/mp4" />
        </video>
      )}
    </>
  );
}
