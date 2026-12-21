// Examples use small independent inputs. No exercise prompts, answers or editor contents are read.
import {core} from "./refresher-algo-core.js";
import {advanced} from "./refresher-algo-advanced.js";

export const title = "Algo gym";
export const placeholder = "Search intervals, BFS, dp, trie…";
export const reveal = "Show suggested method";

export const tools = {
  intervalSort: {
    title:"Order by start, then end",
    python:"ranges = [(5, 8), (1, 4)]\nranges.sort()",
    cpp:"std::vector<std::pair<int,int>> ranges{\n    {5,8}, {1,4}};\nstd::sort(ranges.begin(), ranges.end());",
    rust:"let mut ranges = vec![(5,8), (1,4)];\nranges.sort_unstable();",
  },
  bisect: {
    title:"First ≥ 4 and first > 4",
    python:"from bisect import bisect_left, bisect_right\na = [1, 4, 4, 8]\nlo = bisect_left(a, 4)   # 1\nhi = bisect_right(a, 4)  # 3",
    cpp:"std::vector<int> a{1,4,4,8};\nauto b = a.begin(), e = a.end();\nauto lo = std::lower_bound(b,e,4) - b;\nauto hi = std::upper_bound(b,e,4) - b;",
    rust:"let a = [1, 4, 4, 8];\nlet lo = a.partition_point(|&x| x < 4);\nlet hi = a.partition_point(|&x| x <= 4);",
  },
  prefix: {
    title:"Cumulative totals with a leading zero",
    python:"from itertools import accumulate\np = list(accumulate([4, 2, 7], initial=0))",
    cpp:"std::vector<long long> p{0};\nfor (int x : {4, 2, 7})\n    p.push_back(p.back() + x);",
    rust:"let mut p = vec![0_i64];\nfor x in [4, 2, 7] {\n    p.push(*p.last().unwrap() + x);\n}",
  },
  deque: {
    title:"Remove from either end",
    python:"from collections import deque\nq = deque([2, 5, 7])\nq.popleft()  # 2\nq.pop()      # 7",
    cpp:"std::deque<int> q{2, 5, 7};\nq.pop_front();\nq.pop_back();",
    rust:"use std::collections::VecDeque;\nlet mut q = VecDeque::from([2, 5, 7]);\nq.pop_front();\nq.pop_back();",
  },
  stack: {
    title:"Stack of indices",
    python:"s = [0, 3]\ns.append(5)\ntop = s[-1]\ns.pop()",
    cpp:"std::vector<int> s{0,3};\ns.push_back(5);\nint top = s.back();\ns.pop_back();",
    rust:"let mut s = vec![0, 3];\ns.push(5);\nlet top = s.last().copied();\ns.pop();",
  },
  path: {
    title:"Save a path before undoing",
    python:"path = ['a']\npath.append('b')\nsaved = path.copy()\npath.pop()",
    cpp:"std::vector<char> path{'a'};\npath.push_back('b');\nauto saved = path;\npath.pop_back();",
    rust:"let mut path = vec!['a'];\npath.push('b');\nlet saved = path.clone();\npath.pop();",
  },
  bits: {
    title:"Test and set bit 1",
    python:"mask = 5\nused = bool(mask & (1 << 1))\nmask |= 1 << 1  # 7",
    cpp:"unsigned mask = 5;\nbool used = (mask & (1u << 1)) != 0;\nmask |= 1u << 1;",
    rust:"let mut mask = 5_u32;\nlet used = mask & (1 << 1) != 0;\nmask |= 1 << 1;",
  },
  queue: {
    title:"FIFO queue",
    python:"from collections import deque\nq = deque([0])\nq.append(1)\nu = q.popleft()",
    cpp:"std::queue<int> q;\nq.push(0); q.push(1);\nint u = q.front();\nq.pop();",
    rust:"use std::collections::VecDeque;\nlet mut q = VecDeque::from([0]);\nq.push_back(1);\nlet u = q.pop_front(); // Some(0)",
  },
  heap: {
    title:"Min-heap",
    python:"from heapq import heappush, heappop\nh = []\nheappush(h, (2, 'A'))\ncost, node = heappop(h)",
    cpp:"using Item = std::pair<int, char>;\nstd::priority_queue<Item, std::vector<Item>,\n    std::greater<Item>> h;\nh.emplace(2, 'A');\nauto [cost, node] = h.top(); h.pop();",
    rust:"use std::{cmp::Reverse, collections::BinaryHeap};\nlet mut h = BinaryHeap::new();\nh.push(Reverse((2, 'A')));\nlet item = h.pop(); // Some(Reverse((2, 'A')))",
  },
  map: {
    title:"Look up a child",
    python:"children = {'a': 1}\nnode = children.get('b')  # None",
    cpp:"std::unordered_map<char, int> child{{'a', 1}};\nauto it = child.find('b');\nbool found = it != child.end();",
    rust:"use std::collections::HashMap;\nlet child = HashMap::from([('a', 1)]);\nlet node = child.get(&'b'); // None",
  },
  count: {
    title:"Count occurrences",
    python:"from collections import Counter\nfreq = Counter('aba')\nfreq['a']  # 2",
    cpp:"std::unordered_map<char, int> freq;\nfor (char c : std::string(\"aba\")) ++freq[c];",
    rust:"use std::collections::HashMap;\nlet mut freq = HashMap::new();\nfor c in \"aba\".chars() {\n    *freq.entry(c).or_insert(0) += 1;\n}",
  },
  sort: {
    title:"Order by weight, then endpoints",
    python:"edges = [(3, 0, 1), (1, 1, 2)]\nedges.sort()",
    cpp:"std::vector<std::tuple<int,int,int>> edges{\n    {3,0,1}, {1,1,2}};\nstd::sort(edges.begin(), edges.end());",
    rust:"let mut edges = vec![(3,0,1), (1,1,2)];\nedges.sort_unstable();",
  },
  parent: {
    title:"One representative per vertex",
    python:"parent = list(range(4))",
    cpp:"std::vector<int> parent(4);\nstd::iota(parent.begin(), parent.end(), 0);",
    rust:"let parent: Vec<usize> = (0..4).collect();",
  },
  cache: {
    title:"Move a key to the newest end",
    python:"from collections import OrderedDict\norder = OrderedDict(a=1, b=2)\norder.move_to_end('a')  # b, a",
    cpp:"std::list<char> order{'a', 'b'};\nauto it = order.begin();\norder.splice(order.end(), order, it);",
    rust:"// A tiny trace with a linear-time search\nlet mut order = vec!['a', 'b'];\norder.retain(|&k| k != 'a');\norder.push('a');",
  },
};

const graphs = {title:"Graph basics", lesson:"graphs_lesson", exercises:{
      graphs_lesson:["traversal"], grid_shortest_path:["bfs"], dijkstra:["dijkstra"],
      course_schedule:["dependencies","topological"], critical_path:["dependencies","critical"],
      union_find:["sets"], percolation_step:["connectivity","sets"], kruskal_mst:["spanning","kruskal"],
      prim_mst:["prim"], max_spacing_clusters:["spanning","clustering"],
  }, cards:{
    traversal:{
      related:["bfs","dijkstra"],
      title:"Graph traversal", aliases:"neighbors dfs search",
      rule:"Choose a start and a rule for which vertex to visit next. A queue explores by distance. A stack explores one branch at a time.",
      trace:"A → B → D     Breadth first   A B C D\n└ → C         Depth first     A B D C",
      pitfall:"A traversal from A only reaches vertices accessible from A. Neighbor order can change the trace.",
    },
    bfs:{
      related:["dijkstra"],
      title:"Breadth-first search (BFS)", aliases:"fewest steps shortest path unweighted grid level order queue distance",
      rule:"For equal-cost steps, explore one layer at a time. The first time you discover a vertex gives its minimum number of steps.",
      trace:"    B         Layer 0    A\n  ↗   ↘       Layer 1    B, C\nA       D     Layer 2    D\n  ↘   ↗\n    C",
      cost:"Adjacency lists · O(V + E) time · O(V) extra space",
      pitfall:"Mark a vertex when you enqueue it. Here B and C both reach D, but D enters the queue only once.",
      steps:"distance[start] = 0\nqueue = [start]\nwhile queue is not empty:\n  u = remove front\n  for each undiscovered neighbor v of u:\n    distance[v] = distance[u] + 1\n    append v to queue",
      tool:"queue",
    },
    dijkstra:{
      related:["bfs"],
      title:"Dijkstra’s algorithm", aliases:"weighted shortest path distance priority queue lazy deletion",
      rule:"For nonnegative weights, take the smallest current distance from a min-heap. Try to improve each neighbor through that vertex.",
      trace:"A → B costs 7\nA → C costs 2, C → B costs 1\nBest for B    7 → 3 via C",
      cost:"Binary heap with duplicate entries · O((V + E) log(V + E)) time",
      pitfall:"A heap can hold older distances. Discard stale entries. Negative edges break the finalization rule.",
      steps:"best[start] = 0, others = ∞\nheap = [(0, start)]\nwhile heap has entries:\n  d, u = pop minimum\n  skip if d ≠ best[u]\n  for each edge (u, v, w):\n    if d + w < best[v]:\n      best[v] = d + w\n      push (best[v], v)",
      tool:"heap",
    },
    dependencies:{
      title:"Directed dependencies", aliases:"prerequisite task order directed graph",
      rule:"Read each arrow as a constraint. A → B means A must finish before B can start. Independent prerequisites can run in parallel.",
      trace:"A ─┐\n   ├→ C     C needs A and B\nB ─┘        A and B may trade places",
      pitfall:"Check the direction of the input pairs. An edge pointing to a task adds one prerequisite to that task.",
    },
    topological:{
      related:["critical"],
      title:"Topological order", aliases:"Kahn indegree DAG cycle course scheduling",
      rule:"A vertex is ready when all its prerequisites have been processed. Remove ready vertices and update their outgoing neighbors.",
      trace:"A → C ← B     Incoming counts  A:0 B:0 C:2\nTake A        C:1\nTake B        C:0  → ready",
      cost:"FIFO queue · O(V + E) time · O(V) extra space",
      pitfall:"If the queue empties early, a cycle blocks progress. A min-heap can break ties by smallest label.",
      steps:"enqueue all vertices with indegree 0\nwhile ready is not empty:\n  u = remove next ready vertex\n  emit u\n  for v in successors of u:\n    decrement indegree[v]\n    if indegree[v] = 0: enqueue v",
      tool:"queue",
    },
    critical:{
      related:["topological"],
      title:"Critical path in a DAG", aliases:"longest path topological dynamic programming makespan",
      rule:"Process tasks in dependency order. With unlimited parallelism, the latest finishing prerequisite determines the earliest start.",
      trace:"A (2) ─┐\n       ├→ C (3)   start C = max(2, 5)\nB (5) ─┘          finish C = 8",
      cost:"O(V + E) time with a linear topological traversal",
      pitfall:"Parallel branches overlap. Adding every duration overcounts the work on the critical path.",
      steps:"for v in topological order:\n  start = max(finish[p] for parents p, default 0)\n  finish[v] = start + duration[v]\n  remember which parent set the maximum",
    },
    connectivity:{
      title:"Connected components", aliases:"reachable undirected network",
      rule:"In an undirected graph, vertices belong to the same component if a path links them. A new edge can join two components.",
      trace:"Before    A—B   C—D    2 groups\nAdd B—C   A—B—C—D      1 group",
      pitfall:"A connection can run through several intermediate vertices. A direct edge is optional.",
    },
    sets:{
      related:["connectivity"],
      title:"Union-find (DSU)", aliases:"disjoint sets merge online connectivity path compression percolation",
      rule:"Represent each component by a root. Find follows parent links. Union joins two different roots, usually putting the smaller tree under the larger.",
      trace:"Start       {A} {B} {C}\nUnion A, B  {A, B} {C}\nFind B      A, if A became the root",
      cost:"Size or rank + path compression · O(α(n)) amortized per operation",
      pitfall:"Direct parents can differ inside one group. Compare roots. Ordinary union-find cannot undo arbitrary edge removals.",
      steps:"find(x):\n  while parent[x] ≠ x:\n    parent[x] = parent[parent[x]]\n    x = parent[x]\n  return x",
      tool:"parent",
    },
    spanning:{
      title:"Spanning trees and cuts", aliases:"mst minimum spanning network edge cost",
      rule:"A spanning tree connects all vertices without cycles. A cut separates vertices into two sets. A crossing edge connects the two sides.",
      trace:"A —1— B —2— C\n└──── 5 ────┘\nA tree on 3 vertices has 2 edges.",
      pitfall:"The minimum total weight of a tree and the shortest route between two vertices are different objectives.",
    },
    kruskal:{
      related:["sets","prim"],
      title:"Kruskal’s algorithm", aliases:"minimum spanning tree mst sort edges union-find",
      rule:"Scan edges from cheapest to most expensive. Keep an edge when it joins separate components.",
      trace:"AB 1   take      {A,B} {C} {D}\nBC 2   take      {A,B,C} {D}\nAC 3   skip      cycle\nCD 4   take      {A,B,C,D}",
      cost:"O(E log E) sorting plus disjoint-set operations",
      pitfall:"Disconnected graphs give a forest. Check the number of components before claiming a spanning tree.",
      steps:"start with one set per vertex\nfor (w, u, v) in increasing weight order:\n  if find(u) ≠ find(v):\n    keep the edge\n    union(u, v)",
      tool:"sort",
    },
    prim:{
      related:["kruskal"],
      title:"Prim’s algorithm", aliases:"minimum spanning tree mst cut priority queue dense",
      rule:"Grow one tree. At each step choose the cheapest edge from the tree to a vertex outside it.",
      trace:"From A     AB 2, AC 6     take AB\nFrom A,B   AC 6, BC 1     take BC\nTotal      2 + 1 = 3",
      cost:"Dense scan · O(V²) time · O(V) extra space",
      pitfall:"The key is the cost of one crossing edge. Dijkstra instead compares full distances from a source.",
      steps:"set the start key to 0, others to ∞\nwhile a finite outside key exists:\n  add the vertex with smallest outside key\n  for each outside neighbor v:\n    lower key[v] if this edge is cheaper",
      tool:"heap",
    },
    clustering:{
      related:["kruskal"],
      title:"Single-linkage clustering", aliases:"spacing mst groups clusters",
      rule:"The distance between two groups is the lightest edge joining them. Repeatedly merge the closest pair to build a hierarchy.",
      trace:"AB 1, CD 2, BC 8\nAfter two merges   {A,B}   {C,D}\nClosest crossing edge      BC 8",
      pitfall:"A cheaper edge inside one group cannot measure the gap between groups.",
      steps:"start with singleton groups\nscan edges in increasing weight order\n  skip edges internal to one group\n  record the merge distance\n  combine the two groups",
      tool:"sort",
    },
  }};

const hashing = {title:"Hash maps, caches and tries", lesson:"hashing_lesson", exercises:{
      hashing_lesson:["dictionary"], lru_cache:["lru"], prefix_cache:["budget"],
      prefix_suggestions:["prefix"], autocomplete_ranked:["prefix","ranked"], bpe_train:["bpe"],
  }, cards:{
    dictionary:{
      related:["lru","trie"],
      title:"Dictionary operations", aliases:"hash table map set keys",
      rule:"A map associates each distinct key with a value. A set only records membership. Decide whether a missing key should create a new entry.",
      trace:"Read     a b a\nCounts   a → 2, b → 1\nKeys     {a, b}",
      pitfall:"A missing entry and a stored zero can mean different things.",
      tool:"count",
    },
    lru:{
      related:["budget"],
      title:"Least recently used (LRU)", aliases:"cache eviction recency linked list hash map",
      rule:"Keep a lookup by key and an order by recency. A successful access moves its entry to the newest end.",
      trace:"Oldest → newest    A B C\nRead A             B C A\nEvict oldest       C A",
      cost:"Hash map + doubly linked list · O(1) expected per lookup or single eviction",
      pitfall:"A map can find a key quickly, but scanning a sequence to move it can still cost O(n).",
      steps:"on a hit:\n  locate the entry by key\n  detach it and move it to the newest end\non eviction:\n  remove the oldest from both structures",
      tool:"cache",
    },
    budget:{
      related:["lru"],
      title:"LRU with a capacity budget", aliases:"prefix cache weighted eviction token sizes",
      rule:"Track how much space the entries occupy as well as their recency. The oldest entry leaves first, regardless of its size.",
      trace:"Budget 8     A:2   B:4   C:1    used 7\nRead A       B:4   C:1   A:2    used 7\nRemove B           C:1   A:2    used 3",
      cost:"Removing k entries takes O(k) expected time with constant-time removals.",
      pitfall:"Replacing an existing value changes its contribution. Counting entries alone loses the size information.",
      steps:"on a resize:\n  used = used − previous size + new size\non a removal:\n  used = used − removed size",
      tool:"cache",
    },
    prefix:{
      related:["trie"],
      title:"Prefix lookup", aliases:"starts with dictionary suggestions autocomplete trie sorted range binary search",
      rule:"A trie shares the path to a prefix. In a sorted dictionary, all words beginning with that prefix are neighbors.",
      trace:"Sorted    at  car  cat  dog\nPrefix ca     └─────┘\nTrie      c → a → r or t",
      pitfall:"Finding a prefix does not establish an exact match. Here “ca” reaches two words, yet “ca” itself is absent.",
      steps:"Trie: follow one edge per character\nSorted list: find the first word ≥ prefix\n  scan while words start with the prefix",
      tool:"map",
    },
    trie:{
      related:["suffix","ranked"],
      title:"Trie · shared word prefixes", aliases:"starts with prefix tree dictionary search insert terminal",
      rule:"Each edge consumes one character. A marker records where a stored word ends, even if the node also has children.",
      trace:"root ┬ c ─ a ┬ r ✓\n     │       └ t ✓\n     └ a ─ t ✓\nca → prefix     car → word",
      cost:"O(m) for m characters with constant-time child lookup, plus any listing cost",
      pitfall:"When inserting “ca”, mark the existing node. Adding a duplicate path would break prefix sharing.",
      steps:"node = root\nfor each character c:\n  if c is missing from children: return absent\n  node = child for c\nreturn node",
      tool:"map",
    },
    ranked:{
      related:["trie"],
      title:"Ranked autocomplete", aliases:"top k trie popular prefix tie break",
      rule:"A prefix identifies candidates. A separate ranking rule orders them. For mostly static data, a trie node can cache its best few completions.",
      trace:"Prefix be     bee 4, bell 7, bed 4\nRank by count, then name\n              bell → bed → bee",
      pitfall:"A tie needs a consistent secondary key. A count update can invalidate the ranking at several ancestors.",
      steps:"for each word in overall ranking order:\n  walk its prefix path\n  add the word to each list with room",
      tool:"map",
    },
    bpe:{
      title:"Byte-pair encoding (BPE)", aliases:"tokenizer frequent adjacent pair merging",
      rule:"Count neighboring token pairs. Choose a frequent pair, replace non-overlapping occurrences with a new token and count again.",
      trace:"Symbols     a b a b c\nPair ab     2 occurrences\nMerge ab    [ab] [ab] c",
      pitfall:"In “aaa”, two adjacent pairs overlap. A single pass cannot consume the middle symbol twice.",
      steps:"repeat for each merge:\n  count adjacent pairs within each sequence\n  choose a winner using the tie rule\n  replace matches from left to right",
      tool:"count",
    },
  }};

const strings = {title:"String indexes", lesson:"strings_lesson", exercises:{
      strings_lesson:["indexes"], blocklist_aho_corasick:["aho"], prompt_suffix_trie:["suffix"],
      suffix_array_lcp:["lcp"], corpus_repeats:["indexes","repeats"], memorized_span_automaton:["automaton"],
      inverse_bwt:["bwt"], log_pattern_match:["patterns","nfa"],
  }, cards:{
    indexes:{
      related:["suffix","lcp"],
      title:"What are you indexing?", aliases:"strings substring prefixes dictionary suffix text",
      rule:"A dictionary groups words by their starts. A substring index must also account for starts inside a text. Decide which input stays fixed across queries.",
      trace:"Text       melon\nPrefix     mel   starts at 0\nSubstring  elo   starts at 1\nSuffix     lon   runs to the end",
      pitfall:"Two occurrences can overlap. In “aaaa”, “aa” starts at positions 0, 1 and 2.",
    },
    aho:{
      related:["trie"],
      title:"Aho–Corasick", aliases:"aho corasick multi pattern matching failure links trie blocklist",
      rule:"Build a trie of patterns. A failure link goes to the longest proper suffix that is also a trie prefix. It lets the scan continue without rewinding the text.",
      trace:"Patterns   she, he\nRead       s → sh → she\nEnds here  she and he",
      cost:"With constant-time transitions · O(text length + reported matches) search",
      pitfall:"One position can finish several patterns. Include outputs along failure links.",
      steps:"build failure links in breadth-first order\nfor each character:\n  follow failure links until a move exists\n    or the root is reached\n  take the move if possible\n  report all patterns ending here",
      tool:"queue",
    },
    suffix:{
      related:["trie","lcp"],
      title:"Suffix trie", aliases:"substring lookup overlapping occurrences prompt suffixes",
      rule:"Insert every suffix of one text into a trie. Every substring is a prefix of some suffix, so it can be read from the root.",
      trace:"Text       aba\nStart 0    aba    begins with a\nStart 1     ba\nStart 2      a    begins with a",
      cost:"O(n²) build time · up to O(n²) space · O(m) lookup with constant-time child access",
      pitfall:"Two starts pass through “a”, but only one ends there. A terminal marker cannot count occurrences.",
      steps:"for each starting position i:\n  node = root\n  for each character from i to the end:\n    create its edge if missing\n    follow that edge",
      tool:"map",
    },
    lcp:{
      related:["suffix"],
      title:"Suffix array and LCP", aliases:"longest common prefix kasai doubling ranks suffixes",
      rule:"A suffix array stores start positions in lexicographic order. The longest common prefix (LCP) measures how many leading characters two neighbors share.",
      trace:"Text   aba     sorted suffixes\n2      a       —\n0      aba     1 shared with a\n1      ba      0 shared with aba",
      pitfall:"A text position and its rank in the suffix array are different. Check whether LCP compares with the previous or next row.",
      steps:"rank suffixes by their first character\nfor widths 1, 2, 4, …:\n  sort by the ranks of the two halves\n  assign equal pairs the same new rank\n  stop when every rank is distinct",
    },
    repeats:{
      related:["lcp"],
      title:"Repeated substrings", aliases:"suffix array LCP longest repeat distinct substrings",
      rule:"Suffixes starting with the same characters form a contiguous block in sorted order. Adjacent rows reveal which prefixes have already appeared.",
      trace:"Text       coco\nSuffixes   co, coco, o, oco\nShared     —    2    0   1\nExample    co starts at 0 and 2",
      pitfall:"Repeated occurrences and distinct strings count different things. A longer prefix also contains every shorter prefix.",
      steps:"scan sorted suffixes in order\n  compare each with its predecessor\n  separate the shared prefix from new lengths",
    },
    automaton:{
      related:["suffix"],
      title:"Suffix automaton", aliases:"substring matching state suffix links clone memorized span",
      rule:"States group substrings with the same set of end positions. A transition adds a character. A suffix link moves to a shorter class when the match cannot extend.",
      trace:"Index       abab\nEnds of b   {1, 3}\nEnds of ab  {1, 3}\nOne state can represent both.",
      pitfall:"The length currently matched can be smaller than the longest string represented by the state.",
      steps:"start at the root with length 0\nfor each next character:\n  on a miss, shorten via suffix links\n  extend if a transition exists\n  otherwise reset at the root",
    },
    bwt:{
      title:"Burrows–Wheeler transform", aliases:"inverse bwt lf mapping rotations",
      rule:"Sort the rotations of a text with a unique end marker. Matching equal letters by occurrence number connects the last column to the first.",
      trace:"Sorted rotations of aba$\n$aba   a$ab   aba$   ba$a\nFirst column   $ a a b\nLast column    a b $ a",
      pitfall:"Repeated letters need stable numbering. The second “a” in the last column maps to the second “a” in the first.",
      steps:"label each letter by its occurrence number\nsort the labeled column by letter, stably\nmatch equal labels across the two columns",
    },
    patterns:{
      title:"Pattern matching", aliases:"log filter regex regular expression",
      rule:"A literal consumes one character. Alternation offers a choice. Repetition permits several lengths. Check whether the entire input must match.",
      trace:"Pattern    ab*c\nMatches    ac, abc, abbc\nMiss       ab",
      pitfall:"The star applies to the preceding atom. Grouping changes which part repeats.",
    },
    nfa:{
      related:["patterns"],
      title:"NFA simulation", aliases:"regex regular expressions thompson epsilon nondeterministic automaton",
      rule:"Keep a set of all active states. An ε transition changes state without consuming input. Expand these transitions before reading and after every step.",
      trace:"a(b|c)   after a    expect b or c\n          after ac   accept",
      pitfall:"Multiple paths may reach the same state. Deduplicate during ε expansion to avoid cycling.",
      steps:"active = epsilon closure of start\nfor each input character:\n  move from all active states on that character\n  active = epsilon closure of destinations\ncheck whether an accepting state is active",
    },
  }};

// Course order. Each assignment is [opening card, optional method behind a reveal].
export const sections = [
  core.sweep, core.windows, core.prefix, core.monotonic, core.search, core.heaps,
  core.greedy, hashing, core.backtracking, graphs, core.dp,
  advanced.divide, advanced.paths, advanced.dfs, advanced.flows, advanced.trees,
  advanced.ranges, strings, advanced.strings, advanced.techniques, advanced.sketches,
];

const assignments = new Map();
for (const section of sections) {
  for (const [slug, [topic, suggested]] of Object.entries(section.exercises)) {
    assignments.set(slug, {topic, suggested, fixedLanguage:slug === "sweep_configs" ? "python" : null});
  }
}

export function assignment(slug) {
  // An unmapped problem starts at the searchable index, never a guessed method.
  return assignments.get(slug);
}
