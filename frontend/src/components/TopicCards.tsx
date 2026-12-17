import { ArrowUpRight } from "lucide-react";
import { topics } from "../topics";
export default function TopicCards({
  onChoose,
  disabled = false,
}: {
  onChoose: (index: number) => void;
  disabled?: boolean;
}) {
  return (
    <div className="topic-grid">
      {topics.map((t, i) => (
        <button
          key={t.id}
          disabled={disabled}
          className={"topic " + t.id}
          onClick={() => onChoose(i)}
          aria-label={t.question}
        >
          <img src={"/" + t.id + ".webp"} alt="" width="480" height="480" />
          <span className="topic-caption">{t.title}</span>
          <span className="topic-question">{t.question}</span>
          <span className="jump">
            <ArrowUpRight size={19} />
          </span>
        </button>
      ))}
    </div>
  );
}
