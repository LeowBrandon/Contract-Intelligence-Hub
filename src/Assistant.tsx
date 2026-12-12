import { useState } from "react";
import {
  ArrowUpRight,
  ArrowUp,
  Check,
  CheckCircle2,
  ShieldCheck,
  ScanText,
  Sparkles,
  FileDiff,
  ListChecks,
  Clock3,
  CalendarClock,
  BookOpen,
  ThumbsDown,
  ThumbsUp,
  Workflow,
  FileSearch,
  ClipboardPlus,
} from "lucide-react";
import { api, type Agreement, type Result } from "./model";
type Run = {
  token?: string;
  goal?: string;
  confidence?: number;
  policy?: number;
  summary: string;
  state?: string;
  results: (Result & { label?: string })[];
  trace?: { detail: string; tool: string; ms: number }[];
  proposal?: { record: string; title: string; due: string; owner: string };
  findings?: { topic: string; reason: string; fallback?: string }[];
};
export function Assistant({
  rows,
  show,
  reload,
}: {
  rows: Agreement[];
  show: (r: Result) => void;
  reload: () => void;
}) {
  const [q, setQ] = useState(""),
    [id, setId] = useState(""),
    [literal, setLiteral] = useState(false);
  const [run, set] = useState<Run>(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [saved, save] = useState(false),
    [rated, rate] = useState(false);
  const selected = rows.find((c) => c.id === id);
  const sample = rows.find((c) => c.party === "Linear") || rows[0];
  const presets = [
    [
      FileSearch,
      "Find a liability cap",
      selected
        ? "What is the liability cap?"
        : "What liability cap was agreed with " +
          (sample?.party || "the supplier") +
          "?",
      id,
    ],
    [
      CalendarClock,
      "Upcoming renewals",
      "Which active agreements renew in the next 90 days?",
      id,
    ],
    [
      FileDiff,
      "Compare versions",
      "What changed since the previous version?",
      id || sample?.id,
    ],
    [
      ListChecks,
      "Review risks",
      "Review potential risks against the playbook",
      id || sample?.id,
    ],
    [ScanText, "Key provisions", "Summarize this agreement", id || sample?.id],
    [
      ClipboardPlus,
      "Extract obligations",
      "List all obligations",
      id || sample?.id,
    ],
  ] as const;
  function reset() {
    set(undefined);
    save(false);
    rate(false);
    fail("");
  }
  async function ask(question: string, scope: string) {
    if (!question.trim() || busy) return;
    setId(scope);
    setQ(question);
    reset();
    wait(true);
    try {
      set(
        await api(literal ? "ask" : "agent", { question, id: scope, literal }),
      );
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  async function send(path: string, body: object) {
    wait(true);
    try {
      await api("agent/" + run!.token + "/" + path, body);
      if (path === "confirm") {
        save(true);
        reload();
      } else rate(true);
      fail("");
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  const target = rows.find((r) => r.id === run?.proposal?.record);
  return (
    <div className="agent-grid">
      <div className="stack">
        <section className="composer stack">
          <div className="row wrap">
            <div className="switch">
              {["Agent", "Exact phrase"].map((s, i) => (
                <button
                  key={s}
                  disabled={busy}
                  type="button"
                  className={+literal === i ? "on" : ""}
                  onClick={() => {
                    reset();
                    setLiteral(!!i);
                    setQ("");
                  }}
                >
                  {i ? <ScanText /> : <Sparkles />}
                  {s}
                </button>
              ))}
            </div>
            <select
              aria-label="Source scope"
              value={id}
              disabled={busy}
              onChange={(e) => {
                reset();
                setId(e.target.value);
                setQ("");
              }}
            >
              <option value="">All accessible agreements</option>
              {rows.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.party} · {r.title}
                </option>
              ))}
            </select>
          </div>
          <form
            className="ask"
            onSubmit={(e) => {
              e.preventDefault();
              ask(q, id);
            }}
          >
            <textarea
              aria-label="Question"
              maxLength={400}
              placeholder={
                literal
                  ? "Find a phrase in the source text…"
                  : "Ask about a clause, compare versions or request a review…"
              }
              value={q}
              disabled={busy}
              onChange={(e) => {
                reset();
                setQ(e.target.value);
              }}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  ask(q, id);
                }
              }}
            />
            <button
              className="primary"
              disabled={busy || !q.trim()}
              aria-label="Run request"
            >
              <ArrowUp />
            </button>
          </form>
          <div className="flex wrap">
            {!literal &&
              presets.map(([Icon, label, question, scope]) => (
                <button
                  key={label}
                  className="chip"
                  disabled={busy || !rows.length}
                  onClick={() => ask(question, scope)}
                >
                  <Icon />
                  {label}
                </button>
              ))}
          </div>
          {!run && !id && !literal && (
            <small>
              Single-document shortcuts use{" "}
              {sample?.party || "the first record"} unless you choose a source.
            </small>
          )}
        </section>
        {error && <p role="alert">{error}</p>}
        {busy && !run && (
          <section role="status">Checking authorized sources…</section>
        )}
        {run ? (
          <section className="stack response" aria-live="polite">
            <div className="row wrap">
              <h3 className="flex">
                <Sparkles />
                {literal
                  ? "Phrase matches"
                  : run.state === "answered"
                    ? "Agent response"
                    : run.state === "conflict"
                      ? "Conflicting terms"
                      : "Review required"}
              </h3>
              {run.confidence != null && run.results.length > 0 && (
                <span className="confidence">
                  <i
                    style={{
                      background:
                        "conic-gradient(#078774 " +
                        run.confidence * 100 +
                        "%,#d3ede6 0)",
                    }}
                  />
                  {Math.round(run.confidence * 100)}% match confidence
                </span>
              )}
            </div>
            <div className="answer">{run.summary}</div>
            {run.confidence != null &&
              run.confidence < 0.8 &&
              run.results.length > 0 && (
                <div className="hint">
                  Weak match. Check whether the passage answers the specific
                  question before taking action.
                </div>
              )}
            {run.findings?.map((f, i) => (
              <article className="finding" key={i}>
                <b>{f.topic}</b>
                {f.reason}
                {f.fallback && (
                  <small>
                    {run.policy
                      ? "Approved playbook v" + run.policy
                      : "Unverified sample"}{" "}
                    · {f.fallback}
                  </small>
                )}
              </article>
            ))}
            {!!run.results.length && (
              <h3>
                Source evidence{" "}
                <small>
                  {run.results.length} passage
                  {run.results.length > 1 ? "s" : ""}
                </small>
              </h3>
            )}
            {run.results.map((r, i) => (
              <button key={i} className="result" onClick={() => show(r)}>
                <div className="row">
                  <BookOpen />
                  <strong>{r.title}</strong>
                  <ArrowUpRight />
                </div>
                <small>
                  {r.label ? r.label + " · " : ""}
                  {r.party} · v{r.version} · p. {r.page} § {r.section} ·{" "}
                  {r.status}
                </small>
                <blockquote>{r.quote}</blockquote>
                {r.related && (
                  <blockquote>
                    p. {r.related.page} § {r.related.section} ·{" "}
                    {r.related.quote}
                  </blockquote>
                )}
              </button>
            ))}
            {run.token && (
              <div className="flex">
                <small>
                  {rated ? "Feedback recorded" : "Was this helpful?"}
                </small>
                {!rated &&
                  [true, false].map((v) => (
                    <button
                      key={String(v)}
                      className="bare"
                      disabled={busy}
                      aria-label={v ? "Helpful" : "Needs improvement"}
                      onClick={() => send("feedback", { helpful: v })}
                    >
                      {v ? <ThumbsUp /> : <ThumbsDown />}
                    </button>
                  ))}
              </div>
            )}
          </section>
        ) : (
          !busy && (
            <section className="stack">
              <h3>Try a question</h3>
              {(literal
                ? ["written notice", "monthly performance report"]
                : [
                    "What liability cap was agreed with Linear?",
                    "Which active agreements renew in the next 90 days?",
                    "When are invoices payable?",
                  ]
              ).map((s) => (
                <button
                  className="result row"
                  key={s}
                  onClick={() => ask(s, id)}
                >
                  {s}
                  <ArrowUpRight />
                </button>
              ))}
            </section>
          )
        )}
      </div>
      <div className="stack">
        <section className="stack runinfo">
          <div className="row">
            <h3 className="flex">
              <Workflow /> {run?.trace ? "Run details" : "How it works"}
            </h3>
            {run?.trace && (
              <small className="flex">
                <Clock3 />
                {run.trace.at(-1)?.ms} ms
              </small>
            )}
          </div>
          <div>
            {(
              run?.trace || [
                { tool: "Scope", detail: "Use only records you can access." },
                { tool: "Plan", detail: "Select tools for the question." },
                {
                  tool: "Verify",
                  detail: "Link claims to their source passages.",
                },
                {
                  tool: "Human review",
                  detail: "Wait before creating any task.",
                },
              ]
            ).map((s, i) => (
              <div key={i} className="step">
                <i>{run?.trace ? <Check /> : i + 1}</i>
                <div>
                  <b>{s.tool}</b>
                  <small>{s.detail}</small>
                </div>
              </div>
            ))}
          </div>
          <small className="flex">
            <ShieldCheck />
            Local processing · MiniLM
          </small>
        </section>
        {run?.proposal && target && !saved && (
          <section className="stack">
            <h3 className="flex">
              <ClipboardPlus />
              Suggested task
            </h3>
            <small>{target.party} · Requires your confirmation</small>
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                send(
                  "confirm",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
              }}
            >
              <label>
                Action
                <textarea
                  name="title"
                  minLength={3}
                  maxLength={240}
                  required
                  defaultValue={run.proposal.title}
                />
              </label>
              <label>
                Assign to
                <select name="owner">
                  <option value="reviewer">{target.reviewer} · Reviewer</option>
                  <option value="owner">{target.owner} · Owner</option>
                </select>
              </label>
              <label>
                Due date
                <input
                  name="due"
                  required
                  type="date"
                  defaultValue={run.proposal.due}
                />
              </label>
              <button className="primary" disabled={busy}>
                Confirm task
              </button>
            </form>
          </section>
        )}
        {saved && (
          <div className="hint flex">
            <CheckCircle2 />
            Saved to Review queue
          </div>
        )}
        <small>
          Match confidence estimates passage relevance. It cannot establish
          legal correctness. Verify against the original before acting.
        </small>
      </div>
    </div>
  );
}
