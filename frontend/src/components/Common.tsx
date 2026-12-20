import { Moon, Sun, LoaderCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { useSession } from "../context/session";
export function Brand() {
  return (
    <Link to="/" className="brand">
      <img alt="" src="/mark.svg" />
      <span>
        Med<b>AI</b>
      </span>
    </Link>
  );
}
export function Theme() {
  const { dark, toggle } = useSession();
  return (
    <button
      className="icon"
      title={"Switch to " + (dark ? "light" : "dark") + " theme"}
      onClick={toggle}
    >
      {dark ? <Sun /> : <Moon />}
    </button>
  );
}
export function Busy() {
  return <LoaderCircle className="animate-spin" aria-label="Loading" />;
}
export function Model() {
  const { model, choose, providers } = useSession();
  return (
    <select
      aria-label="Model"
      value={model}
      onChange={(e) => choose(e.target.value)}
    >
      {Object.entries(providers.models).map(([k, v]) => (
        <option key={k} value={k}>
          {k === "extractive" || k === "education" || k === "study"
            ? v
            : k + " · " + v}
        </option>
      ))}
    </select>
  );
}
export const disclaimer =
  "MedAI provides educational information only. It cannot replace professional medical care.";
export function ErrorBox({ text }: { text: string }) {
  return text ? (
    <div role="alert" className="error">
      {text}
    </div>
  ) : null;
}
