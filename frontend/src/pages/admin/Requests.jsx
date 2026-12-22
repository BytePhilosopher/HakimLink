import { Link, useSearchParams } from "react-router-dom";
import RequestDetail from "../../components/RequestDetail.jsx";
import { Badge, Card, Empty, Loading, LoadError, PageHeader, Table } from "../../components/ui.jsx";
import { useApi, useApp } from "../../lib/app.jsx";

export default function Requests() {
  const { meta } = useApp();
  const [params] = useSearchParams();
  const status = params.get("status") ?? "";
  const { data, error, loading } = useApi(`/admin/requests${status ? `?status=${encodeURIComponent(status)}` : ""}`);

  const filters = [["", "All"], ...Object.entries(meta.statuses)];

  return (
    <>
      <PageHeader title="All requests"
        subtitle={<>Every request ever submitted, newest first, as saved in <code className="rounded bg-slate-100 px-1">data/state.json</code>.</>} />
      <div className="mb-4 flex flex-wrap gap-2">
        {filters.map(([value, label]) => (
          <Link key={value} to={value ? `?status=${encodeURIComponent(value)}` : "?"}
            className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
              status === value ? "bg-brand-600 text-white" : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"}`}>
            {label}
          </Link>
        ))}
      </div>
      {loading && !data ? <Loading /> : error ? <LoadError error={error} /> : (
        <Card padded={false}>
          {data.requests.length ? (
            <Table head={["Request", "When & where", "Urgency", "Requested by", "Status", "Details"]}>
              {data.requests.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="td"><div className="font-semibold">{r.specialty}</div><div className="text-xs text-slate-500">{r.id}</div></td>
                  <td className="td whitespace-nowrap">{r.time}<div className="text-xs text-slate-500">{r.town}</div></td>
                  <td className="td"><Badge tone={r.urgency_label}>{r.urgency_label}</Badge></td>
                  <td className="td text-xs text-slate-600">{r.requested_by}</td>
                  <td className="td"><Badge tone={r.status}>{r.status_label}</Badge></td>
                  <td className="td text-sm"><RequestDetail request={r} /></td>
                </tr>
              ))}
            </Table>
          ) : <Empty>No requests with this status.</Empty>}
        </Card>
      )}
    </>
  );
}
