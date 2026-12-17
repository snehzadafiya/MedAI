import { useState, useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { Analytics } from "../components/Analytics";
import { Modal } from "../components/Modal";
import {
  BookOpen,
  Users,
  ChartColumn,
  ArrowLeft,
  Upload,
  RefreshCcw,
  Trash2,
  Eye,
  CloudUpload,
} from "lucide-react";
import { Brand, Busy, ErrorBox, Theme } from "../components/Common";
import { api, explain } from "../services/api";
import { useSession } from "../context/session";
import "../workspace.css";
import "./admin.css";

const routes = [
  { id: "overview", label: "Overview", icon: ChartColumn },
  { id: "documents", label: "Knowledge base", icon: BookOpen },
  { id: "users", label: "Users", icon: Users },
];
function View({ id, close }: { id: string; close: () => void }) {
  const [data, setData] = useState<any>(),
    [page, setPage] = useState(0),
    [error, setError] = useState("");
  useEffect(() => {
    api
      .get("/admin/documents/" + id, { params: { offset: page * 5 } })
      .then((r) => setData(r.data))
      .catch((e) => setError(explain(e)));
  }, [id, page]);
  return (
    <Modal title="Document details" close={close}>
      <ErrorBox text={error} />
      {data && (
        <>
          {Object.entries(data.document)
            .filter(([k]) => !["id", "uploaded_by"].includes(k))
            .map(([k, v]) => (
              <p key={k}>
                <b>{k.replaceAll("_", " ")}</b> · {String(v ?? "—")}
              </p>
            ))}
          <h2>Extracted passages</h2>
          {data.chunks.map((r: any) => (
            <details key={r.chunk_index}>
              <summary>
                Page {r.page_number} · Chunk {r.chunk_index + 1}
              </summary>
              <small>{r.embedding_model}</small>
              <p>{r.content}</p>
            </details>
          ))}
          <Pages page={page} change={setPage} next={data.chunks.length === 5} />
        </>
      )}
    </Modal>
  );
}
function Pages({
  page,
  change,
  next,
}: {
  page: number;
  change: (p: number) => void;
  next: boolean;
}) {
  return (
    <div className="between">
      <button
        className="btn outline"
        disabled={!page}
        onClick={() => change(page - 1)}
      >
        Previous
      </button>{" "}
      {page + 1}{" "}
      <button
        className="btn outline"
        disabled={!next}
        onClick={() => change(page + 1)}
      >
        Next
      </button>
    </div>
  );
}
function FileDrop() {
  const [dragging, setDragging] = useState(false);
  const [files, setFiles] = useState<string[]>([]);
  return (
    <label className={"fileDrop " + (dragging ? "dragging" : "")}>
      <CloudUpload size={27} />
      {files.length
        ? files.length + " PDF" + (files.length > 1 ? "s" : "") + " selected"
        : "Drop PDFs here or click to browse"}
      <small>
        {files.length ? files.join(", ") : "Select one or more text-based PDFs"}
      </small>
      <input
        type="file"
        name="file"
        required
        accept="application/pdf"
        multiple
        aria-label="PDF files"
        onDragOver={() => setDragging(true)}
        onDragLeave={() => setDragging(false)}
        onDrop={() => setDragging(false)}
        onChange={(e) =>
          setFiles(Array.from(e.target.files || [], (file) => file.name))
        }
      />
    </label>
  );
}
type Confirmation = {
  title: string;
  description: string;
  submit: () => Promise<unknown>;
};
function Content({ section }: { section: string }) {
  const { user } = useSession(),
    [data, setData] = useState<any>(),
    [filter, setFilter] = useState(""),
    [query, setQuery] = useState(""),
    [page, setPage] = useState(0),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [rev, setRev] = useState(0),
    [view, setView] = useState(""),
    [uploading, setUploading] = useState("");
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null),
    [batch, setBatch] = useState(0);
  const stats = section === "overview",
    docs = section === "documents",
    base = "/admin/" + (stats ? "analytics" : section);
  const pending =
    docs &&
    data?.some((x: any) =>
      ["queued", "indexing"].includes(x.processing_status),
    );
  useEffect(() => {
    const controller = new AbortController();
    const get = () =>
      api
        .get(base, {
          params: {
            q: query,
            offset: page * 25,
            ...(filter
              ? docs
                ? { status: filter }
                : filter === "inactive"
                  ? { active: false }
                  : { role: filter }
              : {}),
          },
          signal: controller.signal,
        })
        .then((r) => setData(r.data))
        .catch((e) => {
          if (!controller.signal.aborted) setError(explain(e));
        });
    const timer = setTimeout(get, 200),
      poll = pending ? setInterval(get, 2500) : undefined;
    return () => {
      clearTimeout(timer);
      clearInterval(poll);
      controller.abort();
    };
  }, [query, page, filter, rev, pending]);
  async function action(fn: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(explain(e));
    } finally {
      setRev((n) => n + 1);
      setBusy(false);
      setUploading("");
    }
  }
  async function upload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget,
      fields = new FormData(form);
    await action(async () => {
      const errors = [];
      for (const file of fields.getAll("file") as File[]) {
        setUploading(file.name);
        const payload = new FormData();
        payload.append("file", file);
        payload.append("source_license", String(fields.get("license")));
        if (fields.get("url"))
          payload.append("source_url", String(fields.get("url")));
        try {
          await api.post(base + "/upload", payload, { timeout: 180000 });
        } catch (e) {
          errors.push(file.name + " · " + explain(e));
        }
      }
      if (errors.length) setError(errors.join(" / "));
      else {
        form.reset();
        setBatch((n) => n + 1);
      }
      setPage(0);
      setQuery("");
      setFilter("");
    });
  }
  function account(id: string, changes: object) {
    setConfirmation({
      title: "Update account?",
      description:
        "Changing the account status or role signs the user out of every session.",
      submit: () => api.patch(base + "/" + id, changes),
    });
  }
  return (
    <main className="stack">
      <div className="between">
        <div>
          <span className="eyebrow">Administration</span>
          <h1>{routes.find((r) => r.id === section)?.label}</h1>
        </div>
        <div className="flex">
          <button
            title="Refresh"
            className="icon"
            onClick={() => {
              setError("");
              setRev((n) => n + 1);
            }}
          >
            <RefreshCcw />
          </button>
          <Theme />
        </div>
      </div>
      <ErrorBox text={error} />
      {docs && (
        <form className="panel stack" onSubmit={upload}>
          <h2>Upload medical PDFs</h2>
          <p>
            Only add reviewed material you have permission to use. Apply the
            same license to each file in this batch.
          </p>
          <div className="grid md:grid-cols-2 gap-4">
            <label>
              License or permission
              <input name="license" required maxLength={240} />
            </label>
            <label>
              Source URL (optional)
              <input type="url" name="url" />
            </label>
          </div>
          <FileDrop key={batch} />
          <button className="btn" disabled={busy}>
            <Upload /> Upload and index
          </button>
          {uploading && <small>Uploading {uploading}…</small>}
        </form>
      )}
      {!stats && (
        <div className="flex gap-3">
          <input
            className="field"
            placeholder={"Search " + section}
            value={query}
            maxLength={100}
            onChange={(e) => {
              setPage(0);
              setQuery(e.target.value);
            }}
          />
          <select
            aria-label="Filter"
            className="max-w-36"
            value={filter}
            onChange={(e) => {
              setPage(0);
              setFilter(e.target.value);
            }}
          >
            <option value="">All</option>
            {(docs
              ? ["queued", "indexing", "failed", "ready"]
              : ["user", "admin", "inactive"]
            ).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </div>
      )}
      {(!data || busy) && !error && <Busy />}
      {data &&
        (stats ? (
          <Analytics data={data} />
        ) : (
          <>
            <div className="panel overflow-auto">
              <table>
                <thead>
                  <tr>
                    {(docs
                      ? ["Document", "Pages", "Indexing", "Actions"]
                      : ["Account", "Role", "Status", "Actions"]
                    ).map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.map((r: any) => (
                    <tr key={r.id}>
                      {docs ? (
                        <>
                          <td>
                            {r.title}
                            <small>{r.filename}</small>
                          </td>
                          <td>{r.total_pages}</td>
                          <td>
                            {r.processing_status} · {r.progress}%
                            <progress max="100" value={r.progress} />
                            <small>{r.error}</small>
                          </td>
                          <td>
                            <button
                              title="Preview"
                              className="icon"
                              onClick={() => setView(r.id)}
                            >
                              <Eye />
                            </button>
                            {r.processing_status === "failed" && (
                              <button
                                title="Re-index"
                                className="icon"
                                disabled={busy}
                                onClick={() =>
                                  action(() =>
                                    api.post(base + "/" + r.id + "/reindex"),
                                  )
                                }
                              >
                                <RefreshCcw />
                              </button>
                            )}
                            <button
                              title="Delete document"
                              className="icon"
                              disabled={
                                busy || r.processing_status === "indexing"
                              }
                              onClick={() =>
                                setConfirmation({
                                  title: "Delete document?",
                                  description:
                                    "Remove “" +
                                    r.title +
                                    "”, its embeddings and linked citations from the library.",
                                  submit: () => api.delete(base + "/" + r.id),
                                })
                              }
                            >
                              <Trash2 />
                            </button>
                          </td>
                        </>
                      ) : (
                        <>
                          <td>
                            {r.full_name}
                            <small>{r.email}</small>
                          </td>
                          <td>
                            <select
                              aria-label="Change role"
                              disabled={busy || user?.id === r.id}
                              value={r.role}
                              onChange={(e) =>
                                account(r.id, { role: e.target.value })
                              }
                            >
                              <option value="admin">Administrator</option>
                              <option value="user">User</option>
                            </select>
                          </td>
                          <td>{r.active ? "Active" : "Disabled"}</td>
                          <td>
                            <button
                              className="btn outline"
                              disabled={busy || user?.id === r.id}
                              onClick={() =>
                                account(r.id, { active: !r.active })
                              }
                            >
                              {r.active ? "Disable" : "Activate"}
                            </button>
                          </td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
              {!data.length && <p>No results</p>}
            </div>
            <Pages page={page} change={setPage} next={data.length === 25} />
          </>
        ))}
      {confirmation && (
        <Modal title={confirmation.title} close={() => setConfirmation(null)}>
          <p>{confirmation.description}</p>
          <div className="flex gap-3 justify-end">
            <button
              className="btn outline"
              onClick={() => setConfirmation(null)}
            >
              Cancel
            </button>
            <button
              className="btn"
              onClick={() => {
                setConfirmation(null);
                action(confirmation.submit);
              }}
            >
              Confirm
            </button>
          </div>
        </Modal>
      )}
      {view && <View id={view} close={() => setView("")} />}
    </main>
  );
}
export default function Admin() {
  const { section = "overview" } = useParams();
  const current = routes.some((r) => r.id === section) ? section : "overview";
  return (
    <div className="admin workspace">
      <aside>
        <Brand />
        {routes.map(({ id, label, icon: Icon }) => (
          <Link
            key={id}
            to={"/admin/" + id}
            className={id === current ? "selected" : ""}
          >
            <Icon />
            {label}
          </Link>
        ))}
        <Link to="/chat">
          <ArrowLeft />
          Back to chat
        </Link>
      </aside>
      <Content key={current} section={current} />
    </div>
  );
}
