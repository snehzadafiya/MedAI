import type { Message } from "../types";
import { api } from "../services/api";
export function group(date: string) {
  const d = new Date(date),
    today = new Date(),
    yesterday = new Date();
  yesterday.setDate(today.getDate() - 1);
  if (d.toDateString() === today.toDateString()) return "Today";
  if (d.toDateString() === yesterday.toDateString()) return "Yesterday";
  return d.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}
export async function download(id: string, format: "md" | "txt") {
  let rows: Message[] = [];
  while (true) {
    const { data } = await api.get<Message[]>(
      "/conversations/" + id + "/messages",
      { params: { offset: rows.length, limit: 100 } },
    );
    rows = data.concat(rows);
    if (data.length < 100) break;
  }
  const text = rows
    .map(
      (m) =>
        (format === "md" ? "## " : "") +
        (m.role === "assistant" ? "MedAI" : "You") +
        " · " +
        m.created_at +
        "\n\n" +
        m.content +
        "\n" +
        m.citations
          .map(
            (c) =>
              "[" +
              c.index +
              "] " +
              c.title +
              (c.page ? " p. " + c.page : "") +
              (c.url ? " " + c.url : ""),
          )
          .join("\n"),
    )
    .join("\n\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([text], { type: "text/plain;charset=utf-8" }),
  );
  a.download = "medai-chat." + format;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
