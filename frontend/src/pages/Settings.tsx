import { useState } from "react";
import { Link } from "react-router-dom";
import { Modal } from "../components/Modal";
import { PrivateStudy } from "../components/PrivateStudy";
import {
  ArrowLeft,
  UserRound,
  SlidersHorizontal,
  KeyRound,
  Database,
} from "lucide-react";
import { useSession } from "../context/session";
import { api, explain } from "../services/api";
import { ErrorBox, Model, Theme, Busy } from "../components/Common";
import "../workspace.css";
import "../chat.css";
export default function Settings() {
  const { user, logout, reload, dark } = useSession(),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [status, setStatus] = useState("");
  const [deleting, setDeleting] = useState(false);
  async function action(f: () => Promise<void>) {
    setBusy(true);
    setError("");
    setStatus("");
    try {
      await f();
    } catch (e) {
      setError(explain(e));
    } finally {
      setBusy(false);
    }
  }
  function submit(e: React.FormEvent<HTMLFormElement>, password = false) {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    action(async () => {
      if (password) {
        await api.post("/users/change-password", data);
        await logout();
      } else {
        await api.patch("/users/profile", data);
        await reload();
        setStatus("Profile saved");
      }
    });
  }
  return (
    <main className="settings stack">
      <Link to="/chat" className="flex gap-2">
        <ArrowLeft />
        Back to chat
      </Link>
      <div className="between">
        <h1>Settings</h1>
        {busy && <Busy />}
      </div>
      <div className="sticky top-2">
        <ErrorBox text={error} />
        {status && (
          <div role="status" className="pill">
            {status}
          </div>
        )}
      </div>
      <form onSubmit={(e) => submit(e)} className="panel stack">
        <h2>
          <UserRound />
          Profile
        </h2>
        <p>{user?.email}</p>
        <label>
          Full name
          <input
            required
            maxLength={100}
            defaultValue={user?.full_name}
            name="full_name"
          />
        </label>
        <label>
          Preferred answer language
          <select
            name="preferred_language"
            defaultValue={user?.preferred_language}
          >
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
            <option value="gu">ગુજરાતી</option>
          </select>
        </label>
        <button disabled={busy} className="btn">
          Save profile
        </button>
      </form>
      <section className="panel stack">
        <h2>
          <SlidersHorizontal />
          Preferences on this device
        </h2>
        <label>
          Answer provider
          <Model />
        </label>
        <small>
          Study guides use prepared explanations. Private Gemini generates a new
          answer from public MedlinePlus summaries. Other connected cloud models
          may receive your question and recent context.
        </small>
        <PrivateStudy />
        <div className="between">
          {dark ? "Dark" : "Light"} theme
          <Theme />
        </div>
      </section>
      <form onSubmit={(e) => submit(e, true)} className="panel stack">
        <h2>
          <KeyRound />
          Change password
        </h2>
        {["current", "new"].map((k) => (
          <label key={k}>
            {k === "current" ? "Current" : "New"} password
            <input
              required
              autoComplete={k + "-password"}
              minLength={10}
              maxLength={128}
              type="password"
              name={k + "_password"}
            />
          </label>
        ))}
        <button disabled={busy} className="btn outline">
          Update password and sign out
        </button>
      </form>
      <section className="panel stack">
        <h2>
          <Database />
          Conversation data
        </h2>
        <p>
          Chats are stored until deleted. Deleting them also removes their
          citations and feedback.
        </p>
        <button
          className="danger"
          disabled={busy}
          onClick={() => setDeleting(true)}
        >
          Delete all conversations
        </button>
        {deleting && (
          <Modal
            title="Delete all conversations?"
            close={() => setDeleting(false)}
          >
            <p>
              This will permanently erase every conversation, citation and
              rating on your account.
            </p>
            <div className="flex justify-end gap-3">
              <button
                className="btn outline"
                onClick={() => setDeleting(false)}
              >
                Cancel
              </button>
              <button
                className="btn destructive"
                onClick={() => {
                  setDeleting(false);
                  action(async () => {
                    await api.delete("/conversations");
                    setStatus("All chats deleted");
                  });
                }}
              >
                Delete all
              </button>
            </div>
          </Modal>
        )}
      </section>
    </main>
  );
}
