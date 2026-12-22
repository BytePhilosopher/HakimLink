import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Button, ButtonLink, Card, Empty, Loading, PageHeader, Rating, VerifiedBadge } from "../components/ui.jsx";
import { get } from "../lib/api.js";
import { birr, km, useApp } from "../lib/app.jsx";
import { specialtyHelp } from "../lib/plain.js";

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
        subtitle="Choose the kind of doctor to see who is closest to you, or search for a doctor by name." />

      <Card className="mb-6">
        <form onSubmit={search} className="grid gap-4 md:grid-cols-[2fr_1fr_auto] md:items-end" noValidate>
          <div className="space-y-1.5">
            <label htmlFor="q" className="block text-sm font-semibold text-slate-700">Doctor’s name{user.is_admin ? " or license number" : ""}</label>
            <input id="q" type="search" className={`input ${error?.errors?.q ? "input-error" : ""}`} value={text}
              onChange={(e) => setText(e.target.value)} placeholder={user.is_admin ? "e.g. Selam, or MOH-2019-04517" : "e.g. Selam"} />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="town" className="block text-sm font-semibold text-slate-700">Show distance from</label>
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
            <ul className="grid gap-4 p-5 pt-0 md:grid-cols-2">
              {result.results.map((d) => <DoctorCard key={d.license} doctor={d} isAdmin={user.is_admin} />)}
            </ul>
          ) : (
            <Empty>No doctors found. Try another name or specialty.</Empty>
          )}
        </Card>
      ) : (
        <>
          <h2 className="mb-3 text-base font-semibold text-slate-900">Or choose the kind of doctor</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Object.entries(meta.specialties).map(([name, n]) => (
              <Link key={name} to={`/doctors?specialty=${encodeURIComponent(name)}&town=${encodeURIComponent(town)}`}
                className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-brand-500">
                <div className="font-semibold text-slate-800">{name}</div>
                <div className="text-sm text-slate-600">{specialtyHelp(name) || "Specialist doctors"}</div>
                <div className="mt-1 text-xs text-slate-500">{n} doctor{n === 1 ? "" : "s"}</div>
              </Link>
            ))}
          </div>
        </>
      )}
    </>
  );
}

function DoctorCard({ doctor: d, isAdmin }) {
  return (
    <li className="flex flex-col rounded-xl border border-slate-200 p-4 transition hover:border-brand-400">
      <div className="flex items-start gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand-100 font-bold text-brand-700">
          {d.name.replace("Dr. ", "")[0]}
        </div>
        <div className="min-w-0 flex-1">
          <Link to={`/doctors/${d.license}`} className="font-semibold text-slate-900 hover:text-brand-700 hover:underline">{d.name}</Link>
          <div className="text-sm text-slate-600">{d.specialty}</div>
        </div>
        <VerifiedBadge verified={d.verified} />
      </div>
      <dl className="mt-3 grid grid-cols-[90px_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="text-slate-500">Based in</dt>
        <dd className="text-slate-800">{d.town} <span className="text-slate-500">({d.distance_km === 0 ? "same town" : d.distance_km == null ? "no road" : `${km(d.distance_km)} away`})</span></dd>
        <dt className="text-slate-500">Cost</dt>
        <dd className="text-slate-800">{birr(d.rate)} per hour</dd>
        <dt className="text-slate-500">Rating</dt>
        <dd className="text-slate-800"><Rating value={d.rating} /></dd>
        <dt className="text-slate-500">Speaks</dt>
        <dd className="text-slate-800">{d.languages.join(", ") || "Not listed"}</dd>
        {isAdmin && <><dt className="text-slate-500">License</dt><dd className="text-slate-800">{d.license}</dd></>}
      </dl>
      <div className="mt-4 flex flex-wrap gap-2">
        <ButtonLink variant="secondary" size="sm" to={`/doctors/${d.license}`}>View details</ButtonLink>
        {!isAdmin && d.verified && (
          <ButtonLink size="sm" to={`/requests/new?specialty=${encodeURIComponent(d.specialty)}`}>Request a {d.specialty} doctor</ButtonLink>
        )}
      </div>
    </li>
  );
}
