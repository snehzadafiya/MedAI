import "./auth.css";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Eye, EyeOff, ArrowRight } from "lucide-react";
import { api, setToken, explain } from "../services/api";
import { useSession } from "../context/session";
import { Brand, Busy, ErrorBox, Theme, disclaimer } from "../components/Common";
export default function Auth({ register }: { register: boolean }) {
  const { reload } = useSession(),
    [show, setShow] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(
        register ? "/auth/register" : "/auth/login",
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      setToken(data.access_token);
      await reload();
    } catch (e) {
      setError(explain(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="auth">
      <div className="flex justify-between">
        <Brand />
        <Theme />
      </div>
      <section className="auth-layout">
        <div className="auth-art">
          <div>
            <div className="eyebrow">MedAI · Health library</div>
            <h2>
              Understand your <em>health.</em>
            </h2>
            <p>
              Find an answer, read the source and keep your questions in one
              place.
            </p>
          </div>
        </div>
        <form onSubmit={submit} className="stack">
          <h1>{register ? "Create your account" : "Welcome back"}</h1>
          <p>
            {register
              ? "This educational demo saves your chats. Use a nickname and keep personal medical details out of your questions."
              : "Log in to continue to MedAI."}
          </p>
          {register && (
            <label>
              Full name
              <input
                required
                maxLength={100}
                autoComplete="name"
                name="full_name"
                placeholder="Your name"
              />
            </label>
          )}
          <label>
            Email address
            <input
              required
              type="email"
              name="email"
              autoComplete="email"
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <div className="relative">
              <input
                required
                type={show ? "text" : "password"}
                minLength={register ? 10 : 1}
                maxLength={128}
                autoComplete={register ? "new-password" : "current-password"}
                name="password"
                placeholder={
                  register ? "At least 10 characters" : "Your password"
                }
              />
              <button
                type="button"
                title={show ? "Hide password" : "Show password"}
                className="icon reveal"
                onClick={() => setShow(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </div>
          </label>
          <ErrorBox text={error} />
          <button disabled={busy} className="btn">
            {register ? "Create account" : "Log in"}{" "}
            {busy ? <Busy /> : <ArrowRight />}
          </button>
          <p className="text-center">
            {register ? "Already a member?" : "New to MedAI?"}{" "}
            <Link to={register ? "/login" : "/register"}>
              {register ? "Log in" : "Create an account"}
            </Link>
          </p>
        </form>
      </section>
      <small>{disclaimer}</small>
    </main>
  );
}
