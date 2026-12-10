// Dump the real component contracts of OpenUI's built-in libraries.
// `toJSONSchema()` returns a JSON Schema whose `$defs` hold one entry per
// component; we print names, prop order and types so a deterministic
// generator can emit valid OpenUI Lang.
import { openuiChatLibrary, openuiLibrary } from "@openuidev/react-ui";

function describe(name, lib) {
  const schema = lib.toJSONSchema();
  console.log(`\n===== ${name}`);
  console.log("top-level keys:", Object.keys(schema).join(", "));
  console.log("root:", schema.root ?? lib.root ?? "(unknown)");
  const defs = schema.$defs ?? {};
  const names = Object.keys(defs).sort();
  console.log(`components (${names.length}):`, names.join(", "));

  for (const key of names) {
    const def = defs[key];
    const props = def.properties ?? {};
    const required = new Set(def.required ?? []);
    const order = def["x-prop-order"] ?? def["x-props"] ?? Object.keys(props);
    const rendered = (Array.isArray(order) ? order : Object.keys(props))
      .map((prop) => {
        const spec = props[prop] ?? {};
        const type = spec.type ?? (spec.$ref ? spec.$ref.split("/").pop() : spec.anyOf ? "anyOf" : "?");
        const items = spec.items?.type ?? (spec.items?.$ref ? spec.items.$ref.split("/").pop() : undefined);
        const enumValues = spec.enum ? `{${spec.enum.join("|")}}` : "";
        const binding = spec["x-binding"] ? "$" : "";
        return `${prop}${required.has(prop) ? "" : "?"}:${binding}${type}${items ? `<${items}>` : ""}${enumValues}`;
      })
      .join(", ");
    console.log(`\n- ${key}(${rendered})`);
    if (def.description) console.log(`    ${String(def.description).slice(0, 160)}`);
  }
}

describe("openuiChatLibrary", openuiChatLibrary);
describe("openuiLibrary", openuiLibrary);
