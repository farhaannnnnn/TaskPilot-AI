import { Inbox, Loader2, Search } from "lucide-react";
import TaskCard from "./TaskCard";

const VIEW_TITLES = {
  dashboard: "Extracted Tasks",
  all: "All Tasks",
  pending: "Pending Tasks",
  completed: "Completed Tasks",
  high: "High Priority Tasks",
};

const CATEGORIES = [
  "All",
  "Assignment",
  "Project",
  "Meeting",
  "Work",
  "Personal",
  "Other",
];

export default function TaskList({
  tasks,
  loading,
  activeView,
  onSelectView,
  searchQuery,
  onSearchChange,
  categoryFilter,
  onCategoryChange,
  onToggleStatus,
  onEdit,
  onDelete,
  busyTaskId,
}) {
  return (
    <section className="task-list-section" aria-label="Task management list">
      <div className="task-list-header">
        <div>
          <h2 className="section-title">
            {VIEW_TITLES[activeView] || "Tasks"}{" "}
            <span className="section-count">({tasks.length})</span>
          </h2>
        </div>

        <div className="task-filters">
          <div className="filter-tabs" role="tablist" aria-label="Task status filter">
            {[
              { id: activeView === "dashboard" ? "dashboard" : "all", label: "All" },
              { id: "pending", label: "Pending" },
              { id: "completed", label: "Completed" },
              { id: "high", label: "High Priority" },
            ].map((tab) => {
              const isActive =
                activeView === tab.id ||
                (tab.label === "All" && (activeView === "dashboard" || activeView === "all"));
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  className={`filter-tab ${isActive ? "filter-tab-active" : ""}`}
                  onClick={() => onSelectView(tab.id)}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          <div className="filter-controls">
            <div className="search-box">
              <Search size={15} />
              <input
                type="text"
                placeholder="Search title, person, notes..."
                value={searchQuery}
                onChange={(event) => onSearchChange(event.target.value)}
                aria-label="Search tasks"
              />
            </div>

            <select
              className="category-select"
              value={categoryFilter}
              onChange={(event) => onCategoryChange(event.target.value)}
              aria-label="Filter by category"
            >
              {CATEGORIES.map((category) => (
                <option key={category} value={category}>
                  {category === "All" ? "All Categories" : category}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="empty-state card">
          <Loader2 size={26} className="spin empty-icon" />
          <p className="empty-title">Loading saved tasks...</p>
        </div>
      ) : tasks.length === 0 ? (
        <div className="empty-state card">
          <Inbox size={28} className="empty-icon" />
          <p className="empty-title">No matching tasks found</p>
          <p className="empty-subtitle">
            {searchQuery || categoryFilter !== "All"
              ? "Try clearing your search or category filter."
              : activeView === "completed"
                ? "Tasks you mark as completed will appear here."
                : activeView === "high"
                  ? "No urgent or high-priority tasks right now."
                  : "Paste a message above and click Analyze Messages to extract tasks."}
          </p>
        </div>
      ) : (
        <div className="task-grid">
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              onToggleStatus={onToggleStatus}
              onEdit={onEdit}
              onDelete={onDelete}
              busyTaskId={busyTaskId}
            />
          ))}
        </div>
      )}
    </section>
  );
}
