import { createRoot } from "react-dom/client";
import { lazy, Suspense, useEffect, useState, useRef } from "react";
import {
  ChartNoAxesCombined,
  LayoutDashboard,
  Files,
  CalendarDays,
  ClipboardCheck,
  BookOpenText,
  Sparkles,
  PenLine,
  Plus,
  Search,
  Bell,
  ChevronsUpDown,
  ChevronRight,
  Menu,
  X,
  ShieldCheck,
  LogOut,
  CircleHelp,
  PanelLeft,
  FolderClosed,
} from "lucide-react";
import {
  api,
  type Agreement,
  type Register,
  type Result,
  type Session,
  initials,
  reminders,
  days,
  overdue,
} from "./model";
import { Dashboard, Deadlines, RegisterTable } from "./Dashboard";
import { History, Review } from "./Review";
import { Assistant } from "./Assistant";
import { TaskList, Playbook } from "./Workflow";
import { Editor } from "./Editor";
import "./style.css";
const Evaluation = lazy(() => import("./Evaluation"));
const pages = [
  "Overview",
  "Agreements",
  "Review queue",
  "Deadlines",
  "AI agent",
  "Precedents",
  "Playbook",
  "System activity",
  "User guide",
  "Evaluation",
];
const icons = [
  LayoutDashboard,
  Files,
  ClipboardCheck,
  CalendarDays,
  Sparkles,
  FolderClosed,
  BookOpenText,
  ShieldCheck,
  CircleHelp,
  ChartNoAxesCombined,
];
const captions = [
  "Monitor your agreement portfolio and upcoming deadlines.",
  "Search and manage your accessible records.",
  "Follow up on open tasks and agreements under review.",
  "Track actions, renewal notices and expiry dates.",
  "Search, compare and review agreements with verifiable sources.",
  "Review negotiation outcomes and exceptions before reuse.",
  "Review the positions used in agreement checks and drafting.",
  "Authentication and retrieval events. No access to agreement content.",
  "Contract Intelligence Hub · MVP",
  "Compare the local AI agent with the keyword and concept baseline.",
];
function App() {
  const [session, setSession] = useState<Session>(),
    [data, set] = useState<Register>(),
    [error, fail] = useState(""),
    [page, nav] = useState(0),
    [filter, choose] = useState("All agreements"),
    [query, search] = useState(""),
    [modal, pop] = useState(""),
    [record, open] = useState<Agreement>(),
    [hit, highlight] = useState<Result>(),
    [menu, toggle] = useState(false),
    [collapsed, collapse] = useState(false);
  const searchBox = useRef<HTMLInputElement>(null),
    dialog = useRef<HTMLDialogElement>(null);
  const user = session?.user || "",
    rows = data?.records || [],
    editor = ["legal", "owner"].includes(user),
    reader = !["management", "admin"].includes(user);
  function go(n: number, f = "All agreements", q = "") {
    nav(n);
    choose(f);
    search(q);
    open(undefined);
    highlight(undefined);
    toggle(false);
    pop("");
    window.scrollTo(0, 0);
  }
  async function reload() {
    try {
      set(await api<Register>("register"));
      fail("");
    } catch (e) {
      fail(String(e));
    }
  }
  async function start() {
    try {
      const s = await api<Session>("session");
      if (!s.user && s.demo && !sessionStorage.getItem("signedOut")) {
        await api("login", { user: "legal" });
        s.user = "legal";
      }
      setSession(s);
      if (s.user) {
        go(s.user === "admin" ? 7 : 0);
        await reload();
      }
    } catch (e) {
      fail(String(e));
    }
  }
  useEffect(() => {
    start();
    const key = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        searchBox.current?.focus();
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    if (modal) dialog.current?.showModal();
    else dialog.current?.close();
  }, [modal]);
  const logo = (
    <div className="logo">
      <img src="/mark.svg" alt="" />
      <span>
        Contract<span>Hub</span>
        <small>INTELLIGENCE</small>
      </span>
    </div>
  );
  if (!session || (!data && user))
    return <main>{error || "Opening workspace…"}</main>;
  if (!user)
    return (
      <div className="login">
        <section className="stack">
          {logo}
          <h2>Sign in to your workspace</h2>
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                await api(
                  "login",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
                sessionStorage.removeItem("signedOut");
                await start();
              } catch (e) {
                fail(String(e));
              }
            }}
          >
            <select name="user" aria-label="Account">
              {Object.entries(session.roles).map(([k, r]) => (
                <option value={k} key={k}>
                  {r[0]} · {r[1]}
                </option>
              ))}
            </select>
            {session.demo ? (
              <small>Demo accounts · Use fictional data only.</small>
            ) : (
              <input
                required
                name="password"
                aria-label="Password"
                type="password"
              />
            )}
            <button className="primary">Sign in</button>
            {error && <p role="alert">{error}</p>}
          </form>
        </section>
      </div>
    );
  const [name, role] = session.roles[user];
  const pending = rows.filter(
    (c) =>
      c.status === "Under Review" ||
      c.action ||
      data?.tasks.some((t) => t.record === c.id && !t.done),
  );
  const tasks = data!.tasks;
  const due =
    tasks.filter((t) => !t.done && days(t.due) <= 7).length +
    reminders(rows).filter((r) => days(r.date) <= 7).length;
  function show(c: Agreement, r?: Result) {
    open(c);
    highlight(r);
    window.scrollTo(0, 0);
    pop("");
  }
  function link(i: number) {
    const Icon = icons[i];
    return (
      <button
        key={i}
        className={page === i ? "selected" : ""}
        onClick={() => go(i)}
      >
        <Icon />
        {pages[i]}
        {i === 2 && pending.length > 0 && <b>{pending.length}</b>}
      </button>
    );
  }
  const create = editor && (
    <button className="primary" onClick={() => pop("New agreement")}>
      <Plus />
      New agreement
    </button>
  );
  return (
    <div
      className={
        "app " + (menu ? "mobile " : "") + (collapsed ? "collapsed" : "")
      }
    >
      {menu && (
        <button
          aria-label="Close navigation"
          className="scrim"
          onClick={() => toggle(false)}
        />
      )}
      <aside>
        {logo}
        <nav>
          <small>Workspace</small>
          {(user === "admin" ? [7] : reader ? [0, 1, 2, 3] : [0, 1, 3]).map(
            link,
          )}
          {reader && (
            <>
              <small>Intelligence</small>
              {[4, 5, ...(editor ? [6] : [])].map(link)}
              {editor && (
                <button
                  onClick={() => {
                    toggle(false);
                    pop("Draft agreement");
                  }}
                >
                  <PenLine />
                  Draft agreement
                </button>
              )}
            </>
          )}
        </nav>
        <div className="bottom">
          {link(9)}
          {link(8)}
          <button className="profile" onClick={() => pop("Account")}>
            <i className="avatar">{initials(name)}</i>
            <span>
              {name}
              <small>{role}</small>
            </span>
            <ChevronsUpDown />
          </button>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <button
            className="bare hamburger"
            aria-label="Open navigation"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <button
            className="bare desktop"
            aria-label="Toggle sidebar"
            onClick={() => collapse(!collapsed)}
          >
            <PanelLeft />
          </button>
          <span className="crumb">Workspace</span>
          <ChevronRight />
          <strong>{pages[page]}</strong>
          {session.demo && <span className="demo-tag">Demo workspace</span>}
          {user !== "admin" && (
            <form
              className="search"
              onSubmit={(e) => {
                e.preventDefault();
                go(1, "All agreements", searchBox.current?.value);
                if (searchBox.current) searchBox.current.value = "";
              }}
            >
              <Search />
              <input
                aria-label="Search agreements"
                ref={searchBox}
                placeholder="Search agreements…"
              />
              <kbd>⌘ K</kbd>
            </form>
          )}
          {user !== "admin" && (
            <button
              className="bare bell"
              aria-label="Notifications"
              onClick={() => go(3)}
            >
              <Bell />
              {due > 0 && <i />}
            </button>
          )}
          <button
            className="avatar"
            aria-label="Account"
            onClick={() => pop("Account")}
          >
            {initials(name)}
          </button>
        </header>
        <main>
          {error && <p role="alert">{error}</p>}
          {record ? (
            <Review
              key={record.id}
              user={user}
              data={data!}
              record={record}
              hit={hit}
              close={() => open(undefined)}
              reload={reload}
            />
          ) : (
            <>
              <div className="heading">
                <div>
                  <h1>{pages[page]}</h1>
                  <p>{captions[page]}</p>
                </div>
                <div className="flex">
                  {[0, 1].includes(page) && reader && (
                    <button onClick={() => go(4)}>
                      <Sparkles />
                      AI agent
                    </button>
                  )}
                  {[0, 1].includes(page) && create}
                  {page === 6 && (
                    <button
                      className="primary"
                      onClick={() => pop("Draft agreement")}
                    >
                      <PenLine />
                      Draft agreement
                    </button>
                  )}
                </div>
              </div>
              {page === 0 && (
                <Dashboard
                  rows={rows}
                  open={show}
                  calendar={() => go(3)}
                  go={(f) => go(1, f)}
                />
              )}
              {(page === 2 || page === 3) && (
                <TaskList
                  rows={rows}
                  show={(r) =>
                    show(
                      rows.find((c) => c.id === r.id)!,
                      r,
                    )
                  }
                  items={page === 2 ? tasks : tasks.filter((t) => !t.done)}
                  reload={reload}
                />
              )}
              {page === 2 && (
                <div className="hint">
                  {pending.filter(overdue).length} overdue actions · Open a
                  record to access its Workflow tab.
                </div>
              )}
              {[1, 2, 5].includes(page) && (
                <RegisterTable
                  key={page + filter + query}
                  initial={filter}
                  rows={page === 2 ? pending : rows}
                  query={query}
                  open={show}
                  precedents={page === 5}
                />
              )}
              {page === 3 && <Deadlines rows={rows} open={show} />}

              {page === 6 && data?.policy && (
                <Playbook
                  key={data.policy.version}
                  policy={data.policy}
                  allowed={user === "legal"}
                  reload={reload}
                />
              )}
              {page === 7 && (
                <section>
                  <History events={data!.events} />
                </section>
              )}
              {page === 9 && (
                <Suspense fallback={<p>Reading benchmark report…</p>}>
                  <Evaluation />
                </Suspense>
              )}
              {page === 8 && (
                <section className="stack">
                  <h3>Working with the pilot</h3>
                  <p>
                    Use fictional records only. The demo lets anyone switch
                    accounts. Select your avatar to sign out or change roles.
                  </p>
                  <h3>Register and verify</h3>
                  <p>
                    Choose New agreement and check the extracted values against
                    your original. Enter dates and a next action to populate
                    Deadlines. Use Details to upload a revision.
                  </p>
                  <h3>Find evidence</h3>
                  <p>
                    Search the register for metadata. AI agent searches source
                    text. Select a result or review passage to see the original
                    wording. Confirm all dates, interpretations and flagged
                    terms manually.
                  </p>
                  <h3>Review and decide</h3>
                  <p>
                    Reviewers can record decisions in Workflow. Approval does
                    not sign or send a document. The sample playbook and drafts
                    require validation by counsel.
                  </p>
                  <small>© 2026 LeowBrandon · All rights reserved</small>
                </section>
              )}
            </>
          )}
          <div hidden={page !== 4 || !!record}>
            {reader && (
              <Assistant
                reload={reload}
                rows={rows}
                show={(r) =>
                  show(
                    rows.find((c) => c.id === r.id)!,
                    r,
                  )
                }
              />
            )}
          </div>
        </main>
      </div>
      <dialog ref={dialog} onCancel={() => pop("")}>
        <div className="row">
          <h2>{modal}</h2>
          <button className="bare" onClick={() => pop("")} aria-label="Close">
            <X />
          </button>
        </div>
        {modal === "Account" ? (
          <div className="stack">
            <p>
              {name} · {role}
            </p>
            <small>
              {session.demo
                ? "Demo mode · Fictional data only"
                : "Local password account"}
            </small>
            <button
              onClick={async () => {
                await api("logout", {});
                sessionStorage.setItem("signedOut", "1");
                location.reload();
              }}
            >
              <LogOut />
              Sign out{session.demo ? " / Switch role" : ""}
            </button>
          </div>
        ) : (
          modal && (
            <Editor
              key={modal}
              user={user}
              policy={data?.policy?.version}
              law={data?.book["Governing law"]}
              draft={modal === "Draft agreement"}
              done={(c) => {
                reload();
                show(c);
              }}
            />
          )
        )}
      </dialog>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
