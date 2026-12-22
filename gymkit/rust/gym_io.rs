// gymkit Rust harness support: JSON in, typed arguments, timed call, JSON out.
//
// A harness (problems/<slug>/rust/harness.rs) declares `mod gym_io;`, includes the user's solution.rs
// with `include!("solution.rs")`, and calls gym_io::serve with a closure that converts one case's
// arguments, times the user's call with gym_io::timed, and returns the result. Only the user's call
// is timed. The standard library only: no crates, nothing to download at grade time.
//
// Protocol (the same as the C++ harness, gymkit/cpp/gym_io.hpp): stdin holds
// {"cases": [[arg0, arg1, ...], ...]}. The original stdout gets one JSON line per case:
// {"ms": 1.23, "result": ..., "stdout": "..."} or {"error": "...", "stdout": "..."}.
// While a case runs, file descriptor 1 points at a temporary file, so whatever the solution prints
// (println!) is captured per case and cannot corrupt the protocol. A panic fails only its case.
#![allow(dead_code)]

use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap};
use std::fs::File;
use std::io::{Read, Seek, SeekFrom, Write};
use std::os::unix::io::{AsRawFd, FromRawFd};
use std::panic;
use std::time::Instant;

extern "C" {
    fn dup(fd: i32) -> i32;
    fn dup2(old: i32, new: i32) -> i32;
}

#[derive(Clone, Debug, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    Arr(Vec<Json>),
    Obj(Vec<(String, Json)>),
}

impl Json {
    pub fn at(&self, index: usize) -> &Json {
        match self {
            Json::Arr(items) => items.get(index).unwrap_or_else(|| fail("argument index out of range")),
            _ => fail("expected a JSON array"),
        }
    }
    pub fn items(&self) -> &[Json] {
        match self {
            Json::Arr(items) => items,
            _ => fail("expected a list"),
        }
    }
    pub fn get(&self, key: &str) -> Option<&Json> {
        match self {
            Json::Obj(fields) => fields.iter().find(|(k, _)| k == key).map(|(_, v)| v),
            _ => None,
        }
    }
    pub fn as_str(&self) -> &str {
        match self {
            Json::Str(text) => text,
            _ => fail("expected a string"),
        }
    }
    pub fn is_str(&self) -> bool {
        matches!(self, Json::Str(_))
    }
    /// Build a JSON object from (key, value) pairs: `Json::object(vec![("cost", 5.to_json())])`.
    pub fn object(fields: Vec<(&str, Json)>) -> Json {
        Json::Obj(fields.into_iter().map(|(k, v)| (k.to_string(), v)).collect())
    }
}

fn fail(what: &str) -> ! {
    panic!("{}", what)
}

// ---- parsing ---------------------------------------------------------------------------------

struct Parser<'a> {
    s: &'a [u8],
    pos: usize,
}

impl<'a> Parser<'a> {
    fn bad(&self, what: &str) -> ! {
        panic!("bad input JSON: {} at {}", what, self.pos)
    }
    fn skip(&mut self) {
        while self.pos < self.s.len() && matches!(self.s[self.pos], b' ' | b'\n' | b'\r' | b'\t') {
            self.pos += 1;
        }
    }
    fn eat(&mut self, word: &str) -> bool {
        if self.s[self.pos..].starts_with(word.as_bytes()) {
            self.pos += word.len();
            true
        } else {
            false
        }
    }
    fn hex4(&mut self) -> u32 {
        let end = (self.pos + 4).min(self.s.len());
        let hex = std::str::from_utf8(&self.s[self.pos..end]).unwrap_or("");
        self.pos = end;
        u32::from_str_radix(hex, 16).unwrap_or(0xFFFD)
    }
    fn value(&mut self) -> Json {
        self.skip();
        if self.pos >= self.s.len() {
            self.bad("unexpected end");
        }
        match self.s[self.pos] {
            b'[' => {
                self.pos += 1;
                let mut items = Vec::new();
                self.skip();
                if self.pos < self.s.len() && self.s[self.pos] == b']' {
                    self.pos += 1;
                    return Json::Arr(items);
                }
                loop {
                    items.push(self.value());
                    self.skip();
                    if self.eat(",") {
                        continue;
                    }
                    if self.eat("]") {
                        return Json::Arr(items);
                    }
                    self.bad("expected , or ]");
                }
            }
            b'{' => {
                self.pos += 1;
                let mut fields = Vec::new();
                self.skip();
                if self.eat("}") {
                    return Json::Obj(fields);
                }
                loop {
                    self.skip();
                    let key = match self.value() {
                        Json::Str(key) => key,
                        _ => self.bad("object key must be a string"),
                    };
                    self.skip();
                    if !self.eat(":") {
                        self.bad("expected :");
                    }
                    let value = self.value();
                    fields.push((key, value));
                    self.skip();
                    if self.eat(",") {
                        continue;
                    }
                    if self.eat("}") {
                        return Json::Obj(fields);
                    }
                    self.bad("expected , or }");
                }
            }
            b'"' => {
                self.pos += 1;
                let mut bytes = Vec::new();
                while self.pos < self.s.len() && self.s[self.pos] != b'"' {
                    let c = self.s[self.pos];
                    self.pos += 1;
                    if c != b'\\' {
                        bytes.push(c);
                        continue;
                    }
                    if self.pos >= self.s.len() {
                        self.bad("bad escape");
                    }
                    let e = self.s[self.pos];
                    self.pos += 1;
                    match e {
                        b'n' => bytes.push(b'\n'),
                        b't' => bytes.push(b'\t'),
                        b'r' => bytes.push(b'\r'),
                        b'b' => bytes.push(8),
                        b'f' => bytes.push(12),
                        b'u' => {
                            let mut code = self.hex4();
                            // Characters above U+FFFF arrive as a surrogate pair: \ud83d\ude00 is one emoji.
                            if (0xD800..0xDC00).contains(&code) && self.s[self.pos..].starts_with(b"\\u") {
                                let after = self.pos;
                                self.pos += 2;
                                let low = self.hex4();
                                if (0xDC00..0xE000).contains(&low) {
                                    code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
                                } else {
                                    self.pos = after;
                                }
                            }
                            let ch = char::from_u32(code).unwrap_or('\u{FFFD}');
                            let mut buffer = [0u8; 4];
                            bytes.extend_from_slice(ch.encode_utf8(&mut buffer).as_bytes());
                        }
                        other => bytes.push(other),
                    }
                }
                if self.pos >= self.s.len() {
                    self.bad("unterminated string");
                }
                self.pos += 1;
                Json::Str(String::from_utf8_lossy(&bytes).into_owned())
            }
            _ => {
                if self.eat("true") {
                    return Json::Bool(true);
                }
                if self.eat("false") {
                    return Json::Bool(false);
                }
                if self.eat("null") {
                    return Json::Null;
                }
                let start = self.pos;
                while self.pos < self.s.len() && matches!(self.s[self.pos], b'0'..=b'9' | b'-' | b'+' | b'.' | b'e' | b'E') {
                    self.pos += 1;
                }
                let token = std::str::from_utf8(&self.s[start..self.pos]).unwrap_or("");
                if token.is_empty() {
                    self.bad("unexpected character");
                }
                if token.contains(|c| c == '.' || c == 'e' || c == 'E') {
                    Json::Float(token.parse().unwrap_or_else(|_| self.bad("bad number")))
                } else {
                    match token.parse::<i64>() {
                        Ok(value) => Json::Int(value),
                        Err(_) => Json::Float(token.parse().unwrap_or_else(|_| self.bad("bad number"))),
                    }
                }
            }
        }
    }
}

pub fn parse(source: &str) -> Json {
    let mut parser = Parser { s: source.as_bytes(), pos: 0 };
    let value = parser.value();
    parser.skip();
    if parser.pos != parser.s.len() {
        parser.bad("trailing characters");
    }
    value
}

// ---- JSON -> Rust ----------------------------------------------------------------------------

pub trait FromJson: Sized {
    fn from_json(json: &Json) -> Self;
}

/// Argument `index` of a case, converted: `let nums: Vec<i64> = gym_io::arg(args, 0);`
pub fn arg<T: FromJson>(args: &Json, index: usize) -> T {
    T::from_json(args.at(index))
}

pub fn from<T: FromJson>(json: &Json) -> T {
    T::from_json(json)
}

macro_rules! from_int {
    ($($t:ty),*) => {$(
        impl FromJson for $t {
            fn from_json(json: &Json) -> Self {
                let value: i64 = match json {
                    Json::Int(v) => *v,
                    Json::Float(v) if v.fract() == 0.0 => *v as i64,
                    _ => fail(concat!("expected an integer (", stringify!($t), ")")),
                };
                // A value that does not fit the parameter's type would wrap around silently: say so.
                match <$t as std::convert::TryFrom<i64>>::try_from(value) {
                    Ok(v) => v,
                    Err(_) => panic!("the input {} does not fit in {}", value, stringify!($t)),
                }
            }
        }
    )*};
}
from_int!(i32, i64, u32, u64, usize, isize, u8, i128);

impl FromJson for f64 {
    fn from_json(json: &Json) -> Self {
        match json {
            Json::Int(v) => *v as f64,
            Json::Float(v) => *v,
            _ => fail("expected a number"),
        }
    }
}

impl FromJson for f32 {
    fn from_json(json: &Json) -> Self {
        f64::from_json(json) as f32
    }
}

impl FromJson for bool {
    fn from_json(json: &Json) -> Self {
        match json {
            Json::Bool(v) => *v,
            _ => fail("expected a bool"),
        }
    }
}

impl FromJson for String {
    fn from_json(json: &Json) -> Self {
        json.as_str().to_string()
    }
}

impl FromJson for Json {
    fn from_json(json: &Json) -> Self {
        json.clone()
    }
}

impl<T: FromJson> FromJson for Vec<T> {
    fn from_json(json: &Json) -> Self {
        json.items().iter().map(T::from_json).collect()
    }
}

impl<T: FromJson> FromJson for Option<T> {
    fn from_json(json: &Json) -> Self {
        match json {
            Json::Null => None,
            other => Some(T::from_json(other)),
        }
    }
}

macro_rules! from_tuple {
    ($n:expr; $($name:ident $index:tt),*) => {
        impl<$($name: FromJson),*> FromJson for ($($name,)*) {
            fn from_json(json: &Json) -> Self {
                let items = json.items();
                if items.len() != $n {
                    fail(concat!("expected a list of ", stringify!($n)));
                }
                ($($name::from_json(&items[$index]),)*)
            }
        }
    };
}
from_tuple!(2; A 0, B 1);
from_tuple!(3; A 0, B 1, C 2);
from_tuple!(4; A 0, B 1, C 2, D 3);
from_tuple!(5; A 0, B 1, C 2, D 3, E 4);

// ---- Rust -> JSON text -----------------------------------------------------------------------

pub trait ToJson {
    fn write_json(&self, out: &mut String);
    fn to_json(&self) -> Json {
        parse(&{
            let mut text = String::new();
            self.write_json(&mut text);
            text
        })
    }
}

pub fn write_string(out: &mut String, text: &str) {
    out.push('"');
    for c in text.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\t' => out.push_str("\\t"),
            '\r' => out.push_str("\\r"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

macro_rules! to_int {
    ($($t:ty),*) => {$(
        impl ToJson for $t {
            fn write_json(&self, out: &mut String) {
                out.push_str(&self.to_string());
            }
        }
    )*};
}
to_int!(i32, i64, u32, u64, usize, isize, u8, i128);

impl ToJson for f64 {
    fn write_json(&self, out: &mut String) {
        if self.is_finite() {
            let text = format!("{:?}", self);
            out.push_str(&text);
        } else {
            out.push_str("null");
        }
    }
}

impl ToJson for f32 {
    fn write_json(&self, out: &mut String) {
        (*self as f64).write_json(out)
    }
}

impl ToJson for bool {
    fn write_json(&self, out: &mut String) {
        out.push_str(if *self { "true" } else { "false" });
    }
}

impl ToJson for String {
    fn write_json(&self, out: &mut String) {
        write_string(out, self);
    }
}

impl ToJson for str {
    fn write_json(&self, out: &mut String) {
        write_string(out, self);
    }
}

impl ToJson for () {
    fn write_json(&self, out: &mut String) {
        out.push_str("null");
    }
}

impl<T: ToJson + ?Sized> ToJson for &T {
    fn write_json(&self, out: &mut String) {
        (**self).write_json(out)
    }
}

impl<T: ToJson> ToJson for Option<T> {
    fn write_json(&self, out: &mut String) {
        match self {
            Some(value) => value.write_json(out),
            None => out.push_str("null"),
        }
    }
}

impl<T: ToJson> ToJson for Vec<T> {
    fn write_json(&self, out: &mut String) {
        self.as_slice().write_json(out)
    }
}

impl<T: ToJson> ToJson for [T] {
    fn write_json(&self, out: &mut String) {
        out.push('[');
        for (i, item) in self.iter().enumerate() {
            if i > 0 {
                out.push(',');
            }
            item.write_json(out);
        }
        out.push(']');
    }
}

impl<K: ToString, V: ToJson> ToJson for HashMap<K, V> {
    fn write_json(&self, out: &mut String) {
        let sorted: BTreeMap<String, &V> = self.iter().map(|(k, v)| (k.to_string(), v)).collect();
        sorted.write_json(out)
    }
}

impl<K: ToString, V: ToJson> ToJson for BTreeMap<K, V> {
    fn write_json(&self, out: &mut String) {
        out.push('{');
        for (i, (key, value)) in self.iter().enumerate() {
            if i > 0 {
                out.push(',');
            }
            write_string(out, &key.to_string());
            out.push(':');
            value.write_json(out);
        }
        out.push('}');
    }
}

impl ToJson for Json {
    fn write_json(&self, out: &mut String) {
        match self {
            Json::Null => out.push_str("null"),
            Json::Bool(v) => v.write_json(out),
            Json::Int(v) => v.write_json(out),
            Json::Float(v) => v.write_json(out),
            Json::Str(v) => write_string(out, v),
            Json::Arr(items) => items.write_json(out),
            Json::Obj(fields) => {
                out.push('{');
                for (i, (key, value)) in fields.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    write_string(out, key);
                    out.push(':');
                    value.write_json(out);
                }
                out.push('}');
            }
        }
    }
    fn to_json(&self) -> Json {
        self.clone()
    }
}

macro_rules! to_tuple {
    ($($name:ident $index:tt),*) => {
        impl<$($name: ToJson),*> ToJson for ($($name,)*) {
            fn write_json(&self, out: &mut String) {
                out.push('[');
                $(
                    if $index > 0 { out.push(','); }
                    self.$index.write_json(out);
                )*
                out.push(']');
            }
        }
    };
}
to_tuple!(A 0, B 1);
to_tuple!(A 0, B 1, C 2);
to_tuple!(A 0, B 1, C 2, D 3);

// ---- running cases ---------------------------------------------------------------------------

pub struct Timed {
    pub json: String,
    pub ms: f64,
}

/// Time `f()` and serialize what it returns. Serialization is not timed.
pub fn timed<R: ToJson, F: FnOnce() -> R>(f: F) -> Timed {
    let start = Instant::now();
    let value = f();
    let ms = start.elapsed().as_secs_f64() * 1e3;
    let mut json = String::new();
    value.write_json(&mut json);
    Timed { json, ms }
}

thread_local! {
    static PANIC: RefCell<Option<String>> = RefCell::new(None);
}

fn read_capture(capture: &mut File, limit: usize) -> String {
    let _ = std::io::stdout().flush();
    let mut bytes = Vec::new();
    if capture.seek(SeekFrom::Start(0)).is_ok() {
        let _ = capture.take(limit as u64 + 1).read_to_end(&mut bytes);
    }
    let mut text = String::from_utf8_lossy(&bytes).into_owned();
    if bytes.len() > limit {
        let mut cut = limit;
        while !text.is_char_boundary(cut) {
            cut -= 1;
        }
        text.truncate(cut);
        text.push_str("\n... (output truncated)");
    }
    text
}

fn capture_file(dir: &Option<String>, index: usize) -> Option<File> {
    if let Some(dir) = dir {
        let path = format!("{}/case-{}.txt", dir, index);
        if let Ok(file) = std::fs::OpenOptions::new().read(true).write(true).create(true).truncate(true).open(&path) {
            return Some(file);
        }
    }
    let path = std::env::temp_dir().join(format!("gymkit-rs-{}-{}.txt", std::process::id(), index));
    let file = std::fs::OpenOptions::new().read(true).write(true).create(true).truncate(true).open(&path).ok();
    let _ = std::fs::remove_file(&path);
    file
}

/// Run every case on stdin through `handler`. Returns the process exit code.
pub fn serve<H: Fn(&Json) -> Timed + Send + Sync + 'static>(handler: H) -> i32 {
    // Deep recursion is fine in a solution: run on a thread with a large stack.
    let worker = std::thread::Builder::new().stack_size(512 << 20).spawn(move || serve_here(&handler));
    match worker {
        Ok(thread) => thread.join().unwrap_or(1),
        Err(_) => 1,
    }
}

fn serve_here<H: Fn(&Json) -> Timed>(handler: &H) -> i32 {
    let mut input = String::new();
    let _ = std::io::stdin().read_to_string(&mut input);
    let root = parse(&input);
    let cases = match root.get("cases") {
        Some(Json::Arr(cases)) => cases.clone(),
        _ => fail("input has no cases"),
    };
    let _ = std::io::stdout().flush();
    let mut protocol = unsafe { File::from_raw_fd(dup(1)) };
    let capture_dir = std::env::var("GYMKIT_CAPTURE_DIR").ok();

    // A panic's message becomes the case's error; nothing is printed to stderr for it.
    panic::set_hook(Box::new(|info| {
        let message = if let Some(text) = info.payload().downcast_ref::<&str>() {
            text.to_string()
        } else if let Some(text) = info.payload().downcast_ref::<String>() {
            text.clone()
        } else {
            "panic".to_string()
        };
        let place = info.location().map(|l| format!(" at {}:{}", l.file(), l.line())).unwrap_or_default();
        PANIC.with(|slot| *slot.borrow_mut() = Some(format!("panicked: {}{}", message, place)));
    }));

    for (index, args) in cases.iter().enumerate() {
        let mut capture = capture_file(&capture_dir, index);
        if let Some(file) = &capture {
            let _ = std::io::stdout().flush();
            unsafe {
                dup2(file.as_raw_fd(), 1);
            }
        }
        PANIC.with(|slot| *slot.borrow_mut() = None);
        let outcome = panic::catch_unwind(panic::AssertUnwindSafe(|| handler(args)));
        let mut line = String::new();
        match outcome {
            Ok(result) => {
                line.push_str(&format!("{{\"ms\":{:.6},\"result\":{}", result.ms, result.json));
            }
            Err(_) => {
                let message = PANIC.with(|slot| slot.borrow_mut().take()).unwrap_or_else(|| "panic".to_string());
                line.push_str("{\"error\":");
                write_string(&mut line, &message);
            }
        }
        if let Some(file) = capture.as_mut() {
            line.push_str(",\"stdout\":");
            let text = read_capture(file, 16000);
            write_string(&mut line, &text);
        }
        line.push_str("}\n");
        let _ = protocol.write_all(line.as_bytes());
        let _ = protocol.flush();
    }
    0
}
