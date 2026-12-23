export type PlateVariant = "dawn" | "noon" | "dusk" | "night" | "mist";

export type Villa = {
  slug: string;
  name: string;
  type: string;
  location: string;
  tagline: string;
  description: string;
  pricePerNight: number;
  maxGuests: number;
  bedrooms: number;
  bathrooms: number;
  /** Short selling points the host wrote (the API's `features`) and quick facts (`key_facts`). */
  highlights: string[];
  facts: string[];
  amenities: { name: string; group: string; icon?: string; description?: string }[];
  images: { url: string; alt: string; caption?: string }[];
  rating: number | null;
  reviewCount: number;
  featured: boolean;
  /** false when the host has paused bookings for this home */
  bookable: boolean;
  /** drives the illustrated plate shown when a villa has no photograph */
  plate: { variant: PlateVariant; seed: number };
};

export type Review = {
  id: number | string;
  villa: string;
  author: string;
  rating: number;
  title: string;
  comment: string;
  createdAt: string;
};

export type Quote = {
  available: boolean | null;
  nights: number;
  total: number | null;
  message?: string;
};

export type Booking = {
  id: number | string;
  villaSlug: string;
  villaName: string;
  checkIn: string;
  checkOut: string;
  guests: number;
  total: number | null;
  status: string;
  nights: number;
  requests: string;
  createdAt: string;
  location: string;
  image: string;
};

export type User = { email: string; firstName: string; lastName: string; phone: string; birthday: string; photo: string };
