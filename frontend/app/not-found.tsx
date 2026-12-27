import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto grid max-w-xl justify-items-start gap-4 px-4 py-20">
      <h1 className="text-3xl font-semibold">Page not found</h1>
      <p className="text-muted">The page you were looking for doesn&apos;t exist.</p>
      <Link className="font-medium text-primary underline" href="/">
        Go home
      </Link>
    </div>
  );
}
