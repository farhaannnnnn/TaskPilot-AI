import { useState } from "react";
import {
  Calendar,
  Check,
  CheckCircle2,
  Circle,
  Pencil,
  Quote,
  Tag,
  Trash2,
  User,
} from "lucide-react";

function formatDeadline(deadlineStr) {
  if (!deadlineStr) return "No deadline";
  const parts = deadlineStr.split("-");
  if (parts.length !== 3) return deadlineStr;
  const dateObj = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
  if (Number.isNaN(dateObj.getTime())) return deadlineStr;
  return dateObj.toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function getDeadlineState(deadlineStr, status) {
  if (!deadlineStr || status === "Completed") return "normal";
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const [year, month, day] = deadlineStr.split("-").map(Number);
  const due = new Date(year, month - 1, day);
  if (due < today) return "overdue";
  if (due.getTime() === today.getTime()) return "today";
  return "normal";
}

export default function TaskCard({
  task,
  onToggleStatus,
  onEdit,
  onDelete,
  busyTaskId,
}) {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const isCompleted = task.status === "Completed";
  const isBusy = busyTaskId === task.id;
  const deadlineState = getDeadlineState(task.deadline, task.status);

  const priorityClass = `priority-${task.priority.toLowerCase()}`;

  return (
    <article className={`task-card ${isCompleted ? "task-card-completed" : ""}`}>
      <div className="task-card-top">
        <div className="task-title-row">
          <button
            type="button"
            className={`status-toggle-icon ${isCompleted ? "checked" : ""}`}
            onClick={() => onToggleStatus(task)}
            disabled={isBusy}
            aria-label={isCompleted ? "Mark task as pending" : "Mark task as completed"}
            title={isCompleted ? "Mark as Pending" : "Mark as Completed"}
          >
            {isCompleted ? <CheckCircle2 size={20} /> : <Circle size={20} />}
          </button>

          <div className="task-title-wrap">
            <h3 className={`task-title ${isCompleted ? "task-title-done" : ""}`}>
              {task.title}
            </h3>
            <div className="task-badges">
              <span className={`badge ${priorityClass}`}>{task.priority}</span>
              <span className="badge badge-category">
                <Tag size={11} />
                <span>{task.category}</span>
              </span>
              <span
                className={`badge ${
                  isCompleted ? "badge-status-done" : "badge-status-pending"
                }`}
              >
                {task.status}
              </span>
            </div>
          </div>
        </div>
      </div>

      <p className="task-description">{task.description}</p>

      <div className="task-meta-grid">
        <div className="meta-chip">
          <User size={14} />
          <span>{task.assigned_to || "Unassigned"}</span>
        </div>
        <div className={`meta-chip meta-deadline-${deadlineState}`}>
          <Calendar size={14} />
          <span>{formatDeadline(task.deadline)}</span>
        </div>
      </div>

      {task.source_text && (
        <div className="task-source-quote">
          <Quote size={13} />
          <span>&ldquo;{task.source_text}&rdquo;</span>
        </div>
      )}

      <div className="task-card-actions">
        <button
          type="button"
          className="btn btn-sm btn-outline"
          onClick={() => onToggleStatus(task)}
          disabled={isBusy}
        >
          <Check size={14} />
          <span>{isCompleted ? "Mark Pending" : "Complete"}</span>
        </button>

        <button
          type="button"
          className="btn btn-sm btn-outline"
          onClick={() => onEdit(task)}
          disabled={isBusy}
        >
          <Pencil size={14} />
          <span>Edit</span>
        </button>

        {confirmDelete ? (
          <div className="delete-confirm-group">
            <button
              type="button"
              className="btn btn-sm btn-danger"
              onClick={() => onDelete(task.id)}
              disabled={isBusy}
            >
              Confirm Delete
            </button>
            <button
              type="button"
              className="btn btn-sm btn-ghost"
              onClick={() => setConfirmDelete(false)}
              disabled={isBusy}
            >
              Cancel
            </button>
          </div>
        ) : (
          <button
            type="button"
            className="btn btn-sm btn-outline-danger"
            onClick={() => setConfirmDelete(true)}
            disabled={isBusy}
          >
            <Trash2 size={14} />
            <span>Delete</span>
          </button>
        )}
      </div>
    </article>
  );
}
