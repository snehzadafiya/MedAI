import { memo, useState, Children, type ReactNode } from "react";
import Markdown from "react-markdown";
import gfm from "remark-gfm";
import {
  BookOpen,
  Copy,
  ThumbsUp,
  ThumbsDown,
  Check,
  RotateCcw,
  ChevronDown,
  ExternalLink,
} from "lucide-react";
import type { Message } from "../types";
import { api, explain } from "../services/api";
export const Answer = memo(function Answer({
  m,
  retry,
  fail,
}: {
  m: Message;
  retry?: () => void;
  fail: (e: string) => void;
}) {
  const [rating, setRating] = useState(m.rating),
    [copied, setCopied] = useState(false);
  const answer = m.content.replace(
    /^\*\*(?:(?:Daily Gemini limit reached|Today's shared Gemini allowance is used up|Source excerpt) · MedlinePlus|Gemini unavailable · MedlinePlus excerpt|From the indexed source|मूल स्रोत से अंश|મૂળ સ્રોતમાંથી અંશ)\*\*\s*/gm,
    "",
  );
  function withSources(children: ReactNode) {
    if (!m.citations.length) return children;
    return Children.map(children, (child) => {
      if (typeof child !== "string") return child;
      return child.split(/(\[\d{1,3}\])/g).map((piece, i) => {
        if (i % 2 === 0) return piece;
        const ref = m.citations.find(
          (c) => c.index === Number(piece.slice(1, -1)),
        );
        if (!ref) return piece;
        const target = "source-" + m.id + "-" + ref.index;
        return (
          <button
            key={i}
            aria-controls={target}
            className="inline-cite"
            title={ref.title + (ref.page ? " · p. " + ref.page : "")}
            aria-label={"Read source " + ref.index}
            onClick={() => {
              const details = document.getElementById(
                target,
              ) as HTMLDetailsElement | null;
              if (!details) return;
              details.open = true;
              details.querySelector("summary")?.focus({ preventScroll: true });
              details.scrollIntoView({ block: "nearest" });
            }}
          >
            {ref.index}
          </button>
        );
      });
    });
  }
  async function vote(r: number) {
    try {
      await api.post("/messages/" + m.id + "/feedback", { rating: r });
      setRating(r);
    } catch (e) {
      fail(explain(e));
    }
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(answer);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      fail("Clipboard access blocked. Select the response to copy it.");
    }
  }
  return (
    <div className={"answer " + (m.outcome || "")}>
      <div className="bot">
        <img src="/mark.svg" alt="" />
      </div>
      <div className="min-w-0 flex-1">
        <strong>MedAI</strong>
        <time>
          {new Date(m.created_at).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </time>
        <div className="markdown">
          <Markdown
            remarkPlugins={[gfm]}
            components={{
              p: ({ children }) => <p>{withSources(children)}</p>,
              li: ({ children }) => <li>{withSources(children)}</li>,
              td: ({ children }) => <td>{withSources(children)}</td>,
            }}
            skipHtml
            disallowedElements={["img", "a"]}
            unwrapDisallowed
          >
            {answer}
          </Markdown>
        </div>
        {m.citations.map((c) => (
          <details
            id={"source-" + m.id + "-" + c.index}
            className="ref"
            key={c.index}
          >
            <summary>
              <BookOpen size={16} /> Reference {c.index}{" "}
              <ChevronDown size={17} />
            </summary>
            <strong className="block px-4 pt-3">
              {c.title}
              {c.page ? " · p. " + c.page : ""}
            </strong>
            <p className={c.page ? undefined : "study-source"}>{c.excerpt}</p>
            {c.credit ? (
              <small>{c.credit}</small>
            ) : (
              c.title.startsWith("MedlinePlus · ") && (
                <small>
                  Courtesy of MedlinePlus from the National Library of Medicine
                </small>
              )
            )}
            {c.url && (
              <a target="_blank" rel="noreferrer" href={c.url}>
                Open source <ExternalLink size={14} />
              </a>
            )}
          </details>
        ))}
        {m.search_url?.startsWith("https://www.google.com/search?") && (
          <a
            className="inline-flex items-center gap-2 text-sm underline underline-offset-4"
            href={m.search_url}
            target="_blank"
            rel="noreferrer"
          >
            Search trusted health sites on Google <ExternalLink size={14} />
          </a>
        )}
        {m.id && (
          <div className="answer-tools flex items-center gap-1 mt-2">
            <button title="Copy response" className="icon" onClick={copy}>
              {copied ? <Check /> : <Copy />}
            </button>
            {[1, -1].map((r) => (
              <button
                key={r}
                title={r === 1 ? "Helpful" : "Unhelpful"}
                aria-pressed={r === rating}
                className={"icon " + (r === rating ? "active" : "")}
                onClick={() => vote(r)}
              >
                {r > 0 ? <ThumbsUp /> : <ThumbsDown />}
              </button>
            ))}
            {retry && (
              <button className="icon" onClick={retry} title="Regenerate">
                <RotateCcw />
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
});
