import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Button, ButtonLink, Card, Empty, Loading, LoadError, PageHeader, Rating, Table, VerifiedBadge } from "../../components/ui.jsx";
import { birr, useApi } from "../../lib/app.jsx";

export default function Doctors() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const [text, setText] = useState(q);
  const { data, error, loading } = useApi(`/admin/doctors${q ? `?q=${encodeURIComponent(q)}` : ""}`);

  return (
    <>
      <PageHeader title="Doctors" subtitle="Search uses the name and specialty tries; profiles come from the hash table."
        actions={<ButtonLink to="/admin/doctors/new">Register a doctor</ButtonLink>} />
      <Card className="mb-6">
        <form className="flex flex-wrap gap-2" noValidate
          onSubmit={(e) => { e.preventDefault(); setParams(text.trim() ? { q: text.trim() } : {}); }}>
          <input type="search" className={`input flex-1 ${error?.errors?.q ? "input-error" : ""}`} value={text}
            onChange={(e) => setText(e.target.value)} placeholder="Name or specialty prefix, e.g. pedi or selam" aria-label="Search" />
          <Button type="submit">Search</Button>
          {q && <Button type="button" variant="secondary" onClick={() => { setText(""); setParams({}); }}>Clear</Button>}
        </form>
        {error?.errors?.q && <p className="mt-2 text-sm font-medium text-red-600">{error.errors.q}</p>}
      </Card>
      {loading && !data ? <Loading /> : error && !error.errors?.q ? <LoadError error={error} /> : data && (
        <Card padded={false} title={`${data.doctors.length} doctor${data.doctors.length === 1 ? "" : "s"}`}>
          {data.doctors.length ? (
            <Table head={["Doctor", "License", "Specialty", "Town", "Rating", "Rate", "Status", ""]}>
              {data.doctors.map((d) => (
                <tr key={d.license} className="hover:bg-slate-50">
                  <td className="td"><Link to={`/doctors/${d.license}`} className="font-semibold text-brand-700 hover:underline">{d.name}</Link></td>
                  <td className="td whitespace-nowrap text-xs text-slate-500">{d.license}</td>
                  <td className="td">{d.specialty}</td>
                  <td className="td">{d.town}</td>
                  <td className="td"><Rating value={d.rating} /></td>
                  <td className="td whitespace-nowrap">{birr(d.rate)}</td>
                  <td className="td"><VerifiedBadge verified={d.verified} /></td>
                  <td className="td text-right"><ButtonLink variant="secondary" size="sm" to={`/admin/doctors/${d.license}/edit`}>Edit</ButtonLink></td>
                </tr>
              ))}
            </Table>
          ) : <Empty>No doctors found.</Empty>}
        </Card>
      )}
    </>
  );
}
