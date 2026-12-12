export type Agreement = {
  id: string;
  rev: number;
  version: number;
  title: string;
  party: string;
  owner: string;
  unit: string;
  department: string;
  kind: string;
  law: string;
  classification: string;
  value: string;
  start: string;
  end: string;
  notice: string;
  due: string;
  action: string;
  reviewer: string;
  status: string;
  signed: boolean;
  precedent: string;
  context: string;
  filename: string;
  hardcopy: string;
  digitisation: string;
  sample: boolean;
  updated: string;
  created: string;
};
export type Citation = {
  page: number;
  section: string;
  quote: string;
  topic: string;
  reason?: string;
  match?: boolean;
};
export type Result = {
  related?: Pick<Citation, "page" | "section" | "quote">;
} & Pick<Citation, "page" | "section" | "quote"> &
  Pick<Agreement, "title" | "party" | "version" | "status" | "id">;
export type Log = {
  created: string;
  actor: string;
  action: string;
  detail: string;
};
export type Register = {
  policy: Policy | null;
  tasks: Task[];
  records: Agreement[];
  events: Log[];
  book: Record<string, string>;
};
export type Session = {
  user: string;
  roles: Record<string, [string, string, string]>;
  demo: boolean;
};
export type Detail = {
  record: Agreement;
  version: number;
  events: Log[];
  versions: {
    version: number;
    name: string;
    created: string;
    author: string;
    checksum: string;
  }[];
  pages: { text: string; confidence?: number }[];
  analysis: {
    summary: Citation[];
    obligations: Citation[];
    flags: Citation[];
    clauses: Citation[];
  };
};
export async function api<T>(path: string, body?: object): Promise<T> {
  const form = body instanceof FormData;
  const r = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: {
      "X-Hub": "1",
      ...(!form && body ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? body : JSON.stringify(body),
  });
  if (r.status === 401 && path !== "login") {
    sessionStorage.setItem("signedOut", "1");
    location.reload();
  }
  const value = await r.json();
  if (!r.ok)
    throw Error(
      typeof value.detail === "string"
        ? value.detail
        : "Check your input and try again.",
    );
  return value;
}
export const fmt = (s: string, year = true) =>
  s
    ? new Date(s.slice(0, 10) + "T12:00").toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: year ? "numeric" : undefined,
      })
    : "—";
export function days(s: string) {
  const d = new Date();
  return s
    ? Math.round(
        (Date.parse(s) - Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())) /
          86400000,
      )
    : Infinity;
}
export const active = (c: Agreement) => c.status === "Signed/Active";
export const expiring = (c: Agreement) =>
  active(c) && days(c.end) >= 0 && days(c.end) <= 90;
export const overdue = (c: Agreement) => Boolean(c.action) && days(c.due) < 0;
export const missing = (c: Agreement) =>
  !(c.start && c.end && c.law && c.department);
export const initials = (name: string) =>
  name
    .split(" ")
    .map((v) => v[0])
    .join("")
    .slice(0, 2);
export function reminders(rows: Agreement[]) {
  return rows
    .flatMap((c) => [
      ...(active(c) && days(c.notice) >= 0 && days(c.notice) <= 90
        ? [{ c, date: c.notice, label: "Renewal notice" }]
        : []),
      ...(c.action && c.due ? [{ c, date: c.due, label: c.action }] : []),
      ...(expiring(c) ? [{ c, date: c.end, label: "Expiry" }] : []),
    ])
    .sort((a, b) => a.date.localeCompare(b.date));
}

export type Policy = {
  version: number;
  body: Record<string, string>;
  evidence: string;
  author: string;
  created: string;
};
export type Task = {
  key: string;
  record: string;
  version: number;
  due: string;
  owner: string;
  title: string;
  page: number;
  section: string;
  quote: string;
  done: number;
};
