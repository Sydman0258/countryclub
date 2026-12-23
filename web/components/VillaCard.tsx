import Link from "next/link";
import { money } from "@/lib/format";
import type { Villa } from "@/lib/types";
import { Icon } from "./Icon";
import { Rating } from "./Stars";
import { VillaPlate } from "./VillaPlate";

export function VillaCard({
  villa,
  size = "md",
  query = "",
}: {
  villa: Villa;
  size?: "lg" | "md";
  query?: string;
}) {
  return (
    <Link href={`/villas/${villa.slug}${query}`} className={`vc vc--${size}`}>
      <div className="vc__plate">
        <VillaPlate villa={villa} />
        {villa.featured && <span className="vc__flag">Featured</span>}
        {!villa.bookable && <span className="vc__flag vc__flag--off">Bookings paused</span>}
      </div>
      <div className="vc__body">
        <div className="vc__top">
          <h3 className="vc__name">{villa.name}</h3>
          <Rating value={villa.rating} count={villa.reviewCount} />
        </div>
        <p className="vc__tag">{villa.tagline}</p>
        <p className="vc__meta">
          <span>{villa.type}</span>
          <span><Icon name="bed" size={18} />{villa.bedrooms} bed</span>
          <span><Icon name="bath" size={18} />{villa.bathrooms} bath</span>
          <span><Icon name="guests" size={18} />{villa.maxGuests} guests</span>
        </p>
        {villa.location && <p className="vc__meta"><span><Icon name="pin" size={18} />{villa.location}</span></p>}
        <p className="vc__price">
          <strong>{money(villa.pricePerNight)}</strong> a night
        </p>
      </div>
    </Link>
  );
}

export function VillaCardSkeleton() {
  return (
    <div className="vc vc--md vc--skeleton" aria-hidden="true">
      <div className="vc__plate" />
      <div className="vc__body">
        <div className="sk sk--w60" />
        <div className="sk" />
        <div className="sk sk--w40" />
      </div>
    </div>
  );
}
