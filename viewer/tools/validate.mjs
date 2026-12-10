// Validate an OpenUI Lang program against the real component library.
// Usage: node tools/validate.mjs <program.oui>
import { readFileSync } from "node:fs";
import { createParser } from "@openuidev/react-lang";
import { openuiChatLibrary } from "@openuidev/react-ui";

const file = process.argv[2];
if (!file) {
  console.error("usage: node tools/validate.mjs <program.oui>");
  process.exit(2);
}

const program = readFileSync(file, "utf8");
const result = createParser(openuiChatLibrary.toJSONSchema(), "Card").parse(program);
const meta = result.meta ?? {};
const errors = meta.errors ?? [];
const unresolved = meta.unresolved ?? [];
const orphaned = meta.orphaned ?? [];

const ok =
  result.root !== null &&
  !meta.incomplete &&
  errors.length === 0 &&
  unresolved.length === 0 &&
  orphaned.length === 0;

console.log(
  JSON.stringify(
    {
      file,
      ok,
      hasRoot: result.root !== null,
      incomplete: Boolean(meta.incomplete),
      errors,
      unresolved,
      orphaned,
    },
    null,
    2,
  ),
);

process.exit(ok ? 0 : 1);
