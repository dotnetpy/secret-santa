import { Route, Routes } from "react-router";

import LanguagePicker from "./components/LanguagePicker.tsx";
import Snow from "./components/Snow.tsx";
import Home from "./pages/Home.tsx";

export default function App() {
  return (
    <div className="relative min-h-screen">
      <Snow />
      <header className="relative z-10 flex justify-end p-4">
        <LanguagePicker />
      </header>
      <main className="relative z-10 mx-auto max-w-md px-4">
        <Routes>
          <Route path="*" element={<Home />} />
        </Routes>
      </main>
    </div>
  );
}
