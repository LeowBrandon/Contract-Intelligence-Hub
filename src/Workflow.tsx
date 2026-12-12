import { useState } from "react";
import { Check, ChevronRight, History, ShieldCheck } from "lucide-react";
import {
  api,
  type Agreement,
  type Result,
  type Task,
  type Policy,
  fmt,
  days,
} from "./model";

export function TaskList({
  items,
  rows,
  show,
  reload,
}: {
  items: Task[];
  rows: Agreement[];
  show: (r: Result) => void;
  reload: () => void;
}) {
  const [error, set] = useState("");
  if (!items.length) return null;
  async function complete(key: string) {
    try {
      await api("tasks/" + key + "/complete", {});
      set("");
      reload();
    } catch (e) {
      set(String(e));
    }
  }
  return (
    <section className="stack task-list">
      <h3>Confirmed tasks</h3>
      {error && <p role="alert">{error}</p>}
      {items.map((t) => {
        const c = rows.find((r) => r.id === t.record)!;
        return (
          <div className="row wrap" key={t.key}>
            <button
              className="name grow"
              onClick={() => show({ ...c, ...t, title: c.title })}
            >
              <ChevronRight />
              <span>
                {t.title}
                <small>
                  {c.party} · v{t.version} · {t.owner} · {fmt(t.due)}{" "}
                  {!t.done && days(t.due) < 0 ? " · Overdue" : ""}
                </small>
              </span>
            </button>
            {t.done ? (
              <span className="confidence">
                <Check />
                Completed
              </span>
            ) : (
              <button onClick={() => complete(t.key)}>
                <Check />
                Complete
              </button>
            )}
          </div>
        );
      })}
    </section>
  );
}

export function Playbook({
  policy,
  allowed,
  reload,
}: {
  policy: Policy;
  allowed: boolean;
  reload: () => void;
}) {
  const [body, edit] = useState(policy.body),
    [history, show] = useState<Policy[]>(),
    [active, start] = useState(false),
    [error, fail] = useState("");
  async function update(evidence: string) {
    try {
      await api("policy", { body, evidence, version: policy.version });
      start(false);
      reload();
    } catch (e) {
      fail(String(e));
    }
  }
  return (
    <section className="stack">
      <div className="row wrap">
        <strong className="flex">
          <ShieldCheck />
          {policy.version
            ? "Approved v" +
              policy.version +
              " · " +
              policy.author +
              " · " +
              fmt(policy.created)
            : "Illustrative positions · Unverified"}
        </strong>
        <div className="flex wrap">
          <button
            onClick={async () => {
              try {
                show(history ? undefined : await api<Policy[]>("policy"));
              } catch (e) {
                fail(String(e));
              }
            }}
          >
            <History />
            History
          </button>
          {allowed && (
            <button
              onClick={() => {
                edit(policy.body);
                start(!active);
              }}
            >
              {active ? "Cancel" : "Revise positions"}
            </button>
          )}
        </div>
      </div>
      {history && (
        <div>
          {!history.length && <p>No approved versions yet.</p>}
          {history.map((h) => (
            <details key={h.version}>
              <summary>
                v{h.version} · {h.author} · {fmt(h.created)} · {h.evidence}
              </summary>
              {Object.entries(h.body).map(([k, v]) => (
                <p key={k}>
                  {k} · {v}
                </p>
              ))}
            </details>
          ))}
        </div>
      )}
      {active && (
        <div className="hint">
          Approval applies immediately to the entire playbook and the two
          drafting templates. The current originals are preserved. Record
          authorization evidence below.
        </div>
      )}
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          update(String(new FormData(e.currentTarget).get("evidence")));
        }}
      >
        {Object.entries(body).map(([k, v]) => (
          <article className="finding" key={k}>
            {active ? (
              <label>
                {k}
                <textarea
                  required
                  maxLength={1000}
                  value={v}
                  onChange={(e) => edit({ ...body, [k]: e.target.value })}
                />
              </label>
            ) : (
              <>
                <b>{k}</b>
                <p>{v}</p>
              </>
            )}
          </article>
        ))}
        {error && <p role="alert">{error}</p>}
        {active && (
          <>
            <label>
              Approval evidence
              <textarea
                required
                name="evidence"
                minLength={5}
                maxLength={1000}
              />
            </label>
            <button className="primary">
              Approve playbook v{policy.version + 1}
            </button>
          </>
        )}
      </form>
    </section>
  );
}
