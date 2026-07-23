import { NavLink } from "react-router-dom";

const links = [
  { to: "/", label: "Tasks", end: true },
  { to: "/leaderboard", label: "Leaderboard" },
  { to: "/head-to-head", label: "Head-to-Head" },
];

export default function Navbar({ mode }) {
  return (
    <nav className="nav">
      <div className="nav-inner">
        <NavLink to="/" className="brand">
          <span className="dot" /> Model Eval Benchmark
        </NavLink>
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            end={l.end}
            className={({ isActive }) => "link" + (isActive ? " active" : "")}
          >
            {l.label}
          </NavLink>
        ))}
        {mode && (
          <span
            className={"mode-pill " + (mode === "mock" ? "mock" : mode === "live" ? "live" : "")}
            title={
              mode === "mock"
                ? "No API keys set — deterministic offline responses"
                : "Live model APIs in use"
            }
          >
            {mode} mode
          </span>
        )}
      </div>
    </nav>
  );
}
