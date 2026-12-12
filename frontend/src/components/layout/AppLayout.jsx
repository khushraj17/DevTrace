
import { useState, useEffect, useRef } from "react";
import { Outlet } from "react-router-dom";

import Sidebar from "./Sidebar";
import "./AppLayout.css";
import Header from "./Header";

function AppLayout({ theme, toggleTheme }) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [sidebarWidth, setSidebarWidth] = useState(270);
  const [isResizing, setIsResizing] = useState(false);

  const sidebarRef = useRef(null);
  const isDragging = useRef(false);

  // Toggle sidebar collapse
  const toggleSidebar = () => {
    setSidebarCollapsed((prev) => !prev);
  };

  // Start resizing
  const startResize = (event) => {
    if (event.button !== 0) return;

    event.preventDefault();

    isDragging.current = true;
    setIsResizing(true);
  };

  // Handle pointer movement and release
  useEffect(() => {
    const handlePointerMove = (event) => {
      if (!isDragging.current || !sidebarRef.current) return;

      const sidebarLeft =
        sidebarRef.current.getBoundingClientRect().left;

      const newWidth = event.clientX - sidebarLeft;

      setSidebarWidth(
        Math.min(420, Math.max(200, newWidth))
      );
    };

    const stopResize = () => {
      if (!isDragging.current) return;

      isDragging.current = false;
      setIsResizing(false);
    };

    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", stopResize);
    window.addEventListener("pointercancel", stopResize);
    window.addEventListener("blur", stopResize);

    return () => {
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", stopResize);
      window.removeEventListener("pointercancel", stopResize);
      window.removeEventListener("blur", stopResize);
    };
  }, []);

  return (
    <div
      className={`app-layout ${isResizing ? "is-resizing" : ""}`}
      style={{
        gridTemplateColumns: `${
          sidebarCollapsed ? 64 : sidebarWidth
        }px minmax(0, 1fr)`,
      }}
    >
     
      <aside className="app-sidebar" ref={sidebarRef}>
        <Sidebar
          collapsed={sidebarCollapsed}
          onToggle={toggleSidebar}
        />

        {!sidebarCollapsed && (
          <div
            className={`sidebar-resize-handle ${
              isResizing ? "resize-mode-active" : ""
            }`}
            onPointerDown={startResize}
            title="Drag to resize sidebar"
          />
        )}

        
      </aside>
      

      <div className="app-main">
        <main className="app-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default AppLayout;
