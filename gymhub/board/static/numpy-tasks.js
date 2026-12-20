// Public prompts and starters. All numeric checks run locally in numpy-checks.py.
export const tasks = {
  loss: {
    title:"One loss per example", mode:"Debug", topic:"broadcast", minutes:2,
    prompt:"A model outputs pred (N, 1). Its labels are a vector (N,). The dashboard averages N² errors and appears to work. Return just the N paired squared errors as a vector, even when N = 1.",
    example:"pred = [[2], [5]], labels = [1, 3]  →  [1, 4]",
    starter:"def solve(pred, labels):\n    return (pred - labels) ** 2",
    hint:"Select the only column of pred. An unconstrained squeeze also removes a batch of size one.",
    why:"The vector aligns with the last dimension. Two (N,) vectors compare corresponding examples, while (N, 1) and (N,) form a grid."
  },
  distance: {
    title:"Pairwise distances", mode:"Implement", topic:"broadcast", minutes:4,
    prompt:"A retrieval service compares queries x (N, D) with candidates y (M, D). Return the (N, M) matrix of squared Euclidean distances. Sum squared differences across features only.",
    example:"x = [[0, 0], [2, 1]], y = [[1, 1]]  →  [[2], [1]]",
    starter:"def solve(x, y):\n    # Keep a separate axis for each candidate.\n    pass",
    hint:"Give x shape (N, 1, D) and y shape (1, M, D). Reduce the last axis after squaring.",
    why:"Broadcasting forms all pairs. Reducing over D leaves the query and candidate axes intact."
  },
  "speed-distance": {
    title:"Race the distance loop", mode:"Speed battle", topic:"broadcast", minutes:3,
    prompt:"Return the same (N, M) squared distances as this baseline for x (N, D) and y (M, D). Remove Python loops and comprehensions. Beat the loop on 64 queries, 48 candidates and 8 features.",
    example:"x = [[1, 0]], y = [[1, 1], [3, 0]]  →  [[1, 4]]",
    starter:"def solve(x, y):\n    return np.array([[sum((a-b)**2 for a,b in zip(u,v))\n                      for v in y] for u in x])",
    hint:"Try broadcasting. For lower memory, expand the square using two row norms and x @ y.T.",
    why:"Vectorized operations move inner loops into compiled code. Broadcasting can allocate an N × M × D temporary."
  },
  center: {
    title:"The wrong average", mode:"Debug", topic:"broadcast", minutes:3,
    prompt:"Each row of x is a sensor trace. Subtract each trace’s own mean from every reading. The current code silently subtracts the wrong values on square arrays and fails on rectangular ones.",
    example:"[[1, 3], [4, 8]]  →  [[-1, 1], [-2, 2]]",
    starter:"def solve(x):\n    return x - x.mean(axis=1)",
    hint:"Keep the reduced axis as a singleton so the mean has shape (N, 1).",
    why:"Keeping the column axis makes each row’s mean expand across that row."
  },
  gather: {
    title:"Scores for the right labels", mode:"Debug", topic:"indexing", minutes:3,
    prompt:"scores has shape (N, C). labels contains N class indices. The starter returns a grid. Return one score per row at its own label, shape (N,).",
    example:"scores = [[2, 4], [6, 8]], labels = [1, 0]  →  [4, 6]",
    starter:"def solve(scores, labels):\n    return scores[:, labels]",
    hint:"Index with two equal length vectors. Build the first one with np.arange.",
    why:"Paired integer arrays select one coordinate per example. A slice and an index array select a grid."
  },
  "speed-center": {
    title:"Center 1,024 signals", mode:"Speed battle", topic:"broadcast", minutes:3,
    prompt:"Each row is one signal. Subtract its own mean, preserving the input shape. Replace the comprehension with array operations and beat the loop on a 1,024 × 32 matrix.",
    example:"[[1, 3], [4, 8]]  →  [[-1, 1], [-2, 2]]",
    starter:"def solve(x):\n    return np.array([row - row.mean() for row in x])",
    hint:"Compute one column of means in a single call. Keep the reduced axis.",
    why:"One reduction and one subtraction replace thousands of Python calls."
  },
  image: {
    title:"Build a blur filter", mode:"Mini project", topic:"strides", minutes:8,
    prompt:"Denoise a grayscale image (uint8). For every complete 3 × 3 window, return its mean intensity as a float. Skip padding so an H × W image produces (H − 2, W − 2). Avoid integer overflow.",
    example:"np.arange(12).reshape(3, 4)  →  [[5., 6.]]",
    starter:"def solve(image):\n    # Slide a 3 by 3 window over the pixels.\n    pass",
    hint:"np.lib.stride_tricks.sliding_window_view(image, (3, 3)) makes the last two axes the window.",
    why:"A sliding window view reuses pixel storage. A mean over its last two axes yields one value per window."
  },
  recommend: {
    title:"Recommend unseen movies", mode:"Mini project", topic:"indexing", minutes:10,
    prompt:"A user profile has D features. Each row of movies (M, D) is a movie. Rank by dot product with the profile. Exclude rows where seen is True. Return up to three original integer indices in descending score order. Lower indices win ties.",
    example:"profile = [1], movies = [[3], [5], [3]], seen = [False, True, False]  →  [0, 2]",
    starter:"def solve(profile, movies, seen):\n    scores = movies @ profile\n    # Keep track of original row numbers.\n    pass",
    hint:"Start with np.flatnonzero(~seen), then use a stable argsort on negated eligible scores.",
    why:"Filtering changes row positions. Index back into the eligible IDs to recover the original movie indices."
  },
  network: {
    title:"Build a neural classifier", mode:"Mini project", topic:"einsum", minutes:10,
    prompt:"Implement a dense output layer. Compute logits from features x (N, D), weights w (D, C), and bias (C,). Return class probabilities (N, C) using row-wise softmax. Some logits exceed 1,000.",
    example:"x = [[2]], w = [[1, 1]], bias = [1000, 1000]  →  [[0.5, 0.5]]",
    starter:"def solve(x, w, bias):\n    logits = x @ w + bias\n    pass",
    hint:"Subtract each row’s maximum before taking exponentials. Keep both reductions two-dimensional.",
    why:"The common shift cancels in the ratio. The largest shifted logit is zero, so exponentials stay finite."
  },
  interview: {
    title:"Assign the nearest cluster", mode:"Interview", topic:"broadcast", minutes:10,
    prompt:"Assign every row in x (N, D) to its closest center in centers (K, D) by Euclidean distance. Return N integer center indices. In a tie choose the lowest index. Then answer a scaling question.",
    example:"x = [[0], [6], [3]], centers = [[1], [5]]  →  [0, 1, 0]",
    starter:"def solve(x, centers):\n    pass",
    why:"Minimizing squared distance gives the same indices as minimizing distance.",
    follow:"With float64 inputs, N = 10,000, K = 100 and D = 64, how many decimal MB does a materialized (N, K, D) difference array require?",
    answer:512, explain:"10,000 × 100 × 64 × 8 bytes = 512 MB. Processing blocks of rows reduces peak memory."
  },
  attention: {
    title:"Causal attention from scratch", mode:"Boss challenge", topic:"attention", minutes:12,
    prompt:"Combine matrix multiplication, masking and stable softmax. Given q, k and v of shape (T, D), score every query against every key and divide by √D. Block all future keys (column > row) before row-wise softmax. Return the weighted values (T, D).",
    example:"q = k = [[0], [0]], v = [[2], [6]]  →  [[2], [4]]",
    starter:"def solve(q, k, v):\n    pass",
    why:"A triangular mask applied before softmax gives future tokens zero weight and preserves normalization.",
    follow:"For three tokens with identical scores and scalar values 2, 5 and 8, what is the second token’s output?",
    answer:3.5, explain:"Only the first two values are visible. Their scores are equal, so each has weight ½."
  }
};

// The lab and home search share the same titles, step order and activity IDs.
export const guide = [
  ["explore","Explore","Build a grid of sums"],
  ["predict","Predict","Read the output shape"],
  ["loss","Debug",tasks.loss.title],
  ["distance","Implement",tasks.distance.title],
  ["speed-distance","Optimize",tasks["speed-distance"].title],
  ["mastery","Mastery check","Catch a weighting error"]
];
const drills = {
  "sliding-windows":{keywords:"unfold sliding_window_view stride patches", mode:"Playground", title:"Sliding windows", topic:"strides", minutes:2},
  explore:{mode:"Playground", title:guide[0][2], topic:"broadcast", minutes:2},
  predict:{mode:"Predict", title:guide[1][2], topic:"broadcast", minutes:1},
  mastery:{keywords:"weighted loss weights arange", mode:"Mastery check", title:guide[5][2], topic:"broadcast", minutes:3},
  slice:{keywords:"slicing", mode:"Visual puzzle", title:"Match the slice", topic:"indexing", minutes:2}
};
export const activities = {...tasks,...drills};
