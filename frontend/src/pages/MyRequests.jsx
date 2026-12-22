import { useState } from "react";
import { Link } from "react-router-dom";
import RequestDetail from "../components/RequestDetail.jsx";
import { Badge, Button, ButtonLink, Card, Empty, Loading, LoadError, PageHeader, Table } from "../components/ui.jsx";
import { post } from "../lib/api.js";
import { useApi, useToast } from "../lib/app.jsx";

function RateForm({ request, onDone }) {
  const notify = useToast();
  const [stars, setStars] = useState("5");
  const [busy, setBusy] = useState(false);
  const rate = async () => {
    setBusy(true);
    try {
      notify((await post(`/requests/${request.id}/rate`, { stars })).message);
      onDone();
    } catch (err) {
      notify(err.errors?.stars ?? err.message, "error");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="flex items-center gap-1.5">
      <select className="input w-auto py-1 text-xs" value={stars} onChange={(e) => setStars(e.target.value)} aria-label="Stars">
        {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} ★</option>)}
      </select>
      <Button variant="secondary" size="sm" busy={busy} onClick={rate}>Rate</Button>
    </div>
  );
}

export default function MyRequests() {
  const { data, error, loading, reload } = useApi("/requests/mine");
  const notify = useToast();
  const [busy, setBusy] = useState(null);

  const cancel = async (r) => {
    if (!window.confirm(`Cancel request ${r.id}?`)) return;
    setBusy(r.id);
    try {
      notify((await post(`/requests/${r.id}/cancel`)).message);
      reload();
    } catch (err) {
      notify(err.message, "error");
    } finally {
      setBusy(null);
    }
  };

  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;

  return (
    <>
      <PageHeader title="My requests"
        subtitle="Newest first. Waiting requests show their place in the queue; booked ones show your doctor and fee."
        actions={<ButtonLink to="/requests/new">Request a doctor</ButtonLink>} />
      <Card padded={false}>
        {data.requests.length ? (
          <Table head={["Request", "When & where", "Urgency", "Status", "Details", ""]}>
            {data.requests.map((r) => (
              <tr key={r.id} className="hover:bg-slate-50">
                <td className="td"><div className="font-semibold">{r.specialty}</div><div className="text-xs text-slate-500">{r.id}</div></td>
                <td className="td whitespace-nowrap">{r.time}<div className="text-xs text-slate-500">{r.town}</div></td>
                <td className="td"><Badge tone={r.urgency_label}>{r.urgency_label}</Badge></td>
                <td className="td"><Badge tone={r.status}>{r.status_label}</Badge></td>
                <td className="td"><RequestDetail request={r} /></td>
                <td className="td">
                  <div className="flex items-center justify-end gap-2">
                    {r.status === "booked" && !r.rating_given && <RateForm request={r} onDone={reload} />}
                    {["waiting", "booked"].includes(r.status) && (
                      <Button variant="ghost" size="sm" busy={busy === r.id} onClick={() => cancel(r)}>Cancel</Button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </Table>
        ) : (
          <Empty>You have no requests yet. <Link to="/requests/new" className="font-semibold text-brand-700">Request a doctor</Link>.</Empty>
        )}
      </Card>
    </>
  );
}
