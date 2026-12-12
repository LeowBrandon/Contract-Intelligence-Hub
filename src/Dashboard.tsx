import { useState } from "react";
import {
  Files,
  CalendarClock,
  ArrowUpRight,
  ArrowRight,
  ChevronRight,
  FileCheck2,
  ClipboardList,
  Search,
  CalendarDays,
} from "lucide-react";
import {
  type Agreement,
  active,
  expiring,
  fmt,
  days,
  overdue,
  missing,
  initials,
  reminders,
} from "./model";
export const filters: Record<string, (c: Agreement) => boolean> = {
  "All agreements": () => true,
  Active: active,
  "Under Review": (c) => c.status === "Under Review",
  "Expiring soon": expiring,
  Overdue: overdue,
  "Missing metadata": missing,
  Unsigned: (c) => !c.signed,
  ...Object.fromEntries(
    [
      "Draft",
      "Approved",
      "Expired",
      "Terminated",
      "Superseded",
      "Archived",
    ].map((s) => [s, (c: Agreement) => c.status === s]),
  ),
};
export function Badge({ status }: { status: string }) {
  return (
    <span className={"badge " + status.split(/[ /]/)[0]}>
      {status === "Signed/Active" ? "Active" : status}
    </span>
  );
}
type Props = { rows: Agreement[]; open: (c: Agreement) => void };
function Chart({ rows }: { rows: Agreement[] }) {
  const [range, set] = useState(6);
  const d = new Date();
  const months = Array.from({ length: range }, (_, i) => {
    const date = new Date(d.getFullYear(), d.getMonth() + 1 - range + i, 1);
    const count = rows.filter(
      (c) =>
        new Date(c.created.slice(0, 10) + "T12:00") <
        new Date(date.getFullYear(), date.getMonth() + 1, 1),
    ).length;
    return {
      label: date.toLocaleDateString("en-US", { month: "short" }),
      count,
    };
  });
  const max = Math.max(4, Math.ceil(rows.length / 4) * 4);
  const point = (i: number) => [
    (i * 600) / (range - 1),
    150 - (months[i].count / max) * 148,
  ];
  let path = "M" + point(0);
  for (let i = 1; i < range; i++) {
    const [x, y] = point(i),
      [a, b] = point(i - 1),
      mid = (x + a) / 2;
    path += " C" + [mid, b, mid, y, x, y].join(" ");
  }
  return (
    <section className="chart">
      <div className="row">
        <h3>Portfolio growth</h3>
        <select
          aria-label="Chart period"
          value={range}
          onChange={(e) => set(+e.target.value)}
        >
          {[3, 6, 12].map((n) => (
            <option value={n} key={n}>
              Last {n} months
            </option>
          ))}
        </select>
      </div>
      <small className="legend">Cumulative agreements</small>
      <div className="plot">
        {[0, 1, 2, 3, 4].map((i) => (
          <div className="gridline" key={i} style={{ bottom: i * 25 + "%" }}>
            <span>{(i * max) / 4}</span>
          </div>
        ))}
        <svg viewBox="0 0 600 150" preserveAspectRatio="none">
          <defs>
            <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
              <stop stopColor="#0eb59e" stopOpacity=".26" />
              <stop offset="1" stopColor="#0eb59e" stopOpacity=".015" />
            </linearGradient>
          </defs>
          <path d={path + " L600 150H0Z"} fill="url(#fill)" />
          <path
            d={path}
            fill="none"
            stroke="#069782"
            strokeWidth="3"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
        {months.map((m, i) => (
          <div
            className="point"
            key={i}
            style={{ left: (i * 100) / (range - 1) + "%" }}
          >
            <small>{range === 12 ? m.label[0] : m.label}</small>
            <b
              tabIndex={0}
              aria-label={m.label + " " + m.count}
              style={{ top: point(i)[1] / 1.5 + "%" }}
            >
              <span>{m.count}</span>
            </b>
          </div>
        ))}
      </div>
    </section>
  );
}
export function Deadlines({ rows, open, all }: { all?: () => void } & Props) {
  const list = reminders(rows).filter((r) => !all || days(r.date) >= 0);
  return (
    <section className="due">
      <div className="row">
        <h3>{all ? "Upcoming deadlines" : "Action calendar"}</h3>
        {all && (
          <button className="link" onClick={all}>
            View all <ArrowRight />
          </button>
        )}
      </div>
      {!list.length && <p>No deadlines scheduled.</p>}
      {list.slice(0, all ? 4 : undefined).map(({ c, date, label }, i) => (
        <button key={i} className="deadline" onClick={() => open(c)}>
          <span className="datebox">
            {fmt(date, false).split(" ")[0]}
            <b>{date.slice(-2)}</b>
          </span>
          <span className="grow">
            <strong>{c.party}</strong>
            <small>
              {label}
              {!all && " · " + fmt(date)}
            </small>
          </span>
          <span className={"days " + (days(date) < 7 ? "urgent" : "")}>
            {days(date) < 0
              ? -days(date) + "d late"
              : days(date) === 0
                ? "Today"
                : days(date) + " days"}
          </span>
          <ChevronRight />
        </button>
      ))}
    </section>
  );
}
export function Dashboard({
  rows,
  open,
  go,
  calendar,
}: { go: (filter: string) => void; calendar: () => void } & Props) {
  const cards = [
    [
      "All agreements",
      Files,
      rows.filter(missing).length + " missing metadata",
    ],
    ["Active", FileCheck2, rows.filter(active).length + " signed and active"],
    [
      "Under Review",
      ClipboardList,
      rows.filter(overdue).length + " actions overdue",
    ],
    ["Expiring soon", CalendarClock, "Within 90 days"],
  ] as const;
  return (
    <>
      <div className="stats">
        {cards.map(([key, Icon, sub], i) => (
          <button key={key} onClick={() => go(key)}>
            <div className="row">
              <i className={"tile t" + i}>
                <Icon />
              </i>
              {
                [
                  "Total agreements",
                  "Active agreements",
                  "Under review",
                  "Expiring soon",
                ][i]
              }
              <ArrowUpRight />
            </div>
            <div className="number">{rows.filter(filters[key]).length}</div>
            <small>
              {i === 1
                ? Math.round(
                    (rows.filter(active).length * 100) / (rows.length || 1),
                  ) + "% of portfolio"
                : sub}
            </small>
          </button>
        ))}
      </div>
      <div className="panels">
        <Chart rows={rows} />
        <Deadlines rows={rows} open={open} all={calendar} />
      </div>
      <RegisterTable rows={rows} open={open} all={() => go("All agreements")} />
    </>
  );
}
export function RegisterTable({
  rows,
  open,
  all,
  initial = "All agreements",
  query = "",
  precedents = false,
}: {
  all?: () => void;
  initial?: string;
  query?: string;
  precedents?: boolean;
} & Props) {
  const [filter, setFilter] = useState(initial),
    [q, setQ] = useState(query),
    [kind, setKind] = useState(""),
    [unit, setUnit] = useState(""),
    [label, setLabel] = useState("");
  const selected = rows.filter(
    (c) =>
      filters[filter](c) &&
      (!kind || c.kind === kind) &&
      (!unit || c.unit === unit) &&
      (!label || c.precedent === label) &&
      [
        c.title,
        c.party,
        c.owner,
        c.kind,
        c.unit,
        c.law,
        c.action,
        c.context,
        c.reviewer,
        c.department,
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase().trim()),
  );
  return (
    <section className="records">
      {all ? (
        <div className="row">
          <h3>Recent agreements</h3>
          <button className="link" onClick={all}>
            View all <ArrowRight />
          </button>
        </div>
      ) : (
        <div className="tools">
          <label className="search">
            <Search />
            <input
              aria-label="Filter register"
              placeholder="Filter by title, party, owner…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </label>
          <select
            aria-label="Filter status"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            {Object.keys(filters).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          {(
            ["kind", "unit", ...(precedents ? ["precedent"] : [])] as (
              "kind" | "unit" | "precedent"
            )[]
          ).map((k) => (
            <select
              key={k}
              aria-label={k}
              onChange={(e) =>
                ({ kind: setKind, unit: setUnit, precedent: setLabel })[k](
                  e.target.value,
                )
              }
            >
              <option value="">
                All {k === "kind" ? "types" : k === "unit" ? "units" : "labels"}
              </option>
              {Array.from(new Set(rows.map((c) => c[k]))).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          ))}
          <small>{selected.length} records</small>
        </div>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Agreement",
                "Counterparty",
                precedents ? "Precedent" : "Status",
                "Owner",
                "Expiry date",
                "",
              ].map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {selected.slice(0, all ? 5 : undefined).map((c) => (
              <tr key={c.id} onClick={() => open(c)}>
                <td>
                  <button className="name">
                    <i className={"file f" + c.kind}>
                      <Files />
                    </i>
                    <span>
                      {c.title}
                      <small>
                        {c.kind} · v{c.version}
                      </small>
                    </span>
                  </button>
                </td>
                <td>{c.party}</td>
                <td>
                  {precedents ? c.precedent : <Badge status={c.status} />}
                </td>
                <td>
                  <div className="flex">
                    <i className={"avatar " + c.unit}>{initials(c.owner)}</i>
                    {c.owner}
                  </div>
                </td>
                <td>
                  <div className="flex">
                    <CalendarDays />
                    {fmt(c.end)}
                  </div>
                </td>
                <td>
                  <ChevronRight />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!selected.length && (
        <p className="empty">No agreements match this view.</p>
      )}
    </section>
  );
}
