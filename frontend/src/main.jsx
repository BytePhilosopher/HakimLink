import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import "./index.css";

import Layout from "./components/Layout.jsx";
import { Loading } from "./components/ui.jsx";
import { AppProvider, NotificationsProvider, ToastProvider, useApp } from "./lib/app.jsx";
import Account from "./pages/Account.jsx";
import DoctorHome from "./pages/DoctorHome.jsx";
import DoctorProfile from "./pages/DoctorProfile.jsx";
import DoctorSignup from "./pages/DoctorSignup.jsx";
import FindDoctors from "./pages/FindDoctors.jsx";
import Home from "./pages/Home.jsx";
import Login from "./pages/Login.jsx";
import MyRequests from "./pages/MyRequests.jsx";
import NewRequest from "./pages/NewRequest.jsx";
import NotFound from "./pages/NotFound.jsx";
import Signup from "./pages/Signup.jsx";
import Activity from "./pages/admin/Activity.jsx";
import Dashboard from "./pages/admin/Dashboard.jsx";
import DoctorForm from "./pages/admin/DoctorForm.jsx";
import DoctorSignups from "./pages/admin/DoctorSignups.jsx";
import Doctors from "./pages/admin/Doctors.jsx";
import Requests from "./pages/admin/Requests.jsx";
import Users from "./pages/admin/Users.jsx";

/** Only logged-in people (of the given role) get past this. */
function Guard({ role, children }) {
  const { user } = useApp();
  const location = useLocation();
  if (user === undefined) return <Loading />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  const home = user.is_admin ? "/admin" : user.is_doctor ? "/doctor" : "/";
  if (role === "admin" && !user.is_admin) return <Navigate to={home} replace />;
  if (role === "doctor" && !user.is_doctor) return <Navigate to={home} replace />;
  if (role === "user" && (user.is_admin || user.is_doctor)) return <Navigate to={home} replace />;
  return children;
}

/** Doctors don't browse the doctor list; they may only open their own profile. */
function NotForDoctors({ ownProfile = false, children }) {
  const { user } = useApp();
  const { license } = useParams();
  if (user?.is_doctor && !(ownProfile && license?.toUpperCase() === user.license)) return <Navigate to="/doctor" replace />;
  return children;
}

function PublicOnly({ children }) {
  const { user } = useApp();
  if (user === undefined) return <Loading />;
  if (user) return <Navigate to={user.is_admin ? "/admin" : user.is_doctor ? "/doctor" : "/"} replace />;
  return children;
}

function App() {
  const { user } = useApp();
  if (user === undefined) return <Loading />;
  return (
    <Routes>
      <Route path="/login" element={<PublicOnly><Login /></PublicOnly>} />
      <Route path="/signup" element={<PublicOnly><Signup /></PublicOnly>} />
      <Route path="/signup/doctor" element={<PublicOnly><DoctorSignup /></PublicOnly>} />
      <Route element={<Guard><Layout /></Guard>}>
        <Route index element={<Guard role="user"><Home /></Guard>} />
        <Route path="doctors" element={<NotForDoctors><FindDoctors /></NotForDoctors>} />
        <Route path="doctors/:license" element={<NotForDoctors ownProfile><DoctorProfile /></NotForDoctors>} />
        <Route path="requests" element={<Guard role="user"><MyRequests /></Guard>} />
        <Route path="requests/new" element={<Guard role="user"><NewRequest /></Guard>} />
        <Route path="account" element={<Account />} />
        <Route path="doctor" element={<Guard role="doctor"><DoctorHome /></Guard>} />
        <Route path="admin" element={<Guard role="admin"><Dashboard /></Guard>} />
        <Route path="admin/requests" element={<Guard role="admin"><Requests /></Guard>} />
        <Route path="admin/doctors" element={<Guard role="admin"><Doctors /></Guard>} />
        <Route path="admin/doctors/:license/edit" element={<Guard role="admin"><DoctorForm /></Guard>} />
        <Route path="admin/doctor-signups" element={<Guard role="admin"><DoctorSignups /></Guard>} />
        <Route path="admin/activity" element={<Guard role="admin"><Activity /></Guard>} />
        <Route path="admin/users" element={<Guard role="admin"><Users /></Guard>} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <AppProvider>
          <NotificationsProvider>
            <App />
          </NotificationsProvider>
        </AppProvider>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
);
