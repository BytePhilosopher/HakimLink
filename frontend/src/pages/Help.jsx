import { useApp } from "../lib/app.jsx";
import { HowItWorks } from "./Home.jsx";

const USER_QUESTIONS = [
  ["How do I get a doctor?",
    "Press “Request a doctor”, answer three short questions (kind of doctor, how urgent, where and when), check the summary and press “Send request”."],
  ["How is my doctor chosen?",
    "HakimLink looks for doctors of the kind you asked for whose license has been checked and who are free at the time you chose. It picks the one closest to you by road. If two are equally close, the better-rated one is chosen."],
  ["Why do I have to wait?",
    "Requests wait in a line and a HakimLink coordinator matches them in order. Emergencies always go first, then urgent requests, then routine ones; within each group, whoever asked first is served first. “My requests” shows your place in line and updates by itself."],
  ["How much will it cost?",
    "The doctor's hourly price times the length of the visit. Before you send a request you see the lowest and highest price it could be; once a doctor is booked you see the exact amount."],
  ["What if no doctor is found?",
    "You will see why (for example, everyone nearby is busy at that time) and, when possible, a doctor who is free a little later. Press “Try again” to send a new request."],
  ["Can I cancel?",
    "Yes. On “My requests”, press “Cancel request” (or “Cancel booking” once a doctor is booked). The doctor's time is freed for someone else."],
  ["What does “License checked” mean?",
    "The doctor's medical license was confirmed with the Ministry of Health. Only these doctors can be booked."],
  ["How do ratings work?",
    "After a visit, tap 1 to 5 stars on the request. Each request can be rated once, and ratings help choose between equally close doctors."],
];

const ADMIN_QUESTIONS = [
  ["How do I match requests?",
    "On the dashboard, press “Match next request” to handle the person at the front of the line, or “Match everyone waiting” to go through the whole line. Each request gets the closest free doctor with a checked license."],
  ["Who is at the front of the line?",
    "The most urgent request. Among requests that are equally urgent, the one that arrived first."],
  ["How do I add or remove a doctor?",
    "Go to Doctors. “Register a doctor” adds one; open a doctor to edit or remove them. Removing a doctor cancels their bookings."],
  ["Is everything saved?",
    "Yes, every change is saved straight away, so nothing is lost when the app is restarted. “Reset demo data” on the dashboard puts the sample doctors and requests back."],
];

const BEHIND_THE_SCENES = [
  ["Hash table", "Finds a doctor, account or request by its ID straight away."],
  ["Trie (prefix tree)", "Lists doctors by specialty and finds doctors as you type part of a name."],
  ["Min-heap (priority queue)", "Keeps the waiting line in order: most urgent first, then earliest."],
  ["Weighted graph + Dijkstra's algorithm", "Works out the shortest road distance between towns."],
  ["AVL interval tree", "Holds each doctor's bookings and checks a new booking does not overlap an existing one."],
  ["Doubly linked list", "Keeps the recent activity log (bookings, cancellations, removals)."],
];

function Faq({ items }) {
  return (
    <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white shadow-sm">
      {items.map(([q, a]) => (
        <details key={q} className="group px-5 py-4">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-semibold text-slate-900">
            {q}
            <span className="text-xl text-brand-600 transition group-open:rotate-45" aria-hidden="true">+</span>
          </summary>
          <p className="mt-2 text-slate-600">{a}</p>
        </details>
      ))}
    </div>
  );
}

export default function Help() {
  const { user } = useApp();
  return (
    <div className="mx-auto max-w-3xl space-y-10">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">How HakimLink works</h1>
        <p className="mt-2 text-lg text-slate-600">
          HakimLink helps patients, clinics and health centers in Ethiopia find a licensed doctor nearby, for a few hours, at a clear price.
        </p>
      </div>

      <section>
        <h2 className="mb-3 text-xl font-semibold text-slate-900">Three steps</h2>
        <HowItWorks />
      </section>

      <section>
        <h2 className="mb-3 text-xl font-semibold text-slate-900">Questions people ask</h2>
        <Faq items={USER_QUESTIONS} />
      </section>

      {user.is_admin && (
        <section>
          <h2 className="mb-3 text-xl font-semibold text-slate-900">For coordinators</h2>
          <Faq items={ADMIN_QUESTIONS} />
        </section>
      )}

      <section>
        <details className="rounded-xl border border-slate-200 bg-slate-50 px-5 py-4">
          <summary className="cursor-pointer font-semibold text-slate-700">Behind the scenes (for the Data Structures course)</summary>
          <p className="mt-3 text-sm text-slate-600">Each part of HakimLink is built on a data structure written from scratch:</p>
          <dl className="mt-3 grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[220px_1fr]">
            {BEHIND_THE_SCENES.map(([name, use]) => (
              <div key={name} className="contents">
                <dt className="font-semibold text-slate-800">{name}</dt>
                <dd className="text-slate-600">{use}</dd>
              </div>
            ))}
          </dl>
        </details>
      </section>
    </div>
  );
}
