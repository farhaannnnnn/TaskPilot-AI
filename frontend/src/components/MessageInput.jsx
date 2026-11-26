import { AlertCircle, CheckCircle2, Eraser, Info, Loader2, Sparkles } from "lucide-react";

const SAMPLE_MESSAGES = [
  {
    label: "Group Assignment",
    text: "Guys, our AI assignment needs to be submitted by Friday. Farhan, complete the model implementation. I'll handle the report. Everyone needs to upload their work before Thursday evening. Also, don't forget the database lab tomorrow.",
  },
  {
    label: "Project Standup",
    text: "Quick sync from today's meeting: Sara will finalize the API docs by tomorrow. Urgent: someone needs to fix the login redirect bug before Friday. Also, let's schedule a design review next week.",
  },
  {
    label: "Casual Chat (No Tasks)",
    text: "Hey everyone, hope you are doing well! Have a great evening.",
  },
];

export default function MessageInput({
  message,
  onMessageChange,
  onAnalyze,
  onClear,
  loading,
  validationError,
  apiError,
  extractionNotice,
}) {
  function handleSubmit(event) {
    event.preventDefault();
    onAnalyze();
  }

  return (
    <section className="card input-card" aria-label="Message task extractor">
      <div className="card-header-row">
        <div>
          <h2 className="card-title">Extract Tasks from Messages</h2>
          <p className="card-subtitle">
            Paste group chats, meeting notes, emails, or announcements. TaskPilot AI extracts
            actionable items using local Qwen2.5:3B without inventing owners or deadlines.
          </p>
        </div>
      </div>

      <div className="sample-row">
        <span className="sample-label">Examples:</span>
        {SAMPLE_MESSAGES.map((sample) => (
          <button
            key={sample.label}
            type="button"
            className="sample-chip"
            onClick={() => onMessageChange(sample.text)}
            disabled={loading}
          >
            {sample.label}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit}>
        <label htmlFor="message-textarea" className="sr-only">
          Unstructured messages input
        </label>
        <textarea
          id="message-textarea"
          className={`message-textarea ${validationError ? "input-invalid" : ""}`}
          rows={5}
          placeholder={
            "Paste messages here... e.g.\n\"Submit the AI assignment by Friday. Farhan will complete the model. Sara will prepare the report. Also, finish the database lab tomorrow.\""
          }
          value={message}
          onChange={(event) => onMessageChange(event.target.value)}
          disabled={loading}
        />

        {validationError && (
          <div className="alert alert-error" role="alert">
            <AlertCircle size={16} />
            <span>{validationError}</span>
          </div>
        )}

        {apiError && (
          <div className="alert alert-error" role="alert">
            <AlertCircle size={16} />
            <span>{apiError}</span>
          </div>
        )}

        {extractionNotice && (
          <div
            className={`alert ${
              extractionNotice.count > 0 ? "alert-success" : "alert-info"
            }`}
            role="status"
          >
            {extractionNotice.count > 0 ? <CheckCircle2 size={16} /> : <Info size={16} />}
            <span>{extractionNotice.text}</span>
          </div>
        )}

        <div className="input-actions">
          <span className="char-hint">
            {message.trim().length > 0
              ? `${message.trim().length} characters ready`
              : "Supports multi-paragraph conversations & announcements"}
          </span>
          <div className="action-btn-group">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onClear}
              disabled={loading && !message}
            >
              <Eraser size={16} />
              <span>Clear</span>
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? (
                <>
                  <Loader2 size={16} className="spin" />
                  <span>Analyzing Messages...</span>
                </>
              ) : (
                <>
                  <Sparkles size={16} />
                  <span>Analyze Messages</span>
                </>
              )}
            </button>
          </div>
        </div>
      </form>
    </section>
  );
}
