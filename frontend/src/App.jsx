import { useState } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";

import AppLayout from "./components/layout/AppLayout";
import Home from "./pages/Home";
import Chat from "./pages/Chat";

function App() {
  const [theme, setTheme] = useState("dark");

  const toggleTheme = () => {
    setTheme((current) =>
      current === "dark" ? "light" : "dark"
    );
  };

  return (
    <div data-theme={theme}>
      <BrowserRouter>
        <Routes>
          <Route
            element={
              <AppLayout
                theme={theme}
                toggleTheme={toggleTheme}
              />
            }
          >
            <Route path="/" element={<Home />} />
            <Route path="/chat" element={<Chat />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;