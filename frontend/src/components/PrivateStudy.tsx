import { useState } from "react";
import { KeyRound, Lock, Sparkles } from "lucide-react";
import { useSession } from "../context/session";
import { api, explain } from "../services/api";
import { Modal } from "./Modal";
import { ErrorBox } from "./Common";

export function PrivateStudy({ compact = false }: { compact?: boolean }) {
  const { providers, reload, choose } = useSession();
  const [open, setOpen] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  if (!providers.private_study) return null;
  const unlocked = !!providers.models.study;
  async function update(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (unlocked) {
        await api.post("/study/lock");
      } else {
        const f = new FormData(e.currentTarget).get("pass");
        if (!(f instanceof File) || f.size !== 44 || !f.name.endsWith(".key"))
          throw Error("Select MedAI-private.key from your outputs folder.");
        const code = (await f.text()).trim();
        if (!/^[a-zA-Z0-9_-]{43}=$/.test(code))
          throw Error("Invalid pass file.");
        await api.post("/study/unlock", { code, confirmed: true });
      }
      choose(unlocked ? "education" : "study");
      await reload();
      setOpen(false);
    } catch (e) {
      setError(explain(e));
    } finally {
      setBusy(false);
    }
  }
  const label = unlocked ? "Lock private Gemini" : "Unlock private Gemini";
  return (
    <>
      <button
        className={compact ? "icon" : "btn outline"}
        type="button"
        title={label}
        aria-label={label}
        onClick={() => {
          setError("");
          setOpen(true);
        }}
      >
        {unlocked ? <Sparkles size={18} /> : <KeyRound size={18} />}{" "}
        {!compact && label}
      </button>
      {open && (
        <Modal
          title="Private Gemini"
          close={() => {
            if (!busy) setOpen(false);
          }}
        >
          <form className="stack study-access" onSubmit={update}>
            {unlocked ? (
              <p>
                Lock live generation on this browser and return to the study
                guides. Saved conversations stay in your account.
              </p>
            ) : (
              <>
                <p>
                  Ask a general question and get a fresh explanation grounded in
                  MedlinePlus. Only public passages, study topics, format and
                  language go to Google. Google may review those inputs and
                  outputs.
                </p>
                <p>
                  MedAI saves your chat. Keep personal details out. For
                  education only. No diagnosis, individual medical advice or
                  prescriptions.
                </p>
                <label>
                  Private pass file
                  <input name="pass" type="file" accept=".key" required />
                </label>
                <small>
                  Choose MedAI-private.key. Never upload an API key or .env
                  file. Access expires in eight hours or on sign-out.
                </small>
                <label className="study-check">
                  <input type="checkbox" required /> I am the developer, at
                  least 18 and using this demo in India.
                </label>
              </>
            )}
            <ErrorBox text={error} />
            <button type="submit" disabled={busy} className="btn">
              {unlocked ? <Lock size={18} /> : <Sparkles size={18} />}
              {busy
                ? "Please wait…"
                : unlocked
                  ? "Lock Gemini"
                  : "Enable live Gemini"}
            </button>
          </form>
        </Modal>
      )}
    </>
  );
}
