import { Ajv, type ValidateFunction } from "ajv";
import { Ajv2020 } from "ajv/dist/2020.js";
import { Ajv2019 } from "ajv/dist/2019.js";
import { CommandError, object, parseArgs, unpack, type Schema, type Result } from "./protocol.js";

export { CommandError, type Result, type Schema };
export interface Options {
  aliases?: Record<string, string>;
  guidance?: Record<string, string>;
  hints?: Record<string, string>;
  detail?: "compact" | "full" | "key";
  visible?: Record<string, readonly string[]>;
  expanded?: readonly string[];
  server?: string;
}

interface Entry {
  name: string;
  description: string;
  schema: Schema;
  validate: ValidateFunction;
}

const word = /^[\p{L}\p{N}_][\p{L}\p{N}_.-]*$/u;
const intro = "One command: aru <action> --key value or aru <action> {JSON object}. " +
  "Text may contain spaces. Quote literal flags. Arrays/objects use JSON. " +
  "[…] optional fields. Use aru <group or action> --help if needed.\n";

export function keyOption(name: string, field: unknown): boolean {
  return object(field) && (field.type === "boolean" || (Array.isArray(field.enum) && !!field.enum.length)
    || ["query","filter","mode","scope","format","direction","range","target"].includes(name.replace(/[-_]/g,"").toLowerCase()));
}

function signature(schema: Schema, detail: Options["detail"], chosen?: readonly string[]) {
  const props = schema.properties ?? {};
  const keys = Object.keys(props);
  const required = schema.required ?? [];
  if ((!keys.length && schema.additionalProperties !== false) ||
      keys.some(k => !word.test(k)) || required.some(k => !Object.hasOwn(props, k))) return "{JSON}";
  function flag(k: string) {
    const field = props[k];
    let kind = "JSON";
    if (object(field)) {
      if (Array.isArray(field.enum) && [...JSON.stringify(field.enum)].length < 48) {
        kind = JSON.stringify(field.enum);
      } else if (typeof field.type === "string") kind = field.type;
    }
    return "--" + k + " " + kind;
  }
  const flags = required.map(flag);
  const optional = keys.filter(k => !required.includes(k));
  const shown = optional.filter(k => chosen ? chosen.includes(k) :
    detail === "full" || (detail === "key" && keyOption(k, props[k])));
  const items = shown.map(flag);
  if (shown.length < optional.length) items.push("…");
  if (items.length) flags.push("[" + items.join(" ") + "]");
  return flags.join(" ");
}

function normalize(raw: unknown): Entry {
  if (!object(raw)) throw new TypeError("Expected a tool object.");
  const mcp = Object.hasOwn(raw, "inputSchema");
  if (!mcp && raw.type !== "function") throw new TypeError("Expected an MCP or function tool.");
  const spec = !mcp && Object.hasOwn(raw, "function") ? raw.function : raw;
  if (!object(spec) || typeof spec.name !== "string" || !spec.name) throw new TypeError("Missing name.");
  const schema = mcp ? spec.inputSchema : Object.hasOwn(spec, "parameters") ? spec.parameters :
    { type: "object", properties: {}, additionalProperties: false };
  if (!object(schema) || (schema.type !== undefined && schema.type !== "object")) {
    throw new TypeError("Expected an object schema.");
  }
  const description = spec.description ?? "";
  if (typeof description !== "string") throw new TypeError("Invalid description.");
  const dialect = String(schema.$schema ?? "");
  const Validator = dialect.includes("draft-07") ? Ajv : dialect.includes("2019-09") ? Ajv2019 : Ajv2020;
  // Isolate schema IDs between tools. No remote loader or automatic coercion.
  const validate = new Validator({strict: false, ownProperties: true, validateFormats: false}).compile(schema);
  return {name: spec.name, description, schema, validate};
}

export class ToolCLI {
  readonly menu: string;
  readonly #server?: string;
  readonly #guidance = new Map<string, string>();
  readonly #routes = new Map<string, Entry>();

  constructor(tools: readonly unknown[], options: Options = {}) {
    const aliases = new Map(Object.entries(options.aliases ?? {}));
    const hints = new Map(Object.entries(options.hints ?? {}));
    const detail = options.detail === undefined ? "compact" : options.detail;
    if (!["compact","key","full"].includes(detail)) throw new TypeError("Expected detail compact, full or key.");
    const visible = new Map(Object.entries(options.visible ?? {}));
    const expanded = new Set(options.expanded);
    this.#server = options.server;
    const names = new Set<string>();
    const lines = tools.map(raw => {
      const entry = normalize(structuredClone(raw));
      const {name, description, schema} = entry;
      const path = aliases.get(name) ?? name;
      if (!path.split(" ").every(w => word.test(w)) || path.split(" ")[0] === "aru") {
        throw new TypeError("Set a valid alias for " + name);
      }
      if (names.has(name) || this.#routes.has(path)) throw new TypeError("Duplicate tool or command: " + path);
      names.add(name);
      const chars = [...description.trim().replace(/\s+/g, " ")];
      const hint = hints.get(name) ?? (chars.length > 64 ? chars.slice(0, 63).join("") + "…" : chars.join(""));
      if (/[\r\n]/.test(hint)) throw new TypeError("Use single-line hints.");
      this.#routes.set(path, entry);
      const chosen = visible.get(name);
      if (visible.has(name) && (expanded.has(name) || !Array.isArray(chosen) ||
          chosen.some(k => typeof k !== "string" || !Object.hasOwn(schema.properties ?? {}, k) || schema.required?.includes(k)))) {
        throw new TypeError("Set visible to optional names only, without expanded for " + name);
      }
      return [path, signature(schema, expanded.has(name) ? "full" : detail, chosen), hint && "· " + hint].filter(Boolean).join(" ");
    });
    for (const k of [...aliases.keys(), ...hints.keys(), ...visible.keys(), ...expanded]) {
      if (!names.has(k)) throw new TypeError("Unknown tool configuration: " + k);
    }
    for (const [key, note] of Object.entries(options.guidance ?? {})) {
      if (![...this.#routes.keys()].some(p => p === key || p.startsWith(key + " "))) {
        throw new TypeError("Unknown guidance path: " + key + ". Use the visible command or group.");
      }
      if (typeof note !== "string" || !note.trim() || /[\r\n\u2028\u2029]/.test(note)) {
        throw new TypeError("Guidance must be a nonempty single line.");
      }
      this.#guidance.set(key, note.trim());
    }
    this.menu = this.#withGuidance("", lines.sort().join("\n"));
  }

  #withGuidance(path: string, text: string) {
    const notes = [...this.#guidance.keys()].sort()
      .filter(k => !path || k === path || k.startsWith(path + " ") || path.startsWith(k + " "))
      .map(k => "@" + k + " · " + this.#guidance.get(k));
    return [...notes, text].join("\n");
  }

  get responsesTools() {
    return !this.menu ? [] : [{
      type: "function" as const, name: "aru", description: intro + this.menu,
      parameters: {type: "object", properties: {command: {type: "string"}},
        required: ["command"], additionalProperties: false}
    }];
  }

  get tools() {
    return this.responsesTools.map(({type, ...fn}) => ({type, function: fn}));
  }

  #help(path: string) {
    if (!path) return this.menu || "No tools available.";
    const entry = this.#routes.get(path);
    if (entry) return this.#withGuidance(path, "aru " + path + "\n" + entry.description + "\n" + JSON.stringify(entry.schema));
    const lines = [...this.#routes].filter(([key]) => key.startsWith(path + " "))
      .map(([key, value]) => (key + " " + signature(value.schema, "full")).trimEnd());
    if (!lines.length) throw new CommandError("Unknown action. Use aru --help.");
    return this.#withGuidance(path, lines.sort().join("\n"));
  }

  parse(raw: unknown): Result {
    const [input, callId] = unpack(raw);
    let tail = input.trim().replace(/^aru(?:\s+|$)/u, "");
    const pathParts = [];
    while (tail) {
      const part = /^\S+/u.exec(tail)![0];
      if (!word.test(part)) break;
      pathParts.push(part);
      tail = tail.slice(part.length).trimStart();
    }
    const path = pathParts.join(" ");
    const entry = this.#routes.get(path);
    if (tail === "--help" || (!tail && !entry)) return {kind: "help", text: this.#help(path), callId};
    if (!entry) throw new CommandError("Unknown action. Use aru --help.");
    try {
      const args = parseArgs(tail, entry.schema);
      if (!entry.validate(args)) {
        const error = entry.validate.errors?.[0];
        throw new CommandError((error?.instancePath || "$") + " " + error?.message);
      }
      return {kind: "call", name: entry.name, arguments: args, server: this.#server, callId};
    } catch (error) {
      if (!(error instanceof CommandError)) throw error;
      throw new CommandError(error.message + (/[.?!]$/.test(error.message) ? " " : ". ") + "See aru " + path + " --help.");
    }
  }
}
