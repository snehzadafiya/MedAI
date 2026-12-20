import { useState } from "react";
import { Sparkles } from "lucide-react";
import { useSession } from "../context/session";
import { api, explain } from "../services/api";
import { Modal } from "./Modal";
import { ErrorBox } from "./Common";

export function StudyAccess() {
  const { providers: p, reload } = useSession();
  const [open, setOpen] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const enabled = p.study_enabled;
  const q = p.quota;
  const available = p.study_available;
  const status = !available
    ? "Check availability"
    : !enabled
      ? "Review AI eligibility"
      : !q?.remaining || !q.shared_available
        ? "Daily AI allowance used"
        : q.remaining + " / " + q.limit + " AI requests left";
  async function submit(e: React.FormEvent, upgrade = false) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (enabled && !upgrade) {
        await api.delete("/study/consent");
      } else {
        await api.post("/study/consent", {
          questions: true,
          adult: true,
          india: true,
          professional: true,
        });
      }
      await reload();
      setOpen(false);
    } catch (e) {
      setError(explain(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button
        type="button"
        className="study-pill"
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => {
          setError("");
          setOpen(true);
        }}
      >
        <Sparkles size={15} />
        <span className="flex flex-col items-start gap-1 text-left">
          <strong className="text-base">AI and privacy</strong>
          <span>{status}</span>
        </span>
        {enabled && q && (
          <span aria-hidden className="study-meter">
            {Array.from({ length: 5 }, (_, i) => (
              <i
                key={i}
                className={
                  i * q.limit < 5 * q.remaining && q.shared_available
                    ? "full"
                    : ""
                }
              />
            ))}
          </span>
        )}
      </button>
      {open && (
        <Modal
          title="AI and privacy"
          close={() => {
            if (!busy) setOpen(false);
          }}
        >
          <form className="stack study-access" onSubmit={submit}>
            {available ? (
              <>
                <p>
                  Up to 20 free AI requests per account each day, subject to
                  shared capacity. Regenerations and requests that fail after
                  dispatch count too.
                </p>
                {q && (
                  <strong>
                    {q.remaining} of {q.limit} left · Resets{" "}
                    {new Date(q.resets_at).toLocaleString(undefined, {
                      weekday: "short",
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </strong>
                )}
                <p>
                  Google may review filtered general questions, public sources,
                  language and answers. For difficult questions, Europe PMC may
                  receive topic keywords. Some explanations have no matching
                  reference. MedAI saves your chat. Never enter personal or
                  sensitive information.
                </p>
              </>
            ) : (
              <p>
                AI assistance requires an eligible connection in India. You can
                still search the MedlinePlus library.
              </p>
            )}
            {enabled ? (
              <p>
                Withdrawing consent stops AI requests. Your saved chats and
                usage count stay the same.
              </p>
            ) : (
              available && (
                <>
                  <label className="study-check">
                    <input type="checkbox" required />I am at least 18 years
                    old.
                  </label>
                  <label className="study-check">
                    <input type="checkbox" required />I am currently in India.
                  </label>
                  <label className="study-check">
                    <input type="checkbox" required />I am using this developer
                    demo for professional or business evaluation and educational
                    information only. I will not seek medical advice.
                  </label>
                </>
              )
            )}
            {enabled && available && !p.study_questions && (
              <>
                <p>
                  Your current permission covers public passages and topic
                  labels only.
                </p>
                <button
                  className="btn"
                  disabled={busy}
                  type="button"
                  onClick={(e) => submit(e, true)}
                >
                  Allow filtered questions and research lookup
                </button>
              </>
            )}
            <ErrorBox text={error} />
            {(enabled || available) && (
              <button type="submit" disabled={busy} className="btn">
                {busy
                  ? "Please wait…"
                  : enabled
                    ? "Withdraw consent"
                    : "Confirm eligibility"}
              </button>
            )}
          </form>
        </Modal>
      )}
    </>
  );
}
