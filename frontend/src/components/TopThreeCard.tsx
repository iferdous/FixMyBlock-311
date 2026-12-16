import type { KeyboardEvent } from "react";

import { formatCategoryLabel, formatMatchScore } from "../routes";
import type { ClassifyResponse } from "../types";

interface TopThreeCardProps {
  classify: ClassifyResponse;
  selectedCategory: string;
  onSelectCategory: (category: string) => void;
}

export function TopThreeCard({
  classify,
  selectedCategory,
  onSelectCategory,
}: TopThreeCardProps) {
  const topScore = classify.predictions[0]?.match_score ?? 0;
  const lowConfidence = topScore < 0.5;
  const isTextMode = classify.match_mode === "text";

  const hasSelectedPrediction = classify.predictions.some((item) => item.category === selectedCategory);

  function handleRadioKey(event: KeyboardEvent<HTMLDivElement>) {
    const forward = event.key === "ArrowRight" || event.key === "ArrowDown";
    const backward = event.key === "ArrowLeft" || event.key === "ArrowUp";
    if (!forward && !backward) return;

    const radios = Array.from(event.currentTarget.querySelectorAll<HTMLButtonElement>('button[role="radio"]'));
    const current = radios.findIndex((radio) => radio === event.target);
    if (current < 0) return;

    event.preventDefault();
    const next = radios[(current + (forward ? 1 : -1) + radios.length) % radios.length];
    next.focus();
    next.click();
  }

  return (
    <section className="card" aria-labelledby="top-three-heading">
      <p className="card-kicker">
        {isTextMode
          ? "Text match — based on your description, not a photo"
          : "Step 2 · Confirm the category"}
      </p>
      <h2 id="top-three-heading" className="card-title">
        {isTextMode ? "Text match — what could it be?" : "What is it?"}
      </h2>

      {lowConfidence ? (
        <div
          className="alert alert--warning"
          role="alert"
          style={{ marginTop: 0, marginBottom: "0.75rem" }}
        >
          {isTextMode
            ? "Text matching is less accurate than photo matching — check the top 3 and pick the one that looks right."
            : "The model isn't sure — check the top 3 below and pick the one that looks right."}
        </div>
      ) : null}

      <div className="prediction-list" role="radiogroup" aria-label="Top 3 category suggestions" onKeyDown={handleRadioKey}>
        {classify.predictions.map((pred, index) => {
          const isTop = index === 0;
          const isSelected = pred.category === selectedCategory;
          const barWidth = `${Math.max(2, Math.round(pred.match_score * 100))}%`;

          return (
            <button
              key={pred.category}
              type="button"
              role="radio"
              aria-checked={isSelected}
              tabIndex={isSelected || (!hasSelectedPrediction && isTop) ? 0 : -1}
              className={`prediction-item ${isTop ? "prediction-item--top" : ""} ${
                isSelected ? "prediction-item--selected" : ""
              }`}
              onClick={() => onSelectCategory(pred.category)}
            >
              <div className="prediction-header">
                <span className="prediction-name">
                  #{pred.rank} {formatCategoryLabel(pred.category)}
                </span>
                <span className="prediction-score mono">
                  match score {formatMatchScore(pred.match_score)}
                </span>
              </div>
              <div className="score-bar-track" aria-hidden="true">
                <div className="score-bar-fill" style={{ width: barWidth }} />
              </div>
              <div className="prediction-sub">
                {pred.service_name} · {pred.agency}
                {isSelected ? " · Selected" : " · Tap to select"}
              </div>
            </button>
          );
        })}
      </div>

      <p className="eval-caption">
        Model: <span className="mono">{classify.model_version}</span> · {classify.eval_note}
        {classify.eval_n !== null ? (
          <>
            {" "}
            <span className="mono">(eval n={classify.eval_n})</span>
          </>
        ) : null}
      </p>
    </section>
  );
}
