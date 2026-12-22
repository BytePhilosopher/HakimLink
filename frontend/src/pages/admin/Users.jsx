import { Badge, Card, Loading, LoadError, PageHeader, Table } from "../../components/ui.jsx";
import { useApi } from "../../lib/app.jsx";

export default function Users() {
  const { data, error, loading } = useApi("/admin/users");
  if (loading && !data) return <Loading />;
  if (error) return <LoadError error={error} />;
  return (
    <>
      <PageHeader title="Accounts"
        subtitle={<>{data.users.length} accounts in <code className="rounded bg-slate-100 px-1">data/users.json</code>. Passwords are stored only as salted hashes.</>} />
      <Card padded={false}>
        <Table head={["Username", "Type", "Name", "Town", "Phone", "Since"]}>
          {data.users.map((u) => (
            <tr key={u.username} className="hover:bg-slate-50">
              <td className="td font-semibold">{u.username}</td>
              <td className="td"><Badge tone="role">{u.role_label}</Badge></td>
              <td className="td">{u.name}</td>
              <td className="td">{u.town || "—"}</td>
              <td className="td whitespace-nowrap">{u.phone || "—"}</td>
              <td className="td text-xs text-slate-500">{u.created || "—"}</td>
            </tr>
          ))}
        </Table>
      </Card>
    </>
  );
}
