import { useTranslation } from "react-i18next";
import { Navigate, NavLink, Route, Routes } from "react-router";

import { useAuth } from "./auth.tsx";
import ChristmasMusic from "./components/ChristmasMusic.tsx";
import LanguagePicker from "./components/LanguagePicker.tsx";
import Snow from "./components/Snow.tsx";
import DrawDetail from "./pages/admin/DrawDetail.tsx";
import Draws from "./pages/admin/Draws.tsx";
import People from "./pages/admin/People.tsx";
import Login from "./pages/Login.tsx";
import MyHome from "./pages/MyHome.tsx";

const navClass = ({ isActive }: { isActive: boolean }) =>
  `font-semibold ${isActive ? "text-gold" : "opacity-80 hover:opacity-100"}`;

export default function App() {
  const { t } = useTranslation();
  const { me, logout } = useAuth();

  return (
    <div className="relative min-h-screen">
      <Snow />
      {/* Mounted once, outside the routes, so the song keeps playing across login and page changes. */}
      <ChristmasMusic />
      <header className="relative z-10 flex items-center justify-between gap-4 p-4">
        <nav className="flex items-center gap-4 text-sm">
          {me?.role === "admin" && (
            <>
              <NavLink to="/admin/draws" className={navClass}>
                {t("nav.draws")}
              </NavLink>
              <NavLink to="/admin/people" className={navClass}>
                {t("nav.people")}
              </NavLink>
            </>
          )}
        </nav>
        <div className="flex items-center gap-4">
          <LanguagePicker />
          {me && (
            <button type="button" onClick={() => void logout()} className="text-sm opacity-80 hover:opacity-100">
              {t("nav.logout")}
            </button>
          )}
        </div>
      </header>
      <main className={`relative z-10 mx-auto px-4 pb-28 ${me?.role === "admin" ? "max-w-2xl" : "max-w-md"}`}>
        {me === undefined ? (
          <p className="mt-20 text-center opacity-70">{t("common.loading")}</p>
        ) : me === null ? (
          <Login />
        ) : me.role === "admin" ? (
          <Routes>
            <Route path="/admin/draws" element={<Draws />} />
            <Route path="/admin/draws/:drawId" element={<DrawDetail />} />
            <Route path="/admin/people" element={<People />} />
            <Route path="*" element={<Navigate to="/admin/draws" replace />} />
          </Routes>
        ) : (
          <Routes>
            <Route path="/" element={<MyHome />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        )}
      </main>
    </div>
  );
}
