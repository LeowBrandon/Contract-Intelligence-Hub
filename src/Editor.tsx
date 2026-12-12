import { useState, type FormEvent } from "react";
import { api, type Agreement } from "./model";
import { UploadCloud } from "lucide-react";
const inputs = [
  ["title", "Agreement title"],
  ["party", "Counterparty"],
  [
    "kind",
    "Agreement type",
    [
      "Services",
      "Commercial",
      "SLA",
      "NDA",
      "Supply",
      "Software",
      "Lease",
      "Other",
    ],
  ],
  ["unit", "Business unit", ["Technology", "Finance", "Commercial"]],
  ["department", "Department"],
  [
    "classification",
    "Classification",
    ["Internal", "Confidential", "Restricted"],
  ],
  ["owner", "Business owner"],
  ["reviewer", "Reviewer", ["Alex Morgan"]],
  ["start", "Effective date"],
  ["end", "Expiry date"],
  ["notice", "Renewal notice date"],
  ["value", "Value & currency"],
  ["law", "Governing law"],
  [
    "digitisation",
    "Digitisation",
    ["Born digital", "Scanned", "Partial", "Physical copy held"],
  ],
  ["hardcopy", "Hardcopy location"],
  ["action", "Next action"],
  ["due", "Action due"],
] as const;
export function Editor({
  record,
  draft,
  policy,
  law,
  user,
  done,
}: {
  record?: Agreement;
  draft?: boolean;
  policy?: number;
  law?: string;
  user: string;
  done: (c: Agreement) => void;
}) {
  const [meta, set] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      inputs.map(([k]) => [
        k,
        record?.[k] ??
          (
            {
              reviewer: "Alex Morgan",
              kind: "Services",
              unit: "Technology",
              classification: "Internal",
              digitisation: "Born digital",
              law: draft ? law?.slice(0, 250) || "" : "",
            } as Record<string, string>
          )[k] ??
          "",
      ]),
    ),
  );
  const [preview, setPreview] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [file, pick] = useState<File>();
  async function read(f?: File) {
    pick(undefined);
    setPreview("");
    fail("");
    if (!f) return;
    const data = new FormData();
    data.set("file", f);
    wait(true);
    try {
      const r = await api<{
        fields: Record<string, string>;
        ocr: number[];
        pages: number;
        sample: string;
      }>("preview", data);
      set((m) => ({
        ...m,
        party: "",
        law: "",
        owner: "",
        start: "",
        end: "",
        notice: "",
        value: "",
        title: f.name.replace(/\.[^.]+$/, ""),
        ...r.fields,
      }));
      pick(f);
      setPreview(
        r.pages +
          " page(s)" +
          (r.ocr.length
            ? " · OCR confidence: " + r.ocr.join("%, ") + "%"
            : "") +
          " · Verify extracted values\n\n" +
          r.sample,
      );
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    data.set("metadata", JSON.stringify(meta));
    if (draft) data.set("template", meta.kind);
    if (file) data.set("file", file);
    wait(true);
    try {
      done(
        await api<Agreement>(
          record ? "records/" + record.id : "create",
          record ? { rev: record.rev, meta } : data,
        ),
      );
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <form onSubmit={submit} className="stack">
      {!record && !draft && (
        <>
          <label className="upload">
            <UploadCloud /> {file?.name || "Choose PDF, DOCX or TXT"}
            <small>10 MB maximum · Scans use English OCR</small>
            <input
              type="file"
              aria-label="Choose file"
              disabled={busy}
              accept=".pdf,.docx,.txt"
              onChange={(e) => read(e.target.files?.[0])}
            />
          </label>
          {preview && (
            <details>
              <summary>Check extraction</summary>
              <pre>{preview}</pre>
            </details>
          )}
        </>
      )}
      {draft && (
        <div className="hint">
          {meta.kind} template ·{" "}
          {policy ? "Approved playbook v" + policy : "Unverified sample"}.
          Review all terms before reuse.
        </div>
      )}
      <div className="fields">
        {inputs.map(([k, label, options]) => {
          const opts = draft && k === "kind" ? ["NDA", "Services"] : options;
          const props = {
            value: meta[k],
            required: ["owner", "title", "party", "reviewer"].includes(k),
            disabled: busy || (draft && k === "law"),
            onChange: (
              e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>,
            ) => set({ ...meta, [k]: e.target.value }),
          };
          return (
            <label key={k}>
              {label}
              {props.required ? " *" : ""}
              {opts ? (
                <select {...props}>
                  {opts
                    .filter(
                      (v) =>
                        user !== "owner" ||
                        !["Restricted", "Finance", "Commercial"].includes(v) ||
                        k === "kind",
                    )
                    .map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                </select>
              ) : (
                <input
                  {...props}
                  type={
                    ["start", "end", "notice", "due"].includes(k)
                      ? "date"
                      : "text"
                  }
                  maxLength={250}
                />
              )}
            </label>
          );
        })}
      </div>
      {draft && (
        <label>
          Scope of work *<textarea required maxLength={2000} name="scope" />
        </label>
      )}
      {error && <p role="alert">{error}</p>}
      <button
        className="primary"
        disabled={busy || (!draft && !record && !file)}
      >
        {busy
          ? "Processing…"
          : draft
            ? "Generate draft"
            : record
              ? "Save changes"
              : "Register agreement"}
      </button>
    </form>
  );
}
