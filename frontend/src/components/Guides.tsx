import { useState } from "react";
import { ArrowUpRight, BookOpen, ChevronRight, Sparkles } from "lucide-react";
import { Modal } from "./Modal";
import { api, explain } from "../services/api";

type Guide = { topic: string; question: string; gemini: boolean };

export function Guides({
  disabled,
  prepared,
  choose,
}: {
  disabled: boolean;
  prepared: boolean;
  choose: (question: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [entries, setEntries] = useState<Guide[]>([]);
  const [query, setQuery] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);
  async function browse() {
    setOpen(true);
    setLoading(true);
    setNotice("");
    setQuery("");
    try {
      const { data } = await api.get("/guides");
      setEntries(data.questions);
      if (!data.questions.length)
        setNotice(
          data.status === "indexing" || data.status === "queued"
            ? "The library is indexing. Try again in a moment."
            : "The health guide is unavailable.",
        );
    } catch (error) {
      setNotice(explain(error));
    } finally {
      setLoading(false);
    }
  }
  const filtered = entries.filter((item) =>
    (item.question + " " + item.topic)
      .toLowerCase()
      .includes(query.trim().toLowerCase()),
  );
  return (
    <>
      <button
        type="button"
        className="guide-open"
        disabled={disabled || loading}
        onClick={browse}
      >
        <BookOpen size={17} /> Browse health questions{" "}
        <ChevronRight size={16} />
      </button>
      {open && (
        <Modal title="Health library" close={() => setOpen(false)}>
          {loading ? (
            <div role="status">Opening the library…</div>
          ) : notice ? (
            <div role="status">
              {notice}
              <button className="btn mt-4" onClick={browse}>
                Retry
              </button>
            </div>
          ) : (
            <>
              <input
                type="search"
                className="field"
                placeholder="Search topics or questions"
                aria-label="Search health library"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <div className="guide-list">
                {filtered.map((item) => (
                  <button
                    key={item.question}
                    disabled={disabled}
                    onClick={() => {
                      setOpen(false);
                      choose(item.question);
                    }}
                  >
                    <span>
                      <small>{item.topic}</small>
                      {item.question}
                    </span>
                    {prepared && item.gemini ? (
                      <Sparkles aria-label="Prepared with Gemini" size={17} />
                    ) : (
                      <ArrowUpRight size={17} />
                    )}
                  </button>
                ))}
                {!filtered.length && (
                  <div role="status">
                    No matching questions. Try another topic.
                  </div>
                )}
              </div>
              <small className="guide-note">
                {prepared && entries.some((e) => e.gemini)
                  ? "Marked answers were prepared with Gemini using public sources. Your chat stays on MedAI."
                  : "Choose a question to see an answer with a page reference."}
              </small>
            </>
          )}
        </Modal>
      )}
    </>
  );
}
