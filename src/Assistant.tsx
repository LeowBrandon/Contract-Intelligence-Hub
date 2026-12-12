import { useState } from "react";
import { Sparkles, ArrowUpRight, ArrowUp, BookOpen } from "lucide-react";
import { api, type Agreement, type Result } from "./model";
export function Assistant({
  rows,
  show,
}: {
  rows: Agreement[];
  show: (hit: Result) => void;
}) {
  const [literal, switchMode] = useState(false);
  const [question, set] = useState(""),
    [id, scope] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [answer, answerWith] = useState<{
      summary: string;
      engine: string;
      results: Result[];
    }>();
  async function ask(q: string) {
    if (!q.trim()) return;
    set(q);
    wait(true);
    answerWith(undefined);
    fail("");
    try {
      answerWith(await api("ask", { question: q, id, literal }));
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <section className="assistant stack">
      <i className="tile">
        <Sparkles />
      </i>
      <h2>Ask your agreements</h2>
      <p>
        Find relevant passages across accessible records. Check each citation
        before relying on it.
      </p>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
      >
        <div className="tabs">
          {["Ask a question", "Exact phrase"].map((s, i) => (
            <button
              type="button"
              key={s}
              className={+literal === i ? "on" : ""}
              onClick={() => {
                switchMode(!!i);
                answerWith(undefined);
                set("");
              }}
            >
              {s}
            </button>
          ))}
        </div>
        <select
          aria-label="Source scope"
          value={id}
          onChange={(e) => {
            scope(e.target.value);
            answerWith(undefined);
          }}
        >
          <option value="">All accessible agreements</option>
          {rows.map((r) => (
            <option key={r.id} value={r.id}>
              {r.party} · {r.title}
            </option>
          ))}
        </select>
        <div className="ask">
          <textarea
            aria-label="Question"
            required
            value={question}
            onChange={(e) => set(e.target.value)}
            placeholder="Ask a question or search for a clause…"
            maxLength={400}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                ask(question);
              }
            }}
          />
          <button
            className="primary"
            disabled={busy || !question.trim()}
            aria-label="Ask"
          >
            <ArrowUp />
          </button>
        </div>
      </form>
      {busy && <p>Checking sources…</p>}
      {error && <p role="alert">{error}</p>}
      {answer ? (
        <>
          <article className="hint">
            {answer.summary}
            <small>{answer.engine}</small>
          </article>
          {answer.results.length > 0 && <h3>Supporting passages</h3>}
          {answer.results.map((r, i) => (
            <button className="result" key={i} onClick={() => show(r)}>
              <div className="row">
                <BookOpen />
                <strong>{r.title}</strong>
                <ArrowUpRight />
              </div>
              <small>
                {r.party} · v{r.version} · p. {r.page} § {r.section} ·{" "}
                {r.status}
              </small>
              <blockquote>{r.quote}</blockquote>
              {r.related && (
                <blockquote>
                  p. {r.related.page} § {r.related.section} · {r.related.quote}
                </blockquote>
              )}
            </button>
          ))}
        </>
      ) : (
        !busy &&
        !literal &&
        [
          "Which active agreements renew in the next 90 days?",
          "What liability cap was agreed with Linear?",
          "When are invoices payable?",
        ].map((q) => (
          <button className="result row" key={q} onClick={() => ask(q)}>
            {q}
            <ArrowUpRight />
          </button>
        ))
      )}
      <small>
        Local extractive assistant · Concept and keyword matching · Advisory
        only
      </small>
    </section>
  );
}
