import {
  ArrowRight,
  ArrowUp,
  ArrowUpRight,
  BookOpen,
  ChevronDown,
  CirclePlay,
  ExternalLink,
  Menu,
  ShieldCheck,
  Sparkles,
  X,
  Search,
  Languages,
  MessagesSquare,
  Check,
  Copy,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useState, useRef } from "react";
import { Brand, Theme, disclaimer } from "../components/Common";
import { useSession } from "../context/session";
import { Modal } from "../components/Modal";
import TopicCards from "../components/TopicCards";
import { Library } from "../components/Library";
import { topics } from "../topics";
import "./landing.css";

const steps = [
  {
    icon: MessagesSquare,
    title: "Start with a question",
    copy: "Use everyday language. You can ask follow-up questions in the same conversation without repeating the whole story.",
  },
  {
    icon: Search,
    title: "Find relevant evidence",
    copy: "MedAI compares the meaning of your question with passages in its medical library. When there isn’t enough evidence, it says so.",
  },
  {
    icon: BookOpen,
    title: "Check the original page",
    copy: "Open a numbered citation to see the document, page and passage behind the answer.",
  },
  {
    icon: Languages,
    title: "Choose your language",
    copy: "With a connected language model, you can ask for an explanation in English, Hindi or Gujarati. Quoted passages stay in their original language.",
  },
];
const common = [
  [
    "Can MedAI diagnose a condition?",
    disclaimer +
      " Ask a qualified clinician about diagnosis, treatment or medication. For an emergency, contact local emergency services immediately.",
  ],
  [
    "How reliable are the answers?",
    "The assistant can misunderstand questions, miss important context or give an incorrect answer. Check the cited passages and consult a healthcare professional before making a health decision.",
  ],
  [
    "What happens to my questions?",
    "Signed-in conversations stay in your account until deleted. With a cloud model, your question, recent chat history and selected passages may be sent to the provider. Leave out personal identifiers and medical records.",
  ],
];
function Example({ initial, close }: { initial: number; close: () => void }) {
  const [index, setIndex] = useState(initial),
    [copied, setCopied] = useState(false),
    [failed, setFailed] = useState(false);
  const t = topics[index],
    { user, setDraft } = useSession();
  return (
    <Modal title="Example chat" close={close}>
      <div className="examples" aria-label="Choose an example">
        {topics.map((item, i) => (
          <button
            key={item.id}
            aria-pressed={index === i}
            onClick={() => {
              setIndex(i);
              setCopied(false);
              setFailed(false);
            }}
          >
            {item.title}
          </button>
        ))}
      </div>
      <div key={t.id} className="sample-answer" aria-live="polite">
        <div className="question">{t.question}</div>
        <div className="sample-author">
          <img src="/mark.svg" alt="" />
          MedAI
          <button
            className="icon"
            title="Copy answer"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(t.answer);
                setCopied(true);
              } catch {
                setFailed(true);
              }
            }}
          >
            {copied ? <Check /> : <Copy />}
          </button>
        </div>
        {failed && (
          <small>Clipboard blocked. Select the answer to copy it.</small>
        )}
        <p>
          {t.answer} <sup>[1]</sup>
        </p>
        <details className="example-source">
          <summary>
            <BookOpen size={17} />
            [1] Health Basics · p. {t.page}
            <ChevronDown size={17} />
          </summary>
          <p>
            This example comes from a MedAI educational handout based on CDC
            guidance.
          </p>
          <a
            href={"https://www.cdc.gov/" + t.path + "/index.html"}
            target="_blank"
            rel="noreferrer"
          >
            CDC · {t.source} <ExternalLink size={14} />
          </a>
        </details>
      </div>
      <Link
        className="btn"
        onClick={() => setDraft(t.question)}
        to={user ? "/chat" : "/register"}
      >
        Continue in chat <ArrowRight />
      </Link>
    </Modal>
  );
}

export default function Landing() {
  const { user, setDraft } = useSession(),
    nav = useNavigate();
  const [open, setOpen] = useState(false),
    [example, setExample] = useState<number | null>(null),
    [active, setActive] = useState(0);
  const start = user ? "/chat" : "/register";
  const art = useRef<HTMLDivElement>(null);
  return (
    <div className="landing" id="home">
      <header className="mast">
        <div className="wrap between">
          <Brand />
          <nav className={open ? "opened" : ""} onClick={() => setOpen(false)}>
            <a href="#home">Home</a>
            <a href="#topics">Health topics</a>
            <a href="#how">How it works</a>
            <a href="#safety">Safety</a>
            <Link className="mobile-cta" to={start}>
              {user ? "Open chat" : "Get started"}
              <ArrowRight size={15} />
            </Link>
          </nav>
          <div className="actions">
            <Theme />
            {!user && <Link to="/login">Log in</Link>}
            <Link className="btn" to={start}>
              {user ? "Open chat" : "Start chatting"} <ArrowUpRight />
            </Link>
            <button
              className="icon mobile"
              title="Menu"
              aria-expanded={open}
              onClick={() => setOpen(!open)}
            >
              {open ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <main>
        <section
          className="hero"
          onPointerMove={(e) => {
            if (e.pointerType !== "mouse") return;
            const b = e.currentTarget.getBoundingClientRect();
            art.current?.style.setProperty(
              "--mx",
              (e.clientX - b.left - b.width / 2) * 0.016 + "px",
            );
            art.current?.style.setProperty(
              "--my",
              (e.clientY - b.top - b.height / 2) * 0.026 + "px",
            );
          }}
          onPointerLeave={() => {
            art.current?.removeAttribute("style");
          }}
        >
          <div className="hero-art" aria-hidden ref={art}>
            <img
              src="/helix.webp"
              alt=""
              fetchPriority="high"
              width={1536}
              height={1024}
            />
          </div>
          <div className="wrap">
            <div className="intro">
              <div className="eyebrow">
                <Sparkles size={17} /> Health information
              </div>
              <h1>
                Your health,
                <br />
                <em>clearly explained.</em>
              </h1>
              <p>
                Ask a health question and get an answer in plain language with
                sources you can check.
              </p>
              <form
                className="ask"
                onSubmit={(e) => {
                  e.preventDefault();
                  const text = String(
                    new FormData(e.currentTarget).get("question") || "",
                  ).trim();
                  if (text) {
                    setDraft(text);
                    nav(start);
                  } else e.currentTarget.querySelector("input")?.focus();
                }}
              >
                <input
                  name="question"
                  aria-label="Try a health question"
                  autoComplete="off"
                  placeholder="Ask a health question..."
                  maxLength={2000}
                  required
                />
                <button className="btn" title="Continue to chat">
                  <ArrowUp />
                </button>
              </form>
              <div className="hero-actions">
                <button onClick={() => setExample(0)}>
                  <CirclePlay size={19} /> Try an example
                </button>
                <span />
                <small>
                  <ShieldCheck size={16} /> Educational use only
                </small>
              </div>
            </div>
          </div>
        </section>
        <section id="topics" className="wrap collection">
          <div className="between">
            <h2>Explore health topics</h2>
            <button className="underlink" onClick={() => setExample(0)}>
              View examples <ArrowRight size={17} />
            </button>
          </div>
          <TopicCards onChoose={setExample} />
          <Library />
        </section>
        <section id="how" className="wrap walkthrough">
          <div>
            <span className="eyebrow">How it works</span>
            <h2>
              From question
              <br />
              to <em>source.</em>
            </h2>
            <p>
              MedAI searches a medical document library before answering. You
              can read the evidence for yourself.
            </p>
            <button className="btn outline" onClick={() => setExample(1)}>
              Explore a sample answer <ArrowUpRight />
            </button>
          </div>
          <div>
            {steps.map(({ icon: Icon, title, copy }, i) => (
              <div className="step" key={title}>
                <button
                  aria-expanded={active === i}
                  onClick={() => setActive(active === i ? -1 : i)}
                >
                  <Icon />
                  {title}
                  <ChevronDown />
                </button>
                {active === i && <p>{copy}</p>}
              </div>
            ))}
          </div>
        </section>
        <section id="safety">
          <div className="wrap safety-content">
            <div>
              <ShieldCheck size={34} />
              <h2>Safety &amp; privacy</h2>
              <p>{disclaimer}</p>
            </div>
            <div>
              {common.map(([title, copy]) => (
                <details key={title} className="step">
                  <summary>
                    {title}
                    <ChevronDown />
                  </summary>
                  <p>{copy}</p>
                </details>
              ))}
            </div>
          </div>
        </section>
      </main>
      <footer className="wrap between">
        <Brand />
        <p>
          For educational use only. The CDC, ATSDR, HHS and U.S. Government do
          not endorse MedAI.
        </p>
        <a className="underlink" href="#home">
          Back to top <ArrowUp size={16} />
        </a>
      </footer>
      {example !== null && (
        <Example initial={example} close={() => setExample(null)} />
      )}
    </div>
  );
}
