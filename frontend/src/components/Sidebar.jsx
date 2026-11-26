import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Cpu,
  LayoutDashboard,
  ListTodo,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "all", label: "All Tasks", icon: ListTodo, countKey: "total" },
  { id: "pending", label: "Pending", icon: Clock, countKey: "pending" },
  { id: "completed", label: "Completed", icon: CheckCircle2, countKey: "completed" },
  { id: "high", label: "High Priority", icon: AlertTriangle, countKey: "high" },
];

export default function Sidebar({
  activeView,
  onSelectView,
  counts,
  health,
  healthLoading,
  onRefreshHealth,
  mobileOpen,
  onCloseMobile,
}) {
  const isHealthy = health?.status === "ok";

  return (
    <>
      {mobileOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-header">
          <div className="brand">
            <div className="brand-icon">
              <Sparkles size={18} />
            </div>
            <div>
              <div className="brand-name">TaskPilot AI</div>
              <div className="brand-subtitle">Structured Task Workspace</div>
            </div>
          </div>
          <button
            type="button"
            className="icon-btn mobile-close-btn"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Primary navigation">
          <div className="nav-section-label">Views</div>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeView === item.id;
            const badgeCount = item.countKey ? counts[item.countKey] : null;
            return (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${isActive ? "nav-item-active" : ""}`}
                onClick={() => {
                  onSelectView(item.id);
                  onCloseMobile();
                }}
              >
                <span className="nav-item-left">
                  <Icon size={17} />
                  <span>{item.label}</span>
                </span>
                {badgeCount !== null && (
                  <span className={`nav-badge ${isActive ? "nav-badge-active" : ""}`}>
                    {badgeCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="health-card">
            <div className="health-card-top">
              <span className="health-title">
                <Cpu size={14} />
                <span>Local AI Engine</span>
              </span>
              <button
                type="button"
                className="icon-btn"
                onClick={onRefreshHealth}
                disabled={healthLoading}
                title="Refresh backend and Ollama status"
                aria-label="Refresh health status"
              >
                <RefreshCw size={13} className={healthLoading ? "spin" : ""} />
              </button>
            </div>

            <div className="health-status-row">
              <span
                className={`status-dot ${
                  health === null
                    ? "status-dot-unknown"
                    : isHealthy
                      ? "status-dot-ok"
                      : "status-dot-warn"
                }`}
              />
              <span className="health-status-text">
                {health === null
                  ? "Checking connection..."
                  : isHealthy
                    ? `Ready (${health.model})`
                    : health.ollama_reachable
                      ? `Model missing (${health.model})`
                      : "Ollama unreachable"}
              </span>
            </div>
            {health?.timezone && (
              <div className="health-meta">TZ: {health.timezone}</div>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}
