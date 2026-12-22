import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Button, ButtonLink, Card, Empty, Loading, PageHeader, Rating, Table, VerifiedBadge } from "../components/ui.jsx";
import { get } from "../lib/api.js";
import { birr, km, useApp } from "../lib/app.jsx";

export default function FindDoctors() {
  const { user, meta } = useApp();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const specialty = params.get("specialty") ?? "";
  const q = params.get("q") ?? "";
  const town = params.get("town") || user.town || "Addis Ababa";

  const [text, setText] = useState(q);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setText(q);
    if (!specialty && !q) {
      setResult(null);
      setError(null);
      return;
    }
    const query = new URLSearchParams({ town, ...(q ? { q } : { specialty }) });
    setLoading(true);
    get(`/doctors?${query}`)
      .then((data) => {
        if (data.exact) navigate(`/doctors/${data.exact}`, { replace: true });
        else {
          setResult(data);
          setError(null);
        }
      })
      .catch((err) => {
        setResult(null);
        setError(err);
      })
      .finally(() => setLoading(false));
  }, [specialty, q, town, navigate]);

  const search = (event) => {
    event.preventDefault();
    setParams(text.trim() ? { q: text.trim(), town } : { town });
  };

  return (
    <>
      <PageHeader title="Find a doctor"
        subtitle="Choose a specialty to see doctors nearest to you, or search by name or license number." />

      <Card className="mb-6">
        <form onSubmit={search} className="grid gap-4 md:grid-cols-[2fr_1fr_auto] md:items-end" noValidate>
          <div className="space-y-1.5">
            <label htmlFor="q" className="block text-sm font-semibold text-slate-700">Name or license number</label>
            <input id="q" type="search" className={`input ${error?.errors?.q ? "input-error" : ""}`} value={text}
              onChange={(e) => setText(e.target.value)} placeholder="e.g. Selam, or MOH-2019-04517" />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="town" className="block text-sm font-semibold text-slate-700">Distance from</label>
            <select id="town" className="input" value={town}
              onChange={(e) => setParams({ ...Object.fromEntries(params), town: e.target.value })}>
              {meta.towns.map((t) => <option key={t}>{t}</option>)}
            </select>
          </div>
          <Button type="submit">Search</Button>
        </form>
        {error && <p className="mt-3 text-sm font-medium text-red-600">{Object.values(error.errors ?? {})[0] ?? error.message}</p>}
      </Card>

      {loading ? (
        <Loading />
      ) : result ? (
        <Card padded={false} title={result.title}
          action={<Link to={`/doctors?town=${encodeURIComponent(town)}`} className="text-sm font-semibold text-brand-700 hover:underline">All specialties</Link>}>
          {result.results.length ? (
            <Table head={["Doctor", "Specialty", "Town", "Road distance", "Rating", "Rate", "License", ""]}>
              {result.results.map((d) => (
                <tr key={d.license} className="hover:bg-slate-50">
                  <td className="td">
                    <Link to={`/doctors/${d.license}`} className="font-semibold text-brand-700 hover:underline">{d.name}</Link>
                    <div className="text-xs text-slate-500">{d.languages.join(", ")}</div>
                  </td>
                  <td className="td">{d.specialty}</td>
                  <td className="td">{d.town}</td>
                  <td className="td whitespace-nowrap">{km(d.distance_km)}</td>
                  <td className="td"><Rating value={d.rating} /></td>
                  <td className="td whitespace-nowrap">{birr(d.rate)}/hr</td>
                  <td className="td"><VerifiedBadge verified={d.verified} /></td>
                  <td className="td text-right">
                    {!user.is_admin && d.verified && (
                      <ButtonLink variant="secondary" size="sm" to={`/requests/new?specialty=${encodeURIComponent(d.specialty)}`}>Request</ButtonLink>
                    )}
                  </td>
                </tr>
              ))}
            </Table>
          ) : (
            <Empty>No doctors found. Try another name or specialty.</Empty>
          )}
        </Card>
      ) : (
        <>
          <h2 className="mb-3 text-base font-semibold text-slate-900">Specialties</h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {Object.entries(meta.specialties).map(([name, n]) => (
              <Link key={name} to={`/doctors?specialty=${encodeURIComponent(name)}&town=${encodeURIComponent(town)}`}
                className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-brand-500">
                <div className="font-semibold text-slate-800">{name}</div>
                <div className="text-xs text-slate-500">{n} doctor{n === 1 ? "" : "s"}</div>
              </Link>
            ))}
          </div>
        </>
      )}
    </>
  );
}
