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
    ? "AI privacy"
    : !enabled
      ? "Review AI eligibility"
      : !q?.remaining || !q.shared_available
        ? "Daily AI allowance used"
        : q.remaining + " / " + q.limit + " AI requests left";
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (enabled) {
        await api.delete("/study/consent");
      } else {
        await api.post("/study/consent", {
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
        onClick={() => {
          setError("");
          setOpen(true);
        }}
      >
        <Sparkles size={15} />
        <span>{status}</span>
        {enabled && q && (
          <span aria-hidden className="study-meter">
            {Array.from({ length: q.limit }, (_, i) => (
              <i
                key={i}
                className={i < q.remaining && q.shared_available ? "full" : ""}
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
                  Up to five free AI requests per account each day, subject to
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
                  MedAI sends public MedlinePlus passages, topic and format
                  labels, and language to Google. Google may review inputs and
                  outputs. MedAI saves your chat. Keep personal details out.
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
