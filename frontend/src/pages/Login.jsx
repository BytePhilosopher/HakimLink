import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Logo } from "../components/Layout.jsx";
import { Button, FormAlert, TextInput } from "../components/ui.jsx";
import { useApp, useToast } from "../lib/app.jsx";

export function AuthShell({ title, subtitle, children, wide = false }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-b from-brand-50 to-slate-50 px-4 py-10">
      <div className="mb-6"><Logo /></div>
      <div className={`w-full ${wide ? "max-w-2xl" : "max-w-md"} rounded-2xl border border-slate-200 bg-white p-8 shadow-sm`}>
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
        <div className="mt-6">{children}</div>
      </div>
    </div>
  );
}

export default function Login() {
  const { login } = useApp();
  const notify = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    if (!form.username.trim() || !form.password) {
      setError({ message: "Enter your username and password." });
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const user = await login(form.username, form.password);
      notify(`Welcome, ${user.name}.`);
      navigate(location.state?.from ?? (user.is_admin ? "/admin" : "/"), { replace: true });
    } catch (err) {
      setError(err);
      setForm((f) => ({ ...f, password: "" }));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Log in" subtitle="Find a licensed doctor near you, by road distance.">
      <form onSubmit={submit} className="space-y-4" noValidate>
        <FormAlert error={error} />
        <TextInput label="Username" name="username" autoComplete="username" autoFocus
          value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
        <TextInput label="Password" name="password" type="password" autoComplete="current-password"
          hint="Passwords are case-sensitive."
          value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <Button type="submit" busy={busy} className="w-full">Log in</Button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        No account yet? <Link to="/signup" className="font-semibold text-brand-700 hover:underline">Create one</Link>, it takes a minute.
      </p>
    </AuthShell>
  );
}
