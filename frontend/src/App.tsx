import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

type Section = {
  id: number;
  name: string;
  icon: string | null;
  is_active: boolean;
};

type ApiTask = {
  id: number;
  title: string;
  description: string | null;
  section_id: number | null;
  routine_id: number | null;
  priority: "low" | "medium" | "high";
  status: "pending" | "completed" | "missed" | string;
  planned_date: string;
  scheduled_time: string | null;
  created_at: string;
  completed_at: string | null;
  missed_at: string | null;
};

const quotes = [
  "Small steps still move you forward.",
  "You don't need a perfect day. You need a purposeful one.",
  "Discipline is choosing what matters over what feels easy.",
  "Make progress your priority, not perfection.",
  "A little done consistently becomes a lot.",
  "Your future is built by what you do today.",
  "Focus on the next step, not the whole staircase.",
  "You are allowed to grow at your own pace.",
];

function localDateString(date = new Date()) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function formatDate(dateString: string) {
  if (!dateString) return "No date";
  const date = new Date(`${dateString.slice(0, 10)}T00:00:00`);
  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
  });
}

function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function getErrorMessage(error: unknown) {
  return error instanceof Error ? error.message : "Something went wrong.";
}

async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      message = data.detail || message;
    } catch {
      // Keep the fallback message if the response isn't JSON.
    }
    throw new Error(message);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function App() {
  const [sections, setSections] = useState<Section[]>([]);
  const [tasks, setTasks] = useState<ApiTask[]>([]);
  const [activeView, setActiveView] = useState("dashboard");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [busyTaskId, setBusyTaskId] = useState<number | null>(null);
  const [error, setError] = useState("");

  const [showAddTask, setShowAddTask] = useState(false);
  const [newTaskTitle, setNewTaskTitle] = useState("");
  const [newTaskDate, setNewTaskDate] = useState(localDateString());
  const [newTaskDescription, setNewTaskDescription] = useState("");
  const [newTaskPriority, setNewTaskPriority] =
    useState<"low" | "medium" | "high">("medium");
  const [selectedSectionId, setSelectedSectionId] = useState<number | "">("");

  const [quoteIndex, setQuoteIndex] = useState(
    new Date().getDate() % quotes.length,
  );

  const today = localDateString();

  const loadDashboard = async () => {
    setLoading(true);
    setError("");

    try {
      const [sectionData, taskData] = await Promise.all([
        apiRequest<Section[]>("/api/sections/"),
        apiRequest<ApiTask[]>("/api/tasks/"),
      ]);

      setSections(sectionData);
      setTasks(taskData);
      setSelectedSectionId((current) =>
        current !== "" && sectionData.some((section) => section.id === current)
          ? current
          : sectionData[0]?.id ?? "",
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
  }, []);

  const todayTasks = useMemo(
    () => tasks.filter((task) => task.planned_date?.slice(0, 10) === today),
    [tasks, today],
  );

  const upcomingTasks = useMemo(
    () =>
      tasks
        .filter(
          (task) =>
            task.planned_date?.slice(0, 10) > today &&
            task.status === "pending",
        )
        .sort((a, b) => a.planned_date.localeCompare(b.planned_date))
        .slice(0, 5),
    [tasks, today],
  );

  const completedToday = todayTasks.filter(
    (task) => task.status === "completed",
  ).length;

  const pendingToday = todayTasks.filter(
    (task) => task.status === "pending",
  );

  const missedToday = todayTasks.filter((task) => task.status === "missed");

  const progress = todayTasks.length
    ? Math.round((completedToday / todayTasks.length) * 100)
    : 0;

  const completedTasks = tasks.filter(
    (task) => task.status === "completed",
  );

  const activeSection = sections.find(
    (section) => `section-${section.id}` === activeView,
  );

  const sectionTasks = activeSection
    ? tasks.filter((task) => task.section_id === activeSection.id)
    : [];

  const openAddTask = (sectionId?: number) => {
    setSelectedSectionId(sectionId ?? sections[0]?.id ?? "");
    setNewTaskTitle("");
    setNewTaskDescription("");
    setNewTaskDate(today);
    setNewTaskPriority("medium");
    setError("");
    setShowAddTask(true);
  };

  const addTask = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!newTaskTitle.trim() || !newTaskDate || selectedSectionId === "") {
      setError("Please enter a task name, date and section.");
      return;
    }

    setSaving(true);
    setError("");

    try {
      const createdTask = await apiRequest<ApiTask>("/api/tasks/", {
        method: "POST",
        body: JSON.stringify({
          title: newTaskTitle.trim(),
          description: newTaskDescription.trim() || null,
          planned_date: newTaskDate,
          scheduled_time: null,
          section_id: selectedSectionId,
          routine_id: null,
          priority: newTaskPriority,
        }),
      });

      setTasks((current) => [...current, createdTask]);
      setShowAddTask(false);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const toggleTask = async (taskId: number) => {
    setBusyTaskId(taskId);
    setError("");

    try {
      const updatedTask = await apiRequest<ApiTask>(
        `/api/tasks/${taskId}/toggle`,
        { method: "PATCH" },
      );

      setTasks((current) =>
        current.map((task) => (task.id === taskId ? updatedTask : task)),
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusyTaskId(null);
    }
  };

  const getSection = (sectionId: number | null) =>
    sections.find((section) => section.id === sectionId);

  const renderTask = (task: ApiTask, showSection = true) => {
    const section = getSection(task.section_id);

    return (
      <div
        className={`task-row ${task.status === "completed" ? "task-done" : ""}`}
        key={task.id}
      >
        <button
          className={`task-checkbox ${task.status === "completed" ? "checked" : ""}`}
          onClick={() => void toggleTask(task.id)}
          disabled={busyTaskId === task.id}
          aria-label={`Toggle ${task.title}`}
        >
          {task.status === "completed" ?    "✓" : ""}
        </button>

        <div className="task-content">
          <span>{task.title}</span>
          {showSection && (
            <small>
              {section?.icon || "📁"} {section?.name || "Unassigned"}
            </small>
          )}
        </div>

        <time>{formatDate(task.planned_date)}</time>
        <span
          className={`priority-dot priority-${task.priority}`}
          title={`${task.priority} priority`}
        />
      </div>
    );
  };

  const dateLabel = new Date().toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });

  return (
    <div className="taskmind-app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">✦</div>
          <div>
            <h2>TaskMind</h2>
            <span>Your little command center</span>
          </div>
        </div>

        <nav className="main-nav">
          <button
            className={`nav-button ${activeView === "dashboard" ? "active" : ""}`}
            onClick={() => setActiveView("dashboard")}
          >
            <span className="nav-icon">⌂</span>
            <span className="nav-label">Dashboard</span>
          </button>

          <div className="nav-heading">MY LISTS</div>

          {sections.map((section) => (
            <button
              key={section.id}
              className={`nav-button ${activeView === `section-${section.id}` ? "active" : ""}`}
              onClick={() => setActiveView(`section-${section.id}`)}
              title={section.name}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "12px",
                width: "100%",
                minWidth: 0,
                overflow: "hidden",
                whiteSpace: "nowrap",
              }}
            >
              <span
                className="nav-icon"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flex: "0 0 20px",
                  width: "20px",
                }}
              >
                {section.icon || "📁"}
              </span>
              <span
                className="nav-label"
                style={{
                  display: "block",
                  flex: "1 1 auto",
                  minWidth: 0,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                {section.name}
              </span>
            </button>
          ))}

          <button
            className="new-list-button"
            onClick={() => openAddTask()}
            disabled={sections.length === 0}
            title="Add a task to a section"
          >
            <span>＋</span>
            Quick add task
          </button>

          <div className="nav-divider" />

          <button
            className={`nav-button ${activeView === "completed" ? "active" : ""}`}
            onClick={() => setActiveView("completed")}
          >
            <span className="nav-icon">✓</span>
            <span className="nav-label">Completed</span>
          </button>

          <button
            className={`nav-button ${activeView === "history" ? "active" : ""}`}
            onClick={() => setActiveView("history")}
          >
            <span className="nav-icon">◷</span>
            <span className="nav-label">History</span>
          </button>
        </nav>

        <div className="sidebar-footer">
          <span>🌱</span>
          <p>One thing at a time.</p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="date-label">{dateLabel}</p>
            <h1>
              {getGreeting()},
              <br />
              <span>Rajnandinee.</span>
            </h1>
          </div>
          <div className="profile">
            <div className="profile-avatar">R</div>
          </div>
        </header>

        {error && (
          <div className="api-error" role="alert">
            <span>{error}</span>
            <button onClick={() => setError("")} aria-label="Dismiss error">
              ×
            </button>
          </div>
        )}

        {loading ? (
          <section className="loading-state">
            <div className="loading-spinner" />
            <p>Getting your day ready...</p>
          </section>
        ) : (
          <>
            {activeView === "dashboard" && (
              <div className="page-enter">
                <section className="welcome-section">
                  <div>
                    <p className="eyebrow">A calm place to get things done</p>
                    <h2>Let's make today count.</h2>
                    <p className="section-description">
                      You don't have to do everything. Just start with one thing.
                    </p>
                  </div>
                  <div className="leaf-decoration">🌿</div>
                </section>

                <section className="stats-grid">
                  <div className="stat-card">
                    <span className="stat-label">Today's tasks</span>
                    <strong>{todayTasks.length}</strong>
                    <p>planned for today</p>
                  </div>
                  <div className="stat-card">
                    <span className="stat-label">Completed</span>
                    <strong>{completedToday}</strong>
                    <p>tasks finished today</p>
                  </div>
                  <div className="stat-card progress-card">
                    <span className="stat-label">Daily progress</span>
                    <strong>{progress}%</strong>
                    <div className="progress-track">
                      <div
                        className="progress-fill"
                        style={{ width: `${progress}%` }}
                      />
                    </div>
                    <p>{pendingToday.length} still to go</p>
                  </div>
                </section>

                <section className="dashboard-grid">
                  <div className="tasks-panel">
                    <div className="panel-header">
                      <div>
                        <span className="panel-kicker">YOUR FOCUS</span>
                        <h2>Today's tasks</h2>
                      </div>
                      <button
                        className="text-button"
                        onClick={() => openAddTask()}
                      >
                        ＋ Add task
                      </button>
                    </div>

                    {todayTasks.length === 0 ? (
                      <div className="empty-dashboard">
                        <span>☀️</span>
                        <h3>A clear day is a fresh start.</h3>
                        <p>You don't have anything planned for today yet.</p>
                        <button
                          className="primary-add-button"
                          onClick={() => openAddTask()}
                        >
                          ＋ Plan a task
                        </button>
                      </div>
                    ) : (
                      <>
                        <div className="task-list">
                          {todayTasks.map((task) => renderTask(task))}
                        </div>
                        {missedToday.length > 0 && (
                          <p className="task-note">
                            {missedToday.length} task(s) marked as missed.
                          </p>
                        )}
                      </>
                    )}
                  </div>

                  <div className="lists-panel upcoming-panel">
                    <div className="panel-header">
                      <div>
                        <span className="panel-kicker">COMING UP</span>
                        <h2>Next few days</h2>
                      </div>
                    </div>

                    {upcomingTasks.length === 0 ? (
                      <div className="upcoming-empty">
                        <span>🪴</span>
                        <p>
                          Your future looks open. Add a task whenever you're ready.
                        </p>
                      </div>
                    ) : (
                      <div className="task-list">
                        {upcomingTasks.map((task) => renderTask(task))}
                      </div>
                    )}
                  </div>
                </section>

                <section className="quote-card">
                  <div className="quote-mark">“</div>
                  <div>
                    <span className="panel-kicker">A LITTLE REMINDER</span>
                    <p className="quote-text">{quotes[quoteIndex]}</p>
                  </div>
                  <button
                    className="quote-refresh"
                    onClick={() =>
                      setQuoteIndex((index) => (index + 1) % quotes.length)
                    }
                    aria-label="Show another quote"
                    title="Another reminder"
                  >
                    ↻
                  </button>
                </section>
              </div>
            )}

            {activeView.startsWith("section-") && activeSection && (
              <section className="page-section page-enter">
                <div className="list-page-header">
                  <div>
                    <p className="panel-kicker">MY LIST</p>
                    <h2 className="page-title">
                      {activeSection.icon || "📁"} {activeSection.name}
                    </h2>
                    <p className="section-description">
                      Tasks you've organised in this section.
                    </p>
                  </div>
                  <button
                    className="primary-add-button"
                    onClick={() => openAddTask(activeSection.id)}
                  >
                    ＋ Add Task
                  </button>
                </div>

                <div className="list-page">
                  {sectionTasks.length === 0 ? (
                    <div className="empty-list">
                      <div>🌱</div>
                      <h3>This section is ready for a fresh start.</h3>
                      <p>Add your first task here.</p>
                      <button
                        className="primary-add-button"
                        onClick={() => openAddTask(activeSection.id)}
                      >
                        ＋ Add Task
                      </button>
                    </div>
                  ) : (
                    sectionTasks.map((task) => renderTask(task, false))
                  )}
                </div>
              </section>
            )}

            {activeView === "completed" && (
              <section className="page-section page-enter">
                <p className="panel-kicker">YOUR WINS</p>
                <h2 className="page-title">Completed</h2>
                <p className="section-description">
                  Every finished task is proof that you made progress.
                </p>
                <div className="completed-preview">
                  {completedTasks.length === 0 ? (
                    <div className="empty-list">
                      <div>🌱</div>
                      <h3>Your first win is waiting.</h3>
                      <p>Complete a task and it will appear here.</p>
                    </div>
                  ) : (
                    completedTasks.map((task) => (
                      <div className="completed-item" key={task.id}>
                        <span>✓</span>
                        <span>{task.title}</span>
                        <time>{formatDate(task.planned_date)}</time>
                      </div>
                    ))
                  )}
                </div>
              </section>
            )}

            {activeView === "history" && (
              <section className="page-section page-enter">
                <p className="panel-kicker">YOUR JOURNEY</p>
                <h2 className="page-title">History</h2>
                <p className="section-description">
                  A timeline of task activity will live here.
                </p>
                <div className="list-page-placeholder">
                  <p>
                    History needs a dedicated task-events endpoint. We'll connect
                    it next.
                  </p>
                </div>
              </section>
            )}
          </>
        )}

        {showAddTask && (
          <div
            className="modal-overlay"
            onClick={() => !saving && setShowAddTask(false)}
          >
            <form
              className="add-task-modal"
              onSubmit={addTask}
              onClick={(event) => event.stopPropagation()}
            >
              <div className="modal-header">
                <div>
                  <span className="panel-kicker">NEW TASK</span>
                  <h2>Make a little plan.</h2>
                </div>
                <button
                  type="button"
                  className="modal-close"
                  onClick={() => setShowAddTask(false)}
                  disabled={saving}
                >
                  ×
                </button>
              </div>

              <label className="modal-label">
                Task name
                <input
                  type="text"
                  placeholder="What needs to be done?"
                  value={newTaskTitle}
                  onChange={(event) => setNewTaskTitle(event.target.value)}
                  maxLength={200}
                  required
                  autoFocus
                />
              </label>

              <label className="modal-label">
                Section
                <select
                  value={selectedSectionId}
                  onChange={(event) =>
                    setSelectedSectionId(
                      event.target.value ? Number(event.target.value) : "",
                    )
                  }
                  required
                >
                  <option value="">Choose a section</option>
                  {sections.map((section) => (
                    <option key={section.id} value={section.id}>
                      {section.icon || "📁"} {section.name}
                    </option>
                  ))}
                </select>
              </label>

              <label className="modal-label">
                Date
                <input
                  type="date"
                  value={newTaskDate}
                  min={today}
                  onChange={(event) => setNewTaskDate(event.target.value)}
                  required
                />
              </label>

              <label className="modal-label">
                Priority
                <select
                  value={newTaskPriority}
                  onChange={(event) =>
                    setNewTaskPriority(
                      event.target.value as "low" | "medium" | "high",
                    )
                  }
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </label>

              <label className="modal-label">
                Notes <span className="optional-label">(optional)</span>
                <textarea
                  placeholder="Add a little detail..."
                  value={newTaskDescription}
                  onChange={(event) =>
                    setNewTaskDescription(event.target.value)
                  }
                  rows={3}
                />
              </label>

              <div className="modal-actions">
                <button
                  type="button"
                  className="modal-cancel"
                  onClick={() => setShowAddTask(false)}
                  disabled={saving}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="modal-save"
                  disabled={saving || sections.length === 0}
                >
                  {saving ? "Saving..." : "Add task"}
                </button>
              </div>
            </form>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
