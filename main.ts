// Quote the Launch: Most Engaging Post Wins — make.fun entry.
//
// The entry is a post on X. This program only copies POST.json, which
// holds the post's address, from this repository to /output. The house
// reads the post itself and writes its counts to /output/post.counts.json.

import { copyFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const repoDir = dirname(fileURLToPath(import.meta.url));
const postFile = join(repoDir, "POST.json");

mkdirSync("/output", { recursive: true });
copyFileSync(postFile, "/output/POST.json");
console.log("copied POST.json to /output/POST.json");
