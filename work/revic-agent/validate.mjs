import { readFile } from "node:fs/promises";
import { resolve } from "node:path";

const root = new URL(".", import.meta.url);
const config = JSON.parse(await readFile(new URL("agent-config.json", root), "utf8"));
const sourceDocument = await readFile(new URL(config.instructionsFile, root), "utf8");
const instructionsMatch = sourceDocument.match(/```text\r?\n([\s\S]*?)\r?\n```/);
if (!instructionsMatch) {
  console.error("Instructions code block was not found in the specification source");
  process.exit(1);
}
const instructions = instructionsMatch[1];

const requiredSections = [
  "【問い合わせの要点】",
  "【確認事項】",
  "【回答案】",
  "【参照元】"
];
const errors = [];

if (instructions.length > 8000) errors.push(`Instructions exceeds 8000 characters: ${instructions.length}`);
for (const section of requiredSections) {
  if (!instructions.includes(section)) errors.push(`Missing output section: ${section}`);
}
if (!instructions.includes("K-1") || !instructions.includes("K-2") || !instructions.includes("K-3")) {
  errors.push("Instructions must describe K-1, K-2, and K-3");
}
if (instructions.includes("https://") || instructions.includes(".xlsx") || instructions.includes(".pdf")) {
  errors.push("Instructions must not contain URLs or knowledge file names");
}
if (config.settings.usePowerAutomate) {
  errors.push("Power Automate must remain disabled");
}
if (config.settings.customTopics !== false) {
  errors.push("Custom topics must remain disabled for the generative grounded answer flow");
}
if (config.knowledge.find((source) => source.id === "K-2")?.status !== "provisional") {
  errors.push("K-2 must remain provisional");
}
if (config.knowledge.find((source) => source.id === "K-3")?.sites?.length !== 4) {
  errors.push("K-3 must define four public help sites");
}
if (config.knowledge.find((source) => source.id === "K-1")?.environmentSpecific !== true) {
  errors.push("K-1 must remain environment-specific");
}
if (config.knowledge.find((source) => source.id === "K-2")?.environmentSpecific !== true) {
  errors.push("K-2 must remain environment-specific");
}

if (errors.length) {
  console.error(errors.join("\n"));
  process.exitCode = 1;
} else {
  console.log(`REVIC agent definition is valid (${instructions.length} instruction characters)`);
}