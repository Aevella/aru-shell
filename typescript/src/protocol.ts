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

const space = /[ \t\r\n]/;
const alias = /^[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*$/;
function near(a: string, b: string) {
  if (!a || !b || Math.abs(a.length - b.length) > 1) return false;
  if (a.length > b.length) [a,b] = [b,a];
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  if (a.length !== b.length) return a.slice(i) === b.slice(i+1);
  return a.slice(i+1) === b.slice(i+1) ||
    (a[i] === b[i+1] && a[i+1] === b[i] && a.slice(i+2) === b.slice(i+2));
}

function resolve(key: string, props: NonNullable<Schema["properties"]>): string {
  if (Object.hasOwn(props, key)) return key;
  const fold = (name: string) => alias.test(name) ? name.replace(/[-_]/g, "").toLowerCase() : "";
  const ref = fold(key);
  const candidates = Object.keys(props).filter(name => ref && fold(name) === ref);
  if (candidates.length === 1) return candidates[0];
  const kind = candidates.length ? "Ambiguous" : "Unknown";
  const suggestions = candidates.length ? [] : Object.keys(props).filter(k => near(ref, fold(k)));
  if (suggestions.length === 1) throw new CommandError("Unknown flag --" + key + ". Did you mean --" + suggestions[0] + "?");
  const choices = (candidates.length ? candidates : Object.keys(props)).map(k => "--" + k);
  throw new CommandError(kind + " flag --" + key + ". Available: " + (choices.join(", ") || "use a JSON object"));
}

// Preserve whitespace within free text. Only bare flag boundaries terminate a value.
function readValue(text: string, start: number, key: string, string: boolean): [unknown, number] {
  let i = start, quote = "", operator = false;
  const out: string[] = [];
  const rawJSON = !string && ['[', '{'].includes(text[start]);
  const protectedValue = ["'", '"'].includes(text[start]);
  while (i < text.length) {
    const c = text[i];
    if (!quote && space.test(c)) {
      const gap = i;
      while (i < text.length && space.test(text[i])) i++;
      if (i === text.length || text.startsWith("--", i)) break;
      if (!rawJSON) {
        if (!string || protectedValue) throw new CommandError("Unexpected text after --" + key + ". Use one value per flag");
        if (operator || /[\r\n]/.test(text.slice(gap,i)) || ";|&".includes(text[i])) {
          throw new CommandError("Quote --" + key + " to include separators. Send one command per call");
        }
        if (text[i] === "-" && i+1 < text.length && /\p{L}/u.test(text[i+1])) {
          throw new CommandError("Use --name for flags or quote all of --" + key);
        }
      }
      out.push(text.slice(gap, i));
      continue;
    }
    if (c === "\\" && quote !== "'") {
      if (++i === text.length) throw new CommandError("Dangling escape in --" + key + ". Use a JSON object");
      if (quote && !['"', "\\"].includes(text[i])) out.push("\\");
      out.push(text[i]);
    } else if (quote) {
      if (c === quote) quote = "";
      else out.push(c);
    } else if (c === "'" && i > start && i+1 < text.length &&
               /[\p{L}\p{N}]/u.test(text[i-1]) && /[\p{L}\p{N}]/u.test(text[i+1])) {
      out.push(c);
    } else if (c === "'" || c === '"') quote = c;
    else {
      operator ||= ";|&".includes(c);
      out.push(c);
    }
    i++;
  }
  if (quote && string && protectedValue && text[start] === quote && /^(q|query|text|body|message|title|content)$/i.test(key)) {
    const body = text.slice(start+1);
    if (/\S[ \t]+\S/.test(body) && !/["'\\;|&\r\n]|(?:^|\s)-|[{}\[\]]/.test(body)) return [body,i];
  }
  if (quote) throw new CommandError("Unclosed quote in --" + key + ". Close it or pass a JSON object");
  const value = rawJSON ? text.slice(start, i).trimEnd() : out.join("");
  if (string) return [value, i];
  try {
    return [decode(value), i];
  } catch (e) {
    if (e instanceof CommandError) throw new CommandError("--" + key + ": " + e.message);
    throw e;
  }
}

export function parseArgs(text: string, schema: Schema): ObjectMap {
  if (text.startsWith("{") || text.startsWith("'") || text.startsWith('"')) {
    const [value, end] = text.startsWith("{") ? [text,text.length] : readValue(text,0,"arguments",true);
    if (end !== text.length || typeof value !== "string" || !value.startsWith("{")) {
      throw new CommandError("Expected flags or a JSON object");
    }
    const obj = decode(value);
    if (!object(obj)) throw new CommandError("Expected an object");
    return obj;
  }
  const props = schema.properties ?? {};
  const values = new Map<string, unknown>();
  const flag = /--([^=\s]+)(=?)/y;
  let i = 0;
  while (i < text.length) {
    flag.lastIndex = i;
    const match = flag.exec(text);
    if (!match) throw new CommandError("Expected --name value or a JSON object");
    const key = resolve(match[1], props);
    if (values.has(key)) throw new CommandError("Repeated --" + key + ". Supply it once");
    const field = props[key];
    const string = object(field) && (field.type === "string" ||
      (field.type === undefined && Array.isArray(field.enum) && field.enum.length > 0 &&
       field.enum.every(v => typeof v === "string")));
    i = flag.lastIndex;
    if (!match[2]) {
      while (i < text.length && space.test(text[i])) i++;
      if (i === text.length || text.startsWith("--",i)) {
        throw new CommandError("Missing --" + key + " value. Use --" + key + "=VALUE for leading dashes");
      }
    } else if (i < text.length && space.test(text[i])) {
      while (i < text.length && space.test(text[i])) i++;
      if (!string || !text.startsWith("--",i)) {
        throw new CommandError("Expected --" + key + "=VALUE or --" + key + " VALUE");
      }
      values.set(key,"");
      continue;
    }
    const [value,end] = readValue(text,i,key,string);
    values.set(key,value);
    i = end;
  }
  return Object.fromEntries(values);
}
