import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";

// Publish only public library fields, never embeddings or application data.
const topics = JSON.parse(gunzipSync(readFileSync("data/medline.json.gz")));
const catalog = topics.map(({ title, aliases, summary, url }) => ({ title, aliases, summary, url }));
writeFileSync("frontend/dist/topics.json", JSON.stringify(catalog));
for (const file of ["_redirects", "_headers"]) {
  copyFileSync("deploy/" + file, "frontend/dist/" + file);
}
