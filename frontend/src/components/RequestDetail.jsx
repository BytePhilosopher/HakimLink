import { Link } from "react-router-dom";
import { birr, km } from "../lib/app.jsx";

/** One line explaining where a request stands. */
export default function RequestDetail({ request: r }) {
  switch (r.status) {
    case "waiting":
      return <span>Number <strong>{r.queue_position}</strong> in the queue</span>;
    case "booked":
      return (
        <span>
          <Link to={`/doctors/${r.doctor.license}`} className="font-semibold text-brand-700 hover:underline">{r.doctor.name}</Link>
          {" · "}{r.doctor.town}, {km(r.distance_km)} · <strong>{birr(r.fee_etb)}</strong>
          {r.rating_given && <span className="block text-xs text-slate-500">You rated {r.rating_given} ★</span>}
        </span>
      );
    case "not matched":
      return (
        <span>
          {r.reason}
          {r.suggestion && (
            <span className="block text-xs text-slate-600">
              Suggestion: {r.suggestion.doctor} is free from {r.suggestion.from}.
            </span>
          )}
        </span>
      );
    case "withdrawn":
      return <span className="text-slate-500">Cancelled before it was processed</span>;
    default:
      return <span className="text-slate-500">The booking was cancelled</span>;
  }
}
