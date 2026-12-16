import { NavLink } from "react-router-dom";

import {
  Workflow,
  LayoutDashboard,
  History,
  KeyRound,
  Database,
} from "lucide-react";

const dataItems = [
  { name: "Credentials", icon: KeyRound, path: "/credentials" },
  { name: "Records", icon: Database, path: "/records" },
];

export default function Sidebar() {
  return (
    <aside className="sidebar">

      <div className="sidebar-brand">
        <Workflow size={29} />

        <div>
          <h2>AutomateFlow</h2>
          <span>AI Automation</span>
        </div>
      </div>

      <div className="sidebar-label">
        WORKSPACE
      </div>

      <nav className="sidebar-nav">

        <NavLink
          to="/dashboard"
          className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`
          }
        >
          <LayoutDashboard size={20} />
          <span>Dashboard</span>
        </NavLink>

        <NavLink to="/workflows" className={({ isActive }) =>
          `nav-item ${isActive ? "active" : ""}`}>
          <Workflow size={20} />
          <span>Workflows</span>
        </NavLink>

        <NavLink to="/runs" className={({ isActive }) =>
          `nav-item ${isActive ? "active" : ""}`}>
          <History size={20} />
          <span>Run History</span>
        </NavLink>

        {dataItems.map(({ name, icon: Icon, path }) => (
          <NavLink key={name} to={path} className={({ isActive }) =>
            `nav-item ${isActive ? "active" : ""}`}>
            <Icon size={20} />
            <span>{name}</span>
          </NavLink>
        ))}

      </nav>

      <div className="sidebar-bottom">
        <span className="status-dot"></span>
        Local workspace
      </div>

    </aside>
  );
}
