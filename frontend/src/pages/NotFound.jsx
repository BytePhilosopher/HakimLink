import { ButtonLink, Card } from "../components/ui.jsx";

export default function NotFound() {
  return (
    <Card className="mx-auto max-w-md text-center">
      <h1 className="text-2xl font-bold text-slate-900">Page not found</h1>
      <p className="mt-2 text-sm text-slate-500">This page does not exist.</p>
      <ButtonLink to="/" className="mt-5">Go to the start page</ButtonLink>
    </Card>
  );
}
