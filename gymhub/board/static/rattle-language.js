// Use the same token boundaries for coloring and for suppressing suggestions
// inside strings and comments. Keep lifetimes distinct from character literals.
export const rattleKeywords = ("as async await break const continue crate else enum false fn for if impl in let loop " +
  "match mod move mut pub ref return self Self static struct super trait true type unsafe use where while " +
  "requires ensures decreases invariant result").split(" ");
export const rattleTypes = ("bool char str u8 u16 u32 u64 u128 usize i8 i16 i32 i64 i128 isize f32 f64 " +
  "Arc Mutex Rc RefCell Future Poll Context Waker Pin TcpStream TcpListener UdpSocket").split(" ");
// Type a backslash and a name to insert a symbol that keyboards lack.
export const symbols = Object.entries({
  equiv:"≡", le:"≤", lambda:"λ", to:"→", times:"×", or:"⊎", cons:"∷", N:"ℕ", Z:"ℤ", mapsto:"↦",
  top:"⊤", bot:"⊥", inst:"⦃⦄", level:"𝓁", hole:"◌",
});
export const attributes = ["total", "unconfined"];
const keywords = new Set(rattleKeywords);
const types = new Set(rattleTypes);

const paths = new Map(Object.entries({
  std:"cmp collections convert fmt fs future io iter mem net ops option path pin result slice str sync task thread time vec",
  "std::collections":"BTreeMap BTreeSet BinaryHeap HashMap HashSet VecDeque",
  "std::fs":"File OpenOptions read read_to_string write remove_file",
  "std::io":"BufRead BufReader Error ErrorKind Read Result Write",
  "std::net":"Ipv4Addr SocketAddr TcpListener TcpStream UdpSocket",
  "std::sync":"Arc Mutex RwLock atomic mpsc",
  "std::sync::atomic":"AtomicBool AtomicU8 AtomicUsize Ordering",
  "std::sync::mpsc":"channel sync_channel Receiver Sender",
  "std::thread":"scope spawn yield_now sleep",
  "std::future":"Future ready poll_fn",
  "std::task":"Context Poll Wake Waker",
  "std::pin":"Pin pin",
  "std::cmp":"min max Ordering Reverse",
  Vec:"new with_capacity from", String:"new from from_utf8", Option:"Some None", Result:"Ok Err",
  Poll:"Ready Pending", TcpListener:"bind", TcpStream:"connect", UdpSocket:"bind",
  Ipv4Addr:"LOCALHOST", Ordering:"Relaxed Acquire Release AcqRel SeqCst",
}));

export function associatedNames(path) {
  const name = path.split("::").at(-1);
  if (/^[ui](8|16|32|64|128|size)$/.test(name)) return ["MIN","MAX","BITS","from"];
  const values = paths.get(path) || paths.get(name);
  if (values) return values.split(" ");
  return /^[A-Z]/.test(name) ? ["new","from","default"] : [];
}

function scan(source, emit) {
  const token = /\/\/[^\n]*|\/\*|b?r(#{0,255})"|b?"|b?'(?:\\(?:x[\da-fA-F]{2}|u\{[\da-fA-F_]+\}|.)|[^'\\\n])'|#!?\[\w*\]?|\b(?:0x[\da-fA-F_]+|0b[01_]+|0o[0-7_]+|\d[\d_]*)(?:[ui](?:8|16|32|64|128|size))?|[a-zA-Z_]\w*/gu;
  let match;
  while ((match = token.exec(source))) {
    const [word, hashes] = match;
    let kind, open = false;
    if (word.startsWith("//")) {
      kind = "comment";
      open = token.lastIndex === source.length;
    } else if (word === "/*") {
      kind = "comment";
      let depth = 1;
      while (depth && token.lastIndex < source.length) {
        const i = token.lastIndex++;
        if (source.startsWith("/*", i)) { depth++; token.lastIndex++; }
        else if (source.startsWith("*/", i)) { depth--; token.lastIndex++; }
      }
      open = depth !== 0;
    } else if (word.endsWith('"')) {
      kind = "string";
      open = true;
      const end = '"' + (hashes || "");
      while (token.lastIndex < source.length) {
        if (source.startsWith(end, token.lastIndex)) {
          token.lastIndex += end.length;
          open = false;
          break;
        }
        if (hashes === undefined && source[token.lastIndex] === "\\") token.lastIndex++;
        token.lastIndex++;
      }
    } else if (word.endsWith("'")) kind = "string";
    else if (word.startsWith("#") || keywords.has(word)) kind = "keyword";
    else if (/^\d/.test(word)) kind = "literal";
    else if (types.has(word) || /^[A-Z]/.test(word) || word === "std") kind = "builtin";
    else if (source[token.lastIndex] === "(" || source[token.lastIndex] === "!") kind = "function";
    else continue;
    emit(match.index, token.lastIndex, kind);
    if (open) return false;
  }
  return true;
}

export function rattleCode(source) {
  let pos = 0, result = "";
  const complete = scan(source, (start, end, kind) => {
    if (kind !== "comment" && kind !== "string") return;
    result += source.slice(pos, start) + " ";
    pos = end;
  });
  return complete ? result + source.slice(pos) : null;
}

export function paintRattle(layer, source) {
  const fragment = document.createDocumentFragment();
  let pos = 0;
  scan(source, (start, end, kind) => {
    if (start > pos) fragment.append(source.slice(pos, start));
    const span = document.createElement("span");
    span.className = "py-" + kind;
    span.textContent = source.slice(start, end);
    fragment.append(span);
    pos = end;
  });
  fragment.append(source.slice(pos));
  layer.replaceChildren(fragment);
}
