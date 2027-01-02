# HakimLink User Guide

HakimLink is a freelance doctor marketplace for Ethiopia that matches patient and clinic requests to the nearest available licensed doctor, serving emergencies first.

---

## 1. Installation

Requires **Python 3** (and **pytest** + **Flask**):

```bash
git clone https://github.com/BytePhilosopher/HakimLink.git
cd HakimLink
pip install -r requirements.txt
```

---

## 2. Starting the Application

You can use either the **Web App** or the **Command-Line Interface (CLI)**. Both share the same saved data (`data/state.json` and `data/users.json`).

### Web App (Recommended)
```bash
python main.py --web
```
Open **http://127.0.0.1:5000** in your browser. Press `Ctrl + C` in the terminal to stop the server.

### Command-Line App (CLI)
```bash
python main.py
```
Press `0` (or `Ctrl + C`) to exit.

---

## 3. Accounts & Logging In

* **Admin account (built-in):**
  * Username: `admin`
  * Password: `hakimlink2026`
  * *(To add another admin or change an admin password: `python -m hakimlink.auth create-admin USERNAME`)*
* **Patient / Clinic / Health Center accounts:**
  * Click **Create an account** (Web) or choose **2) Create an account** (CLI) to sign up with your name, home town, Ethiopian phone number, and password.

---

## 4. Using HakimLink as a Patient / Clinic

1. **Request a Doctor:**
   * Choose the medical **specialty**, **urgency** (`Emergency`, `Urgent`, or `Routine`), **town**, and **time slot** (start and end hour).
   * Review the estimated nearby doctors and fee range, then submit.
2. **Track & Rate (*My requests*):**
   * See whether your request is waiting or booked, which doctor was assigned, the road distance, and the total fee in ETB.
   * Once booked, you can **rate** the doctor (1–5 stars) or **cancel** your request.
3. **Browse Doctors:**
   * Search doctors by name, specialty prefix, or license number.

---

## 5. Using HakimLink as an Admin

* **Match Next Request / Match All:** Processes the highest-urgency waiting request (Emergencies first, then Urgent, then Routine; ties broken by arrival time).
* **Register / Edit / Remove Doctors:** Add new doctors (duplicate license numbers are rejected), update profiles, or remove a doctor.
* **View Schedules & Cancel Bookings:** Inspect any doctor's booked time slots or cancel a booking.
* **Activity Log:** View recent bookings and cancellations (newest first).

---

## 6. Resetting Demo Data

To restore the original sample doctors and requests (while keeping user accounts):

```bash
python main.py --reset
```
*(Or click **Reset demo data** on the Admin Dashboard in the web app.)*
