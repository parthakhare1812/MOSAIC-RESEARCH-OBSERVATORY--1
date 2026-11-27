import { useState } from "react";
import {
  Check,
  ChevronRight,
  ExternalLink,
  MessageSquareText,
  ShieldCheck,
} from "lucide-react";

import {
  Card,
  Empty,
  SectionTitle,
  Status,
  percent,
} from "../components/UI";

import type { Finding } from "../types";

interface ReviewsProps {
  findings: Finding[];
  onReview: (
    id: string,
    decision: string,
    notes: string
  ) => void;
  busy: boolean;
}

export default function Reviews({
  findings,
  onReview,
  busy,
}: ReviewsProps) {
  const [selected, setSelected] = useState<Finding | null>(null);
  const [decision, setDecision] = useState("needs_more_evidence");
  const [notes, setNotes] = useState("");

  const pending = findings.filter((finding) =>
    ["pending", "needs_more_evidence", undefined, null].includes(
      finding.review_status as any
    )
  );

  const current = selected || pending[0];

  return (
    <div className="review-layout">
      <Card className="review-queue">
        <SectionTitle
          title="Awaiting human review"
          subtitle={`${pending.length} signal(s) require attention`}
        />

        {pending.length > 0 ? (
          pending.map((finding) => (
            <button
              key={finding.id}
              className={`queue-item ${
                current?.id === finding.id ? "active" : ""
              }`}
              onClick={() => {
                setSelected(finding);
                setNotes("");
              }}
            >
              <div className="queue-avatar">
                <ShieldCheck size={17} />
              </div>

              <div className="queue-copy">
                <b>{finding.title || "Research signal"}</b>
                <small>
                  {finding.nct_id || finding.agent_name || "MOSAIC"} ·{" "}
                  {percent(finding.confidence)}
                </small>
              </div>

              <ChevronRight size={16} />
            </button>
          ))
        ) : (
          <Empty
            title="Review queue is clear"
            detail="New pending findings will appear here."
          />
        )}
      </Card>

      <Card className="review-detail">
        {current ? (
          <>
            <div className="detail-kicker">
              HUMAN-IN-THE-LOOP REVIEW
            </div>

            <h2>{current.title || "Research signal"}</h2>

            <div className="detail-tags">
              <Status value={current.review_status} />
              <Status value={current.severity} />

              <span className="detail-confidence">
                {percent(current.confidence)} confidence
              </span>
            </div>

            <div className="detail-section">
              <h4>Agent explanation</h4>
              <p>
                {current.explanation ||
                  "No explanation was provided."}
              </p>
            </div>

            <div className="detail-section">
              <h4>Trial reference</h4>

              <p>
                {current.nct_id ||
                  "No trial identifier available"}
              </p>

              {current.source_url && (
                <a
                  className="external-link"
                  href={current.source_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open registry source
                  <ExternalLink size={13} />
                </a>
              )}
            </div>

            <div className="review-form">
              <h4>
                <MessageSquareText size={16} />
                Record your assessment
              </h4>

              <label className="field">
                <span>Review decision</span>

                <select
                  value={decision}
                  onChange={(event) =>
                    setDecision(event.target.value)
                  }
                >
                  <option value="needs_more_evidence">
                    Needs more evidence
                  </option>

                  <option value="confirmed">
                    Confirm this signal
                  </option>

                  <option value="rejected">
                    Reject this signal
                  </option>
                </select>
              </label>

              <label className="field">
                <span>Reviewer notes</span>

                <textarea
                  rows={4}
                  value={notes}
                  onChange={(event) =>
                    setNotes(event.target.value)
                  }
                  placeholder="Document the evidence considered, limitations and reasoning…"
                />
              </label>

              <button
                className="primary-btn"
                disabled={busy}
                onClick={() =>
                  onReview(current.id, decision, notes)
                }
              >
                <Check size={16} />

                {busy
                  ? "Saving…"
                  : "Save review decision"}
              </button>

              <p className="form-hint">
                Your decision and notes are recorded in review
                history and the audit log.
              </p>
            </div>
          </>
        ) : (
          <Empty
            title="Choose a signal to review"
            detail="Select an item from the queue to inspect its details and record a decision."
          />
        )}
      </Card>
    </div>
  );
}
