
import {
  Workflow,
  Plus,
  MessageSquare,
  Settings,
  PanelLeftClose,
  PanelLeftOpen,
  Code
} from "lucide-react";

import { NavLink } from "react-router-dom";
import "./Sidebar.css";

function Sidebar({ collapsed, onToggle }) {
  return (
    <div
      className={`sidebar-container ${
        collapsed ? "is-collapsed" : ""
      }`}
    >
      <div className="sidebar-top">
        <div className="sidebar-brand">
          <div className="brand-icon">
            <Workflow size={25} />
          </div>

          {!collapsed && <span>DevTrace</span>}
        </div>

        <button
          className="sidebar-toggle"
          onClick={onToggle}
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? (
            <PanelLeftOpen size={19} />
          ) : (
            <PanelLeftClose size={19} />
          )}
        </button>
      </div>

      <nav className="sidebar-nav">

        <NavLink
          to="/"
          end
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
          title="New Analysis"
        >
          <Plus size={21} />
          {!collapsed && <span>New Analysis</span>}
        </NavLink>

        <NavLink
          to="/chat"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
          title="Chat"
        >
          <MessageSquare size={20} />
          {!collapsed && <span>Chat</span>}
        </NavLink>

        <NavLink
          to="/connect"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
          title="Connect Repository"
        >
          <Code size={20} />
          {!collapsed && <span>Connect Repository</span>}
        </NavLink>

      </nav>

      <div className="sidebar-bottom">
        <NavLink
          to="/settings"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
          title="Settings"
        >
          <Settings size={20} />
          {!collapsed && <span>Settings</span>}
        </NavLink>

        {!collapsed && (
          <div className="sidebar-footer">
            <span className="status-dot" />
            <span>DevTrace MVP</span>
            <span className="version">v0.1</span>
          </div>
        )}
      </div>
    </div>
  );
}

export default Sidebar;
