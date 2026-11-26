import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertCircle, Menu, PlusCircle } from "lucide-react";
import Sidebar from "../components/Sidebar";
import SummaryCards from "../components/SummaryCards";
import MessageInput from "../components/MessageInput";
import TaskList from "../components/TaskList";
import EditTaskModal from "../components/EditTaskModal";
import {
  checkHealth,
  deleteTask,
  extractApiError,
  extractTasks,
  fetchTasks,
  updateTask,
  updateTaskStatus,
} from "../services/api";

export default function Dashboard() {
  const [tasks, setTasks] = useState([]);
  const [tasksLoading, setTasksLoading] = useState(true);
  const [tasksError, setTasksError] = useState("");

  const [activeView, setActiveView] = useState("dashboard");
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [messageInput, setMessageInput] = useState("");
  const [extracting, setExtracting] = useState(false);
  const [inputValidationError, setInputValidationError] = useState("");
  const [extractApiErrorMsg, setExtractApiErrorMsg] = useState("");
  const [extractionNotice, setExtractionNotice] = useState(null);

  const [editingTask, setEditingTask] = useState(null);
  const [savingEdit, setSavingEdit] = useState(false);
  const [busyTaskId, setBusyTaskId] = useState(null);

  const [health, setHealth] = useState(null);
  const [healthLoading, setHealthLoading] = useState(false);

  const loadTasks = useCallback(async () => {
    setTasksLoading(true);
    setTasksError("");
    try {
      const data = await fetchTasks();
      setTasks(Array.isArray(data) ? data : []);
    } catch (error) {
      setTasksError(
        extractApiError(error, "Unable to load tasks from the backend server.")
      );
    } finally {
      setTasksLoading(false);
    }
  }, []);

  const loadHealth = useCallback(async () => {
    setHealthLoading(true);
    try {
      const data = await checkHealth();
      setHealth(data);
    } catch {
      setHealth({
        status: "degraded",
        ollama_reachable: false,
        model: "qwen2.5:3b",
        model_available: false,
      });
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTasks();
    loadHealth();
  }, [loadTasks, loadHealth]);

  const counts = useMemo(() => {
    const total = tasks.length;
    const pending = tasks.filter((t) => t.status === "Pending").length;
    const completed = tasks.filter((t) => t.status === "Completed").length;
    const high = tasks.filter((t) => t.priority === "High").length;
    return { total, pending, completed, high };
  }, [tasks]);

  const filteredTasks = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    return tasks.filter((task) => {
      if (activeView === "pending" && task.status !== "Pending") return false;
      if (activeView === "completed" && task.status !== "Completed") return false;
      if (activeView === "high" && task.priority !== "High") return false;
      if (categoryFilter !== "All" && task.category !== categoryFilter) return false;
      if (query) {
        const haystack = [
          task.title,
          task.description,
          task.assigned_to || "",
          task.source_text || "",
          task.category,
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(query)) return false;
      }
      return true;
    });
  }, [tasks, activeView, categoryFilter, searchQuery]);

  async function handleAnalyzeMessages() {
    const trimmed = messageInput.trim();
    setExtractionNotice(null);
    setExtractApiErrorMsg("");

    if (!trimmed) {
      setInputValidationError(
        "Please paste or enter a message before running task extraction."
      );
      return;
    }

    setInputValidationError("");
    setExtracting(true);
    try {
      const response = await extractTasks(trimmed);
      const extracted = Array.isArray(response?.tasks) ? response.tasks : [];

      if (extracted.length > 0) {
        setTasks((prev) => [...extracted, ...prev]);
        setExtractionNotice({
          count: extracted.length,
          text: `Extracted and saved ${extracted.length} actionable ${
            extracted.length === 1 ? "task" : "tasks"
          } to your workspace.`,
        });
      } else {
        setExtractionNotice({
          count: 0,
          text: "No actionable tasks were found in that message. No tasks were created.",
        });
      }
    } catch (error) {
      setExtractApiErrorMsg(
        extractApiError(
          error,
          "Failed to extract tasks. Check that the backend and Ollama are running."
        )
      );
    } finally {
      setExtracting(false);
    }
  }

  function handleClearInput() {
    setMessageInput("");
    setInputValidationError("");
    setExtractApiErrorMsg("");
    setExtractionNotice(null);
  }

  async function handleToggleTaskStatus(task) {
    const nextStatus = task.status === "Completed" ? "Pending" : "Completed";
    setBusyTaskId(task.id);
    setTasksError("");
    try {
      const updated = await updateTaskStatus(task.id, nextStatus);
      setTasks((prev) => prev.map((item) => (item.id === task.id ? updated : item)));
    } catch (error) {
      setTasksError(extractApiError(error, "Failed to update task status."));
    } finally {
      setBusyTaskId(null);
    }
  }

  async function handleSaveEditedTask(taskId, payload) {
    setSavingEdit(true);
    setTasksError("");
    try {
      const updated = await updateTask(taskId, payload);
      setTasks((prev) => prev.map((item) => (item.id === taskId ? updated : item)));
      setEditingTask(null);
    } catch (error) {
      setTasksError(extractApiError(error, "Failed to save task changes."));
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleDeleteTask(taskId) {
    setBusyTaskId(taskId);
    setTasksError("");
    try {
      await deleteTask(taskId);
      setTasks((prev) => prev.filter((item) => item.id !== taskId));
    } catch (error) {
      setTasksError(extractApiError(error, "Failed to delete task."));
    } finally {
      setBusyTaskId(null);
    }
  }

  return (
    <div className="app-shell">
      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        counts={counts}
        health={health}
        healthLoading={healthLoading}
        onRefreshHealth={loadHealth}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <main className="main-content">
        <header className="top-header">
          <div className="header-left">
            <button
              type="button"
              className="icon-btn mobile-menu-btn"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={20} />
            </button>
            <div>
              <h1 className="page-title">Welcome to TaskPilot AI</h1>
              <p className="page-subtitle">
                Turn unstructured messages into validated, trackable tasks powered by local AI.
              </p>
            </div>
          </div>

          {activeView !== "dashboard" && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setActiveView("dashboard")}
            >
              <PlusCircle size={16} />
              <span>Extract New Tasks</span>
            </button>
          )}
        </header>

        <SummaryCards
          counts={counts}
          activeView={activeView}
          onSelectView={setActiveView}
        />

        {activeView === "dashboard" && (
          <MessageInput
            message={messageInput}
            onMessageChange={(val) => {
              setMessageInput(val);
              if (inputValidationError) setInputValidationError("");
            }}
            onAnalyze={handleAnalyzeMessages}
            onClear={handleClearInput}
            loading={extracting}
            validationError={inputValidationError}
            apiError={extractApiErrorMsg}
            extractionNotice={extractionNotice}
          />
        )}

        {tasksError && (
          <div className="alert alert-error" role="alert">
            <AlertCircle size={16} />
            <span>{tasksError}</span>
          </div>
        )}

        <TaskList
          tasks={filteredTasks}
          loading={tasksLoading}
          activeView={activeView}
          onSelectView={setActiveView}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          categoryFilter={categoryFilter}
          onCategoryChange={setCategoryFilter}
          onToggleStatus={handleToggleTaskStatus}
          onEdit={(task) => setEditingTask(task)}
          onDelete={handleDeleteTask}
          busyTaskId={busyTaskId}
        />
      </main>

      <EditTaskModal
        task={editingTask}
        onClose={() => !savingEdit && setEditingTask(null)}
        onSave={handleSaveEditedTask}
        saving={savingEdit}
      />
    </div>
  );
}
