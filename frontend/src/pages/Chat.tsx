import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowUp,
  Square,
  Plus,
  Settings,
  LogOut,
  PanelLeft,
  Search,
  MessageSquare,
  Trash2,
  Pencil,
  LayoutDashboard,
  Download,
  Clock,
  ShieldCheck,
  ChevronUp,
  Languages,
  BookOpen,
  CornerDownLeft,
} from "lucide-react";
import {
  Brand,
  Busy,
  Theme,
  Model,
  ErrorBox,
  disclaimer,
} from "../components/Common";
import { Answer } from "../components/Answer";
import { useSession } from "../context/session";
import { api, explain, stream } from "../services/api";
import { download, group } from "../utils/history";
import type { Message, Conversation } from "../types";
import "../workspace.css";
import "../chat.css";
import TopicCards from "../components/TopicCards";
import { topics } from "../topics";
import { Modal } from "../components/Modal";
import { Guides } from "../components/Guides";
import { StudyAccess } from "../components/StudyAccess";
const path = "/conversations";
export default function Chat() {
  const { id } = useParams(),
    nav = useNavigate();
  const { user, logout, draft, setDraft, model, reload, providers } =
    useSession();
  const [text, setText] = useState(draft),
    [open, setOpen] = useState(window.innerWidth > 800),
    [profile, setProfile] = useState(false),
    [query, setQuery] = useState(""),
    [chats, setChats] = useState<Conversation[]>([]),
    [items, setItems] = useState<Message[]>([]),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [loading, setLoading] = useState(!!id),
    [more, setMore] = useState(false),
    [older, setOlder] = useState(false),
    [version, setVersion] = useState(0),
    [title, setTitle] = useState("New chat"),
    [exporting, setExporting] = useState(false);
  const [language, setLanguage] = useState(user?.preferred_language || "en");
  const [change, setChange] = useState<{
    chat: Conversation;
    remove: boolean;
  } | null>(null);
  const search = useRef<HTMLInputElement>(null);
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (document.querySelector("dialog[open]")) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen(true);
        requestAnimationFrame(() => search.current?.focus());
      }
      if (e.key === "Escape") {
        setProfile(false);
        setExporting(false);
        if (window.innerWidth <= 800) setOpen(false);
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  const abort = useRef<AbortController | null>(null),
    end = useRef<HTMLDivElement>(null),
    textarea = useRef<HTMLTextAreaElement>(null),
    skip = useRef(false),
    active = useRef(id);
  useEffect(() => {
    setDraft("");
    return () => {
      abort.current?.abort();
      abort.current = null;
    };
  }, []);
  async function list(offset = 0, signal?: AbortSignal) {
    try {
      const { data } = await api.get(path, {
        params: { q: query, offset },
        signal,
      });
      setChats((old) => (offset ? [...old, ...data] : data));
      setMore(data.length === 40);
    } catch (e) {
      if (!signal?.aborted) setError(explain(e));
    }
  }
  useEffect(() => {
    const a = new AbortController();
    const t = setTimeout(() => list(0, a.signal), 180);
    return () => {
      clearTimeout(t);
      a.abort();
    };
  }, [query, version]);
  useEffect(() => {
    abort.current?.abort();
    abort.current = null;
    setBusy(false);
    active.current = id;
    setError("");
    setExporting(false);
    setProfile(false);
    if (window.innerWidth <= 800) setOpen(false);
    if (!id) {
      setItems([]);
      setTitle("New chat");
      setOlder(false);
      setLoading(false);
      return;
    }
    const a = new AbortController();
    setLoading(true);
    setItems([]);
    Promise.all([
      api.get(path + "/" + id, { signal: a.signal }),
      api.get(path + "/" + id + "/messages", { signal: a.signal }),
    ])
      .then(([c, r]) => {
        setTitle(c.data.title);
        setItems(r.data);
        setOlder(r.data.length === 50);
      })
      .catch((e) => {
        if (!a.signal.aborted) setError(explain(e));
      })
      .finally(() => {
        if (!a.signal.aborted) setLoading(false);
      });
    return () => a.abort();
  }, [id]);
  useEffect(() => {
    if (!skip.current) end.current?.scrollIntoView({ block: "end" });
    skip.current = false;
  }, [items]);
  async function previous() {
    try {
      const r = await api.get(path + "/" + id + "/messages", {
        params: { offset: items.length },
      });
      if (id !== active.current) return;
      skip.current = true;
      setItems((old) => [...r.data, ...old]);
      setOlder(r.data.length === 50);
    } catch (e) {
      setError(explain(e));
    }
  }
  function go(key = "") {
    abort.current?.abort();
    setBusy(false);
    setText("");
    nav("/chat" + (key ? "/" + key : ""));
    setOpen(window.innerWidth > 800 && open);
    setError("");
  }
  async function ask(value: string, regen = false) {
    const question = value.trim();
    if (!question || busy || loading) return;
    setError("");
    setText("");
    setBusy(true);
    setExporting(false);
    const controller = new AbortController();
    abort.current = controller;
    let key = id;
    let accepted = false;
    const last = items.at(-1);
    const base = regen
      ? last?.role === "assistant"
        ? items.slice(0, -1)
        : items
      : [
          ...items,
          {
            id: crypto.randomUUID(),
            content: question,
            role: "user" as const,
            created_at: new Date().toISOString(),
            citations: [],
          },
        ];
    const answer: Message = {
      id: "",
      role: "assistant",
      content: "",
      created_at: new Date().toISOString(),
      citations: [],
    };
    setItems(base);
    try {
      await stream(
        {
          question,
          conversation_id: id,
          provider: model,
          language,
          regenerate: regen,
        },
        controller.signal,
        (e) => {
          if (controller.signal.aborted) return;
          if (e.type === "meta") {
            key = e.conversation_id;
            accepted = true;
          }
          if (e.type === "delta" || e.type === "reset") {
            answer.content =
              e.type === "reset" ? e.text : answer.content + e.text;
            setItems([...base, { ...answer }]);
          }
          if (e.type === "done") setItems([...base, e]);
        },
      );
    } catch (e) {
      if (!controller.signal.aborted) {
        setError(explain(e));
        setItems(accepted ? base : items);
        setText(question);
      }
    } finally {
      if (model === "study") void reload().catch(() => {});
      if (abort.current === controller && active.current === id) {
        setBusy(false);
        setVersion((n) => n + 1);
        if (!id && key) nav("/chat/" + key, { replace: true });
        else if (controller.signal.aborted && !id) {
          setItems(items);
          setText(question);
        } else if (id && controller.signal.aborted) {
          try {
            const r = await api.get(path + "/" + id + "/messages");
            if (active.current === id) setItems(r.data);
          } catch (e) {
            setError(explain(e));
          }
        }
      }
    }
  }
  async function manage(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!change) return;
    const { chat: c, remove } = change;
    const name = String(
      new FormData(e.currentTarget).get("title") || "",
    ).trim();
    if (!remove && !name) return;
    setChange(null);
    try {
      if (remove) {
        await api.delete(path + "/" + c.id);
        if (c.id === id) go();
      } else {
        await api.patch(path + "/" + c.id, { title: name });
        if (c.id === id) setTitle(name);
      }
      setVersion((n) => n + 1);
    } catch (e) {
      setError(explain(e));
    }
  }
  const last = items.at(-1),
    lastQuestion = [...items].reverse().find((m) => m.role === "user");
  return (
    <div className="workspace">
      {open && (
        <>
          <button
            className="scrim"
            onClick={() => setOpen(false)}
            aria-label="Close menu"
          />
          <aside>
            <div className="between">
              <Brand />
              <button
                title="Collapse sidebar"
                className="icon"
                onClick={() => setOpen(false)}
              >
                <PanelLeft />
              </button>
            </div>
            <button className="btn" disabled={busy} onClick={() => go()}>
              <Plus />
              New chat
            </button>
            <div className="search">
              <Search />
              <input
                ref={search}
                placeholder="Search chats"
                aria-label="Search chats"
                value={query}
                maxLength={120}
                onChange={(e) => setQuery(e.target.value)}
              />
              <kbd>Ctrl K</kbd>
            </div>
            <div className="history">
              {chats.map((c, i) => (
                <div key={c.id}>
                  {(!i ||
                    group(chats[i - 1].updated_at) !== group(c.updated_at)) && (
                    <small>{group(c.updated_at)}</small>
                  )}
                  <div className={"row " + (id === c.id ? "selected" : "")}>
                    <button
                      title={c.title}
                      disabled={busy}
                      onClick={() => go(c.id)}
                    >
                      <MessageSquare />
                      <span className="truncate">{c.title}</span>
                    </button>
                    <button
                      disabled={busy}
                      title="Rename"
                      onClick={() => setChange({ chat: c, remove: false })}
                    >
                      <Pencil />
                    </button>
                    <button
                      title="Delete"
                      disabled={busy}
                      onClick={() => setChange({ chat: c, remove: true })}
                    >
                      <Trash2 />
                    </button>
                  </div>
                </div>
              ))}
              {!chats.length && (
                <small>
                  {query ? "No results" : "Your chats will appear here"}
                </small>
              )}
              {more && (
                <button onClick={() => list(chats.length)}>Load more</button>
              )}
            </div>
            {profile && (
              <div className="profileMenu">
                <Link to="/settings">
                  <Settings />
                  Settings
                </Link>
                {user?.role === "admin" && (
                  <Link to="/admin">
                    <LayoutDashboard />
                    Admin dashboard
                  </Link>
                )}
                <button
                  onClick={() => logout().catch((e) => setError(explain(e)))}
                >
                  <LogOut />
                  Log out
                </button>
              </div>
            )}
            <button
              className="between account"
              aria-expanded={profile}
              onClick={() => setProfile(!profile)}
            >
              <span>{user?.full_name[0]}</span>
              <b className="truncate flex-1 text-left">{user?.full_name}</b>
              <ChevronUp size={18} />
            </button>
          </aside>
        </>
      )}
      <main className={"thread " + (!items.length && !loading ? "empty" : "")}>
        <header className="between toolbar">
          <div className="flex items-center min-w-0 gap-2">
            {!open && (
              <button
                title="Open sidebar"
                className="icon"
                onClick={() => setOpen(true)}
              >
                <PanelLeft />
              </button>
            )}
            <strong className="truncate">{id ? title : "New chat"}</strong>
          </div>
          <div className="flex items-center gap-1">
            <Model />
            {id && (
              <button
                title="Export"
                className="icon"
                onClick={() => setExporting(!exporting)}
              >
                <Download />
              </button>
            )}
            <Theme />
          </div>
          {exporting && id && (
            <div className="export panel">
              {(["md", "txt"] as const).map((f) => (
                <button
                  key={f}
                  onClick={() => {
                    setExporting(false);
                    download(id, f).catch((e) => setError(explain(e)));
                  }}
                >
                  Export {f === "md" ? "Markdown" : "text"}
                </button>
              ))}
            </div>
          )}
        </header>
        <section className="scroll">
          {loading ? (
            <div className="center h-full">
              <Busy />
            </div>
          ) : !items.length ? (
            <div className="welcome">
              <img className="welcome-mark" src="/mark.svg" alt="" />
              <h1>
                What would you <em>like to know?</em>
              </h1>
              <p>
                {model === "study" &&
                providers.quota?.remaining &&
                providers.quota.shared_available
                  ? "Live Gemini · Ask about a health topic or compare two conditions. Leave out personal details."
                  : "Ask a general health question without personal details."}
              </p>
              <TopicCards
                disabled={busy}
                onChoose={(i) => ask(topics[i].question)}
              />
              <Guides
                disabled={busy}
                prepared={model === "education" && language === "en"}
                choose={(q) => ask(q)}
              />
            </div>
          ) : (
            <div className="messages">
              {older && (
                <button
                  onClick={previous}
                  disabled={busy}
                  className="btn outline"
                >
                  <Clock />
                  Earlier messages
                </button>
              )}
              {items.map((m, i) =>
                m.role === "user" ? (
                  <div key={m.id} className="mine">
                    <div className="question">{m.content}</div>
                    <time>{new Date(m.created_at).toLocaleString()}</time>
                  </div>
                ) : (
                  <Answer
                    key={m.id || "stream"}
                    m={m}
                    fail={setError}
                    retry={
                      !busy && i === items.length - 1 && lastQuestion
                        ? () => ask(lastQuestion.content, true)
                        : undefined
                    }
                  />
                ),
              )}
              {busy && (
                <div role="status" className="thinking">
                  <span className="dots">
                    <i />
                    <i />
                    <i />
                  </span>{" "}
                  {last?.role === "assistant"
                    ? "Writing answer…"
                    : "Reading sources…"}
                </div>
              )}
              {!busy &&
                lastQuestion &&
                (last?.role === "user" || last?.outcome === "error") && (
                  <button
                    className="btn outline"
                    onClick={() => ask(lastQuestion.content, true)}
                  >
                    Retry
                  </button>
                )}
              <div ref={end} />
            </div>
          )}
        </section>
        <div className="compose">
          {providers.study_available && <StudyAccess />}
          <ErrorBox text={error} />
          <div className="composer">
            <textarea
              ref={textarea}
              aria-label="Message"
              rows={1}
              maxLength={2000}
              value={text}
              placeholder="Ask a health question..."
              aria-description="Chats are saved. Leave out personal information and medical records."
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  ask(text);
                }
              }}
            />
            <div className="compose-tools between">
              {model === "extractive" ? (
                <span title="Read original text from the medical library">
                  <BookOpen size={16} />
                  Original source text
                </span>
              ) : (
                <label className="quick-language">
                  <Languages size={16} />
                  <select
                    aria-label="Answer language"
                    value={language}
                    disabled={busy}
                    onChange={(e) => setLanguage(e.target.value)}
                  >
                    <option value="en">English</option>
                    <option value="hi">हिन्दी</option>
                    <option value="gu">ગુજરાતી</option>
                  </select>
                </label>
              )}
              <div className="flex gap-3 items-center">
                {text.length > 1500 ? (
                  <small>{text.length}/2000</small>
                ) : (
                  <span className="key-hint">
                    Shift <CornerDownLeft size={13} /> for a new line
                  </span>
                )}
                {busy ? (
                  <button
                    title="Stop generation"
                    className="btn"
                    onClick={() => abort.current?.abort()}
                  >
                    <Square />
                  </button>
                ) : (
                  <button
                    className="btn"
                    title="Send"
                    disabled={!text.trim() || loading}
                    onClick={() => ask(text)}
                  >
                    <ArrowUp />
                  </button>
                )}
              </div>
            </div>
          </div>
          <small>
            <ShieldCheck size={14} />
            {disclaimer}
          </small>
        </div>
      </main>
      {change && (
        <Modal
          title={change.remove ? "Delete conversation?" : "Rename conversation"}
          close={() => setChange(null)}
        >
          <form className="stack" onSubmit={manage}>
            {change.remove ? (
              <p>
                “{change.chat.title}” and its feedback will be permanently
                removed.
              </p>
            ) : (
              <label>
                Conversation title
                <input
                  name="title"
                  defaultValue={change.chat.title}
                  autoFocus
                  required
                  pattern=".*\S.*"
                  maxLength={100}
                />
              </label>
            )}
            <div className="flex gap-3 justify-end">
              <button
                className="btn outline"
                type="button"
                onClick={() => setChange(null)}
              >
                Cancel
              </button>
              <button className={"btn " + (change.remove ? "destructive" : "")}>
                {change.remove ? "Delete" : "Save title"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
