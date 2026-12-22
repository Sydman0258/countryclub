import type { Metadata } from "next";
import { Suspense } from "react";
import { VillaCardSkeleton } from "@/components/VillaCard";
import { VillasBrowser } from "@/components/VillasBrowser";

export const metadata: Metadata = {
  title: "Villas",
  description: "Private villas, cottages and estates on the Country Club grounds.",
};

export default function VillasPage() {
  return (
    <main id="main" className="page">
      <section className="phead phead--photo">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img className="phead__photo" src="/images/villapageimage.jpeg" alt="" width={1344} height={756} fetchPriority="high" />
        <div className="wrap phead__in">
          <h1 className="h1">Choose your villa</h1>
          <p className="phead__lede">Add your dates to see only what’s free. Every price is per night, before tax.</p>
        </div>
      </section>
      <div className="wrap">
        <Suspense
          fallback={
            <div className="grid">
              {[0, 1, 2].map((i) => (
                <VillaCardSkeleton key={i} />
              ))}
            </div>
          }
        >
          <VillasBrowser />
        </Suspense>
      </div>
    </main>
  );
}
