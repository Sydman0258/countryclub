import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main" className="page wrap empty empty--page">
      <h1 className="h2">We couldn’t find that page</h1>
      <p>The villa or page may have moved. Start again from the full collection.</p>
      <Link href="/villas" className="btn btn--primary">
        Browse villas
      </Link>
    </main>
  );
}
