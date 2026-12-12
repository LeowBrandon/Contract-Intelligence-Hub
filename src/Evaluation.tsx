import { useState } from "react";
import {
  FlaskConical,
  ChartNoAxesCombined,
  CheckCheck,
  Timer,
  Target,
  ShieldCheck,
} from "lucide-react";
import report from "../evaluation/results.json";
import initial from "../evaluation/initial.json";

const percentage = (v: number) =>
  (100 * v).toFixed(1).replace(/\.0$/, "") + "%";
const suites = [
  ["Validation", report.validation],
  ["Development", report],
  ["Challenge · first run", initial.challenge],
  ["Challenge · retest", report.challenge],
] as const;
export default function Evaluation() {
  const [selection, select] = useState(0),
    [failedOnly, filter] = useState(true);
  const { agent, ask } = suites[selection][1];
  const stats = [
    [
      Target,
      "Overall accuracy",
      percentage(agent.accuracy),
      agent.correct + " of " + agent.total + " decisions",
    ],
    [
      CheckCheck,
      "Citation accuracy",
      percentage(agent.citation_accuracy),
      "First result · answerable cases",
    ],
    [
      ShieldCheck,
      "Safe abstention",
      percentage(agent.abstention),
      "Unsupported questions",
    ],
    [
      ChartNoAxesCombined,
      "Brier score",
      String(agent.calibration.brier),
      agent.calibration.n + " scored answers · lower is better",
    ],
  ] as const;
  const measures = [
    ["Overall accuracy", "accuracy"],
    ["Citation accuracy", "citation_accuracy"],
    ["Precision", "precision"],
    ["Recall at 3", "recall_at_3"],
    ["Safe abstention", "abstention"],
    ["Source integrity", "source_integrity"],
  ] as const;
  return (
    <div className="stack benchmarks">
      <div className="row wrap">
        <div className="switch wrap">
          {suites.map(([label], i) => (
            <button
              key={label}
              onClick={() => select(i)}
              className={selection === i ? "on" : ""}
            >
              {label}
            </button>
          ))}
        </div>
        <small className="flex">
          <FlaskConical />
          Synthetic cases · Saved run
        </small>
      </div>
      <div className="stats">
        {stats.map(([Icon, title, value, unit], i) => (
          <section key={title}>
            <div className="flex">
              <i className={"tile t" + i}>
                <Icon />
              </i>
              <strong>{title}</strong>
            </div>
            <div className="number">{value}</div>
            <small>{unit}</small>
          </section>
        ))}
      </div>
      <div className="panels">
        <section className="stack">
          <div className="row wrap">
            <h3>Retrieval quality</h3>
            <div className="flex">
              <small className="legend">Agent</small>
              <small className="legend baseline">Baseline</small>
            </div>
          </div>
          {measures.map(([name, k]) => (
            <div className="bars" key={k}>
              <span>{name}</span>
              <div>
                {[agent, ask].map((run, j) => (
                  <div key={j} className="flex">
                    <div className="track">
                      <div style={{ width: run[k] * 100 + "%" }} />
                    </div>
                    <small>{percentage(run[k])}</small>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </section>
        <section className="stack">
          <h3 className="flex">
            <Timer />
            Runtime benchmark
          </h3>
          <small>
            All suites use the same performance sample of 99 warm development
            requests per load level.
          </small>
          {report.performance.agent.map((r, i) => (
            <div key={i} className="perf">
              <b>
                {r.workers} {i ? "clients" : "client"}
              </b>
              <div className="row">
                <small>Median</small>
                <strong>{r.p50} ms</strong>
              </div>
              <div className="row">
                <small>95th percentile</small>
                <strong>{r.p95} ms</strong>
              </div>
              <div className="row">
                <small>Throughput</small>
                <strong>{r.requests_per_second} req/s</strong>
              </div>
            </div>
          ))}
          <small>
            API test client · CPU inference · Excludes the browser and network
          </small>
        </section>
      </div>
      <section className="stack">
        <div className="row wrap">
          <h3>Case review</h3>
          <button onClick={() => filter(!failedOnly)}>
            {failedOnly ? "Show all cases" : "Show failures only"}
          </button>
        </div>
        <p>
          {suites[selection][0]} · {agent.total - agent.correct} missed cases.
          Confidence measures passage relevance. Check the original before
          making a decision.
        </p>
        {agent.cases.map((c, i) =>
          failedOnly && c.correct ? null : (
            <article key={i} className="finding">
              <div className="row wrap">
                <strong>{c.question}</strong>
                <span className={"badge " + (c.correct ? "Signed" : "Expired")}>
                  {c.correct ? "Correct" : "Miss"}
                </span>
              </div>
              <small>
                {c.party} ·{" "}
                {c.gold === null
                  ? "Expected abstention"
                  : "Expected passage " + (c.gold + 1)}{" "}
                ·{" "}
                {c.score == null ? "Unscored" : percentage(c.score) + " match"}
              </small>
              <blockquote>{c.top || "No result returned"}</blockquote>
            </article>
          ),
        )}
      </section>
    </div>
  );
}
