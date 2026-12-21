import { useEffect, useState } from "react";
import { BookOpen, ExternalLink } from "lucide-react";
import { split } from "../services/connection";
import { Modal } from "./Modal";

type Entry = { title: string; aliases: string[]; summary: string; url: string };
export function Library() {
  const [open, setOpen] = useState(false),
    [entries, setEntries] = useState<Entry[]>([]),
    [failed, fail] = useState(false),
    [q, search] = useState(""),
    [size, limit] = useState(12);
  useEffect(() => {
    if (!open || entries.length) return;
    const ctrl = new AbortController();
    fail(false);
    fetch(split ? "/topics.json" : "/api/v1/study/topics", {
      signal: ctrl.signal,
      credentials: "omit",
    })
      .then(async (r) => {
        if (!r.ok) throw Error();
        setEntries(await r.json());
      })
      .catch(() => {
        if (!ctrl.signal.aborted) fail(true);
      });
    return () => ctrl.abort();
  }, [open, entries]);
  const matches = entries.filter((x) =>
    [x.title, ...x.aliases].some((t) =>
      t.toLowerCase().includes(q.toLowerCase().trim()),
    ),
  );
  return (
    <>
      <button
        className="btn outline"
        style={{ margin: "24px auto 0", display: "flex", maxWidth: "100%" }}
        onClick={() => setOpen(true)}
      >
        <BookOpen size={17} />
        Browse the free library
      </button>
      {open && (
        <Modal title="MedlinePlus library" close={() => setOpen(false)}>
          <div className="stack">
            <small>
              Public health information from the National Library of Medicine.
              Search stays in this browser. For education only.
            </small>
            <label>
              Search topics
              <input
                type="search"
                value={q}
                placeholder="Try asthma or migraine"
                onChange={(e) => {
                  search(e.target.value);
                  limit(12);
                }}
              />
            </label>
            {failed ? (
              <p role="alert">
                Unable to load topics. Close and reopen the library to retry.
              </p>
            ) : !entries.length ? (
              <p role="status">Loading topics…</p>
            ) : (
              <>
                <small aria-live="polite">
                  {matches.length.toLocaleString("en-US")} matching topics
                </small>
                {matches.slice(0, size).map((x) => (
                  <details key={x.url} style={{ lineHeight: 1.6 }}>
                    <summary
                      style={{
                        cursor: "pointer",
                        color: "var(--teal)",
                        fontWeight: 650,
                      }}
                    >
                      {x.title}
                    </summary>
                    <p>{x.summary}</p>
                    <a
                      className="underlink"
                      href={x.url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Read on MedlinePlus <ExternalLink size={14} />
                    </a>
                  </details>
                ))}
                {matches.length > size && (
                  <button
                    className="btn outline"
                    onClick={() => limit(size + 12)}
                  >
                    Show more topics
                  </button>
                )}
              </>
            )}
          </div>
        </Modal>
      )}
    </>
  );
}
