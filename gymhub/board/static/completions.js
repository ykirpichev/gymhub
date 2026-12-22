import api from "./completion-data.js";
import {associatedNames, attributes, rattleCode, rattleKeywords, rattleTypes, symbols as rattleGlyphs} from "./rattle-language.js";

const COMPLETIONS = {
  cpp: {
    keywords: "auto bool break case char class const constexpr continue default delete do double else enum explicit extern false float for if inline int long namespace new nullptr operator private protected public return short signed sizeof static static_cast struct switch template this true typedef typename unsigned using virtual void volatile while".split(" "),
    functions: {
      // CUDA
      __syncthreads: "barrier for all threads in the block",
      __syncwarp: "barrier for the threads of a warp",
      __shfl_down_sync: "(mask, value, delta) read value from lane + delta",
      __shfl_xor_sync: "(mask, value, laneMask) butterfly exchange",
      __shfl_sync: "(mask, value, srcLane) broadcast from a lane",
      atomicAdd: "(address, value) atomic add, returns old value",
      atomicMax: "(address, value) atomic max (int)",
      atomicMin: "(address, value) atomic min (int)",
      atomicCAS: "(address, compare, value) compare and swap",
      atomicExch: "(address, value) atomic exchange",
      cudaDeviceSynchronize: "wait for all launched work",
      cudaMalloc: "(void** ptr, size_t bytes)",
      cudaFree: "(void* ptr)",
      cudaMemcpy: "(dst, src, bytes, kind)",
      cudaMemset: "(ptr, value, bytes)",
      cudaGetLastError: "error from the last launch",
      __ldg: "read-only cached load",
      __expf: "fast exp (lower precision)",
      __fdividef: "fast division",
      expf: "float exp", logf: "float log", sqrtf: "float sqrt", rsqrtf: "1 / sqrt(x)", fmaxf: "float max", fminf: "float min",
      fabsf: "float abs", tanhf: "float tanh", powf: "float pow", fmaf: "fused multiply-add",
      make_float2: "", make_float4: "", make_int2: "",
      // C++ standard library
      sort: "(first, last[, comp])", stable_sort: "(first, last[, comp])", reverse: "(first, last)",
      lower_bound: "(first, last, value) first >= value", upper_bound: "(first, last, value) first > value",
      binary_search: "(first, last, value)", max_element: "(first, last)", min_element: "(first, last)",
      accumulate: "(first, last, init)", iota: "(first, last, start)", fill: "(first, last, value)",
      count: "(first, last, value)", find: "(first, last, value)", unique: "(first, last)", next_permutation: "(first, last)",
      swap: "(a, b)", max: "(a, b)", min: "(a, b)", abs: "(x)", make_pair: "(a, b)", move: "(x)", to_string: "(number)",
      memset: "(ptr, value, bytes)", printf: "(format, ...)",
    },
    types: "vector string unordered_map unordered_set map set multiset priority_queue deque queue stack pair tuple array bitset greater less numeric_limits size_t int64_t uint32_t int32_t dim3 float2 float4 int2 int4 __half".split(" "),
    constants: "threadIdx blockIdx blockDim gridDim warpSize INT_MAX INT_MIN LLONG_MAX LLONG_MIN FLT_MAX".split(" "),
    qualifiers: "__global__ __device__ __host__ __shared__ __constant__ __restrict__ __forceinline__".split(" "),
    members: {
      threadIdx: ["x", "y", "z"], blockIdx: ["x", "y", "z"], blockDim: ["x", "y", "z"], gridDim: ["x", "y", "z"],
    },
    snippets: {
      kernel: ["CUDA kernel", "__global__ void ${1:kernel}(const float* ${2:input}, float* ${3:output}, int ${4:N}) {\n\tint i = blockIdx.x * blockDim.x + threadIdx.x;\n\tif (i < ${4:N}) {\n\t\t$0\n\t}\n}"],
      launch: ["kernel launch", "int threads = ${1:256};\nint blocks = (${2:N} + threads - 1) / threads;\n${3:kernel}<<<blocks, threads>>>(${4});\ncudaDeviceSynchronize();"],
      gridstride: ["grid-stride loop", "for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < ${1:N}; i += blockDim.x * gridDim.x) {\n\t$0\n}"],
      shared: ["shared memory tile", "__shared__ float ${1:tile}[${2:256}];"],
      warpreduce: ["warp sum reduction", "for (int offset = 16; offset > 0; offset /= 2)\n\t${1:value} += __shfl_down_sync(0xffffffff, ${1:value}, offset);"],
      for: ["for loop", "for (int ${1:i} = 0; ${1:i} < ${2:n}; ++${1:i}) {\n\t$0\n}"],
      forr: ["range for", "for (auto& ${1:x} : ${2:items}) {\n\t$0\n}"],
      inc: ["#include", "#include <${1:vector}>"],
      main: ["using namespace std", "#include <bits/stdc++.h>\nusing namespace std;\n"],
    },
  },
  rust: {
    keywords: "as break const continue crate else enum false fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait true type unsafe use where while".split(" "),
    functions: {
      println: "!(\"{}\", value) print a line", vec: "![value; n] or vec![a, b, c]", format: "!(\"{}\", value)",
      assert: "!(condition)", unreachable: "!()", panic: "!(\"message\")",
    },
    types: "Vec String HashMap HashSet BTreeMap BTreeSet BinaryHeap VecDeque Reverse Option Some None Result Ok Err usize isize i32 i64 u32 u64 f64 bool char".split(" "),
    constants: "i64::MAX i64::MIN i32::MAX usize::MAX f64::INFINITY".split(" "),
    qualifiers: [],
    members: {
      _default: "len is_empty push pop insert remove get get_mut contains contains_key entry or_insert iter iter_mut into_iter enumerate map filter collect sum min max rev zip sort sort_unstable sort_by_key binary_search extend clear swap last first unwrap unwrap_or clone to_string chars bytes as_bytes split_whitespace peek retain dedup windows chunks".split(" "),
    },
    snippets: {
      for: ["for loop", "for ${1:i} in 0..${2:n} {\n\t$0\n}"],
      uses: ["common imports", "use std::collections::{BinaryHeap, HashMap, HashSet, VecDeque};\nuse std::cmp::Reverse;\n"],
      heap: ["min-heap", "let mut ${1:heap} = BinaryHeap::new();\n${1:heap}.push(Reverse((${2:dist}, ${3:node})));"],
    },
  },
  python: {
    keywords: "and as assert async await break class continue def del elif else except False finally for from global if import in is lambda None nonlocal not or pass raise return True try while with yield".split(" "),
    functions: {
      len: "", range: "(stop) / (start, stop[, step])", enumerate: "(iterable, start=0)", zip: "(*iterables)", sorted: "(iterable, key=None, reverse=False)",
      reversed: "", min: "", max: "", sum: "", abs: "", list: "", dict: "", set: "", tuple: "", print: "", isinstance: "", int: "", float: "", str: "",
      map: "", filter: "", any: "", all: "", divmod: "", pow: "", round: "",
    },
    types: [],
    constants: [],
    qualifiers: [],
    members: {
      tl: "program_id num_programs arange load store zeros full sum max min argmax exp exp2 log sqrt rsqrt sigmoid where dot maximum minimum cdiv constexpr float32 float16 int32 atomic_add reshape trans broadcast_to cumsum".split(" "),
      triton: "jit cdiv autotune Config next_power_of_2 heuristics".split(" "),
    },
    snippets: {
      def: ["function", "def ${1:name}(${2:args}):\n\t$0"],
      for: ["for loop", "for ${1:i} in range(${2:n}):\n\t$0"],
      tritonkernel: ["Triton kernel", "@triton.jit\ndef ${1:kernel}(x_ptr, y_ptr, n, BLOCK: tl.constexpr):\n\tpid = tl.program_id(0)\n\toffsets = pid * BLOCK + tl.arange(0, BLOCK)\n\tmask = offsets < n\n\tx = tl.load(x_ptr + offsets, mask=mask)\n\ttl.store(y_ptr + offsets, ${2:x}, mask=mask)"],
      tritonlaunch: ["Triton launch", "BLOCK = ${1:1024}\ngrid = (triton.cdiv(${2:n}, BLOCK),)\n${3:kernel}[grid](${4}, BLOCK=BLOCK)"],
      imports: ["common imports", "import torch\nimport triton\nimport triton.language as tl\n"],
    },
  },
};

// The generated names come from public Python attributes and Clang's completion
// results. No source is executed or sent to a language server while typing.
for (const table of [api.python, api.cpp]) {
  for (const key of Object.keys(table)) table[key] = table[key].split(" ");
}
const python = api.python;
// Rattle shares Rust syntax, but has its own proof vocabulary and byte-heavy labs.
COMPLETIONS.rattle = {
  ...COMPLETIONS.rust,
  keywords: rattleKeywords,
  types: [...COMPLETIONS.rust.types, ...rattleTypes],
  members: {_default: [
    ...COMPLETIONS.rust.members._default,
    ...("saturating_add saturating_sub saturating_mul checked_add checked_sub checked_mul wrapping_add " +
      "wrapping_sub wrapping_mul abs_diff clamp count_ones to_vec as_slice split_at chunks_exact " +
      "find position fold filter_map take skip copied flatten count next is_some is_ok expect " +
      "read read_to_end read_exact write_all local_addr send_to recv_from accept join spawn lock " +
      "send recv load store fetch_add poll wake wake_by_ref waker").split(" "),
  ]},
};

function rattleSymbols(code) {
  const symbols = new Map();
  for (const [, kind, name] of code.matchAll(/\b(let|const|static|fn|struct|enum|trait|type|for)\s+(?:mut\s+)?(\w+)/g)) {
    symbols.set(name, kind);
  }
  for (const [, name, type] of code.matchAll(/\b(\w+)\s*:\s*(&?(?:mut\s+)?\w+)/g)) symbols.set(name, type);
  return {symbols, resolve: name => name};
}

const cpp = api.cpp;
const pyMembers = new Map(Object.entries({...COMPLETIONS.python.members, ...python,
  F:python["torch.nn.functional"],
  "triton.language":COMPLETIONS.python.members.tl,
}));
const cppMembers = new Map(Object.entries({...COMPLETIONS.cpp.members, ...cpp,
  multiset:cpp.set, multimap:cpp.map, unordered_multiset:cpp.unordered_set, unordered_multimap:cpp.unordered_map,
}));
const preferred = new Set("array asarray arange argsort argmax zeros ones sum mean max min exp where reshape shape sort size push_back emplace_back begin end find vector string unordered_map append get items".split(" "));

// Mask comments and quoted text, preserving line breaks and string literals'
// type. A cursor inside either should not start a completion.
function codeOnly(source, py) {
  const starts = py ? /#|'''|"""|'|"/g : /\/\/|\/\*|'|"/g;
  let match, start = 0, result = "";
  while ((match = starts.exec(source))) {
    const mark = match[0];
    const comment = mark === "#" || mark.startsWith("/");
    let end = starts.lastIndex;
    if (comment) {
      const delimiter = mark === "/*" ? "*/" : "\n";
      end = source.indexOf(delimiter, end);
      if (end < 0) return null;
      end += delimiter.length;
    } else {
      while (end < source.length && !source.startsWith(mark, end)) {
        if (mark.length === 1 && source[end] === "\n") break;
        end += source[end] === "\\" ? 2 : 1;
      }
      if (end >= source.length) return null;
      if (source[end] !== "\n") end += mark.length;
    }
    result += source.slice(start, match.index) + (comment ? " " : "''") + source.slice(match.index, end).replace(/[^\n]/g, "");
    start = starts.lastIndex = end;
  }
  return result + source.slice(start);
}

function pythonSymbols(code) {
  const symbols = new Map();
  function resolve(path) {
    const [root, ...rest] = path.split(".");
    const type = symbols.has(root) ? symbols.get(root) : root === "np" ? "numpy" : root;
    return [type, ...rest].join(".");
  }
  function infer(expr) {
    if (expr.startsWith("[")) return "list";
    if (expr.startsWith("{")) return expr.includes(":") || expr.startsWith("{}") ? "dict" : "set";
    if (/^[rfub]*''/i.test(expr)) return "str";
    const path = expr.match(/^[\w.]+/)?.[0];
    if (!path) return "";
    const name = resolve(path);
    if (name === "numpy.random.default_rng") return "Generator";
    if (name === "numpy.ndarray") return "ndarray";
    if (name === "re.compile") return "re.Pattern";
    if (name.startsWith("torch.nn.") && /^torch\.nn\.[A-Z]/.test(name)) return "torch.nn.Module";
    if (name.startsWith("numpy.") && !pyMembers.has(name)) return "ndarray";
    if (name.startsWith("torch.") && !pyMembers.has(name)) return "torch.Tensor";
    if (name.startsWith("ndarray.") && !/\.(shape|size|ndim|dtype)$/.test(name)) return "ndarray";
    return name;
  }
  // Leave parameters and assignments behind when the cursor moves out of a function.
  const scopes = [];
  const lines = code.split("\n");
  for (const [index, line] of lines.entries()) {
    if (index < lines.length - 1 && !line.trim()) continue;
    const indent = line.match(/^\s*/)[0].length;
    while (scopes.length && indent <= scopes.at(-1).indent) {
      const previous = scopes.pop().symbols;
      symbols.clear();
      for (const [name, type] of previous) symbols.set(name, type);
    }
    const imp = line.match(/^\s*(?:from\s+([\w.]+)\s+)?import\s+(.+)/);
    if (imp) {
      for (const part of imp[2].split(",")) {
        const [path, alias] = part.trim().split(/\s+as\s+/);
        const local = alias || path.split(".")[0];
        if (local) symbols.set(local, imp[1] ? imp[1] + "." + path : alias ? path : local);
      }
    }
    const fn = line.match(/^\s*(?:async\s+)?(?:class|def)\s+(\w+)\s*(?:\(([^)]*)\))?/);
    if (fn) {
      symbols.set(fn[1], "definition");
      scopes.push({indent, symbols:new Map(symbols)});
      for (const part of (fn[2] || "").split(",")) {
        const arg = part.match(/^\s*\**(\w+)(?:\s*:\s*([\w.]+))?/);
        if (arg) symbols.set(arg[1], arg[2] ? infer(arg[2]) : "parameter");
      }
    }
    const assign = line.match(/^\s*(?:for\s+)?(\w+(?:\s*,\s*\w+)*)(?:\s*:\s*([\w.]+)(?:\[[^\]]*\])?)?(?:\s*=(?!=)|\s+in\s+)\s*(.*)/);
    if (assign) {
      const names = assign[1].split(",").map(x => x.trim());
      const type = names.length === 1 && !/^\s*for\b/.test(line) ? infer(assign[2] || assign[3]) : "";
      for (const name of names) if (/^[A-Za-z_]\w*$/.test(name)) symbols.set(name, type);
    }
  }
  return {symbols, resolve, infer};
}

function cppSymbols(code) {
  const symbols = new Map();
  // Collapse template arguments from the inside out, including nested containers.
  for (let i = 0; i < 8 && /<[^<>\n;]+>/.test(code); i++) code = code.replace(/<[^<>\n;]+>/g, "");
  const decl = /\b(?:std::)?(\w+)(?:\s+const\b)?[\s*&]+([A-Za-z_]\w*)\b(?:\s*=\s*(?:std::)?(\w+))?/g;
  for (const [, type, name, value] of code.matchAll(decl)) {
    if (cppMembers.has(type) || /^(auto|int|long|double|float|char|bool|size_t|unsigned)$/.test(type)) {
      symbols.set(name, type === "auto" ? symbols.get(value) || value : type);
    }
  }
  return {symbols, resolve: name => symbols.get(name) || name};
}

export function complete(mode, before, runtime) {
  const language = ({cuda:"cpp", pytorch:"python", triton:"python"})[mode] || mode;
  const data = COMPLETIONS[language];
  const prefix = before.match(/\b[A-Za-z_]\w*$/)?.[0] || "";
  const items = [];
  const result = {prefix, items};
  if (!Object.hasOwn(COMPLETIONS, language) || before.length > 100000) return result;
  const py = language === "python";
  const rattle = language === "rattle";
  const code = rattle ? rattleCode(before) : codeOnly(before, py);
  if (code === null) return result;
  const typed = rattle && code.match(/\\[A-Za-z]*$/)?.[0];
  if (typed) {
    const names = rattleGlyphs.map(([name, glyph]) => ["\\" + name, glyph]).filter(([name]) => name.startsWith(typed));
    return {prefix:typed, items:names.map(([name, glyph]) => (
      {label:glyph, kind:"Constant", detail:name, filter:name, priority:0}))};
  }
  const head = code.slice(0, code.length - prefix.length);
  const seen = new Set();
  const add = (label, kind, detail = "", priority = 2, snippet) => {
    if (!label.startsWith(prefix) || seen.has(label) && !snippet) return;
    seen.add(label);
    items.push({label, kind, detail, priority, snippet});
  };
  const cuda = mode === "cuda";
  if (rattle && /#!?\[$/.test(head)) {
    for (const name of attributes) add(name, "Keyword", "Rattle attribute");
    return result;
  }
  const {symbols, resolve, infer} = py ? pythonSymbols(head) : rattle ? rattleSymbols(head) : cppSymbols(head);
  const member = head.match(/\b([\w.]+(?:::\w+)*)\s*(\.|->|::)$/);
  const call = py && head.match(/\b([\w.]+)\([^()\n]*\)\.$/);
  const importing = py && head.match(/\bfrom\s+([\w.]+)\s+import\s+$/);
  if (member || importing || call) {
    const type = call ? infer(call[1]) : resolve((importing || member)[1]);
    const live = py && member && runtime?.get(member[1]);
    let names;
    if (live) {
      // Modules may expose lazy imports absent from their namespace until first use.
      names = live.type === "module" ? [...live.members, ...(pyMembers.get(type) || [])] : live.members;
    } else if (py) names = pyMembers.get(type);
    else if (rattle) names = member[2] === "::" ? associatedNames(type) : data.members._default;
    else if (language === "rust") names = data.members._default;
    else if (member[2] === "::") names = /^std($|::)/.test(type) ? cppMembers.get(type) : [];
    else if (type !== "std" && (cuda || !Object.hasOwn(data.members, type))) names = cppMembers.get(type);
    for (const name of names || []) {
      const owner = live && live.type !== "module" ? live.type : type;
      const params = api.params[owner]?.[name];
      const detail = typeof params === "string" ? "Keywords · " + params.split(" ").join(", ") :
        member?.[2] === "::" ? owner + "::" + name + (Object.hasOwn(data.functions, name) ? data.functions[name] : "") : owner + "." + name;
      add(name, "Method", detail, preferred.has(name) ? 0 : 1);
    }
  } else if (rattle && /[)\]]\.$/.test(head)) {
    for (const name of data.members._default) add(name, "Method", "Rattle method");
  } else if (/(?:\.|->|::)$/.test(head)) {
    return result; // Unknown receiver: never substitute unrelated global words.
  } else if (py && /\b(import|from)\s+$/.test(head)) {
    for (const name of [...api.modules, "triton"]) if (!name.includes(".")) add(name, "Module");
  } else {
    // Rank named arguments first inside a known NumPy call.
    const args = py && head.match(/\b([\w.]+)\(([^()\n]*,\s*)?$/);
    if (args) {
      const path = resolve(args[1]);
      const dot = path.lastIndexOf(".");
      const params = api.params[path.slice(0, dot)]?.[path.slice(dot + 1)];
      if (typeof params === "string") {
        const keys = params.split(" ");
        const supplied = (args[2] || "").split(",").slice(0,-1);
        const used = new Set(supplied.map((s,i) => s.match(/^\s*(\w+)\s*=/)?.[1] || keys[i]));
        for (const name of keys) if (!used.has(name)) add(name + "=", "Field", path, -1);
      }
    }
    for (const [name, type] of symbols) add(name, rattle && type === "fn" ? "Function" : "Variable", type || "local", 0);
    if (py && runtime) for (const [name, obj] of runtime) add(name, "Variable", obj.type, 0);
    for (const name of data.keywords) add(name, "Keyword", language, 1);
    for (const [name, detail] of Object.entries(data.functions)) {
      if (language === "cpp" && !cuda && !cpp.std.includes(name)) continue;
      add(name, "Function", detail, 1);
    }
    if (py) {
      for (const name of python.builtins) add(name, "Function", "Python built-in");
      if (mode === "pytorch") add("torch", "Module");
      if (mode === "triton") for (const name of ["triton", "tl"]) add(name, "Module");
    }
    if (language === "cpp" || rattle) add("std", "Module", "Standard library", 1);
    for (const name of data.types) if (language !== "cpp" || cuda || cpp.std.includes(name)) add(name, "Class");
    for (const name of data.constants) if (language !== "cpp" || cuda || name.includes("_")) add(name, "Constant");
    if (cuda) for (const name of data.qualifiers) add(name, "Keyword", "CUDA");
    for (const [name, [detail, body]] of Object.entries(data.snippets)) {
      if (mode === "cpp" && !["for","forr","inc","main"].includes(name)) continue;
      if (py && mode !== "triton" && (name.startsWith("triton") || name === "imports")) continue;
      add(name, "Snippet", detail, 3, body);
    }
  }
  items.sort((a,b) => a.priority - b.priority || a.label.localeCompare(b.label));
  return result;
}
