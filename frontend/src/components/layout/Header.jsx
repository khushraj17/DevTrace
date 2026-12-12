import { Sun, Moon } from "lucide-react";
import "./Header.css";


function Header({ theme, toggleTheme }) {
  return (
    <header className="app-header">
      <div className="breadcrumb">
        <span>Workspace</span>
        <span className="breadcrumb-separator">/</span>
        <strong>Overview</strong>
      </div>

      <button
        className="theme-toggle"
        onClick={toggleTheme}
        aria-label="Toggle theme"
      >
        {theme === "dark" ? (
          <Sun size={18} />
        ) : (
          <Moon size={18} />
        )}
        <span>{theme === "dark" ? "Light" : "Dark"} mode</span>
      </button>
    </header>
  );
}

export default Header;