import { AlertCircle, CheckCircle2, Clock, Layers } from "lucide-react";

export default function SummaryCards({ counts, activeView, onSelectView }) {
  const cards = [
    {
      key: "total",
      view: "all",
      label: "Total Tasks",
      value: counts.total,
      icon: Layers,
      tone: "tone-indigo",
    },
    {
      key: "pending",
      view: "pending",
      label: "Pending Tasks",
      value: counts.pending,
      icon: Clock,
      tone: "tone-amber",
    },
    {
      key: "completed",
      view: "completed",
      label: "Completed Tasks",
      value: counts.completed,
      icon: CheckCircle2,
      tone: "tone-green",
    },
    {
      key: "high",
      view: "high",
      label: "High Priority",
      value: counts.high,
      icon: AlertCircle,
      tone: "tone-red",
    },
  ];

  return (
    <section className="summary-grid" aria-label="Task summary">
      {cards.map((card) => {
        const Icon = card.icon;
        const isSelected = activeView === card.view;
        return (
          <button
            key={card.key}
            type="button"
            className={`summary-card ${isSelected ? "summary-card-selected" : ""}`}
            onClick={() => onSelectView(card.view)}
          >
            <div className="summary-card-header">
              <span className="summary-label">{card.label}</span>
              <span className={`summary-icon ${card.tone}`}>
                <Icon size={17} />
              </span>
            </div>
            <div className="summary-value">{card.value}</div>
          </button>
        );
      })}
    </section>
  );
}
