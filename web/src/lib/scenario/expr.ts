// TypeScript port of api/app/scenario/expr.py: same grammar, same functions, same errors.
// Expressions are tokenized and parsed by hand into a small tree, then evaluated by walking
// that tree with a fixed table of functions. Never eval, Function or any dynamic code.
// Cross-checked against Python by expr.test.ts (fixtures in __fixtures__/expr.json).

export const EXPR_MAX_LEN = 200;
const EXPR_PATTERN = /^[0-9A-Za-z_ +\-*/^().,<>=!]+$/;
export const PLACEHOLDER = /\{\{([^{}]+?)\}\}/g;

export class ExprError extends Error {}

export type Env = Record<string, number>;

type Node =
  | { k: "num"; v: number }
  | { k: "name"; n: string }
  | { k: "neg"; a: Node }
  | { k: "bin"; op: string; a: Node; b: Node }
  | { k: "call"; f: string; args: Node[] };

type Fn = (...a: number[]) => number;

const sign: Fn = (x) => (x > 0 ? 1 : 0) - (x < 0 ? 1 : 0);
const MATH: Record<string, [number, number | null, Fn]> = {
  sin: [1, 1, Math.sin], cos: [1, 1, Math.cos], tan: [1, 1, Math.tan],
  asin: [1, 1, Math.asin], acos: [1, 1, Math.acos], atan: [1, 1, Math.atan],
  atan2: [2, 2, Math.atan2],
  sinh: [1, 1, Math.sinh], cosh: [1, 1, Math.cosh], tanh: [1, 1, Math.tanh],
  exp: [1, 1, Math.exp], ln: [1, 1, Math.log], log10: [1, 1, Math.log10],
  sqrt: [1, 1, Math.sqrt], cbrt: [1, 1, Math.cbrt], abs: [1, 1, Math.abs],
  sign: [1, 1, sign],
  min: [1, null, Math.min], max: [1, null, Math.max],
  clamp: [3, 3, (x, lo, hi) => Math.min(Math.max(x, lo), hi)],
  floor: [1, 1, Math.floor], ceil: [1, 1, Math.ceil], round: [1, 1, (x) => Math.floor(x + 0.5)],
}; // prettier-ignore
const LOGIC: Record<string, [number, number]> = { if: [3, 3], and: [2, 2], or: [2, 2], not: [1, 1] };
const CONSTS: Record<string, number> = { pi: Math.PI, e: Math.E };
const COMPARE = ["<", "<=", ">", ">=", "==", "!="];
const TOKEN =
  /^\s*(?:(\d+(?:\.\d+)?(?:[eE]-?\d+)?)|([A-Za-z][A-Za-z0-9_]*)|(<=|>=|==|!=|[-+*/^(),<>]))/;

const isFunction = (n: string) => n in MATH || n in LOGIC;
const has = (o: object, k: string) => Object.prototype.hasOwnProperty.call(o, k);

type Tok = ["num" | "name" | "op", string];

function tokenize(expr: string): Tok[] {
  const out: Tok[] = [];
  let rest = expr;
  while (rest.trim() !== "") {
    const m = TOKEN.exec(rest);
    if (!m) throw new ExprError(`unexpected '${rest.trim()[0]}' in '${expr}'`);
    out.push(m[1] !== undefined ? ["num", m[1]] : m[2] !== undefined ? ["name", m[2]] : ["op", m[3]]);
    rest = rest.slice(m[0].length);
  }
  return out;
}

class Parser {
  private i = 0;
  private toks: Tok[];
  constructor(private expr: string) {
    this.toks = tokenize(expr);
  }
  private peek(): Tok | undefined {
    return this.toks[this.i];
  }
  private take(value?: string): Tok {
    const t = this.peek();
    if (!t) throw new ExprError(`unexpected end of '${this.expr}'`);
    if (value !== undefined && t[1] !== value)
      throw new ExprError(`expected '${value}' but found '${t[1]}' in '${this.expr}'`);
    this.i++;
    return t;
  }
  private at(...values: string[]): boolean {
    const t = this.peek();
    return !!t && t[0] === "op" && values.includes(t[1]);
  }
  parse(): Node {
    const node = this.cond();
    const t = this.peek();
    if (t) throw new ExprError(`unexpected '${t[1]}' in '${this.expr}'`);
    return node;
  }
  private cond(): Node {
    let node = this.sum();
    if (this.at(...COMPARE)) {
      const op = this.take()[1];
      node = { k: "bin", op, a: node, b: this.sum() };
      if (this.at(...COMPARE))
        throw new ExprError(`chained comparison in '${this.expr}': use and(a, b)`);
    }
    return node;
  }
  private sum(): Node {
    let node = this.product();
    while (this.at("+", "-")) {
      const op = this.take()[1];
      node = { k: "bin", op, a: node, b: this.product() };
    }
    return node;
  }
  private product(): Node {
    let node = this.unary();
    while (this.at("*", "/")) {
      const op = this.take()[1];
      node = { k: "bin", op, a: node, b: this.unary() };
    }
    return node;
  }
  private unary(): Node {
    if (this.at("-")) {
      this.take();
      return { k: "neg", a: this.unary() };
    }
    return this.power();
  }
  private power(): Node {
    let node = this.atom();
    if (this.at("^")) {
      this.take();
      node = { k: "bin", op: "^", a: node, b: this.unary() };
    }
    return node;
  }
  private atom(): Node {
    const [kind, value] = this.take();
    if (kind === "num") return { k: "num", v: parseFloat(value) };
    if (kind === "name") {
      if (this.at("(")) return this.call(value);
      if (isFunction(value))
        throw new ExprError(`function '${value}' needs arguments in '${this.expr}'`);
      return { k: "name", n: value };
    }
    if (value === "(") {
      const node = this.cond();
      this.take(")");
      return node;
    }
    throw new ExprError(`unexpected '${value}' in '${this.expr}'`);
  }
  private call(name: string): Node {
    if (!isFunction(name)) throw new ExprError(`unknown function '${name}' in '${this.expr}'`);
    this.take("(");
    const args = [this.cond()];
    while (this.at(",")) {
      this.take();
      args.push(this.cond());
    }
    this.take(")");
    const [lo, hi] = has(MATH, name) ? MATH[name] : LOGIC[name];
    if (args.length < lo || (hi !== null && args.length > hi)) {
      const want = lo === hi ? `${lo}` : `at least ${lo}`;
      throw new ExprError(`${name}() takes ${want} argument(s) in '${this.expr}'`);
    }
    return { k: "call", f: name, args };
  }
}

const trees = new Map<string, Node>();

export function parse(expr: string): Node {
  const cached = trees.get(expr);
  if (cached) return cached;
  if (expr.length > EXPR_MAX_LEN)
    throw new ExprError(`expression longer than ${EXPR_MAX_LEN} characters`);
  if (!EXPR_PATTERN.test(expr))
    throw new ExprError(`expression '${expr}' contains forbidden characters`);
  const tree = new Parser(expr).parse();
  if (trees.size > 4096) trees.clear();
  trees.set(expr, tree);
  return tree;
}

/** Variable names used by an expression (constants excluded). */
export function namesOf(expr: string): Set<string> {
  const out = new Set<string>();
  const walk = (n: Node): void => {
    if (n.k === "name") {
      if (!has(CONSTS, n.n)) out.add(n.n);
    } else if (n.k === "neg") walk(n.a);
    else if (n.k === "bin") {
      walk(n.a);
      walk(n.b);
    } else if (n.k === "call") n.args.forEach(walk);
  };
  walk(parse(expr));
  return out;
}

// Python's math functions raise on a domain error or an overflow; JavaScript returns NaN or
// Infinity. A function result (or a power) that is not finite is therefore an error here.
function checked(value: number, expr: string): number {
  if (Number.isNaN(value)) throw new ExprError(`math error in '${expr}' (math domain error)`);
  if (!Number.isFinite(value)) throw new ExprError(`math error in '${expr}' (math range error)`);
  return value;
}

function ev(n: Node, env: Env, expr: string): number {
  switch (n.k) {
    case "num":
      return n.v;
    case "name":
      if (has(env, n.n)) return env[n.n];
      if (has(CONSTS, n.n)) return CONSTS[n.n];
      throw new ExprError(`unknown name '${n.n}' in '${expr}'`);
    case "neg":
      return -ev(n.a, env, expr);
    case "bin": {
      const a = ev(n.a, env, expr);
      const b = ev(n.b, env, expr);
      switch (n.op) {
        case "+":
          return a + b;
        case "-":
          return a - b;
        case "*":
          return a * b;
        case "/":
          if (b === 0) throw new ExprError(`division by zero in '${expr}'`);
          return a / b;
        case "^":
          if (a === 0 && b < 0) throw new ExprError(`division by zero in '${expr}'`);
          return checked(Math.pow(a, b), expr);
        case "<":
          return +(a < b);
        case "<=":
          return +(a <= b);
        case ">":
          return +(a > b);
        case ">=":
          return +(a >= b);
        case "==":
          return +(a === b);
        default:
          return +(a !== b);
      }
    }
    case "call": {
      const { f, args } = n;
      if (f === "if") return ev(ev(args[0], env, expr) !== 0 ? args[1] : args[2], env, expr);
      if (f === "and") return +(ev(args[0], env, expr) !== 0 && ev(args[1], env, expr) !== 0);
      if (f === "or") return +(ev(args[0], env, expr) !== 0 || ev(args[1], env, expr) !== 0);
      if (f === "not") return +(ev(args[0], env, expr) === 0);
      const values = args.map((a) => ev(a, env, expr));
      return checked(MATH[f][2](...values), expr);
    }
  }
}

/** Value of an expression in an env (variable name -> number). Throws ExprError. */
export function evaluate(expr: string, env: Env): number {
  const value = ev(parse(expr), env, expr);
  if (!Number.isFinite(value)) throw new ExprError(`non-finite value in '${expr}'`);
  return value === 0 ? 0 : value; // no -0
}

/** A Num of the format: a number, or an expression string. */
export function num(v: number | string, env: Env): number {
  return typeof v === "number" ? v : evaluate(v, env);
}

// --- Live values ----------------------------------------------------------------------------

/** Round a decimal string half-to-even at `digits` (Python's format rounding of the exact
 * binary value: toFixed(100) gives that exact value for the magnitudes used here). */
function toFixedEven(value: number, digits: number): string {
  const exact = Math.abs(value).toFixed(100);
  const [int, frac] = exact.split(".");
  const kept = int + frac.slice(0, digits);
  const rest = frac.slice(digits);
  let up = rest[0] > "5" || (rest[0] === "5" && /[1-9]/.test(rest.slice(1)));
  if (rest[0] === "5" && !up && !/[1-9]/.test(rest.slice(1))) {
    up = Number(kept[kept.length - 1]) % 2 === 1; // tie: to even
  }
  let digitsArr = kept.split("").map(Number);
  if (up) {
    let i = digitsArr.length - 1;
    while (i >= 0) {
      if (digitsArr[i] === 9) {
        digitsArr[i] = 0;
        i--;
      } else {
        digitsArr[i]++;
        break;
      }
    }
    if (i < 0) digitsArr = [1, ...digitsArr];
  }
  const s = digitsArr.join("");
  const intLen = s.length - digits;
  const body = digits > 0 ? `${s.slice(0, intLen)}.${s.slice(intLen)}` : s;
  const trimmed = body.replace(/^0+(?=\d)/, "");
  return (value < 0 ? "-" : "") + trimmed;
}

/** How a live value {{expr:n}} is shown (default: up to 2 decimals, zeros trimmed). */
export function formatValue(value: number, digits: number | null, lang = "fr"): string {
  let text: string;
  if (digits === null) {
    text = toFixedEven(value, 2).replace(/0+$/, "").replace(/\.$/, "");
  } else {
    text = toFixedEven(value, digits);
  }
  if (text === "-0" || text === "" || (text.startsWith("-") && Number(text) === 0)) {
    text = text.replace(/^-+/, "") || "0";
  }
  text = text.replace(/^-/, "\u2212"); // true minus sign
  return lang.startsWith("fr") ? text.replace(".", ",") : text;
}

/** Text with every {{expr}} / {{expr:n}} replaced by its value; "?" if it fails. */
export function fillLive(text: string, env: Env, lang = "fr"): string {
  return text.replace(PLACEHOLDER, (_, body: string) => {
    const colon = body.lastIndexOf(":");
    let expr = body;
    let digits: number | null = null;
    if (colon >= 0 && /^\d+$/.test(body.slice(colon + 1))) {
      expr = body.slice(0, colon);
      digits = Number(body.slice(colon + 1));
    }
    try {
      return formatValue(evaluate(expr.trim(), env), digits, lang);
    } catch {
      return "?";
    }
  });
}
