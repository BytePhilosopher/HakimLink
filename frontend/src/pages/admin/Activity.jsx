import { Badge, Card, Empty, Loading, LoadError, PageHeader } from "../../components/ui.jsx";
import { useApi } from "../../lib/app.jsx";

export default function Activity() {
  const { data, error, loading } = useApi("/admin/activity");
  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;
  return (
    <>
      <PageHeader title="Activity log"
        subtitle="Newest first. A bounded doubly linked list keeps the latest 100 events: adding at the head and dropping the oldest are both O(1)." />
      <Card>
        {data.events.length ? (
          <ul className="divide-y divide-slate-100">
            {data.events.map((e, i) => (
              <li key={i} className="flex items-start gap-3 py-2.5 text-sm">
                <Badge tone={e.kind}>{e.kind}</Badge>
                <span className="text-slate-700">{e.text}</span>
              </li>
            ))}
          </ul>
        ) : <Empty>No bookings, cancellations or removals yet.</Empty>}
      </Card>
    </>
  );
}
