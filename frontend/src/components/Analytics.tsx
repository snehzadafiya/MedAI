import { useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  CartesianGrid,
  XAxis,
  YAxis,
} from "recharts";
import {
  Users,
  MessagesSquare,
  MessageSquareText,
  BookOpen,
  Timer,
  ScanSearch,
  Gauge,
  ShieldAlert,
  Layers3,
  ThumbsUp,
  ThumbsDown,
  CircleHelp,
} from "lucide-react";
type Breakdown = Record<string, number>;
type AnalyticsData = {
  users: number;
  conversations: number;
  messages: number;
  documents: number;
  document_chunks: number;
  latency: number | null;
  retrieval: number | null;
  similarity: number | null;
  unsupported_rate: number | null;
  error_rate: number | null;
  daily: { day: string; queries: number; latency: number | null }[];
  feedback: Breakdown;
  indexing: Breakdown;
  providers: Breakdown;
  outcomes: Breakdown;
};

function BreakdownCard({
  title,
  values,
}: {
  title: string;
  values: Breakdown;
}) {
  const total = Object.values(values).reduce((a, b) => a + b, 0);
  return (
    <article className="panel breakdown">
      <h2>{title}</h2>
      {Object.entries(values).map(([k, n]) => (
        <div className="distribution" key={k}>
          <div className="between">
            <span>{k}</span>
            <b>{n}</b>
          </div>
          <div>
            <i style={{ width: (100 * n) / total + "%" }} />
          </div>
        </div>
      ))}
      {!total && <p>No data yet</p>}
    </article>
  );
}
export function Analytics({ data: d }: { data: AnalyticsData }) {
  const [days, setDays] = useState(7);
  const history = d.daily.slice(-days);
  const totals = [
    { label: "Users", value: d.users, icon: Users },
    { label: "Conversations", value: d.conversations, icon: MessagesSquare },
    { label: "Messages", value: d.messages, icon: MessageSquareText },
    { label: "Documents", value: d.documents, icon: BookOpen },
  ];
  const metrics = [
    { label: "Indexed chunks", value: d.document_chunks, icon: Layers3 },
    { label: "Mean response time", value: d.latency, unit: " ms", icon: Timer },
    {
      label: "Retrieval time",
      value: d.retrieval,
      unit: " ms",
      icon: ScanSearch,
    },
    { label: "Mean top similarity", value: d.similarity, icon: Gauge },
    {
      label: "Unsupported",
      value: d.unsupported_rate,
      unit: "%",
      icon: CircleHelp,
    },
    { label: "Error rate", value: d.error_rate, unit: "%", icon: ShieldAlert },
    { label: "Helpful", value: d.feedback["1"] || 0, icon: ThumbsUp },
    { label: "Unhelpful", value: d.feedback["-1"] || 0, icon: ThumbsDown },
  ];
  return (
    <>
      <div className="metrics">
        {totals.map(({ label, value, icon: Icon }) => (
          <article key={label} className="panel">
            <div className="between">
              <p>{label}</p>
              <span>
                <Icon size={19} />
              </span>
            </div>
            <strong>{value.toLocaleString()}</strong>
          </article>
        ))}
      </div>
      <div className="between activity">
        <h2>Activity</h2>
        <div className="range">
          {[7, 30].map((n) => (
            <button
              key={n}
              aria-pressed={days === n}
              onClick={() => setDays(n)}
            >
              {n} active days
            </button>
          ))}
        </div>
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        {(["queries", "latency"] as const).map((k) => {
          const queries = k === "queries";
          const axes = (
            <>
              <CartesianGrid
                vertical={false}
                stroke="var(--line)"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="day"
                tickFormatter={(v) => String(v).slice(5)}
                fontSize={11}
                tick={{ fill: "var(--text)" }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                width={48}
                tick={{ fill: "var(--text)" }}
                fontSize={11}
                allowDecimals={!queries}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: "var(--paper)",
                  borderColor: "var(--line)",
                  color: "var(--ink)",
                  borderRadius: 12,
                }}
                cursor={{ fill: "var(--soft)" }}
              />
            </>
          );
          return (
            <div className="panel chart" key={k}>
              <h2>{queries ? "Daily queries" : "Response time"}</h2>
              <small>
                {queries ? "Questions asked" : "Daily mean in milliseconds"} ·
                UTC
              </small>
              {history.length ? (
                <ResponsiveContainer width="100%" height={194}>
                  {queries ? (
                    <BarChart data={history}>
                      {axes}
                      <Bar
                        dataKey={k}
                        fill="#00978c"
                        name="Questions"
                        maxBarSize={43}
                        radius={[7, 7, 0, 0]}
                      />
                    </BarChart>
                  ) : (
                    <LineChart data={history}>
                      {axes}
                      <Line
                        type="monotone"
                        dataKey={k}
                        stroke="#8876d7"
                        name="Latency (ms)"
                        strokeWidth={3}
                        dot={{ r: 5, fill: "var(--paper)" }}
                      />
                    </LineChart>
                  )}
                </ResponsiveContainer>
              ) : (
                <p>No activity yet</p>
              )}
            </div>
          );
        })}
      </div>
      <h2>Performance &amp; feedback</h2>
      <div className="panel performance">
        {metrics.map(({ label, value, unit, icon: Icon }) => (
          <div className="between" key={label}>
            <Icon size={16} />
            <span>{label}</span>
            <b>
              {value == null
                ? "—"
                : value.toLocaleString(undefined, {
                    maximumFractionDigits: unit ? 2 : 3,
                  }) + (unit || "")}
            </b>
          </div>
        ))}
      </div>
      <div className="grid lg:grid-cols-3 gap-4">
        <BreakdownCard title="Providers" values={d.providers} />
        <BreakdownCard title="Indexing" values={d.indexing} />
        <BreakdownCard title="Outcomes" values={d.outcomes} />
      </div>
    </>
  );
}
