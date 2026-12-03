import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL(".", import.meta.url));
const config = JSON.parse(await readFile(new URL("agent-config.json", import.meta.url), "utf8"));
const instructions = await readFile(new URL("instructions.md", import.meta.url), "utf8");
const errors = [];

for (const section of ["【問い合わせの要点】", "【確認事項】", "【回答案】", "【参照元】"]) {
  if (!instructions.includes(section)) errors.push(`Missing output section: ${section}`);
}
if (instructions.length > 8000) errors.push(`Instructions exceeds 8000 characters: ${instructions.length}`);
if (!instructions.includes("K-1") || !instructions.includes("K-2")) errors.push("K-1 and K-2 are required");
if (instructions.includes("enable_summarization") || instructions.includes("planUsedOutputs")) {
  errors.push("Instructions must not attempt to control internal orchestration parameters");
}
if (config.knowledge.length !== 2 || config.knowledge.some((source) => !["K-1", "K-2"].includes(source.id))) {
  errors.push("The new agent must contain only K-1 and K-2");
}
if (config.solution?.uniqueName !== "REVICTeamsAnswerNew" || config.solution?.publisherUniqueName !== "revicnew") {
  errors.push("The new agent must use the separate solution and publisher");
}
if (config.settings.customTopics !== false || config.settings.usePowerAutomate !== false) {
  errors.push("Custom topics and Power Automate must remain disabled");
}

if (errors.length) {
  console.error(errors.join("\n"));
  process.exitCode = 1;
} else {
  console.log(`New agent definition is valid (${instructions.length} instruction characters)`);
}
