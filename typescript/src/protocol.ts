import { visit } from "jsonc-parser";

export type ObjectMap = Record<string, unknown>;
export type Schema = ObjectMap & {
  properties?: Record<string, boolean | ObjectMap>;
  required?: string[];
};
export type Result =
  | { kind: "help"; text: string; callId?: string }
  | { kind: "call"; name: string; arguments: ObjectMap; callId?: string; server?: string };

export class CommandError extends Error {
  override name = "CommandError";
}
export function object(v: unknown): v is ObjectMap {
  return !!v && typeof v === "object" && !Array.isArray(v);
}

// JSON.parse drops duplicate fields. Check the original text before decoding.
function decode(text: string): unknown {
  const stack: Set<string>[] = [];
  try {
    visit(text, {
      onObjectBegin() { stack.push(new Set()); },
      onObjectEnd() { stack.pop(); },
      onObjectProperty(k) {
        const fields = stack.at(-1)!;
        if (fields.has(k)) throw new CommandError("Repeated JSON key: " + k);
        fields.add(k);
      }
    });
    return JSON.parse(text, (_, v) => {
      if (typeof v === "number" && (!Number.isFinite(v) ||
          (Number.isInteger(v) && !Number.isSafeInteger(v)))) {
        throw new CommandError("Use finite numbers and safe integers. Send large IDs as strings.");
      }
      return v;
    });
  } catch (e) {
    if (e instanceof CommandError) throw e;
    throw new CommandError("Expected valid JSON. Single-quote nested JSON in flags.");
  }
}

export function unpack(raw: unknown): [string, string?] {
  if (typeof raw === "string") return [raw];
  if (!object(raw)) throw new CommandError("Expected a command or function call.");
  let body: unknown = raw;
  let id: unknown;
  if (!Object.hasOwn(raw, "command")) {
    const fn = Object.hasOwn(raw, "function") ? raw.function : raw;
    if (!object(fn) || fn.name !== "aru") throw new CommandError("Expected a call to aru.");
    body = typeof fn.arguments === "string" ? decode(fn.arguments) : fn.arguments;
    id = raw.call_id ?? raw.id;
  }
  if (!object(body) || Object.keys(body).length !== 1 || typeof body.command !== "string") {
    throw new CommandError('Expected {"command":"aru --help"}.');
  }
  return [body.command, typeof id === "string" ? id : undefined];
}

// Match shlex's quoting subset without expansion or execution.
function split(text: string): string[] {
  const tokens: string[] = [];
  let quote = "", token = "", started = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (!quote && /[ \t\r\n]/.test(c)) {
      if (started) tokens.push(token);
      started = false;
      token = "";
      continue;
    }
    started = true;
    if (c === quote) quote = "";
    else if (!quote && (c === "'" || c === '"')) quote = c;
    else if (c === "\\" && quote !== "'") {
      if (++i === text.length) throw new CommandError("Dangling escape.");
      if (quote && !['"', "\\"].includes(text[i])) token += "\\";
      token += text[i];
    } else token += c;
  }
  if (quote) throw new CommandError("Unclosed quote.");
  if (started) tokens.push(token);
  return tokens;
}

export function parseArgs(text: string, schema: Schema): ObjectMap {
  const words = text.startsWith("{") ? [text] : split(text);
  if (words.length === 1 && words[0].startsWith("{")) {
    const obj = decode(words[0]);
    if (!object(obj)) throw new CommandError("Expected an object.");
    return obj;
  }
  const props = schema.properties ?? {};
  const values = new Map<string, unknown>();
  for (let i = 0; i < words.length; i++) {
    const flag = words[i];
    const eq = flag.indexOf("=");
    const key = flag.slice(2, eq < 0 ? undefined : eq);
    if (!flag.startsWith("--") || !Object.hasOwn(props, key)) {
      throw new CommandError("Unknown flag " + flag + ". Available: " + Object.keys(props).join(", "));
    }
    if (values.has(key)) throw new CommandError("Repeated --" + key);
    const value = eq < 0 ? words[++i] : flag.slice(eq + 1);
    if (value === undefined || (eq < 0 && value.startsWith("--"))) {
      throw new CommandError("Missing value. Use --" + key + "=VALUE for leading dashes.");
    }
    const field = props[key];
    const string = object(field) && (field.type === "string" ||
      (!field.type && Array.isArray(field.enum) && field.enum.every(v => typeof v === "string")));
    values.set(key, string ? value : decode(value));
  }
  return Object.fromEntries(values);
}
