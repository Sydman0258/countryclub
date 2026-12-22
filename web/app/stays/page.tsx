import type { Metadata } from "next";
import { Suspense } from "react";
import { StaysView } from "@/components/StaysView";

export const metadata: Metadata = { title: "My stays" };

export default function Stays() {
  return (
    <main id="main" className="page">
      <Suspense>
        <StaysView />
      </Suspense>
    </main>
  );
}
