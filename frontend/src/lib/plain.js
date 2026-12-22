// Everyday words for the medical and system terms the app uses.

export const SPECIALTY_HELP = {
  "Cardiology": "Heart and blood pressure",
  "Dermatology": "Skin, hair and nails",
  "Emergency Medicine": "Accidents and sudden serious illness",
  "Family Medicine": "Everyday care for the whole family",
  "General Practice": "Common illness and check-ups",
  "Gynecology": "Women's health",
  "Internal Medicine": "Adult illness and long-term conditions",
  "Neurology": "Brain, nerves and headaches",
  "Obstetrics": "Pregnancy and childbirth",
  "Ophthalmology": "Eyes and sight",
  "Orthopedics": "Bones, joints and injuries",
  "Pediatrics": "Babies and children",
  "Psychiatry": "Mental health",
  "Radiology": "X-rays and scans",
  "Surgery": "Operations",
};

export const specialtyHelp = (name) => SPECIALTY_HELP[name] ?? "";

/** Short, friendly name for a request's status. */
export const STATUS_TEXT = {
  waiting: "Finding a doctor",
  booked: "Doctor booked",
  visited: "Visit done",
  "not matched": "No doctor found",
  withdrawn: "Cancelled by you",
  cancelled: "Booking cancelled",
};

/** "14:30" -> "2:30 pm". */
export function clock(hhmm) {
  const [h, m] = hhmm.split(":").map(Number);
  if (h === 24) return "midnight";
  const suffix = h < 12 ? "am" : "pm";
  const hour = h % 12 === 0 ? 12 : h % 12;
  return `${hour}:${String(m).padStart(2, "0")} ${suffix}`;
}

/** "14:00–15:30" -> "2:00 pm to 3:30 pm". */
export function clockRange(range) {
  const [a, b] = range.split("–");
  return b ? `${clock(a)} to ${clock(b)}` : range;
}

/** Hours as words: 1.5 -> "1 hour 30 minutes". */
export function duration(hours) {
  const h = Math.floor(hours);
  const m = Math.round((hours - h) * 60);
  const parts = [];
  if (h) parts.push(`${h} hour${h === 1 ? "" : "s"}`);
  if (m) parts.push(`${m} minutes`);
  return parts.join(" ");
}

/** Every quarter hour of the day: [{value: "08:15", label: "8:15 am"}]. */
export const TIMES = Array.from({ length: 96 }, (_, i) => {
  const value = `${String(Math.floor(i / 4)).padStart(2, "0")}:${String((i % 4) * 15).padStart(2, "0")}`;
  return { value, label: clock(value) };
});

/** How long a visit can last, 30 minutes to 12 hours. */
export const DURATIONS = [0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12].map((h) => ({ value: String(h), label: duration(h) }));

/** "08:30" + 1.5 hours -> "10:00" (or "24:00" and beyond, which the server rejects with a clear message). */
export function addHours(hhmm, hours) {
  const [h, m] = hhmm.split(":").map(Number);
  const total = h * 60 + m + Math.round(Number(hours) * 60);
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}
