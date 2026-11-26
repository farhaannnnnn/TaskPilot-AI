import { useEffect, useState } from "react";
import { AlertCircle, Loader2, Save, X } from "lucide-react";

const PRIORITIES = ["High", "Medium", "Low"];
const CATEGORIES = ["Assignment", "Project", "Meeting", "Work", "Personal", "Other"];
const STATUSES = ["Pending", "Completed"];

export default function EditTaskModal({ task, onClose, onSave, saving }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assignedTo, setAssignedTo] = useState("");
  const [deadline, setDeadline] = useState("");
  const [priority, setPriority] = useState("Medium");
  const [category, setCategory] = useState("Other");
  const [status, setStatus] = useState("Pending");
  const [formError, setFormError] = useState("");

  useEffect(() => {
    if (!task) return;
    setTitle(task.title || "");
    setDescription(task.description || "");
    setAssignedTo(task.assigned_to || "");
    setDeadline(task.deadline || "");
    setPriority(task.priority || "Medium");
    setCategory(task.category || "Other");
    setStatus(task.status || "Pending");
    setFormError("");
  }, [task]);

  if (!task) return null;

  function handleSubmit(event) {
    event.preventDefault();
    const trimmedTitle = title.trim();
    const trimmedDesc = description.trim();
    if (!trimmedTitle) {
      setFormError("Task title cannot be empty.");
      return;
    }
    if (!trimmedDesc) {
      setFormError("Task description cannot be empty.");
      return;
    }

    setFormError("");
    onSave(task.id, {
      title: trimmedTitle,
      description: trimmedDesc,
      assigned_to: assignedTo.trim() || null,
      deadline: deadline || null,
      priority,
      category,
      status,
    });
  }

  return (
    <div
      className="modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-labelledby="edit-modal-title"
    >
      <div className="modal-card">
        <div className="modal-header">
          <h2 id="edit-modal-title" className="modal-title">
            Edit Task
          </h2>
          <button
            type="button"
            className="icon-btn"
            onClick={onClose}
            disabled={saving}
            aria-label="Close edit modal"
          >
            <X size={18} />
          </button>
        </div>

        <form className="modal-form" onSubmit={handleSubmit}>
          <div className="form-field">
            <label htmlFor="edit-title">Title</label>
            <input
              id="edit-title"
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              maxLength={255}
              disabled={saving}
            />
          </div>

          <div className="form-field">
            <label htmlFor="edit-description">Description</label>
            <textarea
              id="edit-description"
              rows={3}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              disabled={saving}
            />
          </div>

          <div className="form-row-2">
            <div className="form-field">
              <label htmlFor="edit-assigned">Assigned Person</label>
              <input
                id="edit-assigned"
                type="text"
                placeholder="Unassigned"
                value={assignedTo}
                onChange={(event) => setAssignedTo(event.target.value)}
                maxLength={120}
                disabled={saving}
              />
            </div>

            <div className="form-field">
              <label htmlFor="edit-deadline">Deadline</label>
              <div className="deadline-input-row">
                <input
                  id="edit-deadline"
                  type="date"
                  value={deadline}
                  onChange={(event) => setDeadline(event.target.value)}
                  disabled={saving}
                />
                {deadline && (
                  <button
                    type="button"
                    className="btn btn-sm btn-ghost"
                    onClick={() => setDeadline("")}
                    disabled={saving}
                  >
                    Clear
                  </button>
                )}
              </div>
            </div>
          </div>

          <div className="form-row-3">
            <div className="form-field">
              <label htmlFor="edit-priority">Priority</label>
              <select
                id="edit-priority"
                value={priority}
                onChange={(event) => setPriority(event.target.value)}
                disabled={saving}
              >
                {PRIORITIES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="edit-category">Category</label>
              <select
                id="edit-category"
                value={category}
                onChange={(event) => setCategory(event.target.value)}
                disabled={saving}
              >
                {CATEGORIES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="edit-status">Status</label>
              <select
                id="edit-status"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
                disabled={saving}
              >
                {STATUSES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {formError && (
            <div className="alert alert-error" role="alert">
              <AlertCircle size={15} />
              <span>{formError}</span>
            </div>
          )}

          <div className="modal-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onClose}
              disabled={saving}
            >
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? (
                <>
                  <Loader2 size={15} className="spin" />
                  <span>Saving...</span>
                </>
              ) : (
                <>
                  <Save size={15} />
                  <span>Save Changes</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
