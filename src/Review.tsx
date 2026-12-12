import { useEffect, useState, useRef } from "react";
import {
  Download,
  Upload,
  PenLine,
  ArrowLeft,
  AlertCircle,
} from "lucide-react";
import {
  api,
  type Agreement,
  type Citation,
  type Detail,
  type Register,
  type Log,
  fmt,
} from "./model";
import { Badge } from "./Dashboard";
import { Editor } from "./Editor";
export function History({ events }: { events: Log[] }) {
  return (
    <div>
      {events.map((l, i) => (
        <article className="log" key={i}>
          <strong>{l.action}</strong>
          <small>
            {l.actor} · {new Date(l.created).toLocaleString()}
          </small>
          {l.detail && <p>{l.detail}</p>}
        </article>
      ))}
    </div>
  );
}
const transitions: Record<string, string[]> = {
  Draft: ["Under Review"],
  "Under Review": ["Approved", "Draft"],
  Approved: ["Signed/Active"],
  "Signed/Active": ["Expired", "Terminated", "Superseded"],
};
export function Review({
  record,
  user,
  data,
  close,
  reload,
  hit,
}: {
  record: Agreement;
  user: string;
  data: Register;
  close: () => void;
  reload: () => void;
  hit?: Pick<Citation, "page" | "section" | "quote"> & { version: number };
}) {
  const [detail, set] = useState<Detail>(),
    [tab, select] = useState("Review"),
    [error, fail] = useState(""),
    [editing, edit] = useState(false),
    [highlight, focus] = useState<
      Pick<Citation, "page" | "section" | "quote"> | undefined
    >(hit),
    [other, compare] = useState<Detail>(),
    [busy, wait] = useState(false);
  const [note, write] = useState(""),
    [action, choose] = useState("Comment"),
    [topic, filter] = useState("");
  const mark = useRef<HTMLElement>(null);
  const path = "records/" + record.id;
  const canEdit = ["legal", "owner"].includes(user);
  async function load(v = 0) {
    try {
      wait(true);
      set(await api<Detail>(path + "?v=" + v));
      fail("");
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    if (user !== "management") load(hit?.version);
  }, [path]);
  useEffect(() => {
    mark.current?.scrollIntoView({ block: "center" });
  }, [highlight, detail]);
  if (user === "management")
    return (
      <section className="stack">
        <button onClick={close}>
          <ArrowLeft />
          Back
        </button>
        <h2>{record.title}</h2>
        <p>
          {record.party} · {record.status} · {record.owner} · {record.kind} ·{" "}
          {fmt(record.end)}
        </p>
        <small>Summary access only</small>
      </section>
    );
  if (!detail) return <p>{error || "Loading…"}</p>;
  const { analysis, version, versions, pages, record: c } = detail;
  const policyName = data.policy?.version
    ? "Approved v" + data.policy.version
    : "Unverified sample";
  const current = version === c.version;
  async function save(body: object, versionFile = false) {
    wait(true);
    try {
      await api(path + (versionFile ? "/version" : ""), body);
      choose("Comment");
      write("");
      focus(undefined);
      await load();
      reload();
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  function cite(p: Citation) {
    return (
      p.quote && (
        <button className="cite" onClick={() => focus({ ...p })}>
          <blockquote>{p.quote}</blockquote>
          <small>
            v{version} · p. {p.page} § {p.section} · Show source
          </small>
        </button>
      )
    );
  }
  if (editing)
    return (
      <section className="stack">
        <button onClick={() => edit(false)}>
          <ArrowLeft />
          Cancel
        </button>
        <Editor
          user={user}
          record={c}
          done={() => {
            edit(false);
            load();
            reload();
          }}
        />
      </section>
    );
  return (
    <div className="stack">
      <div className="row wrap">
        <button onClick={close}>
          <ArrowLeft />
          Back
        </button>
        <Badge status={c.status} />
        <span className="grow">
          {c.party} · {c.owner}
        </span>
        {current && canEdit && (
          <button onClick={() => edit(true)}>
            <PenLine />
            Edit record
          </button>
        )}
        {canEdit && (
          <a className="btn" href={"/api/" + path + "/source?v=" + version}>
            <Download />
            Original v{version}
          </a>
        )}
      </div>
      <h2>{c.title}</h2>
      {error && <p role="alert">{error}</p>}
      <div className="split">
        <section className="source">
          <div className="row">
            <strong>Source document</strong>
            <select
              aria-label="Version"
              value={version}
              disabled={busy}
              onChange={(e) => {
                focus(undefined);
                load(+e.target.value);
              }}
            >
              {versions.map((v) => (
                <option key={v.version} value={v.version}>
                  v{v.version} ·{" "}
                  {v.version === c.version ? "Latest" : "Historical"}
                </option>
              ))}
            </select>
          </div>
          {!current && (
            <p>
              Historical text. Register metadata and decisions refer to the
              latest version.
            </p>
          )}
          <div className="paper">
            {pages.map((p, i) => {
              const index =
                highlight?.page === i + 1
                  ? p.text.indexOf(highlight.quote)
                  : -1;
              return (
                <article key={i}>
                  <small>
                    Page {i + 1}
                    {p.confidence != null
                      ? " · OCR " + p.confidence + "% · Verify against original"
                      : ""}
                  </small>
                  <pre>
                    {index < 0 ? (
                      p.text
                    ) : (
                      <>
                        {p.text.slice(0, index)}
                        <mark ref={mark}>{highlight?.quote}</mark>
                        {p.text.slice(index + highlight!.quote.length)}
                      </>
                    )}
                  </pre>
                </article>
              );
            })}
          </div>
        </section>
        <section className="review">
          <div className="tabs">
            {[
              "Review",
              "Summary",
              "Clauses",
              "Obligations",
              "Workflow",
              "Details",
            ].map((t) => (
              <button
                key={t}
                className={tab === t ? "on" : ""}
                onClick={() => select(t)}
              >
                {t}
              </button>
            ))}
          </div>
          <div className="stack contents">
            {tab === "Summary" && (
              <>
                <h3>Key provisions · v{version}</h3>
                <small>
                  First matching passage per topic. Verify against the full
                  source.
                </small>
                {analysis.summary.map((p) => (
                  <article key={p.topic} className="finding">
                    <b>{p.topic}</b>
                    {cite(p)}
                  </article>
                ))}
                {!analysis.summary.length && (
                  <p>No sample provision matched.</p>
                )}
              </>
            )}
            {tab === "Review" && (
              <>
                <h3>{analysis.flags.length} review flags</h3>
                <small>
                  {data.policy ? policyName : "Rule-based checks"} · Check
                  against original
                </small>
                {analysis.flags.map((p, i) => (
                  <article className="finding" key={i}>
                    <strong className="flex">
                      <AlertCircle />
                      {p.topic}
                    </strong>
                    <p>{p.reason}</p>
                    {cite(p)}
                    {data.book[p.topic] && (
                      <div className="hint">
                        {policyName} · {data.book[p.topic]}
                      </div>
                    )}
                    {canEdit && current && (
                      <button
                        className="link"
                        onClick={() => {
                          write(
                            "Proposed amendment · " +
                              p.topic +
                              " · " +
                              policyName +
                              " · " +
                              data.book[p.topic] +
                              " Reason: " +
                              p.reason +
                              (p.page
                                ? " Source v" +
                                  version +
                                  " p." +
                                  p.page +
                                  " §" +
                                  p.section
                                : ""),
                          );
                          choose("Comment");
                          select("Workflow");
                        }}
                      >
                        Propose amendment →
                      </button>
                    )}
                  </article>
                ))}
              </>
            )}
            {tab === "Clauses" && (
              <>
                <select
                  aria-label="Filter clause"
                  value={topic}
                  onChange={(e) => filter(e.target.value)}
                >
                  <option value="">All provisions</option>
                  {[...new Set(analysis.clauses.map((p) => p.topic))].map(
                    (k) => (
                      <option key={k}>{k}</option>
                    ),
                  )}
                </select>
                <select
                  aria-label="Compare precedent"
                  value={other?.record.id || ""}
                  onChange={async (e) => {
                    try {
                      compare(
                        e.target.value
                          ? await api<Detail>("records/" + e.target.value)
                          : undefined,
                      );
                    } catch (e) {
                      fail(String(e));
                    }
                  }}
                >
                  <option value="">Compare with a precedent…</option>
                  {data.records
                    .filter((r) => r.id !== c.id)
                    .map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.party} · {r.precedent}
                      </option>
                    ))}
                </select>
                {other && (
                  <div className="hint">
                    {other.record.title} · {other.record.precedent}
                    <p>{other.record.context}</p>
                  </div>
                )}
                {analysis.clauses
                  .filter((p) => !topic || p.topic === topic)
                  .map((p, i) => (
                    <article className="finding" key={i}>
                      <strong>
                        {p.topic} · {p.match ? "Matches" : "Check wording"}
                      </strong>
                      {cite(p)}
                      {data.book[p.topic] && (
                        <p>
                          {policyName} · {data.book[p.topic]}
                        </p>
                      )}
                      {other && (
                        <div className="hint">
                          {other.record.party} · v{other.version}
                          {other.analysis.clauses
                            .filter((o) => o.topic === p.topic)
                            .map((o, j) => (
                              <blockquote key={j}>
                                p. {o.page} § {o.section} · {o.quote}
                              </blockquote>
                            ))}
                          {!other.analysis.clauses.some(
                            (o) => o.topic === p.topic,
                          ) && " · No match"}
                        </div>
                      )}
                    </article>
                  ))}
              </>
            )}
            {tab === "Obligations" && (
              <>
                <h3>Potential obligations</h3>
                <small>
                  Check the party, dates and wording. Assign follow-up using
                  Edit record.
                </small>
                {analysis.obligations.map((p, i) => (
                  <article key={i}>{cite(p)}</article>
                ))}
                {!analysis.obligations.length && (
                  <p>No explicit duties detected.</p>
                )}
              </>
            )}
            {tab === "Workflow" && (
              <>
                <b>{c.action || "No pending action"}</b>
                <small>
                  Reviewer · {c.reviewer} · Due {fmt(c.due)}
                </small>
                {current && canEdit && (
                  <>
                    <select
                      aria-label="Decision"
                      value={action}
                      onChange={(e) => choose(e.target.value)}
                    >
                      <option>Comment</option>
                      {[
                        ...(transitions[c.status] || []),
                        ...(c.status !== "Archived" ? ["Archived"] : []),
                      ]
                        .filter((k) => user === "legal" || k === "Under Review")
                        .map((k) => (
                          <option value={"status:" + k} key={k}>
                            Move to {k}
                          </option>
                        ))}
                      {user === "legal" &&
                        [
                          "Approved Standard",
                          "Approved Exception",
                          "Negotiated Outcome",
                          "Superseded",
                          "Unverified",
                        ].map((k) => (
                          <option key={k} value={"precedent:" + k}>
                            Label · {k}
                          </option>
                        ))}
                    </select>
                    <textarea
                      aria-label="Evidence"
                      placeholder="Comment, rationale or decision evidence…"
                      value={note}
                      onChange={(e) => write(e.target.value)}
                    />
                    <button
                      className="primary"
                      disabled={busy || !note.trim()}
                      onClick={() =>
                        save({
                          note,
                          rev: c.rev,
                          ...(action === "Comment"
                            ? {}
                            : { [action.split(":")[0]]: action.split(":")[1] }),
                        })
                      }
                    >
                      Record {action === "Comment" ? "comment" : "decision"}
                    </button>
                  </>
                )}
                <h3>Audit history</h3>
                <History events={detail.events} />
              </>
            )}
            {tab === "Details" && (
              <>
                <h3>Register details</h3>
                {Object.entries({
                  Type: c.kind,
                  Unit: c.unit,
                  Department: c.department,
                  Owner: c.owner,
                  Classification: c.classification,
                  Effective: fmt(c.start),
                  Expiry: fmt(c.end),
                  "Renewal notice": fmt(c.notice),
                  Law: c.law,
                  Value: c.value,
                  Signature: c.signed ? "Recorded" : "Unsigned",
                  Digitisation: c.digitisation,
                  Hardcopy: c.hardcopy,
                  Precedent: c.precedent,
                  Context: c.context,
                }).map(([k, v]) => (
                  <div className="row" key={k}>
                    <small>{k}</small>
                    {v || "—"}
                  </div>
                ))}
                <h3>Version history</h3>
                {versions.map((v) => (
                  <article key={v.version}>
                    <b>
                      v{v.version} · {v.name}
                    </b>
                    <small>
                      {v.author} · {fmt(v.created)} · SHA-256 {v.checksum}
                    </small>
                  </article>
                ))}
                {canEdit && (
                  <label className="upload">
                    <Upload /> Upload new version
                    <small>
                      Creates a draft and resets approval. Verify the metadata
                      after upload.
                    </small>
                    <input
                      disabled={busy}
                      type="file"
                      aria-label="New version"
                      accept=".pdf,.txt,.docx"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) {
                          const f = new FormData();
                          f.set("file", file);
                          f.set("rev", String(c.rev));
                          save(f, true);
                        }
                      }}
                    />
                  </label>
                )}
              </>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
