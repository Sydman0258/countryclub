"use client";

import Link from "next/link";
import { useEffect } from "react";

/** A way forward when something breaks: say what happened and what to do next (Peak-End Rule). */
export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <main id="main" className="page wrap empty empty--page">
      <h1 className="h2">That page didn’t load</h1>
      <p>It’s on our side, and nothing you did. Try again, or start from the full collection.</p>
      <div className="empty__actions">
        <button type="button" className="btn btn--primary" onClick={() => retry()}>
          Try again
        </button>
        <Link href="/villas" className="btn btn--secondary">
          Browse villas
        </Link>
      </div>
    </main>
  );
}
