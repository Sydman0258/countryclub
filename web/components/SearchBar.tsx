"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { defaultStay } from "@/lib/format";
import { StayFields, type Stay } from "./StayFields";

export function SearchBar() {
  const router = useRouter();
  const [stay, setStay] = useState<Stay>({ checkIn: "", checkOut: "", guests: 2 });

  useEffect(() => setStay((s) => ({ ...s, ...defaultStay() })), []);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = new URLSearchParams({ check_in: stay.checkIn, check_out: stay.checkOut, guests: String(stay.guests) });
    router.push(`/villas?${q}`);
  };

  return (
    <form className="search" onSubmit={submit} aria-label="Find a villa">
      <StayFields value={stay} onChange={setStay} idPrefix="hero" />
      <button className="btn btn--primary search__go" type="submit">
        Check availability
      </button>
    </form>
  );
}
