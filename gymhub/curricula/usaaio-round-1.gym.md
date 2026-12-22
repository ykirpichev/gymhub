---
id: usaaio-round-1
title: USAAIO Round 1 prep
publish: upload
langs: python
gpu: false
order: 9
levels: Basics, Advanced, Expert
---

Train for the real Round 1, where problems connect several ideas and code has to work. Short lessons and worked pictures build the basics. Then fool a classifier, break k-means, repair a training loop that never learns and build your own autograd. Everything runs on CPU.

- [2027 Round 1 format](https://www.usaaio.org/usa-na-aio/2027)
- [USA–NA–AIO syllabus](https://www.usaaio.org/usa-na-aio/syllabus)
- [Official practice problems](https://contest.usaaio.org/practice)

# Markdown in Google Colab
Write a clear solution that combines an equation, a code excerpt and a reproducible result.

## Start here · Explain a prediction
id: start_here
minutes: 5
concepts: Colab, Markdown, LaTeX
summary: Write a formula, run a calculation and compare the two.

Every coding task in Round 1 starts in a notebook. This lesson covers the part you need. You write a rule, run it and check that the two agree.

**How this course works.** Basics has most of the lessons and a few warm-ups. Advanced has contest-speed questions and code, about three minutes per question, with a lesson before the tasks that need a new idea. Expert has the challenge labs, where you design, break or repair something. Six topics end with a boss lab. Solve the boss and the whole topic counts as done, so if you already know the material, start there. Nothing is locked.

**New to Python?** After this lesson, read [From records to arrays](#/gym/usaaio-round-1/coding_lesson) and [From a table to a decision](#/gym/usaaio-round-1/data_tools), then return to [the math track](#/gym/usaaio-round-1/math_lesson).

#### Make a tiny model

An affine model predicts $\hat y=wx+b$. The hat means “predicted.” The input is $x$, the weight $w$ scales it, and the bias $b$ adds a constant. For $w=2$, $x=3$ and $b=1$, the prediction is `2 × 3 + 1 = 7`.

In [Google Colab](https://colab.research.google.com/), create a notebook. A notebook is a sequence of editable blocks called **cells**. Add a **text** cell and paste this Markdown, the plain-text format that tells Colab how to display your work.

```markdown
## One prediction
The model predicts $\hat{y}=wx+b$. I used `w = 2` and `b = 1`.

$$\hat{y}(3)=2\cdot3+1=7$$
```

Press **Shift + Enter**. Look for a heading, two snippets of code and a centered equation. Now add a **code** cell, type `print(2 * 3 + 1)` and run it.

<figure class="diagram">
<svg role="img" aria-label="A text cell shows the prediction in math. Running a Python code cell prints 7." viewBox="0 0 340 143" width="520" text-anchor="middle">
<rect class="d-a" x="4" y="5" width="332" height="58" rx="5"/>
<text class="d-text d-bold" x="76" y="27">Text cell</text>
<text class="d-text" x="75" y="47">Describe the rule</text>
<path class="d-line" d="M150 13V55"/>
<text class="d-text d-bold" x="243" y="39">ŷ(3) = 2 × 3 + 1 = 7</text>
<rect class="d-b" x="4" y="73" width="332" height="65" rx="5"/>
<text class="d-text d-bold" x="76" y="96">Code cell</text>
<text class="d-text" x="76" y="118">Run the rule</text>
<path class="d-line" d="M150 82V129"/>
<text class="d-text" x="243" y="98">print(2 * 3 + 1)</text>
<text class="d-text d-bold" x="243" y="122">Output   7</text>
</svg>
<figcaption>The text cell records your explanation. The code cell checks the arithmetic. Editing one leaves the other unchanged.</figcaption>
</figure>

#### Four marks worth remembering

- `## ` starts a heading when followed by a space.
- A pair of backticks displays code inside a sentence. For several lines, put three backticks on separate lines above and below the code.
- `$x_{12}^2$` renders $x_{12}^2$. Braces group the two digits, the underscore lowers them and the caret raises the exponent.
- Double dollar signs put a formula on its own line. Inside math, `\frac{a}{b}` makes a fraction and `\cdot` makes a multiplication dot.

**Try it.** Change `x` to 4 in the code cell. What else needs editing?

<details><summary>Check your reasoning</summary>

The code prints 9. Change the worked calculation in the text cell to `$\hat{y}(4)=2\cdot4+1=9$`. The general rule stays the same.

</details>

<details><summary>What does the real Round 1 look like?</summary>

The [2027 format](https://www.usaaio.org/usa-na-aio/2027) has two parts on the same day. Part 1 has 20 questions in 60 minutes, five-way choices or whole numbers from 000 to 999 typed with **three digits**. A correct answer earns 7.5 points, a blank 1.5 and a mistake zero. Part 2 is 75 minutes of coding in Colab on a CPU.

The **Timed mock papers** on the course page follow this format, three digits included. In normal practice, type a number any way you like. Both `7` and `007` count.

</details>

Save the [image classification notebook](/static/usaaio-round-1.ipynb) for the last track.

## A subscript with two digits
id: subscript
difficulty: easy
minutes: 2
concepts: LaTeX
summary: Group an entire index in an inline formula.

Which source in a Colab text cell renders an inline $x_{12}^2$ with both digits in the subscript?

### Choices
- [ ] `$x_12^2$`
- [ ] `$x^{12}_2$`
- [x] `$x_{12}^2$`
- [ ] `$x_{12^2}$`
- [ ] `$x(12)^2$`

### Hints
- An underscore takes just the next symbol unless you group several.

### Explanation
Braces after the underscore group `12` into one index. Put the exponent outside that group to square the indexed value.

## Show the code without running it
id: code_excerpt
difficulty: easy
minutes: 2
concepts: Markdown, Colab
summary: Pick the cell type and delimiters for a multiline example.

You want to show a Python loop with its indentation preserved inside a written solution. It should never run when the notebook executes. What should you use?

### Choices
- [ ] A code cell with a comment on the first line only
- [ ] A text cell with the loop between double dollar signs
- [ ] A code cell ending in a semicolon
- [ ] A text cell with a bullet before each line
- [x] A text cell with a line of three backticks above and below the loop

### Hints
- Think of the difference between formatting source and suppressing output.

### Explanation
A fenced code block preserves line breaks and spaces. A comment applies to one line, and a trailing semicolon can suppress a displayed value while the code still runs.

## Write your own solution cell
id: explain_prediction
difficulty: easy
minutes: 4
concepts: Colab, Markdown
summary: Check your formatting against a computed result.

In a fresh Colab notebook, explain how to compute the mean of 2, 5 and 8. Write a heading, put the formula on its own line, and show the Python expression as inline code. Then verify it in a code cell.

### Checklist
- The heading renders and the formula shows a fraction with all three numbers in the numerator.
- The inline expression displays as code without executing.
- A separate code cell prints 5 or 5.0 when I run it.

### Hints
- Put `\frac{2+5+8}{3}` inside double dollar signs. Compare with `sum([2, 5, 8]) / 3`.

## Typeset a loss without changing it
id: colab_loss
difficulty: medium
minutes: 3
concepts: Markdown, LaTeX

In a Colab text cell you need the mean of the squared residuals, with the square **inside** the sum. Which source displays the intended formula on its own line?

$$L=\frac{1}{n}\sum_{i=1}^{n}(y_i-\hat y_i)^2$$

### Choices
- [ ] `$$L=\frac{1}{n}(\sum_{i=1}^n(y_i-\hat y_i))^2$$`
- [ ] `$L=\frac{1}{n}\sum_{i=1}^n(y_i-\hat y_i)^2$`
- [ ] `$$L=\frac{1}{n}\sum_{i=1}^n(y_i^2-\hat y_i^2)$$`
- [x] `$$L=\frac{1}{n}\sum_{i=1}^n(y_i-\hat y_i)^2$$`
- [ ] `$$L=\sum_{i=1}^n\frac{(y_i-\hat y_i)^2}{n^2}$$`

### Hints
- Check the delimiters, then look at exactly what gets squared.

### Explanation
Double dollar signs select display math. Squaring each residual prevents positive and negative errors from canceling. Divide the resulting sum by the number of samples.

## The total that will not reproduce
id: stale_cells
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: notebook state, reproducibility
summary: Read the run counters and find the hidden second run.

A friend sends you this notebook. Colab shows the counter of each cell's **latest** run.

```text
[1]  rate = 5
     total = 100

[4]  total = total - 4 * rate

[3]  rate = 3

[5]  print(total)
```

No cell ran with an error, and counter 2 belonged to an earlier run of the second cell. You open the notebook and choose **Restart session and run all**. By how much does the printed total differ from your friend's?

### Answer
- 012

### Hints
- Replay the runs in the order 1, 2, 3, 4, 5. What was `rate` each time the second cell ran?

### Explanation
Your friend's runs give 100, then 80, then `rate = 3`, then 68. Running from top to bottom subtracts once with `rate = 5` and prints 80. The difference is 12. Changing a variable below the cell that uses it is what made the result impossible to reproduce.

## The exponent that escaped
id: escaped_exponent
difficulty: medium
minutes: 3
concepts: LaTeX, debugging
summary: Read broken LaTeX the way the renderer does.

A solution contains `$\frac12x_10+e^-0.5x$`. The author sees a formula and moves on. What does a reader actually see?

### Choices
- [ ] $\frac{1}{2}x_{10}+e^{-0.5x}$
- [ ] $\frac{1}{2x_{10}}+e^{-0.5x}$
- [x] $\frac{1}{2}x_{1}0+e^{-}0.5x$
- [ ] $\frac{12x_{10}}{+e}-0.5x$
- [ ] An error message in place of the formula

### Hints
- Without braces, an underscore or a caret takes only the next symbol.

### Explanation
`\frac12` works because each argument is one digit. The underscore takes only `1`, so the zero drops to the baseline. The caret takes only the minus sign. The source needs `x_{10}` and `e^{-0.5x}`. It raises no error, so only rendering the cell and reading it catches this.

## One cell, four clicks
id: rerun_growth
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: notebook state, Python lists
summary: Predict what a cell does when it changes its own input.

You run the first cell once, the second cell **four** times and then the third cell once. What does it print?

```python
data = [2, 4, 6]
```

```python
data.append(sum(data))
```

```python
print(data[-1])
```

### Answer
- 096

### Hints
- After the first append the list sums to 24. What gets appended next?

### Explanation
The appended values are 12, 24, 48 and 96. Each new entry equals the sum so far, so the total doubles every time. A cell that overwrites its own input gives a different answer on every run. Build a new list instead, such as `extended = data + [sum(data)]`.

## Reconstruct the run order
id: cell_order
difficulty: hard
minutes: 8
concepts: notebook state, debugging
summary: Every cell ran once and the notebook printed 11. In which order?

The counters are lost. Each of these five cells ran exactly once after a fresh start, nothing raised an error, and the notebook printed **11**. Put the cells in the order they ran.

### Order
1. `x = 3`
2. `x = x * x`
3. `x = x - 4`
4. `x = 2 * x + 1`
5. `print(x)`

### Hints
- Which cell must run first to avoid a `NameError`? Which one must run last to print the final value?
- Work backward from 11. Only one of the three updates could have produced it from an integer that the other two can reach.

### Explanation
`x = 3` comes first and `print(x)` last, which leaves six orders. Working backward, 11 is not a perfect square, so squaring was not last. If the last step subtracted 4, the value before was 15, which is `2 × 7 + 1`, and 7 is not a square. So doubling came last, from 5. Before that came 9 − 4, and 9 is 3². The other orders print 1, 3, 9, 15 and 45.

## Audit a derivation in Colab
id: audit_derivation
difficulty: hard
minutes: 12
concepts: Colab, Markdown, derivatives

Test whether the gradient of the **mean** squared residual must be zero whenever the residuals sum to zero. Use a fresh Colab notebook.

Use a line through the origin, $p_i=wx_i$, with $x=(1,3)$, $y=(1,7)$ and $w=2$. In a text cell, typeset the loss with a summation and derive its slope. In a code cell, estimate the slope from two nearby loss values.

$$D(h)=\frac{L(w+h)-L(w-h)}{2h}$$

Use $h=0.001$. Explain any disagreement between the claim and the two calculations. Change the order of the samples and rerun the notebook from the beginning.

### Checklist
- My text cell renders the mean squared loss, its derivative and the centered difference as separate equations.
- My Python cell computes both loss values from the data and shows agreement with the derivative to within 0.00001.
- I explained why the residual sum and the weighted residual sum can differ.
- Reversing both lists together preserves my result.

### Hints
- Write each residual as prediction minus target. What multiplies each residual when you differentiate?
- Check after solving. The residuals are 1 and −1. Their mean is zero, but the slope of the mean squared loss is −2.

# Mathematical foundations for AI
boss: nudge_classifier
Connect linear algebra, probability, statistics and optimization to computations you can check by hand.

## How a model combines features
id: math_lesson
minutes: 7
concepts: linear algebra, vectors, eigenvalues
summary: Predict with a weighted sum and see how a matrix changes a vector.

#### From a single input to a feature vector

A **vector** is an ordered list of numbers. For a model with two inputs, write the **features** as $x=(2,1)$ and the corresponding **weights** as $w=(3,4)$. Multiply matching entries and add the products.

<figure class="diagram">
<svg role="img" aria-label="The dot product of (2, 1) and (3, 4) is 6 plus 4, or 10." viewBox="0 0 340 159" width="520" text-anchor="middle">
<text class="d-text d-bold" x="56" y="18">Feature</text>
<text class="d-text d-bold" x="170" y="18">Weight</text>
<text class="d-text d-bold" x="284" y="18">Product</text>
<rect class="d-a" x="5" y="29" width="102" height="30" rx="5"/><text class="d-text d-bold" x="56" y="48.5">2</text>
<text class="d-text" x="119" y="49">×</text>
<rect class="d-fill" x="132" y="29" width="76" height="30" rx="5"/><text class="d-text d-bold" x="170" y="48.5">3</text>
<text class="d-text" x="221" y="49">=</text>
<rect class="d-b" x="234" y="29" width="100" height="30" rx="5"/><text class="d-text d-bold" x="284" y="48.5">6</text>
<rect class="d-a" x="5" y="67" width="102" height="30" rx="5"/><text class="d-text d-bold" x="56" y="86.5">1</text>
<text class="d-text" x="119" y="87">×</text>
<rect class="d-fill" x="132" y="67" width="76" height="30" rx="5"/><text class="d-text d-bold" x="170" y="86.5">4</text>
<text class="d-text" x="221" y="87">=</text>
<rect class="d-b" x="234" y="67" width="100" height="30" rx="5"/><text class="d-text d-bold" x="284" y="86.5">4</text>
<path class="d-line" d="M234 106H334"/>
<text class="d-text" x="154" y="136">Dot product</text>
<rect class="d-c" x="234" y="115" width="100" height="30" rx="5"/><text class="d-text d-bold" x="284" y="134.5">10</text>
</svg>
<figcaption>Each feature multiplies its corresponding weight. Swapping the entries of only one vector changes the result.</figcaption>
</figure>

This multiply-and-add calculation is the **dot product**. Write it as $w^\top x$ in math or `w @ x` for NumPy vectors. Adding a **bias** $b$ produces the affine model $\hat y=w^\top x+b$. With a prediction of 11 and a target of 9, the **residual** is `11 − 9 = 2`. A **loss** converts this error into a penalty that guides weight updates.

#### What does a matrix do?

A **matrix** is a rectangular table. Each row is a vector of weights. Take the dot product of each row with the same input vector to get one output per row.

$$A=\begin{pmatrix}3&1\\1&3\end{pmatrix},\qquad v=\begin{pmatrix}2\\2\end{pmatrix}$$

- Row one gives `3 × 2 + 1 × 2 = 8`.
- Row two gives `1 × 2 + 3 × 2 = 8`.

The result $(8,8)$ is four times the original vector. A nonzero vector that a matrix just scales is an **eigenvector**. The multiplier is its **eigenvalue**. In $Av=\lambda v$, the Greek letter $\lambda$ stands for that multiplier. A negative value reverses the direction.

**Try it.** Use the same matrix on $(1,-1)$. Is it also an eigenvector?

<details><summary>Check your reasoning</summary>

The rows give 2 and −2. Both coordinates have doubled, so the eigenvalue is 2. Checking both coordinates matters. For $(1,0)$ the result is $(3,1)$, which no single multiplier can produce.

</details>

<details><summary>Go deeper · Why split a vector into eigenvectors?</summary>

Write $(2,0)=(1,1)+(1,-1)$. The two pieces scale by 4 and 2. Adding them back gives $(4,4)+(2,-2)=(6,2)$. Check by multiplying the original matrix directly. This is the idea behind an eigenvalue decomposition. In the PCA lesson, the directions will tell us where the data vary most.

</details>

## Five facts about two arrows
id: arrow_facts
difficulty: easy
minutes: 4
concepts: dot product, length, projection
summary: One picture, five quick deductions.

Draw $a=(3,4)$ and $b=(4,-3)$ on paper before you compute anything.

### Blanks
The dot product of $a$ with itself is [[25]], so $a$ has length [[5]]. The dot product of $a$ and $b$ is [[0]], so the angle between them is [[90]] degrees. A third arrow $c=(10,0)$ casts a shadow of length [[6]] on the line through $a$.

### Hints
- For the shadow, take the dot product with $a$ and divide by the length of $a$.

### Explanation
$a\cdot a=9+16=25$. The products 12 and −12 cancel in $a\cdot b$, which is what perpendicular means. The shadow is $c\cdot a/\|a\|=30/5=6$. You will use the same three steps for PCA and cosine similarity.

## Evaluate an affine model
id: bill
difficulty: easy
minutes: 2
concepts: affine functions
placeholder: e.g. 007

For `y = 3x + 4`, what is the output when `x = 5`?

### Answer
- 019

### Hints
- Multiply the input by its weight, then add the bias once.

### Explanation
Multiply before you add: ${3}\cdot5+4=19$. This is a linear model with weight 3 and bias 4. The weight says how much the output grows per unit of `x`, and the bias is the output at `x = 0`.

## Count the cases that matter
id: conditional_counts
minutes: 6
concepts: conditional probability, Bayes rule, statistics
summary: Use a table to reverse a probability and estimate sampling error.

A spam filter flags 8 of 10 spam messages. It also flags 9 of 90 ordinary messages. You open the flagged folder. How likely is a message there to be spam?

<figure class="diagram">
<svg role="img" aria-label="Of 100 messages, 17 are flagged. Eight of those 17 are spam and nine are ordinary." viewBox="0 0 340 161" width="520" text-anchor="middle">
<text class="d-text d-bold" x="160" y="19">Flagged</text>
<text class="d-text" x="233" y="19">Clear</text>
<text class="d-text" x="304" y="19">Total</text>
<text class="d-text d-bold" x="55" y="50">Spam</text>
<text class="d-text d-bold" x="55" y="85">Ordinary</text>
<text class="d-text d-bold" x="55" y="120">Total</text>
<rect class="d-a" x="125" y="28" width="69" height="32" rx="5"/><text class="d-text d-bold" x="159.5" y="48.5">8</text><rect class="d-fill" x="197" y="28" width="69" height="32" rx="5"/><text class="d-text d-bold" x="231.5" y="48.5">2</text><rect class="d-fill" x="269" y="28" width="69" height="32" rx="5"/><text class="d-text d-bold" x="303.5" y="48.5">10</text>
<rect class="d-a" x="125" y="63" width="69" height="32" rx="5"/><text class="d-text d-bold" x="159.5" y="83.5">9</text><rect class="d-fill" x="197" y="63" width="69" height="32" rx="5"/><text class="d-text d-bold" x="231.5" y="83.5">81</text><rect class="d-fill" x="269" y="63" width="69" height="32" rx="5"/><text class="d-text d-bold" x="303.5" y="83.5">90</text>
<rect class="d-b" x="125" y="98" width="69" height="32" rx="5"/><text class="d-text d-bold" x="159.5" y="118.5">17</text><rect class="d-fill" x="197" y="98" width="69" height="32" rx="5"/><text class="d-text d-bold" x="231.5" y="118.5">83</text><rect class="d-fill" x="269" y="98" width="69" height="32" rx="5"/><text class="d-text d-bold" x="303.5" y="118.5">100</text>
<text class="d-text d-bold" x="170" y="153">8 spam messages out of 17 flags</text>
</svg>
<figcaption>Start with the condition. If you know a message was flagged, only the flagged column belongs in your denominator.</figcaption>
</figure>

**Conditional probability** means restricting the group before counting. The vertical bar in $P(A\mid B)$ means “given that B happened.”

- $P(\text{flag}\mid\text{spam})=8/10=80\%$. Read across the spam row.
- $P(\text{spam}\mid\text{flag})=8/17\approx47\%$. Read down the flagged column.

Why the big change? Ordinary messages outnumber spam nine to one. Even a small false alarm rate produces many flags. **Bayes’ rule** expresses the same count using probabilities.

$$P(A\mid B)=\frac{P(B\mid A)P(A)}{P(B)}$$

Here the numerator is ${0.8}\times0.1=0.08$, the share of all messages that are both spam and flagged. Divide by 0.17, the share flagged.

#### How much data is enough?

A sample average can differ from the true average just by chance. Suppose each independent observation lies between 0 and 1 and has the same mean. **Hoeffding’s inequality** gives an upper bound on the chance that your average misses that mean by at least $t$.

$$B=2e^{-2nt^2}$$

Here $n$ counts observations, $t$ is the error you care about, and $e$ is about 2.718. If $n=200$ and $t=0.1$, the exponent is −4. The probability is at most about 3.7%. This is a ceiling, so the actual chance could be smaller.

**Try it.** To halve the error tolerance while keeping the same bound, what should happen to the sample count?

<details><summary>Check your reasoning</summary>

Halving the tolerance divides its square by four. Use four times as many observations to keep the product $nt^2$ fixed. Starting at 200 means collecting 800 in total.

</details>

## Count the false alarms
id: false_alarm
difficulty: easy
minutes: 2
concepts: conditional probability
placeholder: e.g. 007

A model flags 40 samples. Of those flags, 30 are correct. What percentage of the flags are false alarms?

### Answer
- 025

### Hints
- Find the number of incorrect flags, then divide by all flags.

### Explanation
Ten of the 40 flags are wrong, and ${10}/40=25\%$. The denominator is the number of flags, so this is one minus precision. The false positive rate divides by the number of true negatives instead, which the question does not even give.

## How a model learns from a mistake
id: loss_slope
minutes: 8
concepts: gradient descent, derivatives, chain rule
summary: Use a slope to choose the direction and size of an update.

Set the target to 4. Call the prediction $p$. A useful loss is $L=(p-4)^2/2$. Squaring makes errors in either direction costly. Dividing by two keeps the derivative simple.

<figure class="diagram">
<svg role="img" aria-label="A graph of half squared error has its minimum at a prediction of four. Moving from six to five reduces loss from two to one half." viewBox="0 0 340 192" width="520" text-anchor="middle">
<path class="d-line" d="M32 25V150H320"/>
<text class="d-text d-bold" x="34" y="18">Loss</text>
<path class="d-line" d="M44 24Q176 276 308 24"/>
<path class="d-line d-dash" d="M32 94H264V150 M32 136H220V150"/>
<text class="d-text" x="44" y="166">1</text>
<text class="d-text" x="88" y="166">2</text>
<text class="d-text" x="132" y="166">3</text>
<text class="d-text" x="176" y="166">4</text>
<text class="d-text" x="220" y="166">5</text>
<text class="d-text" x="264" y="166">6</text>
<text class="d-text" x="308" y="166">7</text>
<text class="d-text d-bold" x="174" y="187">Prediction</text>
<text class="d-text" x="16" y="98">2</text>
<text class="d-text" x="15" y="140">0.5</text>
<circle class="d-c" cx="176" cy="150" r="4"/>
<circle class="d-a" cx="264" cy="94" r="4"/>
<circle class="d-b" cx="220" cy="136" r="4"/>
<text class="d-text d-bold" x="224" y="51">Start (6, 2)</text>
<path class="d-line" d="M241 57L261 86M261 80L261 86L256 84"/>
<path class="d-line" d="M252 99L220 124M226 123L220 124L222 118"/>
<text class="d-text d-bold" x="163" y="76">Goal (4, 0)</text>
<path class="d-line" d="M163 81L176 141M178 135L176 141L172 137"/>
</svg>
<figcaption>At 6 the curve rises as you move right. A small step left cuts the loss. At 4 the slope is zero.</figcaption>
</figure>

#### What is a derivative?

A slope is the change in height divided by the change in horizontal position. A **derivative** is the slope when you zoom in very close. Near 6, raising the prediction to 6.01 raises the loss from 2 to 2.02005. The ratio `0.02005 / 0.01` is 2.005. For smaller and smaller changes it approaches 2.

Two shortcuts are enough for the next exercise.

1. The slope of $u^2$ is ${2}u$. The slope of $\frac12u^2$ is $u$.
2. For a chain of calculations, multiply the slopes along the path. This is the **chain rule**.

With $u=p-4$, changing $p$ by one changes $u$ by one. So $dL/dp=u\cdot1=p-4$. At 6 this gives the same slope of 2.

#### Compute the gradient with respect to the weights

For $p=2w_1+w_2+1$, start with $w=(2,1)$, so $p=6$. Change one weight at a time and hold the others fixed. The resulting slope is a **partial derivative**. The list of all those slopes is the **gradient**. Read $\partial L/\partial w_1$ as “the slope of the loss as the first weight changes.” The symbol $\nabla_w L$ collects these slopes into a vector.

| Weight | Slope of prediction | Slope of loss |
| --- | --- | --- |
| First | 2 | 2 × 2 = 4 |
| Second | 1 | 2 × 1 = 2 |

**Gradient descent** subtracts a small multiple of the gradient from the old weights. The multiplier is the **learning rate**. With a rate of 0.1, the new weights are $(2-0.4,1-0.2)=(1.6,0.8)$. The prediction becomes 5 and the loss drops to 0.5.

For several examples, average their gradients if the loss is a mean. In $\frac{1}{n}\sum_i L_i$, the symbol $\sum$ says to add the losses for all $n$ examples, then the factor $\frac{1}{n}$ turns that total into an average. For a sum of loss terms, add their derivatives. For an intercept $b$ added to the prediction, the slope of the prediction with respect to $b$ is 1.

**Try it.** Try a learning rate of 0.5 from the original weights. Is a bigger step always better?

<details><summary>Check your reasoning</summary>

The weights become $(0,0)$ and the prediction becomes 1. The loss jumps to 4.5. This upward-curving parabola is a convex loss. Even here, a large step can overshoot the minimum.

</details>

<details><summary>Go deeper · Can you solve for the best slope directly?</summary>

Try a line through the origin, $p=wx$, for the two pairs $(1,2)$ and $(2,5)$. Add the half-squared errors and differentiate with respect to $w$.

$$L=\tfrac12(w-2)^2+\tfrac12(2w-5)^2$$

$$\frac{dL}{dw}=(w-2)+2(2w-5)=5w-12$$

At the bottom of this upward-opening parabola, the slope is zero. Solve ${5}w-12=0$ to get $w=2.4$. For many observations the same steps give $w=\frac{\sum_i x_i y_i}{\sum_i x_i^2}$ when at least one input is nonzero. Gradient descent approaches the minimum by repeated steps when the learning rate is small enough.

</details>

## Shadows, stretches and repeated steps
id: geometry_lesson
difficulty: medium
minutes: 8
concepts: projections, eigenvalues, determinants, gradient descent
summary: Split a vector into useful parts and predict what many steps will do.

Many contest problems get short once you split a vector into two perpendicular parts. This lesson shows two ways to do that.

#### Shadows

The **projection** of $x$ onto the line through $v$ is the point of the line closest to $x$. It is a multiple of $v$.

$$\text{proj}_v(x)=\frac{x\cdot v}{v\cdot v}\,v$$

Take $x=(4,3)$ and $v=(1,2)$. The two dot products are 10 and 5, so the shadow is ${2}v=(2,4)$. What remains is $(4,3)-(2,4)=(2,-1)$.

<figure class="diagram">
<svg role="img" aria-label="The vector (4, 3) splits into its shadow (2, 4) on the line through (1, 2) and the perpendicular remainder (2, -1)." viewBox="0 0 340 176" width="520" text-anchor="middle">
<path class="d-line" d="M60 156H300M80 170V10"/>
<path class="d-line d-dash" d="M80 156L152 12"/>
<path d="M80 156L144 28" fill="none" stroke="var(--d-a-ink)" stroke-width="3"/>
<path d="M80 156L208 60" fill="none" stroke="var(--text)" stroke-width="2.5"/>
<path d="M144 28L208 60" fill="none" stroke="var(--d-c-ink)" stroke-width="3"/>
<circle class="d-a" cx="144" cy="28" r="4"/><circle class="d-c" cx="208" cy="60" r="4"/>
<text class="d-text d-bold" x="98" y="72">(2, 4)</text>
<text class="d-text d-bold" x="238" y="64">(4, 3)</text>
<text class="d-text d-bold" x="196" y="34">(2, −1)</text>
</svg>
<figcaption>The shadow and the remainder meet at a right angle, so their squared lengths add up, 20 + 5 = 25.</figcaption>
</figure>

Check a projection with one dot product. The remainder must be perpendicular to $v$, and ${2}\cdot1-1\cdot2=0$. For a plane in three dimensions, it is often easier to remove the shadow on the plane's **normal vector**, the direction perpendicular to the whole plane.

#### Stretches

A symmetric matrix has perpendicular eigenvectors. Along each one it only stretches. That gives you several results without multiplying matrices.

- The eigenvalues add up to the **trace**, the sum of the diagonal. They multiply to the **determinant**.
- $A^k$ has the same eigenvectors, and each eigenvalue is raised to the power $k$. Adding $cI$ adds $c$ to every eigenvalue.
- For a vector $u$ of length one, $u^\top Au$ lies between the smallest and the largest eigenvalue. If $A$ is a covariance matrix, this number is the variance of the data along $u$.

For $A=\begin{pmatrix}3&1\\1&3\end{pmatrix}$ the trace is 6 and the determinant 8, so the eigenvalues are 4 and 2.

#### Many steps

Gradient descent on $\frac12w^\top Aw$ replaces $w$ by $w-\eta Aw$. Along an eigenvector with eigenvalue $\lambda$, every step multiplies the component by ${1}-\eta\lambda$. You can follow each direction on its own.

**Try it.** Use the matrix above and $\eta=0.4$. What happens to the two components in each step? What changes at $\eta=0.6$?

<details><summary>Check your reasoning</summary>

At 0.4 the factors are ${1}-1.6=-0.6$ and ${1}-0.8=0.2$. The first component changes its sign in every step but shrinks. At 0.6 its factor is −1.4, so it grows without limit, although the other direction still converges. The steepest direction decides how large a step may be.

</details>

## Apply a matrix three times
id: matrix_power
difficulty: medium
minutes: 3
concepts: eigenvectors, matrix powers

Let $A=\begin{pmatrix}4&1\\1&4\end{pmatrix}$ and $v=(3,1)^\top$. What is the first entry of $A^3v$?

### Answer
- 277

### Hints
- The eigenvectors of $A$ are $(1,1)$ and $(1,-1)$. How much of each does $v$ contain?

### Explanation
$v=2\,(1,1)+1\,(1,-1)$. $A$ multiplies the first direction by 5 and the second by 3. After three applications the vector is ${2}\cdot125\,(1,1)+27\,(1,-1)=(277,223)$. The two entries started at a ratio of 3 to 1 and are now almost equal, because the direction with the larger eigenvalue takes over. Power iteration finds the leading eigenvector this way.

## A rare label
id: posterior
difficulty: medium
minutes: 3
placeholder: e.g. 007
concepts: Bayes rule, conditional probability
summary: Reverse a conditional probability using counts.

Of 1,000 photos, 100 contain a fox. A detector flags 90% of fox photos and 10% of the remaining photos. What percentage of flagged photos contain a fox?

### Answer
- 050

### Hints
- Count true and false alarms separately.
- Divide the true alarms by all alarms.

### Explanation
The detector flags 90 of the 100 fox photos and 90 of the other 900. So ${90}/180=50\%$ of the flagged photos show a fox. A detector that is right 90% of the time is still wrong in half of its alarms here, because foxes are rare.

## A smaller error bar
id: concentration
difficulty: medium
minutes: 3
concepts: statistics, Hoeffding
summary: Work out how sample size scales with precision.

A two-sided error bound is $B=2\exp(-2nt^2)$. You want the same bound after dividing tolerance $t$ by three. How many independent samples do you need relative to the original $n$?

### Choices
- [ ] $n/9$
- [ ] $n/3$
- [ ] $n$
- [ ] ${3}n$
- [x] ${9}n$

### Hints
- Keep the exponent constant and watch the square.

### Explanation
The product $nt^2$ must stay fixed. The new squared tolerance is one ninth as large, so the sample count must grow by a factor of nine.

## One coordinate of a gradient
id: partial_derivative
difficulty: medium
minutes: 3
placeholder: e.g. 007
concepts: derivatives, chain rule
summary: Differentiate a loss with a regularization penalty.

For $L(u,v)=(uv-2)^2+u^2$, find $\partial L/\partial u$ at $(u,v)=(3,4)$.

### Answer
- 086

### Hints
- Treat the second coordinate as a constant.
- The inner derivative of $uv-2$ with respect to $u$ is $v$.

### Explanation
The derivative is ${2}(uv-2)v+2u$. Substituting gives ${2}\cdot10\cdot4+6=86$. The last six comes from the penalty.

## Balance fit against weight size
id: ridge_minimum
difficulty: medium
minutes: 3
concepts: optimization, regularization
placeholder: e.g. 007

A model predicts $wx$ without a bias. Two training pairs are $(1,5)$ and $(2,8)$. The loss is the **sum** of squared errors plus ${2}w^2$. What value of $w$ minimizes it?

### Answer
- 003

### Hints
- Expand the loss as a quadratic in one variable.
- At the minimum the derivative is zero.

### Explanation
The loss is $(w-5)^2+(2w-8)^2+2w^2=7w^2-42w+89$. Its derivative is ${14}w-42$. The zero occurs at 3 and the positive quadratic coefficient guarantees a minimum.

## Update a line in one step
id: line_step
difficulty: medium
minutes: 7
concepts: gradient descent, linear regression
summary: Update a slope and intercept from the same batch of residuals.

Each value in `xs` is an input. The value at the same position in `ys` is its target. Both lists have the same positive length. Predict $wx+b$ for each input. Return `[new_w, new_b]` after one simultaneous gradient descent step of size `lr` on the **mean half-squared error**.

$$L=\frac{1}{2n}\sum_i(wx_i+b-y_i)^2$$

For `xs=[0, 2]`, `ys=[1, 5]`, zero parameters and `lr=0.1`, return `[0.5, 0.3]`.

<details><summary>First coding exercise? Trace the example</summary>

Replace `pass` in the editor. Use `for x, y in zip(xs, ys):` to visit one input and target at a time. Indent the loop body. Both predictions start at zero, so the residuals are −1 and −5.

- Multiply each residual by its input and average the products. The slope gradient is `(0 + (−10)) / 2 = −5`.
- Average the residuals themselves. The intercept gradient is `(−1 + (−5)) / 2 = −3`.
- Subtract 0.1 times each gradient from its old parameter. Use `return [new_w, new_b]` after the loop.

Try **Run** while debugging. Use **Submit** when you want the board to record your result.

</details>

### Starter
```python
def solve(xs, ys, w, b, lr):
    # Compute both gradients before updating either parameter.
    pass
```

### Solution
```python
def solve(xs, ys, w, b, lr):
    errors = [w*x + b - y for x, y in zip(xs, ys)]
    dw = sum(e*x for e, x in zip(errors, xs)) / len(xs)
    db = sum(errors) / len(xs)
    return [w - lr*dw, b - lr*db]
```

### Tests
```python
solve([0, 2], [1, 5], 0, 0, 0.1) == [0.5, 0.3]
solve([-1, 1], [-3, 1], 1, 0, 0.5) == [1.5, -0.5]
solve([0], [3], 4, 1, 1) == [4, 3]
solve([1, 2, 3], [3, 5, 7], 2, 1, 0.4) == [2, 1]
solve([-3, 0, 2], [1, 2, 4], -0.5, 0.25, 0.02) == [-0.42166666666666663, 0.28833333333333333]
```

### Hints
- Write each residual as prediction minus target.
- Average `error * x` for the slope and `error` for the intercept.

### Editorial
For each point the chain rule multiplies the residual by the derivative of the prediction. The two derivatives are $x_i$ and 1. Accumulate them together so both use the old parameters.

```python
dw = db = 0
for x, y in zip(xs, ys):
    e = w*x + b - y
    dw += e*x
    db += e
return [w - lr*dw/len(xs), b - lr*db/len(xs)]
```

One pass takes linear time and constant extra space. If every input is zero, only the intercept should move.

## How randomness adds up
id: spread_lesson
difficulty: medium
minutes: 8
concepts: variance, covariance, independence
summary: Find the variance of sums, averages and mixtures with four short rules.

You average the predictions of several models. By how much does the result jump around? You can answer this without a simulation.

#### Four rules

The variance is the mean squared distance from the mean. Multiplying out gives a form that is easier to compute, $\text{Var}(X)=E[X^2]-E[X]^2$, where $E$ is the average over all outcomes.

1. **Scale.** $\text{Var}(aX+b)=a^2\,\text{Var}(X)$. A shift changes nothing.
2. **Sum.** $\text{Var}(X+Y)=\text{Var}(X)+\text{Var}(Y)+2\,\text{Cov}(X,Y)$.
3. **Independence.** Independent variables have covariance 0, so their variances simply add.
4. **Hidden state.** If a coin flip decides which source you see, the total variance is the mean of the variances plus the variance of the means.

Let $X$ and $Y$ have variances 5 and 2 and covariance 1. Then $X-Y$ has variance ${5}+2-2=5$. The minus sign flips only the covariance term. For ${2}X+Y$ you get ${4}\cdot5+2+2\cdot2=26$.

For rule 4, take two machines that you see equally often. Their readings have means 0 and 4 and variances 1 and 3. The mean variance is 2. The means lie 2 away from their center, which adds 4. The total is 6.

#### Why more models stop helping

Average $n$ predictions, each with variance $v$, where every pair has covariance $c$. The sum has $n$ variances and $n(n-1)$ ordered pairs. Divide by $n^2$.

<figure class="diagram">
<svg role="img" aria-label="Variance of an average of 1, 4 and 16 models with variance 12 and covariance 3. It falls from 12 to 5.25 and 3.56, but never below 3." viewBox="0 0 340 168" width="520" text-anchor="middle">
<rect class="d-a" x="50" y="20" width="56" height="120" rx="3"/>
<rect class="d-a" x="142" y="87.5" width="56" height="52.5" rx="3"/>
<rect class="d-a" x="234" y="104.4" width="56" height="35.6" rx="3"/>
<path class="d-line" d="M30 140H310"/>
<path class="d-line d-dash" d="M30 110H310"/>
<text class="d-text d-bold" x="78" y="15">12</text>
<text class="d-text d-bold" x="170" y="82">5.25</text>
<text class="d-text d-bold" x="262" y="98">3.56</text>
<text class="d-text" x="78" y="158">1 model</text>
<text class="d-text" x="170" y="158">4 models</text>
<text class="d-text" x="262" y="158">16 models</text>
</svg>
<figcaption>Here v = 12 and c = 3. The average can never get below the dashed line at 3, the part that all models share.</figcaption>
</figure>

For four models you get $(4\cdot12+12\cdot3)/16=5.25$. Four independent models would reach 3.

**Try it.** During training, dropout sets an activation of 3 to zero with probability one half and doubles it otherwise. What are the mean and the variance of the result?

<details><summary>Check your reasoning</summary>

The outcomes are 0 and 6. The mean is still 3, which is why dropout rescales. The mean square is $(0+36)/2=18$, so the variance is ${1}8-9=9$. A weight of 2 on this activation would turn 9 into 36.

</details>

## A sensor with two moods
id: mixture_spread
difficulty: medium
minutes: 3
concepts: variance, mixtures
placeholder: e.g. 007

A sensor is in its quiet state 75% of the time. Its readings then have mean 2 and variance 4. The rest of the time it is noisy, with mean 10 and variance 8. What is the variance of a reading if you don't know the state?

### Answer
- 017

### Hints
- The spread inside each state is only part of the answer. How far apart are the two means?

### Explanation
The average variance inside the states is ${0}.75\cdot4+0.25\cdot8=5$. The overall mean is 4, so the means themselves vary by ${0}.75\cdot(2-4)^2+0.25\cdot(10-4)^2=12$. The total is ${5}+12=17$. Averaging the two variances alone misses the larger part.

## At least one cat
id: at_least_one_cat
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: conditional probability, counting
summary: A condition that sounds harmless changes the odds.

A folder holds ten photos and four of them show cats. A sampler draws two different photos at random. Someone peeks and says, “At least one is a cat.” What is the probability, in percent, that **both** are cats?

### Answer
- 020

### Hints
- Count unordered pairs. How many of the 45 pairs contain at least one cat?

### Explanation
Six pairs are all cats and fifteen have none, so 30 of the 45 pairs fit the hint. The answer is ${6}/30=20\%$. The tempting answer of one third, 3 of the 9 other photos, applies if you know that a **particular** photo is a cat.

## Flagged twice
id: second_flag
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: Bayes rule, independence
summary: One alarm is weak evidence. What about two?

One part in ten is defective. A camera flags 80% of defective parts and 20% of good ones. Two cameras inspect the same part, and their results are independent once you know whether the part is defective. Both flag it. What is the probability, in percent, that it is defective?

### Answer
- 064

### Hints
- Imagine 1,000 parts and send them past both cameras.

### Explanation
Of 100 defective parts, 64 are flagged twice. Of 900 good parts, 36 are flagged twice. The answer is ${64}/100=64\%$. A single flag gives only ${80}/260\approx31\%$.

## How many attempts?
id: retry_budget
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: probability, logarithms
summary: Buy reliability with repeated attempts.

A training job finishes with probability 0.7, independently each time you launch it. What is the smallest number of launches that gives at least a 99.9% chance that one or more finish?

### Answer
- 006

### Hints
- Work with the probability that every launch fails.

### Explanation
You need $0.3^n\le0.001$. Five launches leave 0.00243 and six leave 0.000729, so six are enough. Each extra launch divides the failure probability by about 3.3.

## Add up a matrix you never build
id: outer_sum
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: outer product, linear algebra
summary: Find the sum of six entries without computing any of them.

Let $M=ab^\top+cd^\top$ with $a=(1,2)$, $b=(3,0,1)$, $c=(0,1)$ and $d=(2,5,-1)$. What is the sum of all six entries of $M$?

### Answer
- 018

### Hints
- Every entry of $ab^\top$ is one entry of $a$ times one entry of $b$. Factor the total.

### Explanation
The entries of an outer product sum to (sum of the first vector) × (sum of the second). That gives ${3}\cdot4+1\cdot6=18$. Checking the long way, $M$ has rows $(3,0,1)$ and $(8,5,1)$.

## Project onto a plane
id: onto_a_plane
difficulty: medium
minutes: 3
concepts: projections, normal vectors
placeholder: e.g. 007

A plane through the origin is spanned by $a=(1,1,0)$ and $b=(1,0,1)$. Project $x=(5,1,1)$ onto this plane. What is the squared length of the projection?

### Answer
- 024

### Hints
- $a$ and $b$ are not orthogonal. Which single direction does the projection remove?

### Explanation
The vector $n=(1,-1,-1)$ is orthogonal to both $a$ and $b$. Since $x\cdot n=3$ and $n\cdot n=3$, the projection is $x-n=(4,2,2)$, with squared length 24. Adding the separate projections onto $a$ and $b$ gives $(3,3,0)+(3,0,3)=(6,3,3)$. That is longer than $x$ itself and counts the shared direction twice.

## A determinant without the matrix
id: eigen_product
difficulty: medium
minutes: 3
concepts: eigenvalues, determinants
placeholder: e.g. 007

A symmetric 3 × 3 matrix $A$ has the eigenvalues 1, 2 and 4. What is $\det(A^2+A)$?

### Answer
- 240

### Hints
- What does $A^2+A$ do to an eigenvector of $A$?

### Explanation
If $Av=\lambda v$, then $(A^2+A)v=(\lambda^2+\lambda)v$. The new eigenvalues are 2, 6 and 20, and their product is 240. As a check, $\det(A)\cdot\det(A+I)=8\cdot30=240$. The tempting $\det(A^2)+\det(A)=72$ is wrong, because the determinant of a sum is not the sum of the determinants.

## Slope of a squashed loss
id: tanh_chain
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: tanh, chain rule
summary: Differentiate through an activation using only its output.

Let $s=\tanh(2w)$ and $L=50s^2$. At the current weight, $s=0.5$. What is $dL/dw$?

You never need the value of $w$. If you do not remember the derivative of tanh, get it from $\tanh z=\dfrac{e^z-e^{-z}}{e^z+e^{-z}}$ and the quotient rule.

### Answer
- 075

### Hints
- $\tanh'(z)=1-\tanh^2(z)$, so the slope depends only on the output $s$.

### Explanation
Multiply three slopes. $dL/ds=100s=50$, $ds/dz=1-s^2=0.75$ and $dz/dw=2$. The product is 75. Frameworks use the same trick and keep only the activation's output for the backward pass.

## Spread along a slanted line
id: direction_variance
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: covariance, PCA, quadratic form
summary: A covariance matrix knows the variance in every direction.

A centered cloud of points has covariance matrix $C=\begin{pmatrix}7&2\\2&4\end{pmatrix}$. You project every point onto the line in direction $(2,1)$. What is the variance of the projected coordinates?

### Answer
- 008

### Hints
- Make the direction unit length, then compute $u^\top Cu$.

### Explanation
With $u=(2,1)/\sqrt5$, the variance is $\frac{1}{5}(4\cdot7+2\cdot2\cdot2+4)=8$. Multiplying gives $C(2,1)^\top=(16,8)^\top$, so $(2,1)$ is an eigenvector and 8 is its eigenvalue. No direction has more variance, because the other eigenvalue is ${11}-8=3$.

## Take one direction out of the data
id: remove_direction
difficulty: medium
minutes: 8
concepts: projections, matrices

Every row of `X` is a data point and `axis` is a nonzero vector, not necessarily of length one. Remove from each row its projection onto `axis`, so that every returned row is orthogonal to `axis`. Use NumPy without a loop and return nested lists.

For `X=[[3,1],[2,2]]` and `axis=[1,1]`, return `[[1,-1],[0,0]]`. The second row is parallel to the axis and disappears.

### Starter
```python
import numpy as np

def solve(X, axis):
    pass
```

### Solution
```python
import numpy as np

def solve(X, axis):
    X, a = np.array(X, dtype=float), np.array(axis, dtype=float)
    scale = X @ a / (a @ a)
    return (X - np.outer(scale, a)).tolist()
```

### Tests
```python
solve([[3,1],[2,2]],[1,1]) == [[1,-1],[0,0]]
solve([[1,2,3],[4,5,6],[7,8,10]],[1,0,2]) == [[-0.3999999999999999, 2.0, 0.20000000000000018], [0.7999999999999998, 5.0, -0.40000000000000036], [1.5999999999999996, 8.0, -0.8000000000000007]]
solve([[5,-3]],[0,4]) == [[5.0, 0.0]]
solve([[0,0,0],[1,1,1]],[2,-1,-1]) == [[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]
solve([[1],[-2]],[3]) == [[0.0], [0.0]]
```

### Hints
- One dot product per row gives one scale per row. What shape does the matrix of all projections have?

### Editorial
Each row $x$ loses $\frac{x\cdot a}{a\cdot a}\,a$. The scales form a vector with one entry per row, and the outer product with $a$ turns them into a matrix of the same shape as `X`. Check the result with `result @ axis`, which must be zero up to rounding. Dividing by the length of $a$ instead of its square works only for unit vectors.

The same step finds a second principal component: remove the first one, then look for the largest variance again. It is also used to remove an unwanted direction from word vectors.

```python
import numpy as np

def solve(X, axis):
    X, a = np.array(X, dtype=float), np.array(axis, dtype=float)
    scale = X @ a / (a @ a)
    return (X - np.outer(scale, a)).tolist()
```

## Update a belief many times
id: update_beliefs
difficulty: medium
minutes: 8
concepts: Bayes rule, log probabilities

There are several hypotheses with positive prior weights that need not sum to 1. `table[h][s]` is the probability that hypothesis `h` produces symbol `s`. You observe the symbols in `data`, which are independent given the hypothesis. Return the posterior probabilities.

For `prior=[1,1]`, `table=[[0.5,0.5],[0.9,0.1]]` and `data=[0,0]`, the likelihoods are 0.25 and 0.81, so return `[0.25/1.06, 0.81/1.06]`.

The data may contain thousands of symbols. At least one hypothesis can explain them, but others may give a symbol the probability 0.

### Starter
```python
import math

def solve(prior, table, data):
    pass
```

### Solution
```python
import math

def solve(prior, table, data):
    logs = []
    for p, row in zip(prior, table):
        total = math.log(p)
        for s in data:
            total += math.log(row[s]) if row[s] > 0 else -math.inf
        logs.append(total)
    top = max(logs)
    weights = [math.exp(v - top) for v in logs]
    return [w / sum(weights) for w in weights]
```

### Tests
```python
solve([1,1],[[0.5,0.5],[0.9,0.1]],[0,0]) == [0.2358490566037736,0.7641509433962265]
solve([1,3],[[0.5,0.5],[0.2,0.8]],[]) == [0.25, 0.75]
solve([1,1,2],[[1,0],[0.5,0.5],[0.1,0.9]],[0,1,1]) == [0.0, 0.4355400696864112, 0.5644599303135889]
solve([2,1],[[0.25,0.25,0.5],[0.25,0.5,0.25]],[0,1,2,1]) == [0.5, 0.5]
solve([1,1],[[0.5,0.5],[0.49,0.51]],[0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1]) == [0.574457188167613, 0.42554281183238707]
```

### Hints
- The product of thousands of probabilities rounds to 0. What can you add up instead?
- Before you go back from logs to probabilities, subtract the largest log. What does this do to the ratios?

### Editorial
Multiplying directly works for short data. After about a thousand symbols every product rounds to 0, and dividing by the sum gives `0/0`. Sums of logs stay in a harmless range. Subtracting the largest log scales all weights by the same factor, which cancels in the division, and the best hypothesis then has weight 1.

A probability of 0 needs care, because `math.log(0)` raises an error. Minus infinity is the right value: `math.exp(-math.inf)` is 0, so one impossible symbol rules the hypothesis out for good.

```python
import math

def solve(prior, table, data):
    logs = []
    for p, row in zip(prior, table):
        total = math.log(p)
        for s in data:
            total += math.log(row[s]) if row[s] > 0 else -math.inf
        logs.append(total)
    top = max(logs)
    weights = [math.exp(v - top) for v in logs]
    return [w / sum(weights) for w in weights]
```

## Every correlation at once
id: correlation_matrix
difficulty: medium
minutes: 8
concepts: covariance, correlation

Rows of `X` are samples and columns are features. Return the matrix of Pearson correlations between all pairs of columns as nested lists. A constant column has no correlation: put 0 in its whole row and column, on the diagonal as well. Use NumPy without a loop. Do not call `np.corrcoef` or `np.cov`.

For `X=[[1,2,5],[2,4,5],[3,6,5]]`, return `[[1,1,0],[1,1,0],[0,0,0]]`.

### Starter
```python
import numpy as np

def solve(X):
    pass
```

### Solution
```python
import numpy as np

def solve(X):
    X = np.array(X, dtype=float)
    Z = X - X.mean(axis=0)
    length = np.sqrt((Z ** 2).sum(axis=0))
    Z = np.divide(Z, length, out=np.zeros_like(Z), where=length > 0)
    return (Z.T @ Z).tolist()
```

### Tests
```python
solve([[1,2,5],[2,4,5],[3,6,5]]) == [[1,1,0],[1,1,0],[0,0,0]]
solve([[1,3],[2,2],[3,1]]) == [[0.9999999999999998, -0.9999999999999998], [-0.9999999999999998, 0.9999999999999998]]
solve([[0,1,2],[1,0,4],[5,2,1],[3,3,3]]) == [[1.0000000000000002, 0.6404447607135402, -0.5240002587656238], [0.6404447607135402, 1.0, -0.4], [-0.5240002587656238, -0.4, 1.0]]
solve([[7,7]]) == [[0.0, 0.0], [0.0, 0.0]]
solve([[1],[4]]) == [[1.0000000000000002]]
```

### Hints
- After you center a column and scale it to length 1, the dot product of two columns is their correlation.

### Editorial
Center the columns, divide each by its length, and one matrix product gives every pair. The number of samples cancels, so it does not matter whether you divide by $n$ or $n-1$. A constant column has length 0. `np.divide` with `where` leaves zeros there and avoids `nan`, which would otherwise spread to the whole row and column.

A correlation matrix is therefore a matrix of cosine similarities of centered columns. That is why its eigenvalues are never negative.

```python
import numpy as np

def solve(X):
    X = np.array(X, dtype=float)
    Z = X - X.mean(axis=0)
    length = np.sqrt((Z ** 2).sum(axis=0))
    Z = np.divide(Z, length, out=np.zeros_like(Z), where=length > 0)
    return (Z.T @ Z).tolist()
```

## Store a big table as a few columns
id: svd_lesson
difficulty: medium
minutes: 8
concepts: SVD, rank, low-rank approximation
summary: Split a matrix into layers and keep only the strong ones.

A table of 1,000 users by 500 films has half a million entries. If tastes follow a handful of patterns, you can store far fewer numbers. How few?

#### A table made from two lists

Give each user one number $a_i$ (how much they like action) and each film one number $b_j$ (how much action it has). Predict the rating as $a_ib_j$. The whole table is the **outer product** $ab^\top$. It has half a million entries but only 1,500 stored numbers. Its **rank** is 1, because every row is a multiple of $b$.

Add a second pair of lists for comedy and the rank becomes 2. The **singular value decomposition (SVD)** finds the best such layers for any matrix.

$$M=\sigma_1u_1v_1^\top+\sigma_2u_2v_2^\top+\dots\qquad \sigma_1\ge\sigma_2\ge\dots\ge0$$

Each $u$ and each $v$ has length one, and different layers are perpendicular. The **singular value** $\sigma$ says how strong its layer is.

<figure class="diagram">
<svg role="img" aria-label="Bars for singular values 6, 3 and 2. Keeping the first leaves squared error 13 out of 49." viewBox="0 0 340 150" width="520" text-anchor="middle">
<rect class="d-a" x="40" y="20" width="60" height="96" rx="3"/>
<rect class="d-fill" x="140" y="68" width="60" height="48" rx="3"/>
<rect class="d-fill" x="240" y="84" width="60" height="32" rx="3"/>
<path class="d-line" d="M20 116H320"/>
<text class="d-text d-bold" x="70" y="72">σ₁ = 6</text>
<text class="d-text d-bold" x="170" y="96">σ₂ = 3</text>
<text class="d-text d-bold" x="270" y="104">σ₃ = 2</text>
<text class="d-text" x="70" y="136">keep, 36</text>
<text class="d-text" x="220" y="136">drop, 9 + 4 = 13</text>
</svg>
<figcaption>Squares add up. The first layer holds 36 of the total 49.</figcaption>
</figure>

#### What do you lose?

Measure a matrix by its **Frobenius norm**, the square root of the sum of its squared entries. That sum always equals $\sigma_1^2+\sigma_2^2+\cdots$ over all layers. If you keep the first $r$ layers, the squared error is the sum of the dropped $\sigma^2$, and no other rank-$r$ matrix does better.

For singular values 6, 3 and 2, the total is 49. Keeping one layer loses 13. The relative error is $\sqrt{13/49}\approx0.52$. Keeping two loses only 4, for a relative error of $\sqrt{4/49}\approx0.29$.

```python
import numpy as np
M = np.array([[6., 0., 0.], [0., 3., 0.], [0., 0., 2.]])
U, s, Vt = np.linalg.svd(M, full_matrices=False)
r = 1
approx = U[:, :r] * s[:r] @ Vt[:r]
print(s)                                              # [6. 3. 2.]
print(np.sqrt(((M - approx) ** 2).sum() / (M ** 2).sum()))  # 0.515...
```

The SVD also explains similarity tables. For $S=EE^\top$, the nonzero eigenvalues of $S$ are the squared singular values of $E$. A table built from 40-number rows can never have rank above 40, however many rows there are.

**Try it.** How many numbers do you store for a rank-3 version of the user and film table?

<details><summary>Check your reasoning</summary>

Each layer needs ${1000}+500$ numbers if you fold $\sigma$ into one of the lists. Three layers need 4,500, less than 1% of the original.

</details>

## Reconstruct a point from one direction
id: projection_error
difficulty: hard
minutes: 7
concepts: projection, PCA, residual
placeholder: e.g. 007

A compressor centers each point by subtracting $\mu=(1,2,-1)$, then keeps only its projection onto the line through the origin in direction $v=(2,-1,2)$. To reconstruct the point, it adds the mean back.

For $x=(6,1,1)$, find **nine times the squared Euclidean distance** between the original and reconstructed points.

### Answer
- 045

### Hints
- Translate the point first. The direction vector is not a unit vector.
- For a centered point z, subtract the squared projected length from the squared length of z.

### Explanation
The centered point is $z=(5,-1,2)$, with squared length 30. The dot product $z^\top v=15$ and $v^\top v=9$. The squared projected length is ${15}^2/9=25$. The residual is perpendicular to the line, so its squared length is 5. Adding the same mean back does not change this distance. Multiply by nine to get 45.

## Choose a stable learning rate
id: stability
difficulty: hard
minutes: 7
concepts: eigenvalues, optimization
placeholder: e.g. 007

Consider $L(w)=\tfrac12 w^\top A w$ with $A=\begin{pmatrix}6&2\\2&6\end{pmatrix}$. Every step replaces $w$ by $w-\eta Aw$. The learning rate is $\eta=m/100$ for a positive integer $m$.

What is the largest $m$ that guarantees convergence to zero from **every** starting vector?

### Answer
- 024

### Hints
- Along an eigenvector with eigenvalue λ, one step multiplies the vector by `1 − ηλ`.
- An alternating sign is acceptable only if the magnitude shrinks.

### Explanation
The directions $(1,1)$ and $(1,-1)$ have eigenvalues 8 and 4. Both step multipliers must have magnitude strictly below 1. The tighter bound is ${0}<\eta<2/8=0.25$. At 0.25 the first direction flips sign forever. The largest allowed hundredth is 0.24.

## Reverse a covariance
id: extra_2_reverse_a_covariance
difficulty: hard
minutes: 6
concepts: covariance
placeholder: e.g. 007

X and Y have variances 4 and 9. The variance of X + Y is 19. What is the variance of 2X − Y?

### Answer
- 013

### Hints
- Recover the covariance from the variance of the sum.

### Explanation
From ${1}9=4+9+2c$ the covariance is $c=3$. Then $\mathrm{Var}(2X-Y)=4\cdot4+9-2\cdot2\cdot3=13$. The 2 is squared in front of the variance but not in front of the covariance, and the minus sign affects only the covariance term.

## The spectrum of a similarity matrix
id: cosine_spectrum
difficulty: hard
minutes: 6
concepts: rank, eigenvalues, trace
placeholder: e.g. 007

Forty word vectors with 8 coordinates each are scaled to length 1 and stored as the rows of $W$. The matrix $W$ has rank 8. Let $S=WW^\top$ be the matrix of cosine similarities. Let $z$ be the number of zero eigenvalues of $S$, and $m$ the average of the other eigenvalues. What is $z+m$?

### Answer
- 037

### Hints
- What are the numbers on the diagonal of $S$, and what do they add up to?

### Explanation
$S$ is 40 × 40 and has the rank of $W$, so $z=40-8=32$. The eigenvalues sum to the trace. Every diagonal entry is the similarity of a word with itself, which is 1, so the trace is 40 and the 8 nonzero eigenvalues average 5. The answer is 37. $S$ cannot be inverted, however different the words are. The 2026 Round 1 asked about such a matrix.

## The largest value on a circle
id: largest_quadratic
difficulty: hard
minutes: 6
concepts: eigenvalues, quadratic forms
placeholder: e.g. 007

Let $f(x,y)=2x^2+4xy+5y^2$. What is the largest value of $f$ on the circle $x^2+y^2=9$?

### Answer
- 054

### Hints
- Write $f$ as $v^\top Av$ with a symmetric matrix. Half of the mixed term goes in each corner.

### Explanation
The matrix is $\begin{pmatrix}2&2\\2&5\end{pmatrix}$, with trace 7 and determinant 6, so its eigenvalues are 1 and 6. On a circle of radius 3 the largest value is ${6}\cdot9=54$, reached along $(1,2)$. Trying only the axes gives $f(0,3)=45$, which misses the mixed term. The same argument shows that the first principal component has the largest variance.

## Audit an embedding table
id: embedding_table
difficulty: hard
minutes: 8
concepts: cosine similarity, rank, eigenvalues
summary: Six deductions about a table with 250,000 entries, no computer needed.

An embedding table $E$ stores 500 words, one per row. Every row is a vector of 40 numbers scaled to **unit length**. You build the similarity table $S=EE^\top$.

### Blanks
Every diagonal entry of $S$ equals [[1]], so the eigenvalues of $S$ add up to [[500]]. The squared singular values of $E$ add up to [[500]]. The rank of $S$ is at most [[40]], so at least [[460]] of its eigenvalues are zero and its determinant is [[0]].

### Hints
- The trace of a square matrix equals the sum of its eigenvalues.
- $S$ is a product through a layer of width 40.

### Explanation
A unit vector has dot product 1 with itself, so the trace is 500, and the trace is the sum of the eigenvalues. Those eigenvalues are the squared singular values of $E$. Their sum is also the sum of all squared entries of $E$, which is 1 per row. $S$ inherits rank at most 40 from $E$, leaving at least 460 zero eigenvalues. Zero is an eigenvalue, so $S$ has determinant 0 and no inverse.

## How few numbers can hold this table?
id: rank_budget
difficulty: hard
minutes: 20
concepts: SVD, low-rank approximation, NumPy
summary: Compress a matrix to the smallest rank that meets an error target.

Return `[r, saved]` for a rectangular table `M` with `m` rows and `n` columns.

- `r` is the smallest rank whose best approximation $M_r$ has relative error at most `tol`, where the error is $\|M-M_r\|_F/\|M\|_F$.
- `saved` is how many numbers you save by storing `r` pairs of lists, `m*n - r*(m+n)`. It is negative when the factors take more room than the table.

A table of zeros needs `r = 0`. Use NumPy. `tol` is between 0 and 1, and no test sits within 0.0001 of a decision boundary, except exact zeros. Treat singular values below `1e-9` times the largest as zero.

For `M=[[6,0,0],[0,3,0],[0,0,2]]`, the relative errors of ranks 0, 1, 2 and 3 are about 1, 0.52, 0.29 and 0. With `tol=0.3`, return `[2, -3]`.

### Starter
```python
import numpy as np

def solve(M, tol):
    M = np.asarray(M, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(M, tol):
    M = np.asarray(M, dtype=float)
    m, n = M.shape
    s = np.linalg.svd(M, compute_uv=False)
    s = np.where(s > 1e-9 * s[0], s, 0)
    total = (s**2).sum()
    if total == 0:
        return [0, m * n]
    lost = np.append(np.cumsum((s**2)[::-1])[::-1], 0)
    r = int(np.argmax(np.sqrt(lost / total) <= tol))
    return [r, m * n - r * (m + n)]
```

### Tests
```python
solve([[6,0,0],[0,3,0],[0,0,2]], 0.3) == [2, -3]  # example
solve([[6,0,0],[0,3,0],[0,0,2]], 0.6) == [1, 3]  # one layer
solve([[0,0],[0,0],[0,0]], 0.1) == [0, 6]  # zeros
solve([[1,2,3,4],[2,4,6,8],[3,6,9,12],[-1,-2,-3,-4]], 0) == [1, 8]  # exact rank one
solve([[5]], 0.5) == [1, -1]  # single entry
solve([[10,0,0],[0,1,0],[0,0,1]], 0.15) == [1, 3]  # squares, not sums
solve([[1,2,0,3,1],[2,4,0,6,2],[0,1,5,0,2],[1,3,5,3,3],[4,0,1,1,0],[5,3,6,4,3]], 0.05) == [3, -3]  # hidden rank three
solve([[1,2,0,3,1],[2,4,0,6,2],[0,1,5,0,2],[1,3,5,3,3],[4,0,1,1,0],[5,3,6,4,3]], 0.35) == [2, 8]  # loose target
solve([[3,-4]], 0.01) == [1, -1]  # one row
```

### Hints
- `np.linalg.svd(M, compute_uv=False)` returns the singular values in decreasing order. You never need to build the approximation.
- The squared error of rank `r` is the sum of the squares after the first `r`. Include `r = 0`.

### Editorial
The squared error of the best rank-$r$ approximation is the tail sum $\sigma_{r+1}^2+\sigma_{r+2}^2+\dots$. One reversed cumulative sum gives the tails for every rank. Append a zero for full rank, then take the first rank that meets the target.

```python
s = np.linalg.svd(M, compute_uv=False)
lost = np.append(np.cumsum((s**2)[::-1])[::-1], 0)
r = int(np.argmax(np.sqrt(lost / (s**2).sum()) <= tol))
```

A common mistake sums the singular values instead of their squares, which overstates the error. Another starts at rank 1 and misses the table of zeros.

## The smallest nudge that fools a classifier
id: nudge_classifier
difficulty: hard
minutes: 20
concepts: linear classifier, adversarial example, optimization
summary: Change every pixel by a hair and flip the decision.

A linear classifier computes the score $w^\top x+b$ and answers “stop sign” when the score is positive. You want to push the input $x$ onto the decision boundary, where the score is exactly 0. You may change every feature, but **no feature may move by more than** $\varepsilon$.

Return `[eps, x_new]` with the smallest $\varepsilon$ that works and an input that achieves it. Features with zero weight must stay as they are.

- If the score is already 0, return `[0, x]`.
- If every weight is zero and the score is not 0, no change helps. Return `[-1, x]`.

For `w=[1, -3]`, `b=0` and `x=[4, 0]`, the score is 4. Moving both features by 1 in the right directions reaches 0, so return `[1, [3, 1]]`.

Before you code, guess. If an image has 10,000 features instead of 2, does the smallest nudge get larger or smaller?

### Starter
```python
def solve(w, b, x):
    pass
```

### Solution
```python
def solve(w, b, x):
    score = sum(p * q for p, q in zip(w, x)) + b
    if score == 0:
        return [0, x]
    reach = sum(abs(p) for p in w)
    if reach == 0:
        return [-1, x]
    step = score / reach
    return [abs(step), [q - step * ((p > 0) - (p < 0)) for p, q in zip(w, x)]]
```

### Tests
```python
solve([1, -3], 0, [4, 0]) == [1, [3, 1]]  # example
solve([2, 0, 2], 1, [-3, 7, 0.5]) == [1, [-2, 7, 1.5]]  # negative score, zero weight
solve([0, 0], 2, [5, 1]) == [-1, [5, 1]]  # nothing to move
solve([0, 0], 0, [5, 1]) == [0, [5, 1]]  # already on the boundary
solve([1, 1], -3, [1, 2]) == [0, [1, 2]]  # score zero
solve([5], -1, [2]) == [1.8, [0.2]]  # one feature
solve([1,-1,1,-1,1,-1,1,-1,1,-1,1,-1,1,-1,1,-1,1,-1,1,-1], 0.5, [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]) == [0.025, [-0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025, -0.025, 0.025]]  # many small weights
solve([0.5, -2, 1.5], -0.25, [1, 3, -2]) == [2.1875, [3.1875, 0.8125, 0.1875]]  # mixed signs
```

### Hints
- If feature $j$ moves by at most $\varepsilon$, how much can it change the score? What is the best direction for a negative weight?
- Together the features can change the score by $\varepsilon\sum_j|w_j|$.

### Editorial
Feature $j$ changes the score by at most $\varepsilon|w_j|$, so the total change is at most $\varepsilon\|w\|_1$. To cancel a score of $s$ you need $\varepsilon=|s|/\|w\|_1$, and the only way to reach it is to move every feature by the full amount against $\operatorname{sign}(w_j)$ when $s$ is positive.

$$x_{\text{new}}=x-\frac{s}{\|w\|_1}\operatorname{sign}(w)$$

The nudge shrinks as features are added, because many tiny changes all push the same way. That is why an image classifier can fail on a picture that looks unchanged to you. The fast gradient sign method applies this idea to deep networks, with the gradient of the loss in place of $w$.

# Basic coding
boss: no_loop_gradient
Move from Python lists to table operations and vectorized NumPy code.

## From records to arrays
id: coding_lesson
minutes: 6
concepts: Python, NumPy, broadcasting
summary: Read a table by rows or columns and predict an array's shape.

A Python **list** keeps values in order. To represent a table, use one inner list per row. Run this three-row, two-column example in Colab.

```python
rows = [[1, 4], [3, 2], [5, 0]]
print(rows[0])      # first row, [1, 4]
print(rows[0][1])   # second column, 4
for row in rows:
    print(sum(row) / len(row))
```

Indices start at zero. The loop takes one row at a time. All three averages are 2.5. What if you want the average for each column?

<figure class="diagram">
<svg role="img" aria-label="A three by two score table. Down each column the means are three and two. Across each row the mean is two point five." viewBox="0 0 340 212" width="520" text-anchor="middle">
<text class="d-text d-bold" x="68" y="17">Feature 1</text>
<text class="d-text d-bold" x="137" y="17">Feature 2</text>
<text class="d-text d-bold" x="263" y="17">Row mean</text>
<rect class="d-a" x="35" y="26" width="66" height="33" rx="5"/><text class="d-text d-bold" x="68" y="47">1</text><rect class="d-fill" x="104" y="26" width="66" height="33" rx="5"/><text class="d-text d-bold" x="137" y="47">4</text>
<rect class="d-a" x="35" y="62" width="66" height="33" rx="5"/><text class="d-text d-bold" x="68" y="83">3</text><rect class="d-fill" x="104" y="62" width="66" height="33" rx="5"/><text class="d-text d-bold" x="137" y="83">2</text>
<rect class="d-a" x="35" y="98" width="66" height="33" rx="5"/><text class="d-text d-bold" x="68" y="119">5</text><rect class="d-fill" x="104" y="98" width="66" height="33" rx="5"/><text class="d-text d-bold" x="137" y="119">0</text>
<path class="d-line" d="M180 42L211 42M206 39L211 42L206 45"/>
<rect class="d-b" x="220" y="26" width="86" height="33" rx="5"/><text class="d-text d-bold" x="263" y="47">2.5</text>
<path class="d-line" d="M180 78L211 78M206 75L211 78L206 81"/>
<rect class="d-b" x="220" y="62" width="86" height="33" rx="5"/><text class="d-text d-bold" x="263" y="83">2.5</text>
<path class="d-line" d="M180 114L211 114M206 111L211 114L206 117"/>
<rect class="d-b" x="220" y="98" width="86" height="33" rx="5"/><text class="d-text d-bold" x="263" y="119">2.5</text>
<path class="d-line" d="M68 139L68 157M71 152L68 157L65 152"/>
<path class="d-line" d="M137 139L137 157M140 152L137 157L134 152"/>
<rect class="d-a" x="35" y="164" width="66" height="32" rx="5"/><text class="d-text d-bold" x="68" y="184.5">3</text>
<rect class="d-a" x="104" y="164" width="66" height="32" rx="5"/><text class="d-text d-bold" x="137" y="184.5">2</text>
<text class="d-text" x="263" y="153">axis = 1</text>
<text class="d-text" x="260" y="181">Column means</text>
<text class="d-text" x="260" y="199">axis = 0</text>
</svg>
<figcaption>Read down a column for its mean and across a row for its mean. The reduced axis disappears unless you explicitly keep it.</figcaption>
</figure>

#### Choose which direction to average

NumPy is a Python library for numerical arrays. The **shape** tells you the length of each dimension. A shape of `(3, 2)` means three rows and two columns.

```python
import numpy as np
X = np.array([[1, 4], [3, 2], [5, 0]])
print(X.shape)                       # (3, 2)
print(X.mean(axis=0))                # [3. 2.]
print(X.mean(axis=1))                # [2.5 2.5 2.5]
print(X.mean(axis=1, keepdims=True).shape)  # (3, 1)
```

#### How can you subtract one row from three?

`X - X.mean(axis=0)` subtracts `[3, 2]` from **each** row. The first row becomes `[-2, 2]`. This is **broadcasting**, where a smaller array acts as if it were repeated.

Compare shapes from the right. Two lengths work together when they match or one of them is 1. A missing dimension acts like a 1. For example, combining `(3, 1)` and `(1, 2)` gives `(3, 2)`.

**Try it.** What shape should the row means have to subtract one mean from each row of `X`?

<details><summary>Check your reasoning</summary>

Use `(3, 1)`. The single column stretches across both columns. A shape of `(3,)` would align 3 with the last dimension 2, which fails. Try both in Colab.

</details>

## Broadcasting a column
id: broadcast_size
difficulty: easy
minutes: 2
placeholder: e.g. 007
concepts: broadcasting, NumPy
summary: Predict how many values a broadcast expression produces.

NumPy arrays `a` and `b` have shapes `(4, 1, 3)` and `(1, 5, 1)`. How many scalar entries does `(a + b).sum(axis=2)` contain?

### Answer
- 020

### Hints
- Align the shapes from the right. A dimension of size one can expand.

### Explanation
The sum before reduction has shape `(4, 5, 3)`. Summing over the last axis leaves `(4, 5)`, containing 20 numbers.

## Labels to rows, no loop
id: one_hot_rows
difficulty: easy
minutes: 5
concepts: NumPy, indexing
summary: Turn class numbers into one-hot rows with a single indexing step.

A classifier wants each label as a row with a 1 in the label's column and 0 elsewhere. Given a nonempty list `labels` of integers from 0 to `k-1`, return the table with one row per label.

For `labels=[2, 0]` and `k=3`, return `[[0, 0, 1], [1, 0, 0]]`. Can you do it without a loop?

### Starter
```python
import numpy as np

def solve(labels, k):
    pass
```

### Solution
```python
import numpy as np

def solve(labels, k):
    return np.eye(k)[labels].tolist()
```

### Tests
```python
solve([2, 0], 3) == [[0, 0, 1], [1, 0, 0]]  # example
solve([0], 1) == [[1]]
solve([1, 1, 3], 4) == [[0, 1, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]  # repeats
solve([0, 0], 2) == [[1, 0], [1, 0]]  # absent class
```

### Hints
- `np.eye(k)` already contains every row you could need.
- Index it with the whole list at once.

### Editorial
Row `j` of the identity matrix is the one-hot vector for class `j`. Indexing with a list picks rows in that order, with repeats.

```python
return np.eye(k)[labels].tolist()
```

Broadcasting gives another one-liner, `np.asarray(labels)[:, None] == np.arange(k)`.

## From a table to a decision
id: data_tools
minutes: 7
concepts: pandas, plotting, standardization, Python
summary: Filter rows, compare groups and put features on a common scale.

A pandas **DataFrame** is a table with named columns. Each comparison produces one true or false value per row. Using that list of booleans to select rows is called **masking**.

```python
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

df = pd.DataFrame({
    "first": [1, 3, 5],
    "second": [4, 2, 0],
    "team": ["red", "blue", "red"]
})
keep = (df["first"] >= 3) & (df["second"] > 0)
print(df.loc[keep])
print(df.groupby("team")["first"].mean())
sns.scatterplot(data=df, x="first", y="second", hue="team")
plt.show()
```

The operator `&` combines two boolean masks. Put parentheses around each comparison. Only the row labeled blue passes both tests.

<figure class="diagram">
<svg role="img" aria-label="Scatterplot of the two features with points at (1,4), (3,2) and (5,0)." viewBox="0 0 340 174" width="520" text-anchor="middle">
<text class="d-text d-bold" x="78" y="14">Feature 2</text>
<path class="d-line" d="M44 24V136H316"/>
<text class="d-text" x="30" y="140">0</text>
<text class="d-text" x="30" y="115">1</text>
<text class="d-text" x="30" y="90">2</text>
<text class="d-text" x="30" y="65">3</text>
<text class="d-text" x="30" y="40">4</text>
<text class="d-text" x="91" y="153">1</text>
<text class="d-text" x="138" y="153">2</text>
<text class="d-text" x="185" y="153">3</text>
<text class="d-text" x="232" y="153">4</text>
<text class="d-text" x="279" y="153">5</text>
<circle class="d-a" cx="91" cy="36" r="6"/>
<circle class="d-b" cx="185" cy="86" r="6"/>
<circle class="d-a" cx="279" cy="136" r="6"/>
<text class="d-text" x="119" y="40">Red</text>
<text class="d-text" x="222" y="90">Blue</text>
<text class="d-text" x="306" y="129">Red</text>
<text class="d-text d-bold" x="175" y="171">Feature 1</text>
</svg>
<figcaption>Each point represents a row. Both groups have a mean of 3 for the first feature. The scatterplot also shows that the second feature decreases as the first increases in this sample.</figcaption>
</figure>

#### Two useful tools for the coding problems

**Write a function.** GymHub calls your function with several inputs. Replace `pass` with your code. Use `return` to send the result back to the grader. Printing an answer only displays it. For instance, this function returns the average of a nonempty list.

```python
def solve(numbers):
    return sum(numbers) / len(numbers)

print(solve([2, 4, 6]))  # 4.0
```

**Count pairs.** `zip` walks down two lists together. Here it prints `(0, 1)` and `(1, 1)`. Use a separate row for each true label when you count correct and incorrect predictions.

```python
for actual, guess in zip([0, 1], [1, 1]):
    print((actual, guess))
```

**Compare features fairly.** Imagine comparing distances in meters and times in hours. Large numbers can dominate a distance calculation. Standardizing a column expresses each value as a number of standard deviations above or below its mean.

For training values 2 and 6, the mean is 4. The two deviations are −2 and 2. Square them, average the squares and take the square root. The population standard deviation is $\sqrt{(4+4)/2}=2$. A new value of 7 becomes $(7-4)/2=1.5$.

Fit the mean and spread on training examples only. Using the future test results to prepare the training data would give your model information it would lack in real use.

**Try it.** Both training values are 4. What would go wrong with the same formula?

<details><summary>Check your reasoning</summary>

Their spread is zero, so division is undefined. The upcoming exercise tells you to divide by 1 in this case. A new value of 7 then becomes 3.

</details>

## Keep the right rows
id: filter_table
difficulty: easy
minutes: 2
concepts: pandas, masks
summary: Combine two conditions on a DataFrame.

A pandas DataFrame `df` has numeric columns `score` and `time`. Which expression returns all columns of just the rows with score at least 8 and time strictly below 10?

### Choices
- [ ] `df[(df.score > 8) & (df.time <= 10)]`
- [ ] `df[(df.score >= 8) | (df.time < 10)]`
- [ ] `df[(df.score >= 8) and (df.time < 10)]`
- [x] `df.loc[(df.score >= 8) & (df.time < 10)]`
- [ ] `df.loc[:, (df.score >= 8) & (df.time < 10)]`

### Hints
- Combine boolean Series element by element and index the row axis.

### Explanation
Each comparison makes one boolean per row. Parentheses preserve the comparisons, and `&` intersects the masks. Python's `and` requests a single truth value from an entire Series. A mask after the comma in `.loc` selects columns.

## Build a confusion matrix
id: count_pairs
difficulty: easy
minutes: 6
concepts: Python, confusion matrix
summary: Count predictions by true class without sharing rows.

Two equally long lists `truth` and `pred` contain integer labels from 0 through `k-1`, with `k >= 1`. Return a `k` by `k` nested list. Cell `[i][j]` counts examples with true label `i` and predicted label `j`. Include absent classes.

For `truth=[0, 1, 1]`, `pred=[1, 1, 1]` and `k=2`, return `[[0, 1], [0, 2]]`.

### Starter
```python
def solve(truth, pred, k):
    pass
```

### Solution
```python
def solve(truth, pred, k):
    table = [[0]*k for _ in range(k)]
    for actual, guess in zip(truth, pred):
        table[actual][guess] += 1
    return table
```

### Tests
```python
solve([0, 1, 1], [1, 1, 1], 2) == [[0, 1], [0, 2]]
solve([], [], 2) == [[0, 0], [0, 0]]
solve([2, 2, 0], [0, 0, 1], 3) == [[0, 1, 0], [0, 0, 0], [2, 0, 0]]
solve([0, 0], [0, 0], 1) == [[2]]
solve([3, 2, 3, 1, 0, 2], [1, 0, 3, 1, 3, 2], 4) == [[0, 0, 0, 1], [0, 1, 0, 0], [1, 0, 1, 0], [0, 1, 0, 1]]
```

### Hints
- Allocate each row independently. `[[0]*k]*k` shares one row.
- Iterate over `zip(truth, pred)` and update one cell per pair.

### Editorial
Build rows with `[[0]*k for _ in range(k)]`. For each pair `(i, j)`, increment `table[i][j]`. The sum of row `i` should equal `truth.count(i)` and the diagonal counts correct predictions. Initialization takes $O(k^2)$ time and storage. Counting takes $O(n)$ time.

## A window or a copy?
id: views_lesson
difficulty: medium
minutes: 7
concepts: views, strides, indexing
summary: Know which NumPy expressions share memory and find an entry without printing the array.

Two lines of NumPy look almost the same. One of them changes your original data.

```python
import numpy as np
x = np.arange(12).reshape(3, 4)
a = x[:, ::2]       # slices give a window, called a view
b = x[[0, 2]]       # a list of indices gives a copy
a[0, 0] = 100
b[0, 1] = -1
print(x[0])         # [100   1   2   3]
```

Slices, `.T` and most `reshape` calls return a **view**. It has its own shape but reads the same memory. Index lists and boolean masks return a **copy**. When either one stands on the **left** of an assignment, as in `x[mask] = 0`, NumPy writes into `x` itself.

#### Where does an entry live?

Memory is one long line. NumPy stores the rows one after the other, so in a 3 × 4 array the entry in row $i$ and column $j$ has the flat position ${4}i+j$. The **strides** say how many bytes to move for one step along each axis. Here each number takes 8 bytes, so the strides are `(32, 8)`.

<figure class="diagram">
<svg role="img" aria-label="Twelve cells in one line of memory. The view x[:, ::2] reads cells 0, 2, 4, 6, 8 and 10." viewBox="0 0 340 92" width="520" text-anchor="middle">
<rect class="d-a" x="14" y="24" width="26" height="30"/><rect class="d-fill" x="40" y="24" width="26" height="30"/><rect class="d-a" x="66" y="24" width="26" height="30"/><rect class="d-fill" x="92" y="24" width="26" height="30"/>
<rect class="d-a" x="118" y="24" width="26" height="30"/><rect class="d-fill" x="144" y="24" width="26" height="30"/><rect class="d-a" x="170" y="24" width="26" height="30"/><rect class="d-fill" x="196" y="24" width="26" height="30"/>
<rect class="d-a" x="222" y="24" width="26" height="30"/><rect class="d-fill" x="248" y="24" width="26" height="30"/><rect class="d-a" x="274" y="24" width="26" height="30"/><rect class="d-fill" x="300" y="24" width="26" height="30"/>
<text class="d-text d-bold" x="27" y="44">0</text><text class="d-text" x="53" y="44">1</text><text class="d-text d-bold" x="79" y="44">2</text><text class="d-text" x="105" y="44">3</text><text class="d-text d-bold" x="131" y="44">4</text><text class="d-text" x="157" y="44">5</text><text class="d-text d-bold" x="183" y="44">6</text><text class="d-text" x="209" y="44">7</text><text class="d-text d-bold" x="235" y="44">8</text><text class="d-text" x="261" y="44">9</text><text class="d-text d-bold" x="287" y="44">10</text><text class="d-text" x="313" y="44">11</text>
<text class="d-text" x="66" y="74">row 0</text><text class="d-text" x="170" y="74">row 1</text><text class="d-text" x="274" y="74">row 2</text>
</svg>
<figcaption>The view a reads the colored cells. Its strides are (32, 16), because one step to the right skips a cell.</figcaption>
</figure>

A transpose moves no data. It only swaps the strides to `(8, 32)`. To find an entry of a complicated view, translate its indices back to the original array one step at a time.

#### Repeated indices

`x[idx] += 1` reads the chosen entries, adds one and writes them back. Each entry is written once, even if its index appears in `idx` twice. `np.add.at(x, idx, 1)` counts every appearance.

**Try it.** Start again from `x = np.arange(12).reshape(3, 4)`. Run `c = x[1:, 1:]`, `c += 10`, `d = x[[0]]` and `d[:] = 0`. What is `x.sum()`?

<details><summary>Check your reasoning</summary>

The numbers 0 to 11 add up to 66. The view `c` covers six entries, and each grows by 10, which gives 126. The array `d` is a copy, so setting it to zero leaves `x` alone. The answer is 126.

</details>

## Filter rows, then columns
id: mask_two_axes
difficulty: medium
minutes: 3
concepts: boolean masks, axes

What is the result?

```python
x = np.arange(12).reshape(3, 4)
x[x.sum(axis=1) > 10][:, x.max(axis=0) > 9].sum()
```

### Answer
- 034

### Hints
- `axis=1` gives one number per row, and `axis=0` gives one per column. Build both masks from the original array.

### Explanation
The row sums are 6, 22 and 38, so the last two rows stay. The column maxima are 8, 9, 10 and 11, so only the last two columns stay. What remains is 6, 7, 10 and 11, with sum 34. Writing both masks into one pair of brackets, `x[rows, cols]`, would pair them up and pick just 6 and 11.

## Scale data that does not fit in memory
id: pool_statistics
difficulty: medium
minutes: 8
concepts: mean and variance, streaming data

A data set is too large to load at once. For each chunk you stored the number of rows in `counts`, the column means in `means` and the population variances in `variances`. The last two have one row per chunk and one column per feature. Return `[mean, variance]` of the whole data set, each as a list with one number per feature. Use NumPy.

For `counts=[1, 3]`, `means=[[0], [4]]` and `variances=[[0], [0]]`, the data is 0, 4, 4, 4. Return `[[3], [3]]`.

### Starter
```python
import numpy as np

def solve(counts, means, variances):
    pass
```

### Solution
```python
import numpy as np

def solve(counts, means, variances):
    n = np.array(counts, dtype=float)[:, None]
    m, v = np.array(means, dtype=float), np.array(variances, dtype=float)
    mean = (n * m).sum(axis=0) / n.sum()
    var = (n * (v + (m - mean) ** 2)).sum(axis=0) / n.sum()
    return [mean.tolist(), var.tolist()]
```

### Tests
```python
solve([1, 3], [[0], [4]], [[0], [0]]) == [[3], [3]]
solve([2, 2], [[1, 5], [1, 7]], [[4, 0], [2, 1]]) == [[1.0, 6.0], [3.0, 1.5]]
solve([5], [[2, -1, 0]], [[1, 3, 0]]) == [[2.0, -1.0, 0.0], [1.0, 3.0, 0.0]]
solve([10, 1, 4], [[0.5, 100], [-2, 90], [3, 95]], [[1, 25], [0, 0], [0.25, 4]]) == [[1.0, 98.0], [2.566666666666667, 27.066666666666666]]
solve([1, 1, 1], [[1], [2], [6]], [[0], [0], [0]]) == [[3.0], [4.666666666666667]]
```

### Hints
- Large chunks count more. The spread inside the chunks is only one part of the total variance.

### Editorial
The total mean weights every chunk by its number of rows. A row of chunk $c$ has the mean squared distance $v_c+(m_c-m)^2$ from the total mean $m$, the spread inside the chunk plus the squared gap between the two means. The weighted average of these is the total variance. Averaging the variances alone gives 0 in the example, where the chunks differ but have no spread of their own.

The same formula lets several machines compute the statistics for a scaler or for batch normalization together.

```python
import numpy as np

def solve(counts, means, variances):
    n = np.array(counts, dtype=float)[:, None]
    m, v = np.array(means, dtype=float), np.array(variances, dtype=float)
    mean = (n * m).sum(axis=0) / n.sum()
    var = (n * (v + (m - mean) ** 2)).sum(axis=0) / n.sum()
    return [mean.tolist(), var.tolist()]
```

## Shrink an image with holes
id: masked_blocks
difficulty: medium
minutes: 6
concepts: reshaping, masked means

`image` is a two-dimensional list of numbers. `seen` has the same shape and holds 1 where a pixel was measured and 0 where it is missing. Cut the image into blocks of `size` by `size` pixels, which fit exactly. Return a smaller image with the mean of the measured pixels of each block, or 0 for a block without any. Use NumPy, without a loop.

For `image=[[1, 3, 50, 50], [99, 5, 50, 50]]`, `seen=[[1, 1, 0, 0], [0, 1, 0, 0]]` and `size=2`, return `[[3, 0]]`.

### Starter
```python
import numpy as np

def solve(image, seen, size):
    pass
```

### Solution
```python
import numpy as np

def solve(image, seen, size):
    x, m = np.array(image, dtype=float), np.array(seen, dtype=float)
    h, w = x.shape
    blocks = (h // size, size, w // size, size)
    total = (x * m).reshape(blocks).sum(axis=(1, 3))
    count = m.reshape(blocks).sum(axis=(1, 3))
    return (total / np.maximum(count, 1)).tolist()
```

### Tests
```python
solve([[1, 3, 50, 50], [99, 5, 50, 50]], [[1, 1, 0, 0], [0, 1, 0, 0]], 2) == [[3, 0]]
solve([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16]], [[1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 0]], 2) == [[3.5, 5.5], [11.5, 12.666666666666666]]
solve([[4, -2], [7, 0]], [[1, 0], [1, 1]], 1) == [[4.0, 0.0], [7.0, 0.0]]
solve([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[0, 0, 1], [0, 1, 0], [1, 0, 0]], 3) == [[5.0]]
solve([[1, 2], [3, 4], [5, 6], [7, 8]], [[1, 0], [0, 1], [1, 1], [0, 0]], 2) == [[2.5], [5.5]]
```

### Hints
- Give the array four axes, so that two of them run inside a block. In which order must they come?

### Editorial
Reshape from `(h, w)` to `(h/size, size, w/size, size)`. Axes 1 and 3 then run inside a block, and summing over them leaves one number per block. The order matters: a shape such as `(h/size, w/size, size, size)` has the right number of entries but mixes pixels from different blocks. Sum the measured values and the mask separately and divide, with at least 1 in the denominator.

Two by two average pooling is this function with a full mask and `size=2`.

```python
import numpy as np

def solve(image, seen, size):
    x, m = np.array(image, dtype=float), np.array(seen, dtype=float)
    h, w = x.shape
    blocks = (h // size, size, w // size, size)
    total = (x * m).reshape(blocks).sum(axis=(1, 3))
    count = m.reshape(blocks).sum(axis=(1, 3))
    return (total / np.maximum(count, 1)).tolist()
```

## The list that remembers
id: default_list
difficulty: medium
minutes: 3
concepts: default arguments, references
placeholder: e.g. 007

What does this program print?

```python
def add(x, seen=[]):
    seen.append(x)
    return sum(seen)

print(add(5) + add(7, []) + add(4) + add(1))
```

### Answer
- 031

### Hints
- When is the default list created, and how many times?

### Explanation
Python builds the default list once, when it defines the function. The calls without a list share it, so they return 5, ${5}+4=9$ and ${5}+4+1=10$. The call with its own list returns 7 and leaves the shared one alone. The sum is 31. The usual fix is `seen=None` and a new list inside the function.

## Slice a square twice
id: reversed_block
difficulty: medium
minutes: 3
concepts: slicing, two axes
placeholder: e.g. 007

What is the result?

```python
x = np.arange(36).reshape(6, 6)
x[4:0:-2, ::-1][:, 2::3].sum()
```

### Answer
- 078

### Hints
- Write down the chosen rows first. Then reverse the columns before you pick from them.

### Explanation
The rows are 4 and 2, because the stop 0 is excluded. The reversed columns are 5, 4, 3, 2, 1, 0, and `2::3` keeps the third and the sixth of them, columns 3 and 0. The entries are 27 and 24 from row 4, and 15 and 12 from row 2. They sum to 78. If you overlook the reversal, you pick columns 2 and 5 and get 86.

## The price of a distance matrix
id: pairwise_memory
difficulty: medium
minutes: 3
concepts: broadcasting, memory
placeholder: e.g. 007

`x` is a `float64` array with 200 points in 3 dimensions, so its shape is (200, 3). You compute all pairwise distances with

```python
diff = x[:, None] - x[None]
dist = (diff ** 2).sum(-1) ** 0.5
```

How many kilobytes does `diff` need? Use 1 kB = 1000 bytes.

### Answer
- 960

### Hints
- Find the shape of `diff` before you think about bytes.

### Explanation
The shapes (200, 1, 3) and (1, 200, 3) broadcast to (200, 200, 3), which is 120,000 numbers of 8 bytes, or 960 kB. The input needs less than 5 kB. With 20,000 points `diff` would need 9.6 GB. The identity $\|a-b\|^2=\|a\|^2+\|b\|^2-2a\cdot b$ avoids the third axis.

## Where is the largest value?
id: find_the_pixel
difficulty: medium
minutes: 3
concepts: row-major order, argmax
placeholder: e.g. 007

A batch of feature maps has the shape (8, 3, 6, 9) for image, channel, row and column. `maps.argmax()` returns 461. All indices count from 0. Compute 100 × channel + 10 × row + column for the largest value.

### Answer
- 232

### Hints
- How many entries does one image hold? How many does one channel hold?

### Explanation
An image holds ${3}\cdot6\cdot9=162$ entries, and ${4}61=2\cdot162+137$, so it is image 2. A channel holds 54, and ${1}37=2\cdot54+29$ gives channel 2. Finally ${2}9=3\cdot9+2$ gives row 3 and column 2, so the answer is 232. In code, `np.unravel_index(461, maps.shape)` returns (2, 2, 3, 2).

## Best column against the row average
id: keepdims_gap
difficulty: medium
minutes: 3
concepts: reductions, broadcasting
placeholder: e.g. 007

What is the result?

```python
x = np.arange(12).reshape(3, 4)
(x.max(axis=0, keepdims=True) - x.mean(axis=1, keepdims=True)).sum()
```

### Answer
- 048

### Hints
- What is the shape of each of the two terms, and of their difference?

### Explanation
The maxima are $(8,9,10,11)$ with shape (1, 4). The means are 1.5, 5.5 and 9.5 with shape (3, 1). The difference has shape (3, 4), so each maximum appears three times and each mean four times: ${3}\cdot38-4\cdot16.5=48$. Without `keepdims` the shapes (4,) and (3,) would not fit together.

## Write through a mask
id: mask_write
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: NumPy, masks, slicing
summary: Follow values as they are written back in a new order.

What does this print?

```python
import numpy as np
x = np.arange(10)
x[x % 3 == 0] = x[::3][::-1].copy()
print(10 * x[3] + x[6])
```

### Answer
- 063

### Hints
- List the four positions that the mask selects, then the four values on the right in order.

### Explanation
The mask selects positions 0, 3, 6 and 9. The right side holds 9, 6, 3 and 0. Values land in order, so `x[3]` becomes 6 and `x[6]` becomes 3.

## Order or rank?
id: order_or_rank
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: NumPy, argsort
summary: Two calls to argsort answer two different questions.

What does this print?

```python
import numpy as np
s = np.array([30, 10, 20, 40])
order = np.argsort(s)
rank = np.argsort(order)
print(100 * rank[0] + 10 * order[0] + rank[3])
```

### Answer
- 213

### Hints
- `order[0]` is the position of the smallest score. `rank[0]` is the place of the first score.

### Explanation
Sorting visits positions `[1, 2, 0, 3]`, so that is `order`. The score 30 is third smallest and has rank 2. The full ranks are `[2, 0, 1, 3]`. The expression is 200 + 10 + 3.

## The merge that made money
id: inflated_total
difficulty: medium
minutes: 3
concepts: joins, duplicate keys
placeholder: e.g. 007

A shop has four orders. Customer 1 ordered for 10 and for 20, customer 2 for 5, and customer 3 for 7. The table `cards` lists loyalty cards by customer: 1, 1 and 3.

```python
orders.merge(cards, on="customer", how="left")["amount"].sum()
```

What does this return?

### Answer
- 072

### Hints
- How many rows does each order turn into? A left join keeps orders without a partner.

### Explanation
Customer 1 has two cards, so both of their orders appear twice and count ${2}\cdot30=60$. Customer 2 has no card, but a left join keeps the row, which adds 5. Customer 3 adds 7. The result is 72, although the shop sold for 42. A left join never loses rows, but it can multiply them. Check `cards["customer"].is_unique` first.

## Fit once or fit twice
id: refit_scaler
difficulty: medium
minutes: 3
concepts: scikit-learn, standardization, leakage
placeholder: e.g. 007

What does this print?

```python
import numpy as np
from sklearn.preprocessing import StandardScaler
train = np.array([[2.], [2.], [6.], [6.]])
test = np.array([[10.], [16.]])
scaler = StandardScaler().fit(train)
a = scaler.transform(test)
b = scaler.fit_transform(test)
print(round(((a - b) ** 2).sum()))
```

`StandardScaler` divides by the population standard deviation, whose variance divides by $n$.

### Answer
- 041

### Hints
- `fit_transform` forgets the training data and learns a new mean and spread from the two test rows.

### Explanation
The training data has mean 4 and standard deviation 2, so `a` holds 3 and 6. The second call learns from the test rows alone. Their mean is 13 and their standard deviation 3, so `b` holds −1 and 1. The squared differences are 16 and 25, together 41. The test rows lie far outside the training range, and `b` hides exactly that. Call `fit` on training data only and `transform` on everything else.

## How tall is the last bar?
id: bar_height
difficulty: medium
minutes: 3
concepts: matplotlib, histogram, density
placeholder: e.g. 007

What is **1,000 times** the height of the last bar?

```python
values = [0, 1, 2, 2, 3, 3, 3, 4, 7, 10]
plt.hist(values, bins=[0, 2, 4, 10], density=True)
```

With `density=True`, the areas of all bars add up to 1. A value on a border counts for the bin on its right, except that the last bin includes its right end.

### Answer
- 050

### Hints
- A bar's area is the share of the values in its bin. Which width does the last bin have?

### Explanation
The last bin holds 4, 7 and 10, which is a share of 0.3. Its width is 6, so the height is 0.3/6 = 0.05, and 1,000 times that is 50. The first bin holds only 2 values, but its bar has the height 0.2/2 = 0.1, twice as tall. With bins of different widths, compare areas and not heights. Without `density=True` the bars show counts, and wide bins look too important.

## Two bars from the same table
id: bar_estimator
difficulty: medium
minutes: 3
concepts: seaborn, mean and median, groups
placeholder: e.g. 007

A table `df` has a row for each game. Team red scored 10, 12, 14 and 60 points, and team blue scored 20 and 30.

```python
fig, ax = plt.subplots(1, 2, sharey=True)
sns.barplot(data=df, x="team", y="points", ax=ax[0])
sns.barplot(data=df, x="team", y="points", estimator="median", ax=ax[1])
```

By default, `sns.barplot` draws the mean of each group. In the left plot, red minus blue is $L$. In the right plot, it is $R$. What is $L-R$?

### Answer
- 011

### Hints
- Compute four bar heights. For an even number of values, the median is the mean of the two in the middle.

### Explanation
The left bars show the means, 96/4 = 24 for red and 25 for blue, so $L=-1$. The right bars show the medians, 13 and 25, so $R=-12$. The difference is 11. One game with 60 points nearly doubles red's mean and leaves its median alone. A bar hides this, so plot the single points as well, for example with `sns.stripplot`.

## Count the inner steps
id: halving_loop
difficulty: medium
minutes: 3
concepts: loops, integer division
placeholder: e.g. 007

What is `count` at the end?

```python
count, n = 0, 40
while n > 1:
    for i in range(n):
        count += 1
    n //= 2
```

### Answer
- 077

### Hints
- List the values that `n` takes. `//` rounds down.

### Explanation
`n` is 40, 20, 10, 5 and 2, and the loop stops at 1. The sum is 77. Although there are two nested loops, the total stays below ${2}\cdot40$, because each round costs half of the one before. Nested loops do not always mean quadratic time.

## How unusual is the newest value?
id: rolling_zscore
difficulty: medium
minutes: 9
concepts: rolling windows, standard deviation

For every full window of `width` consecutive values, compare the **last** value with the window. Return $(x-\mu)/\sigma$, where $\mu$ and $\sigma$ are the mean and the standard deviation of that window. Divide by `width` in the variance. If all values in the window are equal, return 0 for it.

For `xs=[1,1,4,4]` and `width=3`, the windows are `[1,1,4]` and `[1,4,4]`, so return `[1.4142135623730951, 0.7071067811865475]`. If no window fits, return an empty list.

### Starter
```python
def solve(xs, width):
    pass
```

### Solution
```python
def solve(xs, width):
    out = []
    for end in range(width, len(xs) + 1):
        w = xs[end - width:end]
        mean = sum(w) / width
        var = sum((v - mean) ** 2 for v in w) / width
        out.append(0 if max(w) == min(w) else (w[-1] - mean) / var ** 0.5)
    return out
```

### Tests
```python
solve([1,1,4,4],3) == [1.4142135623730951,0.7071067811865475]
solve([5,5,5,8],2) == [0, 0, 1.0]
solve([1,2],3) == []
solve([3,1,4,1,5,9,2,6],4) == [-0.9622504486493763, 1.2602520756252087, 1.4852968963237645, -0.722897396012249, 0.2]
solve([0.1,0.1,0.1,0.1],3) == [0, 0]
solve([2,7],1) == [0, 0]
```

### Hints
- A window that ends just before position `end` starts at `end - width`.
- Compare the largest and the smallest value to detect a constant window. Why is `var == 0` less safe?

### Editorial
The first window ends at position `width` and the last at `len(xs)`, so the range needs `+ 1`. Testing `var == 0` is risky: the mean of three values 0.1 is not exactly 0.1 in floating point, so the variance is tiny but not zero, and the result is a wild number instead of 0.

Each window costs `width` steps here. For long windows, keep running sums of $x$ and $x^2$ and use $\sigma^2=\overline{x^2}-\mu^2$. That is faster, but it subtracts two similar numbers and loses digits when the mean is large.

```python
def solve(xs, width):
    out = []
    for end in range(width, len(xs) + 1):
        w = xs[end - width:end]
        mean = sum(w) / width
        var = sum((v - mean) ** 2 for v in w) / width
        out.append(0 if max(w) == min(w) else (w[-1] - mean) / var ** 0.5)
    return out
```

## Share the rank on a tie
id: average_ranks
difficulty: medium
minutes: 9
concepts: ranking, ties

Return the rank of every value, with 1 for the smallest. Equal values share the average of the ranks that they cover together.

For `xs=[30,10,30,20]`, the two values 30 cover the ranks 3 and 4, so return `[3.5,1,3.5,2]`.

### Starter
```python
def solve(xs):
    pass
```

### Solution
```python
def solve(xs):
    order = sorted(range(len(xs)), key=xs.__getitem__)
    ranks = [0] * len(xs)
    start = 0
    while start < len(xs):
        end = start
        while end < len(xs) and xs[order[end]] == xs[order[start]]:
            end += 1
        for i in order[start:end]:
            ranks[i] = (start + 1 + end) / 2
        start = end
    return ranks
```

### Tests
```python
solve([30,10,30,20]) == [3.5,1,3.5,2]
solve([]) == []
solve([7,7,7]) == [2.0, 2.0, 2.0]
solve([2,1,2,1,2]) == [4.0, 1.5, 4.0, 1.5, 4.0]
solve([-1.5,0,3,-1.5,0,8]) == [1.5, 3.5, 5.0, 1.5, 3.5, 6.0]
solve([5]) == [1.0]
```

### Hints
- Sort the indices and walk over groups of equal values.
- A group at sorted positions `start` to `end - 1` covers the ranks `start + 1` to `end`. What is their average?

### Editorial
After sorting, equal values stand next to each other. A group in the positions `start` to `end - 1` covers the ranks `start + 1` to `end`, and the average of consecutive integers is the average of the first and the last. The result goes back to the original index, which is the step that is easy to forget.

Pearson correlation of such ranks is Spearman's correlation. The same ranks also give the area under the ROC curve with ties handled correctly, because each tied pair then counts one half.

```python
def solve(xs):
    order = sorted(range(len(xs)), key=xs.__getitem__)
    ranks = [0] * len(xs)
    start = 0
    while start < len(xs):
        end = start
        while end < len(xs) and xs[order[end]] == xs[order[start]]:
            end += 1
        for i in order[start:end]:
            ranks[i] = (start + 1 + end) / 2
        start = end
    return ranks
```

## The latest value you could have known
id: latest_reading
difficulty: medium
minutes: 9
concepts: time joins, leakage

A sensor stores readings as `[time, value]` pairs in any order. For each query time, return the value of the latest reading that is **not later** than the query. If there is none, return `None`. If several readings have the same time, the one that comes last in the list replaces the others.

For `readings=[[5,50],[1,10],[3,30]]` and `queries=[4,0,5]`, return `[30,None,50]`.

### Starter
```python
def solve(readings, queries):
    pass
```

### Solution
```python
from bisect import bisect_right

def solve(readings, queries):
    rows = sorted(readings, key=lambda r: r[0])
    times = [t for t, _ in rows]
    out = []
    for q in queries:
        i = bisect_right(times, q)
        out.append(rows[i - 1][1] if i else None)
    return out
```

### Tests
```python
solve([[5,50],[1,10],[3,30]],[4,0,5]) == [30,None,50]
solve([],[1,2]) == [None, None]
solve([[2,7],[2,3],[1,9]],[2,1,10]) == [3, 9, 3]
solve([[2,9],[2,1]],[2]) == [1]
solve([[4,0],[8,1]],[4,7,8,3]) == [0, 0, 1, None]
solve([[1,1]],[]) == []
```

### Hints
- Sort the readings by time only. What does a stable sort do with equal times?
- `bisect_right` counts the readings with a time up to and including the query.

### Editorial
Sort by time, then find the insertion point of each query. `bisect_right` puts the query after all equal times, so the reading just before it is the one you want. If you sort whole pairs instead of times, equal times are ordered by value and the wrong one wins.

This is an as-of join, `merge_asof` in pandas. It is the right tool for building training data from logs. Joining to the *nearest* reading may pick one from the future, and the model then looks better in validation than it can ever be in use.

```python
from bisect import bisect_right

def solve(readings, queries):
    rows = sorted(readings, key=lambda r: r[0])
    times = [t for t, _ in rows]
    out = []
    for q in queries:
        i = bisect_right(times, q)
        out.append(rows[i - 1][1] if i else None)
    return out
```

## Accumulate repeated indices
id: repeat_indices
difficulty: hard
minutes: 7
concepts: NumPy, indexing
placeholder: e.g. 007

Run this mentally. What is the final integer printed?

```python
import numpy as np
a = np.zeros(4, dtype=int)
idx = np.array([1, 1, 2, 1, 2])
a[idx] += 2
np.add.at(a, idx, np.arange(1, 6))
print(int(10 * a[1] + a[2]))
```

### Answer
- 100

### Hints
- Advanced indexing first gathers the selected values into a temporary array.
- `np.add.at` processes repeated indices one update at a time.

### Explanation
The buffered update writes 2 to both selected positions. The next operation adds 1, 2 and 4 at position 1, and 3 and 5 at position 2. The final values are 9 and 10, giving `10 × 9 + 10 = 100`.

## Map a view
id: extra_3_map_a_view
difficulty: hard
minutes: 6
concepts: NumPy
placeholder: e.g. 007

Run `x = np.arange(20).reshape(4,5)`, then `y = x.T[1::2]` and `y[:] = 0`. What is `x.sum()` now?

### Answer
- 114

### Hints
- A transpose and basic slice share memory.

### Explanation
Rows 1 and 3 of `x.T` are columns 1 and 3 of `x`. Both the transpose and the slice are views, so writing zeros into `y` erases those columns in `x`. They held ${3}4$ and ${4}2$, and ${190}-34-42=114$. With `x.T[[1, 3]]` the indexing would copy, and the sum would stay 190.

## Separate copies
id: extra_3_separate_copies
difficulty: hard
minutes: 6
concepts: NumPy
placeholder: e.g. 007

Run `x = np.arange(10)`, `a = x[::2]`, `b = x[[0,2,4,6,8]]`, `a += 1` and `b *= 2` in order. What is `x.sum() + b.sum()`?

### Answer
- 090

### Hints
- One selection is a view and the other is a copy.

### Explanation
`x[::2]` is a view, so `a += 1` adds 1 to five entries of `x` and its sum rises from 45 to 50. Indexing with a list made `b` a copy before that change, so it still held 0, 2, 4, 6 and 8, and doubles to a sum of 40. Together that is 90.

## Inspect byte strides
id: extra_3_inspect_byte_strides
difficulty: hard
minutes: 6
concepts: NumPy
placeholder: e.g. 007

A C-contiguous NumPy array of float64 values has shape (3, 4, 5). For `x.transpose(2,0,1)[:,::2,:]` what is the byte stride on axis 1?

### Answer
- 320

### Hints
- That axis was the original first axis.

### Explanation
The original strides are $(160,40,8)$ bytes. After the transpose, axis 1 is the old axis 0, with stride 160, and the slice `::2` doubles it to 320. No data moves in either step. NumPy only writes new shape and stride numbers.

## Find a different neighbor for every row
id: cosine_neighbors
difficulty: hard
minutes: 16
concepts: NumPy, cosine similarity, masking

A sensor produces a rectangular table `X` of finite real numbers. For each row, return the index of the **other** nonzero row with the greatest cosine similarity.

$$s(a,b)=\frac{a^\top b}{\|a\|_2\|b\|_2}$$

The norm is the square root of the sum of squares. A zero row has no direction. Return −1 for a zero query or when no eligible neighbor exists. Similarities may be negative. Among scores within `1e-10` of the maximum, return the smallest zero-based index.

Use NumPy. Aim for a vectorized solution with no Python loop over pairs. There are 1 to 500 rows, each with 1 to 50 entries in [−100, 100]. Nonzero rows have norm at least `1e-6`.

For `[[1, 0], [0, 0], [-2, 0]]`, return `[2, -1, 0]`.

### Starter
```python
import numpy as np

def solve(X):
    x = np.asarray(X, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(X):
    x = np.asarray(X, dtype=float)
    lengths = np.sqrt((x*x).sum(axis=1))
    valid = lengths > 0
    u = x / np.where(valid, lengths, 1)[:, None]
    scores = u @ u.T
    scores[:, np.logical_not(valid)] = -np.inf
    np.fill_diagonal(scores, -np.inf)
    best = scores.max(axis=1)
    winners = scores >= best[:, None] - 1e-10
    return np.where(valid & np.isfinite(best), winners.argmax(axis=1), -1).tolist()
```

### Tests
```python
solve([[1, 0], [0, 0], [-2, 0]]) == [2, -1, 0]
solve([[1, 1]]) == [-1]
solve([[0], [0], [0]]) == [-1, -1, -1]
solve([[1], [0]]) == [-1, -1]
solve([[1, 0], [2, 0], [3, 0], [0, 4]]) == [1, 0, 0, 0]
solve([[1, 0.00001], [1, 0], [1, 0]]) == [1, 0, 0]
solve([[2, 1], [-3, 2], [0, -1], [4, -2]]) == [3, 0, 3, 0]
```

### Hints
- Normalize the rows once. Pairwise dot products then give all the similarities.
- Set invalid columns and the diagonal to negative infinity. Check for an empty candidate set before accepting an index.

### Editorial
Normalize each nonzero row, then use `u @ u.T` to compute the full score matrix. Zero is a legitimate score, so use negative infinity to exclude candidates. Form a boolean mask of entries within tolerance of each maximum. The first true entry wins. Override invalid queries and empty candidate sets with −1.

This takes $O(n^2d)$ time and $O(n^2+nd)$ space for $n$ rows of width $d$.

## Solve word analogies
id: word_analogy
difficulty: hard
minutes: 25
concepts: embeddings, cosine similarity, NumPy
summary: Paris is to France as Rome is to what? Answer with vector arithmetic.

Word embeddings place words so that directions carry meaning. The step from “France” to “Paris” is close to the step from “Italy” to “Rome.” Build the function that uses this.

`words` is a list of distinct strings and `vectors` holds one nonzero vector per word. To answer “`a` is to `b` as `c` is to …”

1. Scale every vector to unit length.
2. Compute the target $\hat b-\hat a+\hat c$.
3. Return the word whose vector has the largest **cosine similarity** to the target. Never return `a`, `b` or `c`. On a tie within `1e-9`, return the word listed first.

Tests have at least four words, and `a`, `b` and `c` are all in the list. If the target is the zero vector, every similarity counts as 0.

### Starter
```python
import numpy as np

def solve(words, vectors, a, b, c):
    V = np.asarray(vectors, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(words, vectors, a, b, c):
    V = np.asarray(vectors, dtype=float)
    V = V / np.sqrt((V**2).sum(axis=1, keepdims=True))
    i, j, k = (words.index(w) for w in (a, b, c))
    scores = V @ (V[j] - V[i] + V[k])
    scores[[i, j, k]] = -np.inf
    return words[int(np.argmax(scores >= scores.max() - 1e-9))]
```

### Tests
```python
solve(["france","paris","italy","rome","pizza"], [[1,0,0],[1,1,0],[0,0,1],[0,1,1],[0,0.2,1]], "france", "paris", "italy") == "rome"
solve(["man","king","woman","queen","apple","crown"], [[1,0,0.1],[1,2,0.1],[0,0.1,1],[0,2,1],[3,0,-1],[0.4,2,0]], "man", "king", "woman") == "queen"
solve(["a","b","c","near","huge"], [[1,0],[0.9,0.1],[0,1],[0.05,1],[90,60]], "a", "b", "c") == "near"  # length must not matter
solve(["short","long","x","right","wrong"], [[0.1,0,0],[0,20,0],[0,0,1],[-1,1,1],[0,1,0]], "short", "long", "x") == "right"  # scale before adding
solve(["p","q","r","s"], [[1,0],[0,1],[-1,0],[0,-1]], "p", "q", "r") == "s"  # one candidate
solve(["d","t1","t2","p","q","r"], [[-1,0.5],[2,2],[1,1],[1,0],[0,1],[1,0.01]], "p", "q", "r") == "t1"  # tie
solve(["e","p","q","r"], [[0,1],[1,0],[2,0],[3,1]], "p", "q", "p") == "r"  # repeated word
```

### Hints
- Normalize the rows once with `keepdims=True`. After that, one matrix-vector product scores every word.
- The target's own length scales all scores equally. Does it change the winner?
- Without the exclusion rule the winner is usually `b` or `c`. Set those three scores to `-np.inf`.

### Editorial
With unit rows, `V @ target` is the cosine similarity times the target's length, the same factor for every word, so the order is unchanged. A single product replaces a loop over the vocabulary.

```python
V = V / np.sqrt((V**2).sum(axis=1, keepdims=True))
scores = V @ (V[j] - V[i] + V[k])
scores[[i, j, k]] = -np.inf
```

Skipping the first normalization lets long vectors dominate the target. Skipping the exclusion usually returns one of the question words, since the target starts from them.

## No loops, no shortcuts
id: no_loop_gradient
difficulty: hard
minutes: 30
concepts: NumPy, softmax, gradients, vectorization
summary: Write the gradient of a softmax classifier with pure array operations.

Contest graders like to take your favorite tools away. Compute the gradient of a softmax classifier **with NumPy only and without any loop**. The grader reads your code and rejects `for`, `while`, comprehensions, `map`, `np.vectorize`, `np.apply_along_axis` and any import except NumPy.

`X` has one example per row, shape `(n, d)`. `labels` holds `n` class numbers. `W` has shape `(d, k)`, one column per class. The scores are $Z=XW$, the probabilities $P$ are the softmax of each row of $Z$, and the loss is the mean of $-\ln P_{i,\text{label}_i}$ over the examples.

Return $\partial L/\partial W$ as a nested list of shape `(d, k)`. Scores can reach ±5,000, so a plain `np.exp(Z)` overflows.

For `X=[[2]]`, `labels=[0]` and `W=[[0, 0]]`, both probabilities are 0.5 and the answer is `[[-1, 1]]`.

### Starter
```python
import numpy as np

def solve(X, labels, W):
    X = np.asarray(X, dtype=float)
    W = np.asarray(W, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(X, labels, W):
    X = np.asarray(X, dtype=float)
    W = np.asarray(W, dtype=float)
    Z = X @ W
    P = np.exp(Z - Z.max(axis=1, keepdims=True))
    P /= P.sum(axis=1, keepdims=True)
    P[np.arange(len(P)), labels] -= 1
    return (X.T @ P / len(P)).tolist()
```

### Files
```python file=problem.py
import ast
import random
from pathlib import Path

import numpy as np

from gymkit.spec import Problem

LOOPS = (ast.For, ast.While, ast.AsyncFor, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
CALLS = {"map", "filter", "vectorize", "apply_along_axis", "apply_over_axes", "fromiter", "frompyfunc", "eval", "exec", "__import__"}


def check_source(source):
    for node in ast.walk(ast.parse(source)):
        line = getattr(node, "lineno", 0)
        assert not isinstance(node, LOOPS), f"line {line}: loops and comprehensions are not allowed here"
        if isinstance(node, ast.Import):
            bad = [a.name for a in node.names if a.name.split(".")[0] != "numpy"]
            assert not bad, f"line {line}: import only NumPy, not {bad[0]}"
        if isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] == "numpy", f"line {line}: import only NumPy, not {node.module}"
        name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
        assert name not in CALLS, f"line {line}: {name} is a loop in disguise"


def reference(X, labels, W):
    X, W = np.asarray(X, dtype=float), np.asarray(W, dtype=float)
    Z = X @ W
    P = np.exp(Z - Z.max(axis=1, keepdims=True))
    P /= P.sum(axis=1, keepdims=True)
    P[np.arange(len(P)), labels] -= 1
    return (X.T @ P / len(P)).tolist()


def cases():
    rng = random.Random(4)
    n, d, k = 7, 3, 4
    table = lambda r, c, s: [[round(rng.uniform(-s, s), 2) for _ in range(c)] for _ in range(r)]
    return [
        {"_name": "example", "X": [[2]], "labels": [0], "W": [[0, 0]]},
        {"_name": "two examples share a class", "X": [[1, 0], [0, 1]], "labels": [1, 1], "W": [[0, 0], [0, 0]]},
        {"_name": "huge scores", "X": [[1], [-1]], "labels": [0, 0], "W": [[5000, 4999]]},
        {"_name": "random batch", "X": table(n, d, 2), "labels": [rng.randrange(k) for _ in range(n)], "W": table(d, k, 1)},
        {"_name": "one class", "X": [[3, 1]], "labels": [0], "W": [[2], [5]]},
    ]


def call(module, args):
    check_source(Path(module.__file__).read_text())
    return module.solve(*args)


def build():
    return Problem(slug="no_loop_gradient", title="No loops, no shortcuts", difficulty="hard",
                   summary="softmax gradient without loops", params=["X", "labels", "W"],
                   reference=reference, functional_cases=cases, call=call)
```

### Hints
- For one example, the gradient with respect to the scores is $P-\text{one-hot}$. Which array operation subtracts 1 at one column per row?
- Subtract each row's maximum before you exponentiate.
- An example contributes the outer product of its features and its score gradient. Summing outer products over rows is a matrix product.

### Editorial
For each row the slope of the loss with respect to the scores is $P_i-e_{\text{label}_i}$. The weight $W_{jc}$ multiplies feature $j$, so its gradient is the mean over examples of $X_{ij}(P-Y)_{ic}$, which is $X^\top(P-Y)/n$.

```python
P = np.exp(Z - Z.max(axis=1, keepdims=True))
P /= P.sum(axis=1, keepdims=True)
P[np.arange(len(P)), labels] -= 1
return (X.T @ P / len(P)).tolist()
```

Check two things on any answer. Each row of the result sums to zero, because raising all scores together changes nothing. The shape matches `W`.

# Machine learning
boss: knn_contest
Choose a validation strategy, compare classifiers and find structure in unlabeled data.

## How to trust a prediction
id: ml_lesson
minutes: 7
concepts: validation, classification, F1, leakage
summary: Choose what to hold out and count the two ways a detector can fail.

A birdwatcher records several calls from each bird. A classifier uses measurements of a clip to predict a category, such as “robin.” We have a correct label for every training clip. Learning from labeled examples is **supervised learning**.

How could a classifier get a high score without learning much about robins? If it hears the same bird in training and validation, it might recognize the individual or the background sounds.

<figure class="diagram">
<svg role="img" aria-label="Two clips each from birds A, B and C. A random clip split repeats birds B and C in both sets. A grouped split reserves both clips from bird C." viewBox="0 0 340 183" width="520" text-anchor="middle">
<text class="d-text d-bold" x="170" y="18">Split by clip</text>
<text class="d-text" x="47" y="46">Train</text>
<text class="d-text" x="47" y="77">Validate</text>
<rect class="d-a" x="96" y="28" width="54" height="25" rx="5"/><text class="d-text d-bold" x="123" y="45">A1</text>
<rect class="d-a" x="156" y="28" width="54" height="25" rx="5"/><text class="d-text d-bold" x="183" y="45">A2</text>
<rect class="d-b" x="216" y="28" width="54" height="25" rx="5"/><text class="d-text d-bold" x="243" y="45">B1</text>
<rect class="d-c" x="276" y="28" width="54" height="25" rx="5"/><text class="d-text d-bold" x="303" y="45">C1</text>
<rect class="d-b" x="96" y="59" width="54" height="25" rx="5"/><text class="d-text d-bold" x="123" y="76">B2</text>
<rect class="d-c" x="156" y="59" width="54" height="25" rx="5"/><text class="d-text d-bold" x="183" y="76">C2</text>
<path class="d-line" d="M8 92H332"/>
<text class="d-text d-bold" x="170" y="112">Split by bird</text>
<text class="d-text" x="47" y="137">Train</text>
<text class="d-text" x="47" y="168">Validate</text>
<rect class="d-a" x="96" y="120" width="54" height="25" rx="5"/><text class="d-text d-bold" x="123" y="137">A1</text>
<rect class="d-a" x="156" y="120" width="54" height="25" rx="5"/><text class="d-text d-bold" x="183" y="137">A2</text>
<rect class="d-b" x="216" y="120" width="54" height="25" rx="5"/><text class="d-text d-bold" x="243" y="137">B1</text>
<rect class="d-b" x="276" y="120" width="54" height="25" rx="5"/><text class="d-text d-bold" x="303" y="137">B2</text>
<rect class="d-c" x="96" y="151" width="54" height="25" rx="5"/><text class="d-text d-bold" x="123" y="168">C1</text>
<rect class="d-c" x="156" y="151" width="54" height="25" rx="5"/><text class="d-text d-bold" x="183" y="168">C2</text>
</svg>
<figcaption>Letters identify birds. Numbers identify clips. The top split repeats B and C across both sets. The bottom split tests on an entirely new bird.</figcaption>
</figure>

**Training data** fit the model. **Validation data** help choose settings. Keep a final **test set** untouched until those choices are fixed. Information crossing these boundaries can make a result look too good. This is called **leakage**.

In **cross-validation**, divide the available training data into groups called folds. Hold out one fold, train on the others, and repeat until each fold has been held out once. Average the scores. For the bird problem, keep all clips of one bird in the same fold. Fit any scaling step again inside each training split.

#### What did the detector miss?

A detector says “robin” for ten clips. Eight really are robins. Another twelve robins go undetected. Use **positive** to mean robin.

| Actual label | Says robin | Says other |
| --- | --- | --- |
| Robin | 8 true positives | 12 false negatives |
| Other | 2 false positives | 78 true negatives |

- **Accuracy** asks how often either label was correct. The diagonal gives 86 out of 100.
- **Precision** asks how many alerts were right. Divide 8 by 10 to get 80%.
- **Recall** asks how many real robins were found. Divide 8 by 20 to get 40%.

**F1** combines precision and recall. Call the three relevant counts TP, FP and FN using the initials above.

$$F_1=\frac{2\,TP}{2\,TP+FP+FN}=\frac{16}{30}\approx0.53$$

**Try it.** What would the accuracy and recall be for a detector that always says “other”?

<details><summary>Check your reasoning</summary>

It gets 80 of 100 clips right, but finds zero of the 20 robins. That is 80% accuracy and 0% recall. A high accuracy alone can hide a useless detector.

</details>

## Count the missed calls
id: recall_check
difficulty: easy
minutes: 2
concepts: recall
placeholder: e.g. 007

A bird detector finds 18 of the 24 robin calls in a recording. It also raises six false alarms. What is its recall as a whole percentage?

### Answer
- 075

### Hints
- Recall starts with all actual robin calls.

### Explanation
The detector found 18 out of 24 calls, or 75%. False alarms affect precision. They do not change the number of real robin calls.

## Find structure without labels
id: unsupervised
minutes: 8
concepts: k-means, PCA, covariance
summary: Move cluster centers and see why a diagonal can capture more variation than either axis.

In **unsupervised learning**, you look for structure without a correct label for each example. Consider two different questions about a set of points.

#### Which points belong together?

**K-means** divides points into $k$ groups. Start with $k$ centers. Assign each point to the nearest center and move each center to its group's average. Repeat until the assignments settle.

Try the numbers 1, 3, 7 and 9 with centers 0 and 8. The halfway point is 4. The first pair goes left and the second goes right. The new centers are 2 and 8. Their midpoint is now 5, so the groups stay the same.

#### Can one number describe two measurements?

Consider two features that tend to increase together. Subtract each feature’s mean to center the data at zero. **Principal component analysis (PCA)** finds the direction that captures the greatest variance when the points are projected onto a line.

<figure class="diagram">
<svg role="img" aria-label="Five centered points lie near an upward diagonal. A dashed perpendicular shows the shortest path from a point to the diagonal." viewBox="0 0 340 207" width="520" text-anchor="middle">
<path class="d-line" d="M70 102H270 M170 9V195"/>
<text class="d-text" x="295" y="106">Feature 1</text>
<text class="d-text" x="205" y="15">Feature 2</text>
<path class="d-line" d="M85 187L255 17"/>
<path class="d-line d-dash" d="M108 136L122 150 M136 164L122 150 M204 40L218 54 M232 68L218 54"/>
<circle class="d-a" cx="108" cy="136" r="5"/>
<circle class="d-a" cx="232" cy="68" r="5"/>
<circle class="d-a" cx="204" cy="40" r="5"/>
<circle class="d-a" cx="136" cy="164" r="5"/>
<circle class="d-a" cx="170" cy="102" r="5"/>
<text class="d-text d-bold" x="67" y="34">First direction</text>
<path class="d-line" d="M103 41L191 78M188 73L191 78L185 79"/>
<text class="d-text" x="260" y="156">Perpendicular</text>
<text class="d-text" x="260" y="172">distance</text>
<path class="d-line" d="M267 140L222 65M222 71L222 65L227 68"/>
</svg>
<figcaption>Imagine shining light straight toward the diagonal. Each point casts a shadow on the line. The location of that shadow is its new one-number description.</figcaption>
</figure>

**Variance** measures spread using squared distances from a mean. **Covariance** measures whether two features rise and fall together. For centered data, average the pairwise products. A positive value favors the upward diagonal.

Take a covariance matrix with 4 on the diagonal and 2 elsewhere. Each feature contributes 4 units of variance. The total is 8. Multiply the matrix by $(1,1)$ and you get $(6,6)$. Multiply by $(1,-1)$ and you get $(2,-2)$. The eigenvalues are 6 and 2. The first direction therefore explains ${6}/8=75\%$ of the variance.

**Try it.** If you reverse the arrow along the first direction, does the fraction of variance change?

<details><summary>Check your reasoning</summary>

No. The projected numbers change sign. Their squared distances, and hence the explained variance, stay the same.

</details>

<details><summary>Go deeper · Compute PCA with NumPy</summary>

Build a covariance matrix from centered columns. The transpose `Z.T` turns each column into a row, so each cell in `Z.T @ Z` is a sum of products. Here we divide by the population size. The symmetric matrix solver `eigh` returns eigenvalues in increasing order, with eigenvectors in matching columns.

```python
import numpy as np
X = np.array([[1., 2.], [2., 1.], [4., 5.], [5., 4.]])
Z = X - X.mean(axis=0)
cov = Z.T @ Z / len(Z)
values, directions = np.linalg.eigh(cov)
print(values)                    # [0.5 4.5]
print(values[-1] / values.sum()) # 0.9
print(Z @ directions[:, -1])     # one number per row
```

</details>

## When are labels missing?
id: choose_task
difficulty: easy
minutes: 2
concepts: unsupervised learning

Which task can you do with only the measurements for each flower and no known species labels?

### Choices
- [ ] Predict the correct species using a labeled training set.
- [ ] Measure classification accuracy against the true species.
- [x] Cluster the flowers by petal length and width.
- [ ] Calculate recall for each species.
- [ ] Train a decision tree to predict the species.

### Hints
- Which task can discover groups before you know their names?

### Explanation
Clustering uses similarities between measurements. The discovered groups may or may not line up with the species.

## Choose a model for the job
id: choose_model
minutes: 7
concepts: kNN, model selection, bias and variance
summary: Compare a local vote with a fitted rule and test a model in Colab.

A model that estimates a continuous value performs **regression**. Predicting a category such as a bird species is **classification**. One way to classify is to find the $k$ closest labeled examples and let them vote. This is **k-nearest neighbors**, or kNN.

<figure class="diagram">
<svg role="img" aria-label="A query at 5 is closest to a B at 4 but its three nearest neighbors at 3, 4 and 7 contain two A points." viewBox="0 0 340 148" width="520" text-anchor="middle">
<text class="d-text d-bold" x="169" y="17">Three nearest neighbors</text>
<rect class="d-fill" x="94" y="26" width="156" height="66" rx="5"/>
<path class="d-line" d="M20 70H322"/>
<text class="d-text d-bold" x="50" y="48">B</text>
<circle class="d-b" cx="50" cy="70" r="6"/>
<text class="d-text d-bold" x="110" y="48">A</text>
<circle class="d-a" cx="110" cy="70" r="6"/>
<text class="d-text d-bold" x="140" y="48">B</text>
<circle class="d-b" cx="140" cy="70" r="6"/>
<text class="d-text d-bold" x="230" y="48">A</text>
<circle class="d-a" cx="230" cy="70" r="6"/>
<text class="d-text d-bold" x="290" y="48">B</text>
<circle class="d-b" cx="290" cy="70" r="6"/>
<text class="d-text" x="20" y="109">0</text>
<text class="d-text" x="50" y="109">1</text>
<text class="d-text" x="80" y="109">2</text>
<text class="d-text" x="110" y="109">3</text>
<text class="d-text" x="140" y="109">4</text>
<text class="d-text" x="170" y="109">5</text>
<text class="d-text" x="200" y="109">6</text>
<text class="d-text" x="230" y="109">7</text>
<text class="d-text" x="260" y="109">8</text>
<text class="d-text" x="290" y="109">9</text>
<rect class="d-c" x="157" y="55" width="26" height="29" rx="5"/><text class="d-text d-bold" x="170" y="74">?</text>
<text class="d-text d-bold" x="170" y="137">New example at 5</text>
</svg>
<figcaption>The single closest point votes B. With three neighbors, A wins two votes to one. Both points at distance two are included.</figcaption>
</figure>

For two features, use the Pythagorean theorem. From $(1,2)$ to $(4,6)$ the differences are 3 and 4. The distance is $\sqrt{3^2+4^2}=5$. Comparing the squared distances gives the same ordering and saves a square root.

#### What do other models learn?

- **Linear regression** fits a weighted sum plus a bias by reducing squared error.
- **Logistic regression** turns a weighted sum into a probability with an S-shaped function. A zero score becomes 0.5. A large positive score approaches probability 1.
- A **support vector machine** looks for a boundary with a wide gap between the closest examples of the two classes. A soft margin allows some mistakes.
- A **decision tree** asks a sequence of questions such as “Is the pitch above 500 Hz?” A random forest combines many trees trained with some randomness to reduce sensitivity to individual examples.

A rigid rule can miss a real pattern even with lots of data. That is **high bias**. A model whose predictions change drastically when you replace a few training examples has **high variance**. Compare training and validation scores as you adjust model complexity.

**Try it.** You have 99% training accuracy and 64% validation accuracy with one neighbor. What would you try next?

<details><summary>Check your reasoning</summary>

This gap suggests overfitting. Compare several larger values of k on the same validation splits. A larger neighborhood can reduce sensitivity to noise. If k gets too large, the majority class may win almost everywhere.

</details>

<details><summary>Try it in Colab · Compare three settings</summary>

The flower dataset comes with scikit-learn. Each row contains four measurements. Each label is one of three flower species. Here rows are treated as independent. The pipeline fits its scaler on the training rows of each fold.

```python
from sklearn.datasets import load_iris
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_iris(return_X_y=True)
for k in [1, 5, 25]:
    model = make_pipeline(StandardScaler(),
                          KNeighborsClassifier(k))
    scores = cross_val_score(model, X, y, cv=5)
    print(k, scores, scores.mean())
```

Look at the five individual scores too. Does the same setting win in every fold?

</details>

## Why some weights become exactly zero
id: regularize_lesson
minutes: 8
concepts: L1, L2, regularization, bias and variance
summary: Compare two penalties on a single weight, then use them to fight overfitting.

A model with 1,000 features and 100 examples can fit its training data perfectly and still fail on new data. A **penalty** on the size of the weights limits that freedom. The two standard choices behave very differently.

#### One weight, two penalties

Suppose the data alone want $w=4$, so the error is $(w-4)^2$.

- **L2 (ridge)** adds $\lambda w^2$. Setting the slope ${2}(w-4)+2\lambda w$ to zero gives $w=4/(1+\lambda)$. It shrinks, but never reaches zero.
- **L1 (lasso)** adds $\lambda|w|$. For positive $w$ the slope is ${2}(w-4)+\lambda$, giving $w=4-\lambda/2$. Once $\lambda$ reaches 8, the best choice is exactly $w=0$.

<figure class="diagram">
<svg role="img" aria-label="As the penalty grows from 0 to 10, the L1 weight falls in a straight line and stays at zero from 8. The L2 weight curves toward zero without reaching it." viewBox="0 0 340 170" width="520" text-anchor="middle">
<path class="d-line" d="M40 20V130H320"/>
<path class="d-line" d="M40 30L256 130H310" stroke-width="3"/>
<polyline class="d-line" points="40,30 53.5,63.3 67,80 94,96.7 121,105 148,110 175,113.3 202,115.7 229,117.5 256,118.9 283,120 310,120.9" stroke-dasharray="5 4"/>
<text class="d-text d-bold" x="190" y="84">L1</text>
<text class="d-text d-bold" x="292" y="112">L2</text>
<text class="d-text" x="24" y="35">4</text>
<text class="d-text" x="24" y="134">0</text>
<text class="d-text" x="256" y="147">8</text>
<text class="d-text" x="180" y="164">Penalty strength λ</text>
</svg>
<figcaption>L1 pulls with the same force however small the weight is, so it can push the weight all the way to zero. The L2 pull fades as the weight shrinks.</figcaption>
</figure>

With many features, L1 therefore keeps a few and drops the rest. The result is called **sparse**. L2 keeps all of them small.

#### What the penalty trades away

A strong penalty makes the model rigid. It may miss real patterns, which raises **bias**. In exchange its predictions change less when the training data change, which lowers **variance**. With no penalty it is the other way around. Validation data tell you where to stop. In the same way, a larger $k$ in kNN or a shallower tree raises bias and lowers variance.

#### Seeing is not measuring

**t-SNE** and **UMAP** squeeze many features into a two-dimensional picture by keeping near neighbors close. They are good for spotting groups. The gaps between groups and the sizes of the groups can be artifacts of the settings, so do not read them as distances. Unlike PCA, the axes have no simple meaning.

**Try it.** Two weights want the values 4 and 1. With an L1 penalty of $\lambda=3$ on each, what do they become?

<details><summary>Check your reasoning</summary>

The first becomes ${4}-1.5=2.5$. The second would become −0.5, but past zero the pull changes direction, so it stops at 0. The weak feature is gone and the strong one stays.

</details>

## Read the gap
id: read_the_gap
difficulty: easy
minutes: 3
concepts: bias and variance, overfitting
summary: Diagnose a tree that aced the homework and failed the test.

A decision tree of depth 20 scores 99% on its training data and 64% on validation data. Which change is the most sensible next experiment?

### Choices
- [ ] Grow the tree to depth 40 to reduce its bias.
- [x] Try depths such as 3, 5 and 8, which raises bias but lowers variance.
- [ ] Report 99%, since more data went into it.
- [ ] Add the validation rows to the training data and keep the 99%.
- [ ] Remove the validation set because it disagrees.

### Hints
- The model already fits its training data. What does the 35-point gap tell you?

### Explanation
A large gap means high variance. The tree has memorized details that do not carry over. A shallower tree is less flexible. Comparing several depths on validation data shows where the trade-off is best.

## Same subject, different day
id: grouped_split
difficulty: medium
minutes: 3
concepts: cross-validation, leakage
summary: Design an evaluation for new subjects.

A watch records many walks for each of 80 people. Your model must recognize activities for people it has never seen. Which evaluation best estimates that performance?

### Choices
- [ ] Randomly shuffle the individual sensor readings into folds.
- [x] Split by person, fitting the scaler only on training people within each fold.
- [ ] Train on each person's first walks and validate on their last walks.
- [ ] Fit PCA on all walks before grouping folds by person.
- [ ] Use the test set to select the best tree depth and report that same test score.

### Hints
- What information would you have about a new wearer at training time?

### Explanation
Holding out whole people prevents the model from recognizing a familiar wearer. Even unsupervised transformations like PCA must be fitted inside each training fold to keep held-out measurements out of training.

## Recover the F1 score
id: f1_score
difficulty: medium
minutes: 3
placeholder: e.g. 007
concepts: precision, recall, F1
summary: Combine missed detections and false alarms.

A classifier has 24 true positives, 8 false positives and 4 false negatives. What is 100 times its F1 score?

### Answer
- 080

### Hints
- F1 is the harmonic mean of precision and recall.
- Use $F_1=2TP/(2TP+FP+FN)$.

### Explanation
The numerator is 48 and the denominator is 60. The result is 0.8, so the answer is 80. True negatives play no role in F1.

## One k-means iteration
id: cluster_update
difficulty: medium
minutes: 3
placeholder: e.g. 007
concepts: k-means
summary: Perform an assignment and a center update by hand.

The points are `[0, 2, 4, 10, 14]` on a line. Initial centers are 0 and 12. Assign by Euclidean distance, then recompute both centers once. What is the distance between the new centers?

### Answer
- 010

### Hints
- Locate the midpoint between the original centers first.

### Explanation
The boundary lies halfway between the centers, at 6. The points 0, 2 and 4 have mean 2, and 10 and 14 have mean 12, so the new centers are 10 apart. The next round would assign the points in the same way, so k-means has converged.

## Which axis explains the most?
id: pca_variance
difficulty: medium
minutes: 3
concepts: PCA, eigenvalues
summary: Read explained variance from a covariance matrix.

A centered dataset has covariance matrix $\begin{pmatrix}5&3\\3&5\end{pmatrix}$. What fraction of the total variance is explained by its first principal component?

### Choices
- [ ] 20%
- [ ] 50%
- [ ] 60%
- [x] 80%
- [ ] 100%

### Hints
- Try the vectors $(1,1)$ and $(1,-1)$.
- Divide the larger eigenvalue by the trace.

### Explanation
The two eigenvalues are 8 and 2. Their sum is the total variance. Projecting onto the unit vector along $(1,1)$ retains ${8}/(8+2)=0.8$.

## Is setting B really better?
id: paired_folds
difficulty: medium
minutes: 3
concepts: cross-validation, paired comparison
placeholder: e.g. 007

Two settings are tested on the same five folds. Setting A scores 70, 81, 64, 75 and 60 percent, and setting B scores 74, 83, 70, 77 and 66. Take the five differences B − A. Divide their mean by its standard error, which is the sample standard deviation (dividing by $n-1$) over $\sqrt n$. What is the square of this number?

### Answer
- 020

### Hints
- Work only with the differences. The large spread between folds then disappears.

### Explanation
The differences are 4, 2, 6, 2 and 6, with mean 4. Their squared deviations add up to 16, so the sample variance is ${1}6/4=4$. The squared standard error is ${4}/5$, and ${4}^2/(4/5)=20$. The mean lead is about 4.5 standard errors. Compared fold by fold B wins every time, although A's best fold beats most of B's.

## Classify by nearest neighbors
id: nearest_vote
difficulty: medium
minutes: 12
concepts: kNN, distances, Python
summary: Implement deterministic neighbor selection and tie breaking.

`train` contains rows of real features, `labels` holds one nonnegative integer class per row, and `queries` has the same feature width. For each query, take the `k` closest training rows by Euclidean distance. Equal distances favor the **earlier training row**. Return the most frequent class among those neighbors, choosing the **smaller label** on a vote tie.

Return a list in query order. Assume ${1}\le k\le n$ and at most 200 training rows. For `train=[[0], [2]]`, `labels=[9, 1]` and `queries=[[1]]`, the result is `[9]` for `k=1` and `[1]` for `k=2`.

### Starter
```python
from collections import Counter

def solve(train, labels, queries, k):
    pass
```

### Solution
```python
from collections import Counter

def solve(train, labels, queries, k):
    result = []
    for q in queries:
        distances = [sum((x-y)**2 for x, y in zip(row, q)) for row in train]
        nearest = sorted(range(len(train)), key=distances.__getitem__)[:k]
        votes = Counter(labels[i] for i in nearest)
        result.append(min(votes, key=lambda label: (-votes[label], label)))
    return result
```

### Tests
```python
solve([[0], [2]], [9, 1], [[1]], 1) == [9]
solve([[0], [2]], [9, 1], [[1]], 2) == [1]
solve([[0, 0], [1, 3], [1, 2], [2, 4]], [5, 2, 5, 2], [[0, 1], [2, 5]], 3) == [5, 2]
solve([[1], [1], [1]], [3, 2, 1], [[1]], 2) == [2]
solve([[0]], [3], [], 1) == []
solve([[3, 0], [2, 2]], [4, 7], [[0, 0]], 1) == [7]
```

### Hints
- A square root preserves the ordering. Sort pairs of squared distance and row index.
- After counting votes, minimize `(-count, label)`.

### Editorial
The two ties happen at different stages. Sorting `(distance_squared, index)` first keeps the correct neighbors, even when labels disagree. With the chosen indices `ids`, use

```python
votes = Counter(labels[i] for i in ids)
winner = min(votes, key=lambda y: (-votes[y], y))
```

Sorting by label during distance selection would fail the first example. With $n$ rows and $d$ features, each query takes $O(nd+n\log n)$ time and $O(n)$ extra space.

## Move the threshold
id: curve_lesson
difficulty: medium
minutes: 8
concepts: thresholds, ROC, AUC, expected cost
summary: Turn scores into decisions and judge a ranking without choosing a threshold.

A classifier usually returns a score, not a decision. You choose the threshold. Here are five examples, sorted by score.

| Score | 0.9 | 0.8 | 0.7 | 0.4 | 0.3 |
| --- | --- | --- | --- | --- | --- |
| True label | 1 | 0 | 1 | 1 | 0 |

Predict positive for scores of at least $t$ and lower $t$ step by step. Each step flags one more example, so you only update two counts.

| Threshold | Hits | False alarms | F1 | Cost |
| --- | --- | --- | --- | --- |
| 0.9 | 1 | 0 | 0.50 | 10 |
| 0.8 | 1 | 1 | 0.40 | 12 |
| 0.7 | 2 | 1 | 0.67 | 7 |
| 0.4 | 3 | 1 | 0.86 | 2 |
| 0.3 | 3 | 2 | 0.75 | 4 |

The last column charges 5 for a missed positive and 2 for a false alarm. Other prices can move the best threshold, even though the model stays the same.

#### Judge the ranking itself

The **true positive rate** is the share of positives you flag, which is recall. The **false positive rate** is the share of negatives you flag. Plot one against the other for all thresholds and you get the **ROC curve**.

<figure class="diagram">
<svg role="img" aria-label="ROC staircase through (0, 1/3), (1/2, 1/3), (1/2, 1) and (1, 1). The area below it is two thirds." viewBox="0 0 340 190" width="520" text-anchor="middle">
<rect class="d-a" x="110" y="110" width="65" height="45"/>
<rect class="d-a" x="175" y="20" width="65" height="135"/>
<path class="d-line" d="M110 20V155H250"/>
<path d="M110 155V110H175V20H240" fill="none" stroke="var(--text)" stroke-width="2.5"/>
<text class="d-text d-bold" x="142" y="137">1/6</text>
<text class="d-text d-bold" x="207" y="92">1/2</text>
<text class="d-text" x="175" y="178">false positive rate</text>
<text class="d-text" x="58" y="84">true</text><text class="d-text" x="58" y="100">positive rate</text>
</svg>
<figcaption>Go up for a positive and right for a negative. The area under the staircase is 1/6 + 1/2 = 2/3.</figcaption>
</figure>

The area under the curve, **AUC**, has a simple meaning. Pick a random positive and a random negative. AUC is the chance that the positive has the higher score, where a tie counts one half. The example has ${3}\cdot2=6$ pairs. The scores 0.9, 0.7 and 0.4 win 2, 1 and 1 of them, so AUC is 4/6. Counting pairs is faster than drawing.

AUC compares positives only with negatives, so it stays the same when negatives become ten times as common. Precision does not. For a rare class, look at precision too.

**Try it.** A broken model gives every example the score 0.5. What are its AUC and its best accuracy on our five examples?

<details><summary>Check your reasoning</summary>

Every pair is a tie, so AUC is 0.5, as bad as guessing. Its best accuracy is still 60%, because calling everything positive is right three times out of five.

</details>

## F1 for both classes
id: macro_f1
difficulty: medium
minutes: 3
concepts: F1, macro average
placeholder: e.g. 007

A classifier is tested on 150 examples. It finds 30 of the 60 positives and raises 10 false alarms. What is the macro F1 score in percent? Macro F1 is the plain average of the F1 score of each class.

### Answer
- 070

### Hints
- Compute F1 twice. In the second round, the negatives play the role of the positives.

### Explanation
For the positives, $TP=30$, $FP=10$ and $FN=30$, so $F_1=\frac{60}{60+10+30}=0.6$. For the negatives, 80 are correct, 30 missed positives are false alarms and 10 are missed, so $F_1=\frac{160}{160+30+10}=0.8$. The average is 70%. Accuracy is 73%. Macro F1 gives the small class the same weight as the large one.

## A penalty with a corner
id: lasso_corner
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: L1 regularization, optimization
summary: One weight survives the L1 penalty and the other does not.

Minimize $(u-7)^2+(v-2)^2+6\left(|u|+|v|\right)$ over real $u$ and $v$. What is the smallest value?

### Answer
- 037

### Hints
- The two variables do not interact. Minimize each part by itself, and check what happens at zero.

### Explanation
For $u$ the slope ${2}(u-7)+6$ is zero at $u=4$, which costs ${9}+24=33$. For $v$ the same step would give −1, but the pull changes direction at zero, so the best is $v=0$ with cost 4. The total is 37.

## Three models by hand
id: model_math_lesson
difficulty: medium
minutes: 9
concepts: logistic regression, decision tree, SVM, scikit-learn
summary: Compute what a logistic model, a tree and a support vector machine optimize.

You know what these models are for. Contest questions ask what they compute.

#### Logistic regression adds up odds

A probability $p$ has the **odds** $p/(1-p)$. Logistic regression says that the logarithm of the odds is a weighted sum, $\ln\frac{p}{1-p}=w^\top x+b$. Raising feature $j$ by one therefore **multiplies the odds** by $e^{w_j}$.

Suppose $p=0.2$, so the odds are 1 to 4. A weight is $\ln2$, and you raise its feature by 3. The odds grow by the factor ${2}^3=8$ and become 2 to 1. The new probability is ${2}/3$. It did not grow eightfold.

#### A tree tries every cut

A group in which a share $p$ of the labels is 1 has the **Gini impurity** ${2}p(1-p)$. It is 0 for a pure group and at most one half. To score a cut, average the impurity of both sides, weighted by their sizes.

Sort eight examples by one feature and read the labels `0 0 0 1 1 1 1 0`. Cutting after the third gives a pure left side and a right side with $p=4/5$, so the score is $\frac58\cdot2\cdot\frac45\cdot\frac15=0.2$. Cutting in the middle gives $p=\frac14$ and $p=\frac34$, and a score of 0.375. The tree takes the first cut. Only the order of the feature values matters, so rescaling a feature does not change a tree.

#### A support vector machine ignores easy examples

Write the labels as $y=\pm1$ and call the score $s$. The **hinge loss** is $\max(0,1-ys)$.

<figure class="diagram">
<svg role="img" aria-label="Hinge loss over the margin y times s. It falls in a straight line and is zero from margin 1 on." viewBox="0 0 340 160" width="520" text-anchor="middle">
<path class="d-line" d="M30 130H310M130 140V14"/>
<path d="M50 20L190 130H305" fill="none" stroke="var(--d-a-ink)" stroke-width="3"/>
<circle class="d-c" cx="82" cy="45" r="5"/><circle class="d-b" cx="162" cy="108" r="5"/><circle class="d-a" cx="250" cy="130" r="5"/>
<text class="d-text" x="58" y="64">wrong</text>
<text class="d-text" x="216" y="100">right, but close</text>
<text class="d-text" x="250" y="118">safe</text>
<text class="d-text" x="130" y="154">0</text><text class="d-text" x="190" y="148">1</text>
<text class="d-text d-bold" x="292" y="148">y · s</text>
</svg>
<figcaption>From a margin of 1 on, the loss and its slope are zero. Such a point no longer influences the boundary.</figcaption>
</figure>

Below a margin of 1, the gradient with respect to $w$ is $-yx$. A penalty on $\|w\|^2$ keeps the scores from growing just to reach the margin.

#### The same models in scikit-learn

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=0)
pipe = make_pipeline(StandardScaler(), SVC(kernel="linear"))
search = GridSearchCV(pipe, {"svc__C": [0.01, 0.1, 1]}, cv=5)
search.fit(X_train, y_train)
print(search.best_params_, search.score(X_test, y_test))
```

`fit` learns from data, `transform` applies what was learned, and `fit_transform` does both. Because the scaler is part of the pipeline, every fold fits its own scaler on its own training rows.

**Try it.** How many support vector machines does this program train?

<details><summary>Check your reasoning</summary>

It tries three settings in five folds each, which makes 15. Then `GridSearchCV` trains the best setting once more on all training rows. That is 16.

</details>

## Three weak judges
id: majority_vote
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: ensembles, probability
summary: Why does a vote beat its members?

Three classifiers are each right 80% of the time, and their mistakes are independent. You take the majority vote on a yes-or-no question. What is its accuracy in percent, rounded to the nearest integer?

### Answer
- 090

### Hints
- The vote is right when all three are right or exactly two are.

### Explanation
All three are right with probability 0.512. Exactly two are right with probability ${3}\cdot0.8^2\cdot0.2=0.384$. The sum is 0.896. A random forest aims for this effect. Real trees make related mistakes, so the gain is smaller, and that is why the forest randomizes rows and features.

## Predicting a coin flip
id: coin_flip_leak
difficulty: medium
minutes: 3
concepts: leakage, feature selection, cross-validation
summary: A model reaches 88% on labels that contain no information.

A student gives 100 patients random labels by flipping a fair coin and records 10,000 columns of random noise. They keep the 20 columns that correlate best with the labels over **all 100 patients**, then run five-fold cross-validation on those columns and measure 88% accuracy. What should they expect on new patients?

### Choices
- [ ] About 88%, because cross-validation holds out data.
- [ ] About 80%, since each fold trains on four fifths of the patients.
- [ ] About 100%, once the model is refit on all patients.
- [x] About 50%, because choosing the columns already used the held-out labels.
- [ ] About 12%, because the relation reverses.

### Hints
- Which step saw the labels of the held-out patients?

### Explanation
Among 10,000 noise columns, some match 100 coin flips by luck, and the selection step finds them using every patient. The folds then test on labels that already influenced the features. Choose features inside each training fold and the score falls to about 50%.

## Where should the tree cut?
id: gini_cut
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: decision tree, Gini impurity
summary: Test the promising cuts, not all of them.

Eight examples are sorted by one feature, and their labels read `1 1 1 0 1 0 0 0`. A tree places one cut between two neighbors. A side whose fraction of ones is $p$ has impurity ${2}p(1-p)$, and the cut's score is the average of both sides weighted by their sizes. What is **100 times** the lowest score?

### Answer
- 020

### Hints
- A good cut leaves one side pure. Two cuts do that well. Compare them with a cut in the middle.

### Explanation
Cutting after the third example leaves a pure left side and one 1 among five on the right. The score is $\frac58\cdot2\cdot\frac15\cdot\frac45=0.2$. Cutting after the fifth gives the same by symmetry. The middle cut scores ${2}\cdot\frac34\cdot\frac14=0.375$.

## Stuck in a bad clustering
id: kmeans_stuck
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: k-means, local minimum
summary: K-means stops, but it is not done.

Four points sit at the corners of a rectangle, $(0,0)$, $(0,2)$, $(6,0)$ and $(6,2)$. K-means starts with centers $(3,0)$ and $(3,2)$ and runs until nothing changes. How many times larger is its total squared distance than that of the best pair of clusters?

### Answer
- 009

### Hints
- Which points does each starting center claim? Does its mean move?

### Explanation
Each center claims the two points in its row, and their mean is where the center already is. The algorithm stops at once with cost ${4}\cdot9=36$. Grouping left and right costs ${4}\cdot1=4$. The ratio is 9. This is why libraries restart k-means from several positions.

## Odds, not percentages
id: logistic_odds
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: logistic regression, odds
summary: See what a logistic weight does to the odds.

A logistic regression gives a photo a 25% chance of showing a fox. One of its weights equals $\ln 3$. You raise that feature by 2 and leave the others alone. What is the new probability in percent?

### Answer
- 075

### Hints
- Logistic regression is linear in $\ln\frac{p}{1-p}$. What does adding ${2}\ln3$ do to the odds?

### Explanation
A probability of 25% means odds of 1 to 3. Adding ${2}\ln3$ to the score multiplies the odds by ${3}^2=9$, giving 3 to 1, or 75%. The same change would lift a 90% prediction only to about 98.8%.

## Cluster two units
id: unsupervised_scale
difficulty: medium
minutes: 3
concepts: Cluster two units

Converting one feature from meters to centimeters changes Euclidean k-means. Which preprocessing makes the result invariant to this positive rescaling for nonconstant features, assuming the same initial examples?

### Choices
- [ ] Subtract the minimum only
- [x] Standardize each column
- [ ] Sort the rows
- [ ] Duplicate the feature
- [ ] Subtract a global scalar

### Hints
- Centering alone does not cancel a scale factor.

### Explanation
Multiplying a feature by 100 multiplies its mean and its standard deviation by 100, so the standardized values do not change. Subtracting the minimum or a constant only shifts the data. A shift never changes distances, so it cannot repair the scale.

## The neighbor that income hides
id: scaled_neighbor
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: kNN, standardization
summary: Run 1-NN twice, before and after scaling.

A 1-NN model stores three people as (age, income) with a numeric label.

| Person | Age | Income | Label |
| --- | --- | --- | --- |
| A | 31 | 52,000 | 11 |
| B | 40 | 50,500 | 22 |
| C | 35 | 51,000 | 33 |

The query is (30, 50,000). First predict with the raw features. Then predict after dividing age by its spread of 5 and income by its spread of 1,000. What is the **sum** of the two predicted labels?

### Answer
- 055

### Hints
- Without scaling, a few years of age are nothing next to hundreds of dollars.

### Explanation
Raw distances are ruled by income, so B wins with a gap of 500 and predicts 22. After scaling, the squared distances are 4.04 for A, 4.25 for B and 2 for C, so the prediction is 33. The sum is 55.

## From singular values to variance
id: singular_share
difficulty: medium
minutes: 3
concepts: PCA, singular values
placeholder: e.g. 007

A centered data matrix has the singular values 6, 3, 2 and 1. What percentage of the variance do the first two principal components keep?

### Answer
- 090

### Hints
- The variance along a component is not proportional to the singular value itself.

### Explanation
The variance along a component is proportional to the **square** of its singular value. The squares are 36, 9, 4 and 1, so two components keep ${45}/50=90\%$. Using the values without squaring gives ${9}/12=75\%$, and you would keep more components than you need.

## The bill for an honest estimate
id: nested_fits
difficulty: medium
minutes: 3
concepts: nested cross-validation
placeholder: e.g. 007

You choose among 6 settings with 4-fold cross-validation and refit the winner on the same data. To estimate the quality of this whole procedure, you repeat it inside each of 5 outer folds. Finally you run it once more on all data to get the model you ship. How many models do you train?

### Answer
- 150

### Hints
- Count one run of the inner procedure first. How often does it run?

### Explanation
One run costs ${6}\cdot4$ fits and one refit, 25 in total. It runs once for each outer fold and once at the end, so ${6}\cdot25=150$. The outer folds score data that played no part in choosing the setting. The inner score of the winner is too optimistic, because it was picked for being the best.

## Everyone else is the training set
id: leave_one_out
difficulty: medium
minutes: 3
concepts: leave-one-out, nearest neighbor
placeholder: e.g. 007

Five points lie on a line at 0, 1, 3, 6 and 7. Their labels are A, A, B, B and A. You test a 1-nearest-neighbor classifier with leave-one-out validation. What is its accuracy in percent?

### Answer
- 040

### Hints
- For each point, find the closest of the other four.

### Explanation
The points 0 and 1 are each other's neighbors and share a label, so both are right. The point 3 is closest to 1 and gets A, which is wrong. The points 6 and 7 are neighbors with different labels, so both are wrong. The accuracy is ${2}/5=40\%$. If you forget to leave the point out, every point is its own neighbor and the accuracy is 100%.

## Squash the scores
id: auc_squash
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: ranking, AUC
summary: Some metrics only care about order.

Three positives score 0.9, 0.6 and 0.4. Four negatives score 0.7, 0.5, 0.2 and 0.1. You replace every score $s$ by $s^3$. What percentage of positive-negative pairs now rank the positive higher? This number is the area under the ROC curve (AUC).

### Answer
- 075

### Hints
- Does cubing ever change which of two positive numbers is larger?

### Explanation
Cubing keeps the order, so count pairs on the original scores. The positives beat 4, 3 and 2 negatives, which is 9 of 12 pairs. A threshold of 0.5 would now flag different examples, so accuracy at a fixed threshold can change while AUC cannot.

## Fit an imputer
id: median_fill
difficulty: medium
minutes: 10
concepts: Fit an imputer

In both lists `-1` marks a missing value. Compute the median of the values that are present in `train`, and return `test` with every missing value replaced by it. `train` has at least one value.

For `train=[4,-1,2]` and `test=[-1,9]`, return `[3,9]`.

### Starter
```python
def solve(train, test):
    pass
```

### Solution
```python
def solve(train, test):
    a = sorted(x for x in train if x != -1)
    n = len(a)
    m = (a[(n-1)//2] + a[n//2])/2
    return [m if x == -1 else x for x in test]
```

### Tests
```python
solve([4,-1,2],[-1,9]) == [3,9]
solve([8,1,6],[0,-1,-1]) == [0, 6.0, 6.0]
solve([3],[]) == []
solve([1,2],[-1]) == [1.5]
solve([10,-1,-1,20,60],[-1,100,-1]) == [20.0, 100, 20.0]
solve([1,2],[50,60,-1]) == [50, 60, 1.5]
```

### Hints
- For even counts average the middle pair after sorting.

### Editorial
Drop the markers before you sort, or the `-1` entries pull the median down. For an even count, average the two middle values. The expressions `(n-1)//2` and `n//2` name the same position when `n` is odd, so one formula covers both cases. The median comes from `train` only, since using `test` would leak information.

```python
def solve(train, test):
    a = sorted(x for x in train if x != -1)
    n = len(a)
    m = (a[(n-1)//2] + a[n//2])/2
    return [m if x == -1 else x for x in test]
```

## Best threshold
id: threshold_hits
difficulty: medium
minutes: 10
concepts: Best threshold

A classifier predicts 1 when the score is at least `t`. Try every value that appears in `scores` as `t` and return the one with the most correct predictions. On a tie return the smallest. The lists are nonempty and the labels are 0 or 1.

For `scores=[1,2,3]` and `labels=[0,1,1]`, return `2`.

### Starter
```python
def solve(scores, labels):
    pass
```

### Solution
```python
def solve(scores, labels):
    def hits(t):
        return sum((v >= t) == y for v,y in zip(scores,labels))
    return max(sorted(set(scores)), key=hits)
```

### Tests
```python
solve([1,2,3],[0,1,1]) == 2
solve([2,2,2],[1,0,1]) == 2
solve([-3,2,7],[1,0,1]) == -3
solve([3,1,5,6],[0,0,0,1]) == 6
solve([4,1,3,2],[0,1,1,0]) == 1
solve([5,5,1,9],[1,0,0,1]) == 5
```

### Hints
- Scan thresholds in ascending order. Replace the best only on strict improvement.

### Editorial
The number of correct predictions changes only at an observed score, so no other threshold is worth trying. `max` keeps the first of several equal candidates, and sorting makes that the smallest one. This takes quadratic time. Sorting the pairs once and updating the count as the threshold rises needs only $O(n\log n)$.

```python
def solve(scores, labels):
    def hits(t):
        return sum((v >= t) == y for v,y in zip(scores,labels))
    return max(sorted(set(scores)), key=hits)
```

## One step of a linear SVM
id: hinge_step
difficulty: medium
minutes: 10
concepts: hinge loss, subgradient

A linear classifier scores an example with $s=w\cdot x+b$. The labels are −1 and 1. The loss is

$$\frac{\lambda}{2}\|w\|^2+\frac1n\sum_i\max(0,\,1-y_is_i).$$

Take one gradient descent step from `w` and `b`, and return `[new_w, new_b]`. An example with $y_is_i=1$ exactly contributes no gradient. The bias is not penalized.

For `X=[[1,0],[0,2]]`, `y=[1,-1]`, `w=[0,0]`, `b=0`, `lam=0` and `rate=1`, return `[[0.5,-1],0]`.

### Starter
```python
def solve(X, y, w, b, lam, rate):
    pass
```

### Solution
```python
def solve(X, y, w, b, lam, rate):
    n = len(X)
    grad = [lam * v for v in w]
    grad_b = 0
    for x, t in zip(X, y):
        if t * (sum(p * q for p, q in zip(w, x)) + b) < 1:
            grad = [g - t * v / n for g, v in zip(grad, x)]
            grad_b -= t / n
    return [[p - rate * g for p, g in zip(w, grad)], b - rate * grad_b]
```

### Tests
```python
solve([[1,0],[0,2]],[1,-1],[0,0],0,0,1) == [[0.5,-1],0]
solve([[1],[3]],[1,1],[1],0,0.5,0.1) == [[0.95], 0.0]
solve([[2,1],[-1,1],[0,-3]],[1,-1,-1],[0.5,-0.5],0.25,0.1,0.5) == [[0.975, 0.025000000000000022], 0.08333333333333334]
solve([[4],[-4]],[1,-1],[1],0,0.1,1) == [[0.9], 0]
solve([[1,1]],[-1],[1,2],3,0,0.1) == [[0.9, 1.9], 2.9]
```

### Hints
- Which examples have a loss that changes when $w$ moves a little?
- For such an example, the derivative of ${1}-y(w\cdot x+b)$ is $-yx$ for $w$ and $-y$ for $b$.

### Editorial
Only examples inside the margin, with $y_is_i<1$, have a gradient, and it is $-y_ix_i/n$. A correct prediction with $y_is_i=0.5$ still pushes, which separates this loss from counting mistakes. The penalty adds $\lambda w$. Without active examples the step only shrinks $w$, and that widens the margin until some example touches it.

Compute all gradients with the old `w` and `b`. If you update inside the loop, the result depends on the order of the examples. That is a different algorithm, stochastic gradient descent.

```python
def solve(X, y, w, b, lam, rate):
    n = len(X)
    grad = [lam * v for v in w]
    grad_b = 0
    for x, t in zip(X, y):
        if t * (sum(p * q for p, q in zip(w, x)) + b) < 1:
            grad = [g - t * v / n for g, v in zip(grad, x)]
            grad_b -= t / n
    return [[p - rate * g for p, g in zip(w, grad)], b - rate * grad_b]
```

## One full round of k-means
id: kmeans_round
difficulty: medium
minutes: 10
concepts: k-means, empty clusters

Do one round of k-means. Assign each point to the closest center by Euclidean distance, and take the smallest index on a tie. Then move each center to the mean of its points. A center without points stays where it is. Return `[labels, new_centers]`.

For `points=[[0],[2],[9]]` and `centers=[[1],[8],[50]]`, return `[[0,0,1],[[1],[9],[50]]]`.

### Starter
```python
def solve(points, centers):
    pass
```

### Solution
```python
def solve(points, centers):
    def dist(p, c):
        return sum((a - b) ** 2 for a, b in zip(p, c))
    labels = [min(range(len(centers)), key=lambda j: dist(p, centers[j])) for p in points]
    moved = []
    for j, c in enumerate(centers):
        mine = [p for p, k in zip(points, labels) if k == j]
        moved.append([sum(v) / len(mine) for v in zip(*mine)] if mine else c)
    return [labels, moved]
```

### Tests
```python
solve([[0],[2],[9]],[[1],[8],[50]]) == [[0,0,1],[[1],[9],[50]]]
solve([[1,1],[1,3],[5,5],[7,5]],[[0,0],[6,6]]) == [[0, 0, 1, 1], [[1.0, 2.0], [6.0, 5.0]]]
solve([[2,0]],[[1,0],[3,0]]) == [[0], [[2.0, 0.0], [3, 0]]]
solve([[0,0],[4,0],[4,4]],[[0,0],[0,0]]) == [[0, 0, 0], [[2.6666666666666665, 1.3333333333333333], [0, 0]]]
solve([[1,2],[3,4],[5,9]],[[100,100],[0,0],[5,8]]) == [[1, 2, 2], [[100, 100], [1.0, 2.0], [4.0, 6.5]]]
```

### Hints
- Finish all assignments before you move a center.
- `zip(*mine)` turns a list of points into a list of coordinates.

### Editorial
The two steps use different information. The assignment needs the old centers, and the means need the finished assignment. An empty cluster would divide by zero, so it needs its own rule. Keeping the center is the simplest one. Libraries often move it to the point that is farthest from its center.

Neither step can increase the total squared distance. The assignment picks the closest center, and the mean is the point with the smallest sum of squared distances. So k-means always stops, but maybe in a poor solution.

```python
def solve(points, centers):
    def dist(p, c):
        return sum((a - b) ** 2 for a, b in zip(p, c))
    labels = [min(range(len(centers)), key=lambda j: dist(p, centers[j])) for p in points]
    moved = []
    for j, c in enumerate(centers):
        mine = [p for p, k in zip(points, labels) if k == j]
        moved.append([sum(v) / len(mine) for v in zip(*mine)] if mine else c)
    return [labels, moved]
```

## The area under a curve without a curve
id: auc_ties
difficulty: medium
minutes: 10
concepts: ROC, ranking, ties

The area under the ROC curve equals the chance that a random positive example gets a higher score than a random negative one. A tie counts one half. Return this number for `scores` and binary `labels`. Both classes occur.

For `scores=[0.9,0.4,0.4,0.1]` and `labels=[1,1,0,0]`, three of the four pairs are in the right order and one is tied, so return `0.875`.

Real test sets have many thousands of rows, so look for a way that does not compare all pairs.

### Starter
```python
def solve(scores, labels):
    pass
```

### Solution
```python
def solve(scores, labels):
    rows = sorted(zip(scores, labels))
    below = wins = i = 0
    while i < len(rows):
        j = i
        pos = neg = 0
        while j < len(rows) and rows[j][0] == rows[i][0]:
            pos += rows[j][1]
            neg += 1 - rows[j][1]
            j += 1
        wins += pos * (below + neg / 2)
        below += neg
        i = j
    return wins / (below * (len(rows) - below))
```

### Tests
```python
solve([0.9,0.4,0.4,0.1],[1,1,0,0]) == 0.875
solve([1,2],[1,0]) == 0.0
solve([3,3,3],[1,0,1]) == 0.5
solve([0.2,0.8,0.5,0.5,0.7],[0,1,1,0,0]) == 0.75
solve([-1,-2,5,5,5,0],[0,0,1,1,0,1]) == 0.7777777777777778
solve([15,37,34,8,23,38,30,37,4,38,0,30,16,35,14,12,30,34,35,30,25,9,14,9,33,24,0,4,10,37,2,19,1,17,30,38,24,27,25,36,28,8,23,6,2,8,31,13,16,27,19,26,32,24,36,22,34,37,26,37,14,21,1,17,38,10,20,34,36,36,6,13,36,17,18,7,4,30,30,5,22,4,26,9,1,18,27,26,7,2,38,39,2,24,37,21,35,17,32,15,2,19,0,4,6,38,34,2,12,26,18,39,16,9,2,21,20,23,8,24,24,29,33,24,38,35,6,39,32,17,27,15,19,27,16,33,19,35,21,0,26,37,20,1,24,39,37,8,3,21,29,22,22,38,17,31,1,37,3,1,23,16,29,19,37,38,20,11,23,11,20,23,38,16,19,24,6,1,36,8,19,32,14,17,15,20,11,27,6,6,38,20,21,14,28,10,5,21,13,36,28,17,14,7,2,33,12,20,36,11,17,21,5,39,22,37,8,26,18,33,17,29,22,26,18,26,36,26,2,26,9,12,0,30,39,32,27,35,14,2,29,33,18,34,21,14,4,37,18,7,15,2,2,32,12,27,36,3,0,30,7,10,32,19,15,1,33,34,26,3,39,7,21,8,16,34,30,3,22,14,12,7,34,7,10,15,17,8,0,31,36,25,3,17,15,17,39,33,33,27],[1,1,0,0,0,1,1,1,1,0,0,1,1,1,0,0,1,1,0,1,1,1,0,0,1,1,0,0,0,1,1,0,1,0,0,1,0,1,1,1,1,0,0,1,1,1,1,0,0,0,1,0,0,0,0,0,1,1,1,1,0,0,0,1,1,0,0,0,1,0,0,0,1,1,0,0,0,1,1,0,0,0,1,0,1,0,0,0,1,1,0,1,0,0,0,1,1,0,1,0,0,1,0,0,0,1,1,0,0,0,1,1,0,1,0,0,0,0,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,1,1,0,1,0,0,1,0,1,0,0,1,1,0,0,1,0,1,0,0,0,1,0,0,0,0,1,1,1,0,0,1,0,0,1,0,1,1,1,1,0,1,1,0,1,0,0,1,1,1,1,1,0,0,0,1,1,0,1,0,1,0,1,0,0,0,1,0,0,0,0,0,1,0,1,0,0,0,0,1,1,0,0,0,0,1,1,0,1,1,0,0,1,0,0,1,1,0,0,0,1,1,0,1,0,1,1,1,1,1,1,0,0,0,0,0,0,1,0,0,1,0,0,0,0,1,0,0,0,1,0,1,1,0,0,0,1,1,0,0,1,0,1,0,0,1,0,0,1,0,0,0,0,1,1,0,1,0,1,1,0,1,0,1,0,0]) == 0.6530477834302325
```

### Hints
- Sort by score. For each positive, how many negatives have a smaller score?
- Handle all examples with the same score together.

### Editorial
After sorting, walk from the lowest score up and count the negatives seen so far. Each positive in a group of equal scores beats all negatives below the group and ties with the ones inside it. The sort dominates the time. Comparing all pairs would need up to 100 million steps for 20,000 scores.

The order inside a tied group must not matter. If you count example by example, the result depends on how the sort arranged the ties, and a model that gives everyone the same score could reach 0 or 1 instead of 0.5.

```python
def solve(scores, labels):
    rows = sorted(zip(scores, labels))
    below = wins = i = 0
    while i < len(rows):
        j = i
        pos = neg = 0
        while j < len(rows) and rows[j][0] == rows[i][0]:
            pos += rows[j][1]
            neg += 1 - rows[j][1]
            j += 1
        wins += pos * (below + neg / 2)
        below += neg
        i = j
    return wins / (below * (len(rows) - below))
```

## Score a decision stump
id: tree_cut
difficulty: medium
minutes: 10
concepts: Score a decision stump

A decision tree sends an example left if its feature is strictly below `t` and right otherwise. The Gini impurity of a group in which a share $p$ of the labels is 1 equals ${2}p(1-p)$. Return the mean impurity of the two groups, weighted by their sizes. An empty group contributes 0.

For `x=[0,1,2,3]`, `y=[0,1,1,1]` and `t=2`, the groups have impurities 1/2 and 0, so return `0.25`.

### Starter
```python
def solve(x, y, t):
    pass
```

### Solution
```python
def solve(x, y, t):
    total = 0
    for side in (False,True):
        group = [v for u,v in zip(x,y) if (u<t)==side]
        if group:
            p = sum(group)/len(group)
            total += len(group)*2*p*(1-p)
    return total/len(y)
```

### Tests
```python
solve([0,1,2,3],[0,1,1,1],2) == 0.25
solve([1,1],[0,1],1) == 0.5
solve([2],[0],3) == 0.0
solve([1,2,3],[1,0,1],2) == 0.3333333333333333
solve([5,1,4,2,3],[1,0,1,0,1],3) == 0.0
solve([1,2,3,4,5],[0,1,0,0,1],2) == 0.4
```

### Hints
- The impurity of a binary node with positive fraction p is 2p(1−p).

### Editorial
The weights matter. Without them, a split that isolates one example would look excellent, because that single example is pure. Here a group counts in proportion to its size. A tree computes this number for every possible `t` and keeps the smallest.

```python
def solve(x, y, t):
    total = 0
    for side in (False,True):
        group = [v for u,v in zip(x,y) if (u<t)==side]
        if group:
            p = sum(group)/len(group)
            total += len(group)*2*p*(1-p)
    return total/len(y)
```

## Compare two decision thresholds
id: split_scores
difficulty: hard
minutes: 7
concepts: F1, model selection
placeholder: e.g. 007

Three groups of predictions share scores within each group. At a threshold of `t`, predict positive when the score is **at least** `t`.

| Score | Actual positives | Actual negatives |
| --- | --- | --- |
| 0.9 | 6 | 1 |
| 0.6 | 3 | 5 |
| 0.3 | 1 | 14 |

Among the three listed thresholds, choose the one that maximizes F1. What is **100 times the recall** at that threshold?

### Answer
- 090

### Hints
- For each threshold count positives in every included group.
- Use `2 × TP / (number predicted positive + number actually positive)`.

### Explanation
There are ten actual positives. The F1 values are `12/17`, `18/25` and `20/40`. The middle threshold narrowly wins. It finds nine of ten positives, giving 90% recall.

## Trade off costs
id: extra_4_trade_off_costs
difficulty: hard
minutes: 6
concepts: metrics
placeholder: e.g. 007

Positive predictions cost 3 per false alarm. Misses cost 8 each. Scores 0.9, 0.6 and 0.2 have (positive, negative) counts (5,1), (3,4), (1,12). What is the lowest cost among inclusive thresholds at these scores?

### Answer
- 023

### Hints
- Accumulate predictions from highest score down.

### Explanation
At 0.9 there is 1 false alarm and there are 4 misses, which costs ${3}+32=35$. At 0.6 there are 5 false alarms and 1 miss, which costs ${1}5+8=23$. At 0.2 nothing is missed, but 17 false alarms cost 51. The best threshold depends on the two costs. If a miss cost 100, the last one would win.

## How common must it be?
id: needed_prevalence
difficulty: hard
minutes: 6
concepts: Bayes rule, precision
placeholder: e.g. 007

A test finds 90% of the sick and wrongly flags 10% of the healthy. What percentage of the tested people must be sick for a positive result to be right 75% of the time?

### Answer
- 025

### Hints
- Precision of 75% means three true alarms for each false one.

### Explanation
Let $p$ be the share of sick people. True alarms are ${0}.9p$ and false alarms are ${0}.1(1-p)$. The condition ${0}.9p=3\cdot0.1(1-p)$ gives ${1}.2p=0.3$, so $p=25\%$. In odds form it is one line: the test multiplies the odds by 9, and odds of ${1}/3$ become 3. The same test on a population with 1% sick is right for only 8% of its alarms.

## Ten models that agree too much
id: correlated_ensemble
difficulty: hard
minutes: 6
concepts: ensembles, correlation
placeholder: e.g. 007

Ten models each make a prediction with variance 20. Any two of them have a correlation of 0.4. You average the ten predictions. What is 10 times the variance of the average?

### Answer
- 092

### Hints
- Write the variance of a sum with all its covariances. How many pairs are there?

### Explanation
Each covariance is ${0}.4\cdot20=8$. The sum has the variance ${1}0\cdot20+90\cdot8=920$, and dividing by ${1}0^2$ gives 9.2, so the answer is 92. Independent models would reach 2. Even infinitely many models cannot get below 8 here. This is why a random forest hides features from its trees: it lowers the correlation, not the variance of each tree.

## Estimate the rare class
id: extra_4_estimate_the_rare_class
difficulty: hard
minutes: 6
concepts: precision, base rates
placeholder: e.g. 007

One percent of a population is positive. Recall is 90% and the false positive rate is 1%. In 10000 examples with those exact rates, what is precision as a percentage rounded to the nearest integer?

### Answer
- 048

### Hints
- Work with counts.

### Explanation
Of 100 positives, 90 are found. Of 9,900 negatives, 1% or 99 are flagged by mistake. Precision is ${90}/189\approx48\%$, so more than half of the alarms are false although the detector is right about 99% of the time. When positives are rare, the false positive rate decides the precision.

## Fit and reverse a PCA compression
id: pca_reconstruct
difficulty: hard
minutes: 18
concepts: PCA, NumPy, reconstruction error

A device stores only one number per observation. Fit one principal component using **training rows only**, compress each test row and reconstruct it. Return the squared reconstruction errors in test order. Sum the squared errors across features without dividing by the number of features.

`train` and `test` are nonempty lists of rows of equal width, with at least two features. The largest eigenvalue of the centered training covariance is unique. You may use `np.linalg.eigh`. Your result must be independent of which sign the solver chooses for the eigenvector.

For `train=[[1, 3], [3, 3]]` and `test=[[2, 5], [8, 3]]`, return `[4, 0]`.

### Starter
```python
import numpy as np

def solve(train, test):
    X = np.asarray(train, dtype=float)
    Z = np.asarray(test, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(train, test):
    X = np.asarray(train, dtype=float)
    mu = X.mean(axis=0)
    X = X - mu
    Z = np.asarray(test, dtype=float) - mu
    _, vectors = np.linalg.eigh(X.T @ X)
    u = vectors[:, -1]
    residual = Z - (Z @ u)[:, None] * u
    return (residual**2).sum(axis=1).tolist()
```

### Tests
```python
solve([[1, 3], [3, 3]], [[2, 5], [8, 3]]) == [4, 0]
solve([[0, 0], [2, 2], [4, 4]], [[1, 3], [-1, -1], [2, 2]]) == [2, 0, 0]
solve([[1, 4, 2], [1, 6, 2], [1, 8, 2]], [[4, 2, -2]]) == [25]
solve([[0, 2], [2, 0]], [[0, 0], [3, 1]]) == [2, 2]
solve([[1, 0], [-1, 0], [0, 2], [0, -2]], [[3, 9], [4, 4]]) == [9, 16]
solve([[2, 1, 5], [4, -1, 3], [6, -3, 1]], [[4, 2, 3], [4, 0, 5]]) == [6, 2]
```

### Hints
- Subtract the training mean from both sets. Multiplying the covariance matrix by a positive constant preserves its eigenvectors.
- For a unit direction u, the reconstruction in centered coordinates is the score times u.

### Editorial
Let `X` and `Z` be the centered arrays. Get the final column of the eigenvectors from `np.linalg.eigh(X.T @ X)`. Each score in `Z @ u` is a scalar. Multiply it by the direction to recover the component parallel to `u`. Subtract the result from `Z` and sum squared residuals across columns.

Flipping the sign of `u` flips each score too. Their product stays unchanged. A single test row is a useful check because subtracting the test mean would always reconstruct it perfectly.

## Break k-means
id: break_kmeans
difficulty: hard
minutes: 25
concepts: k-means, local minimum, counterexample
summary: Build a data set on which k-means gives an answer 1,000 times worse than the best one.

Now you are the adversary. Design a data set on which k-means with two clusters stops at a terrible answer.

Return `[points, first, second]`.

- `points` holds 3 to 8 distinct points `[x, y]` with coordinates between −1,000 and 1,000.
- `first` and `second` are the positions in the list of two different points. K-means uses those **points themselves** as its starting centers.

The grader assigns each point to the nearest center (the first center wins ties), moves each center to the mean of its points, and repeats until nothing changes. It then finds the best split into two groups by trying all of them. You pass when your final total squared distance is at least `ratio` times the best one. The best one must be above zero.

The tests ask for a ratio of 2, then 50, then 1,000.

### Starter
```python
def solve(ratio):
    points = [[0, 0], [0, 1], [5, 0], [5, 1]]
    return [points, 0, 3]
```

### Solution
```python
def solve(ratio):
    return [[[0, 0], [0, 2], [100, 0], [100, 2]], 0, 1]
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def _mean(group):
    return [sum(p[0] for p in group) / len(group), sum(p[1] for p in group) / len(group)]


def _d(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def _cost(groups):
    return sum(_d(p, _mean(g)) for g in groups if g for p in g)


def lloyd(points, first, second):
    centers = [list(points[first]), list(points[second])]
    sides = None
    for _ in range(100):
        new = [int(_d(p, centers[1]) < _d(p, centers[0])) for p in points]
        if new == sides:
            break
        sides = new
        for c in (0, 1):
            group = [p for p, s in zip(points, sides) if s == c]
            if group:
                centers[c] = _mean(group)
    return _cost([[p for p, s in zip(points, sides) if s == c] for c in (0, 1)])


def best(points):
    n = len(points)
    return min(_cost([[p for i, p in enumerate(points) if mask >> i & 1], [p for i, p in enumerate(points) if not mask >> i & 1]])
               for mask in range(1, 2 ** (n - 1)))


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 3, "return [points, first, second]"
    points, first, second = got
    assert isinstance(points, (list, tuple)) and 3 <= len(points) <= 8, "use 3 to 8 points"
    for p in points:
        assert isinstance(p, (list, tuple)) and len(p) == 2, f"each point is [x, y], got {p!r}"
        assert all(isinstance(v, (int, float)) and abs(v) <= 1000 for v in p), f"coordinates go from -1000 to 1000, got {p!r}"
    points = [[float(v) for v in p] for p in points]
    assert len({tuple(p) for p in points}) == len(points), "the points must be distinct"
    n = len(points)
    assert all(isinstance(i, int) and 0 <= i < n for i in (first, second)) and first != second, \
        "first and second are two different positions in the list"
    reached, optimum = lloyd(points, first, second), best(points)
    assert optimum > 1e-9, "the best split has zero cost, so a ratio makes no sense: use at least one more point"
    assert reached >= case["ratio"] * optimum * (1 - 1e-9), \
        f"k-means stopped at cost {reached:.6g} and the best split costs {optimum:.6g}: {reached / optimum:.4g} times worse, need {case['ratio']}"


def reference(ratio):
    return f"any data set where k-means ends {ratio} times worse than the best split"


def cases():
    return [{"_name": f"{r} times worse", "ratio": r} for r in (2, 50, 1000)]


def build():
    return Problem(slug="break_kmeans", title="Break k-means", difficulty="hard", summary="k-means local minimum",
                   params=["ratio"], reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Look back at **Stuck in a bad clustering**. Which grouping of a rectangle's corners is stable but wrong?
- The starting centers must be data points. Pick two that force the wrong grouping on the first assignment.
- Stretch the rectangle. How does the ratio depend on its width and height?

### Editorial
Take the corners of a rectangle with width $W$ and height $H$, much wider than tall. Start from the two corners on the **left** side. Every point is closer to the start in its own row, so k-means groups by row. Each center moves to the middle of its row, and the assignment no longer changes.

The final cost is ${4}(W/2)^2=W^2$. The best grouping, left against right, costs $H^2$. The ratio is $(W/H)^2$, so a 100 by 2 rectangle gives 2,500, and you can make it as large as you like.

No number of extra iterations helps, because k-means only ever moves downhill. The k-means++ method picks the second center far from the first with high probability, which avoids this trap most of the time. Restarting covers the rest.

## Contest · Win with nearest neighbors
id: knn_contest
difficulty: hard
minutes: 45
concepts: kNN, feature selection, standardization, macro F1
summary: An open-ended contest. Beat the hidden test with nothing but kNN.

The real Round 1 has ended with a task like this one. You get data, one permitted model and a hidden test set. How you prepare the data is up to you.

`X_train` holds 200 rows with 40 measurements each, and `y_train` holds labels 0 and 1. Return one predicted label for each row of `X_test`.

- **Allowed model.** Use k-nearest neighbors, written by you with NumPy. Anything goes for preparing the features and choosing the settings.
- **Score.** Your predictions are graded with **macro F1**, the average of the F1 scores of the two classes. You need at least **0.94** on each of three hidden data sets.
- **What you know.** About a third of the rows are positive. The measurements have very different units. Most of them have nothing to do with the label, and you are not told which.

Plain 1-NN on the raw numbers scores around 0.5. Standardizing helps a lot and still falls short. Use **Run** to print what you find in the data, and split the training rows to test your ideas before you submit.

### Starter
```python
import numpy as np

def solve(X_train, y_train, X_test):
    X = np.asarray(X_train, dtype=float)
    y = np.asarray(y_train)
    T = np.asarray(X_test, dtype=float)
    # Baseline: one nearest neighbor on the raw features.
    d = ((T[:, None, :] - X[None, :, :]) ** 2).sum(axis=2)
    return y[d.argmin(axis=1)].tolist()
```

### Solution
```python
import numpy as np

def solve(X_train, y_train, X_test):
    X = np.asarray(X_train, dtype=float)
    y = np.asarray(y_train)
    T = np.asarray(X_test, dtype=float)
    mu, sd = X.mean(axis=0), X.std(axis=0)
    X, T = (X - mu) / sd, (T - mu) / sd
    gap = np.abs(X[y == 1].mean(axis=0) - X[y == 0].mean(axis=0))
    X, T = X * gap**2, T * gap**2
    d = ((T[:, None, :] - X[None, :, :]) ** 2).sum(axis=2)
    votes = y[np.argsort(d, axis=1)[:, :9]].mean(axis=1)
    return (votes > 0.5).astype(int).tolist()
```

### Files
```python file=problem.py
import numpy as np

from gymkit.spec import Problem

NEED = 0.94


def data(seed):
    rng = np.random.default_rng(seed)
    n, m, signal, noise = 200, 300, 4, 36
    y = (rng.random(n + m) < 0.35).astype(int)
    X = rng.normal(size=(n + m, signal + noise))
    X[:, :signal] += np.where(y[:, None] == 1, 1.0, -1.0) * np.array([1.0, -1.1, 0.95, 1.05])
    order = rng.permutation(signal + noise)
    scale = 10.0 ** rng.uniform(-1, 3, size=signal + noise)
    scale[-2:] = 3000, 5000  # two noise columns with the largest numbers
    X = np.round(X * scale + rng.uniform(-5, 5, size=signal + noise) * scale, 4)[:, order]
    return X[:n].tolist(), y[:n].tolist(), X[n:].tolist(), y[n:].tolist()


def macro_f1(truth, pred):
    total = 0
    for c in (0, 1):
        hit = sum(t == c and p == c for t, p in zip(truth, pred))
        wrong = sum((t == c) != (p == c) for t, p in zip(truth, pred))
        total += 2 * hit / (2 * hit + wrong) if hit else 0
    return total / 2


SEEDS = {"data set 1": 1, "data set 2": 20, "data set 3": 58}


def compare(got, want, case):
    truth = data(SEEDS[case["_name"]])[3]
    got = list(got) if isinstance(got, (list, tuple)) or hasattr(got, "tolist") else got
    assert isinstance(got, list) and len(got) == len(truth), f"return one label per test row, {len(truth)} in total"
    assert all(p in (0, 1) for p in got), "labels are 0 or 1"
    score = macro_f1(truth, got)
    print(f"{case['_name']}: macro F1 {score:.3f}")
    assert score >= NEED, f"macro F1 is {score:.3f}, need at least {NEED:.2f}"


def cases():
    out = []
    for name, seed in SEEDS.items():
        X, y, T, _ = data(seed)
        out.append({"_name": name, "X_train": X, "y_train": y, "X_test": T})
    return out


def reference(X_train, y_train, X_test):
    return f"any labels with macro F1 of at least {NEED:.2f}"


def build():
    return Problem(slug="knn_contest", title="Contest · Win with nearest neighbors", difficulty="hard",
                   summary="kNN with feature selection", params=["X_train", "y_train", "X_test"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Standardize each column with training statistics first. Then measure how far apart the two class means are in each column.
- A column with no signal adds noise to every distance. Drop it, or multiply it by a small weight.
- One neighbor follows every noisy point. Hold out 50 training rows and compare k = 1, 5, 9 and 15.

### Editorial
Three steps lift the score, and each fixes a different problem.

1. **Standardize.** Otherwise the columns with the largest units decide every distance.
2. **Weight or drop columns.** After scaling, the gap between the two class means is large for four columns and much smaller for the other 36. Multiplying each column by a power of its gap silences the noise.
3. **Vote among more neighbors.** Nine neighbors average out individual noisy rows.

```python
gap = np.abs(X[y == 1].mean(axis=0) - X[y == 0].mean(axis=0))
X, T = X * gap**2, T * gap**2
```

Compute the gaps from training rows only. When you estimate your score with cross-validation, repeat this step inside every fold. The question **Predicting a coin flip** shows what happens otherwise. In a contest, also write two sentences on why you chose each step. The official graders give credit for the reasoning.

# Advanced coding for deep learning in PyTorch
boss: tiny_autograd
Select values by batch, track gradients and update parameters on the CPU.

## Shapes before syntax
id: torch_lesson
minutes: 6
concepts: PyTorch, tensors, autograd
summary: Pick one score from each row and see which numbers affect the answer.

A **tensor** in PyTorch stores numbers in an array. A **batch** is a group of examples processed together. A classifier with two examples and three possible classes returns a table of shape `(2, 3)`. Each raw score is a **logit**. A higher score means the model favors that class.

Suppose the correct labels are `[1, 2]`. Columns start at zero. Pick column 1 from row 0 and column 2 from row 1. Notice that the second row's highest score belongs to the wrong class.

<figure class="diagram">
<svg role="img" aria-label="In row zero select column one, score five. In row one select column two, score four. Their mean is four and a half." viewBox="0 0 340 155" width="520" text-anchor="middle">
<text class="d-text" x="95" y="19">Col 0</text>
<text class="d-text" x="150" y="19">Col 1</text>
<text class="d-text" x="205" y="19">Col 2</text>
<text class="d-text" x="30" y="50">Row 0</text>
<text class="d-text" x="30" y="89">Row 1</text>
<rect class="d-fill" x="69" y="28" width="52" height="36" rx="5"/><text class="d-text d-bold" x="95" y="50.5">1</text><rect class="d-a" x="124" y="28" width="52" height="36" rx="5"/><text class="d-text d-bold" x="150" y="50.5">5</text><rect class="d-fill" x="179" y="28" width="52" height="36" rx="5"/><text class="d-text d-bold" x="205" y="50.5">0</text>
<rect class="d-fill" x="69" y="67" width="52" height="36" rx="5"/><text class="d-text d-bold" x="95" y="89.5">7</text><rect class="d-fill" x="124" y="67" width="52" height="36" rx="5"/><text class="d-text d-bold" x="150" y="89.5">3</text><rect class="d-a" x="179" y="67" width="52" height="36" rx="5"/><text class="d-text d-bold" x="205" y="89.5">4</text>
<path class="d-line" d="M242 46L266 46M261 43L266 46L261 49"/>
<path class="d-line" d="M242 85L266 85M261 82L266 85L261 88"/>
<rect class="d-a" x="272" y="28" width="59" height="36" rx="5"/><text class="d-text d-bold" x="301.5" y="50.5">5</text>
<rect class="d-a" x="272" y="67" width="59" height="36" rx="5"/><text class="d-text d-bold" x="301.5" y="89.5">4</text>
<rect class="d-b" x="65" y="116" width="210" height="30" rx="5"/><text class="d-text d-bold" x="170" y="135.5">Mean = (5 + 4) / 2 = 4.5</text>
</svg>
<figcaption>The target gives the column. Pair it with its row number to select exactly one value per example.</figcaption>
</figure>

```python
import torch
scores = torch.tensor([[1., 5., 0.], [7., 3., 4.]],
                      requires_grad=True)
target = torch.tensor([1, 2])
chosen = scores[torch.arange(2), target]
print(chosen)         # tensor([5., 4.]) with history
chosen.mean().backward()
print(scores.grad)
```

#### Which entries change the mean?

Imagine increasing 5 by 1. The average rises by 0.5. Changing an unselected entry does nothing. The gradient table therefore holds 0.5 at the two chosen positions and zero elsewhere.

**Autograd** is PyTorch's way of computing these derivatives. `requires_grad=True` asks it to track operations on the floating-point scores. `backward()` traces the result back to the starting tensor, also called a **leaf**, and adds the derivatives into `scores.grad`. Calling it on a new calculation using the same scores adds to the stored gradients again.

**Try it.** Replace `scores[torch.arange(2), target]` with `scores[:, target]`. How many scores do you get?

<details><summary>Check your reasoning</summary>

The colon selects all rows. Both requested columns appear in both rows, giving `[[5, 0], [3, 4]]`. That is four scores instead of two.

</details>

## Pick one class per image
id: row_predictions
difficulty: easy
minutes: 5
concepts: PyTorch, indexing

Each row of `scores` contains class scores for one image. Return the zero-based index of the largest score in each row as a flat list. Break ties in favor of the first index. Use PyTorch. The table is nonempty and rectangular.

For `[[1, 3], [2, 2]]`, return `[1, 0]`.

### Starter
```python
import torch

def solve(scores):
    x = torch.tensor(scores, dtype=torch.float64)
    pass
```

### Solution
```python
import torch

def solve(scores):
    return torch.tensor(scores, dtype=torch.float64).argmax(dim=1).tolist()
```

### Tests
```python
solve([[1, 3], [2, 2]]) == [1, 0]
solve([[-2, -4, -1]]) == [2]
solve([[0], [2]]) == [0, 0]
solve([[1.5, 2.1, 2.1], [-1, -1, -2]]) == [1, 0]
```

### Hints
- The class axis is dimension 1.
- `argmax` returns a position.

### Editorial
Use `x.argmax(dim=1).tolist()`. A row with tied maxima returns the first position. Omitting the dimension would return one position for the entire batch.

## Write the forward pass of a layer
id: linear_forward
difficulty: easy
minutes: 6
concepts: PyTorch, linear layer, shapes
summary: Rebuild the arithmetic inside nn.Linear.

`torch.nn.Linear(d, m)` stores its weights with shape `(m, d)`, one row per **output**. Your batch `X` has shape `(n, d)`, one row per example. Return the layer's output, a nested list of shape `(n, m)`, given `X`, the weights `W` and the bias `b` of length `m`. Use PyTorch tensors, but not `nn.Linear` itself.

For `X=[[1, 2]]`, `W=[[3, 4], [0, 1], [1, 0]]` and `b=[0, 1, -1]`, return `[[11, 3, 0]]`.

### Starter
```python
import torch

def solve(X, W, b):
    X = torch.tensor(X, dtype=torch.float64)
    W = torch.tensor(W, dtype=torch.float64)
    b = torch.tensor(b, dtype=torch.float64)
    pass
```

### Solution
```python
import torch

def solve(X, W, b):
    X = torch.tensor(X, dtype=torch.float64)
    W = torch.tensor(W, dtype=torch.float64)
    b = torch.tensor(b, dtype=torch.float64)
    return (X @ W.T + b).tolist()
```

### Tests
```python
solve([[1, 2]], [[3, 4], [0, 1], [1, 0]], [0, 1, -1]) == [[11, 3, 0]]  # example
solve([[1, 0], [0, 1]], [[1, 2], [3, 4]], [0, 0]) == [[1, 3], [2, 4]]  # square weights hide a missing transpose
solve([[2], [3], [4]], [[-1]], [5]) == [[3], [2], [1]]
solve([[0, 0, 0]], [[1, 2, 3]], [7]) == [[7]]
```

### Hints
- Write the shapes next to each other. Which axis of `W` must meet the `d` of `X`?

### Editorial
`(n, d) @ (d, m)` needs the transposed weights. The bias of length `m` broadcasts over the rows.

```python
return (X @ W.T + b).tolist()
```

With square weights, `X @ W` also runs and returns wrong numbers without any error. Test a new layer with `m` different from `d`.

## Turn scores into probabilities
id: torch_training
minutes: 7
concepts: softmax, cross-entropy, training loop
summary: Convert two scores to probabilities and trace a single optimizer step.

Raw scores can be negative and need not sum to one. **Softmax** exponentiates each score and divides by the sum of those positive values. Try a row with two scores, 0 and 1.

<figure class="diagram">
<svg role="img" aria-label="Softmax converts scores zero and one into positive weights one and 2.72, then probabilities 0.27 and 0.73." viewBox="0 0 340 151" width="520" text-anchor="middle">
<text class="d-text d-bold" x="49" y="19">Scores</text>
<text class="d-text d-bold" x="167" y="19">Exponential</text>
<text class="d-text d-bold" x="286" y="19">Divide by 3.72</text>
<rect class="d-fill" x="9" y="30" width="80" height="30" rx="5"/><text class="d-text d-bold" x="49" y="49.5">0</text>
<path class="d-line" d="M94 45L116 45M111 42L116 45L111 48"/>
<rect class="d-a" x="122" y="30" width="90" height="30" rx="5"/><text class="d-text d-bold" x="167" y="49.5">1</text>
<path class="d-line" d="M217 45L239 45M234 42L239 45L234 48"/>
<rect class="d-b" x="245" y="30" width="84" height="30" rx="5"/><text class="d-text d-bold" x="287" y="49.5">0.27</text>
<rect class="d-fill" x="9" y="68" width="80" height="30" rx="5"/><text class="d-text d-bold" x="49" y="87.5">1</text>
<path class="d-line" d="M94 83L116 83M111 80L116 83L111 86"/>
<rect class="d-a" x="122" y="68" width="90" height="30" rx="5"/><text class="d-text d-bold" x="167" y="87.5">2.72</text>
<path class="d-line" d="M217 83L239 83M234 80L239 83L234 86"/>
<rect class="d-b" x="245" y="68" width="84" height="30" rx="5"/><text class="d-text d-bold" x="287" y="87.5">0.73</text>
<rect class="d-a" x="9" y="111" width="86" height="31" rx="5"/>
<rect class="d-b" x="95" y="111" width="234" height="31" rx="5"/>
<text class="d-text d-bold" x="52" y="131">27%</text>
<text class="d-text d-bold" x="212" y="131">73%</text>
</svg>
<figcaption>Both probabilities use the same denominator. Each example gets its own row totaling one, up to rounding.</figcaption>
</figure>

In PyTorch, `dim=-1` means the last axis. If each row holds class scores, `scores.softmax(dim=-1)` normalizes each row. A built-in softmax can handle very large scores by subtracting the largest one before exponentiating. The common factor cancels when you divide.

#### How do we reward a better prediction?

For one example, **cross-entropy** with a single correct class is $-\ln(p)$, where $p$ is the probability assigned to that class. The natural logarithm undoes exponentiation by $e$. If the true class is 1, the loss is about 0.31. If it is 0, the loss is about 1.31. Giving the right answer less probability costs more.

```python
import torch
import torch.nn.functional as F
model = torch.nn.Linear(2, 2)
optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
X = torch.tensor([[1., 2.]])
y = torch.tensor([1])

optimizer.zero_grad()             # clear old slopes
logits = model(X)                 # predict
loss = F.cross_entropy(logits, y) # includes normalization
loss.backward()                   # compute slopes
optimizer.step()                  # update parameters
print(loss.item())                # loss before the step
```

The **optimizer** is the object that updates the weights. Here SGD subtracts 0.1 times each gradient. Use integer class indices as labels. Convert the loss to a Python number with `.item()` after you have used the tensor to compute gradients.

For regression, you can replace cross-entropy with a mean squared error. Adding a **penalty** such as $\lambda\sum_j w_j^2$ discourages large weights. The symbol $\sum$ means add the terms, and $\lambda$ controls the strength of the penalty.

**Try it.** Add 100 to both scores, giving `[100, 101]`. Which class gains probability?

<details><summary>Check your reasoning</summary>

Neither. Subtracting the row maximum gives `[-1, 0]` for both versions. Softmax depends on differences between scores.

</details>

## Normalize scores over classes
id: class_axis
difficulty: easy
minutes: 2
concepts: softmax, tensor shapes
summary: Select the probability axis for a sequence model.

`z` has shape `(batch, time, classes)`. You need one probability distribution over classes for every example at every time step. Which expression does this for arbitrary real logits?

### Choices
- [x] `torch.softmax(z, dim=-1)`
- [ ] `torch.softmax(z, dim=0)`
- [ ] `torch.softmax(z, dim=1)`
- [ ] `torch.sigmoid(z)`
- [ ] `z / z.sum(dim=2, keepdim=True)`

### Hints
- Which index should vary while the example and time stay fixed?

### Explanation
The last axis contains the competing classes. Softmax exponentiates and normalizes over that axis. Sigmoid treats classes independently, and dividing raw scores by their sum can produce negative values or a zero denominator.

## Where gradients add up and where they stop
id: gradient_flow_lesson
difficulty: medium
minutes: 8
concepts: autograd, broadcasting, detach, gradient accumulation
summary: Predict what backward() writes into .grad for the cases that cause real bugs.

Autograd follows a few fixed rules. If you know them, you can predict `.grad` without running the code.

#### A value used twice gets a sum

Broadcasting is hidden reuse. One bias added to two entries is used twice, so its gradient is the sum over both.

```python
import torch
x = torch.tensor([1., 2.], requires_grad=True)
b = torch.tensor(3., requires_grad=True)
((x + b) ** 2).sum().backward()
print(x.grad, b.grad)    # tensor([ 8., 10.]) tensor(18.)
```

<figure class="diagram">
<svg role="img" aria-label="The bias b feeds two sums, 4 and 5. Gradients 8 and 10 flow back and add up to 18 at b." viewBox="0 0 340 150" width="520" text-anchor="middle">
<path class="d-line" d="M96 32H196M96 116H196M96 74L196 38M96 74L196 110"/>
<rect class="d-fill" x="26" y="16" width="70" height="32" rx="5"/><rect class="d-a" x="26" y="58" width="70" height="32" rx="5"/><rect class="d-fill" x="26" y="100" width="70" height="32" rx="5"/>
<rect class="d-b" x="196" y="16" width="118" height="32" rx="5"/><rect class="d-b" x="196" y="100" width="118" height="32" rx="5"/>
<text class="d-text" x="61" y="37">x₀ = 1</text><text class="d-text d-bold" x="61" y="79">b = 3</text><text class="d-text" x="61" y="121">x₁ = 2</text>
<text class="d-text" x="255" y="37">4² , slope 8</text><text class="d-text" x="255" y="121">5² , slope 10</text>
<text class="d-text d-bold" x="255" y="79">b gets 8 + 10</text>
</svg>
<figcaption>Going forward, b is copied to both sums. Going back, the two slopes add up.</figcaption>
</figure>

The other cases follow the same idea.

- **Indexing** sends the gradient back to the chosen entries. An entry chosen twice gets two contributions, the others get 0.
- **`max`** sends everything to the winner.
- **`detach()`** returns the same number without its history. Autograd treats it as a constant.

For $y=x\cdot x$ at $x=3$ the gradient is 6. For `x * x.detach()` it is 3, because only the first factor counts. The value of the loss is the same in both cases, so printing the loss will not show you the difference.

#### `.grad` is a running total

`backward()` **adds** to `.grad`. That is why a training loop calls `zero_grad()`. It is also useful when a batch does not fit in memory, because you can process it in parts and step once.

Take care with the averages. Four examples have the gradients 2, 4, 6 and 12, with mean 6. Two parts of two examples have the means 3 and 9. After two calls of `backward()`, `.grad` holds 12, twice the right value. Divide each part's loss by the number of parts. If the parts have different sizes, weight each one by its share of the examples.

**Try it.** Let `w` be 2 and `loss = w * w.detach() + w`. You run the forward pass and `backward()` twice without clearing. What is `w.grad`?

<details><summary>Check your reasoning</summary>

One pass gives ${2}+1=3$, since the detached factor is the constant 2. The second pass adds another 3. The answer is 6.

</details>

## Detach one copy
id: half_detached
difficulty: medium
minutes: 3
concepts: autograd, detach
placeholder: e.g. 007

What is `x.grad` after this code?

```python
x = torch.tensor(2., requires_grad=True)
y = x ** 2
loss = (y - y.detach() / 2) ** 2
loss.backward()
```

### Answer
- 016

### Hints
- For the backward pass, treat the detached value as a plain number.

### Explanation
The bracket is ${4}-2=2$. The detached half counts as the constant 2, so the derivative is ${2}\cdot2\cdot\frac{dy}{dx}=4\cdot2x=16$. Without `detach()` the loss would be $(y/2)^2$ with derivative 8. The value of the loss is the same in both cases, and only the gradient tells them apart. Methods that chase a fixed copy of their own output rely on this.

## Catch a silent broadcast
id: batch_broadcast
difficulty: medium
minutes: 3
concepts: PyTorch, broadcasting
placeholder: e.g. 007

A PyTorch model returns `p = torch.tensor([[1.], [4.]])`. The labels are `y = torch.tensor([1., 4.])`. What integer does `int(((p - y)**2).sum().item())` return?

### Answer
- 018

### Hints
- Align the shapes `(2, 1)` and `(2,)` from the right.

### Explanation
Subtraction produces `[[0, -3], [3, 0]]`. Squaring and adding gives 18. Use `p.squeeze(1)` before subtracting to compare corresponding samples only.

## Which temperature fits best?
id: pick_temperature
difficulty: medium
minutes: 8
concepts: cross-entropy, calibration

A trained classifier is too sure of itself. Dividing its logits by a temperature can fix that. `logits` has one row per example, `targets` holds the true classes and `temperatures` some positive candidates. For each candidate, compute the mean cross-entropy after dividing all logits by it. Return `[temperature, loss]` for the smallest loss and take the earlier candidate on a tie. Use PyTorch. Logits can be as large as 10,000.

For `logits=[[2, 0], [2, 0]]`, `targets=[0, 1]` and `temperatures=[1, 4]`, the model is right only half of the time, so the higher temperature wins. Return `[4, 0.7241]` up to rounding.

### Starter
```python
import torch
import torch.nn.functional as F

def solve(logits, targets, temperatures):
    pass
```

### Solution
```python
import torch
import torch.nn.functional as F

def solve(logits, targets, temperatures):
    z, y = torch.tensor(logits, dtype=torch.float64), torch.tensor(targets)
    losses = [F.cross_entropy(z / t, y).item() for t in temperatures]
    best = min(range(len(losses)), key=losses.__getitem__)
    return [temperatures[best], losses[best]]
```

### Tests
```python
solve([[2, 0], [2, 0]], [0, 1], [1, 4]) == [4, 0.7240769841801067]
solve([[3, 1, 0], [0, 2, 1], [1, 0, 4]], [0, 1, 2], [2, 1, 0.5]) == [0.5, 0.055441009921004425]
solve([[0, 0, 0]], [2], [5, 1, 3]) == [5, 1.0986122886681098]
solve([[10000, 0], [0, 10000], [10000, 0]], [0, 1, 1], [1, 100, 5000]) == [5000, 0.7935946777096393]
solve([[5, 1, 0], [4, 0, 1], [0, 6, 1], [1, 0, 3]], [0, 2, 1, 2], [0.5, 1, 1.5, 2, 3]) == [2, 0.647832887906519]
solve([[10000, 0], [0, 10000]], [1, 0], [2, 1]) == [2, 5000]
```

### Hints
- `F.cross_entropy` takes logits, not probabilities. What would go wrong with a softmax and a logarithm for huge logits?

### Editorial
`F.cross_entropy(z / t, y)` applies a stable log-softmax and averages over the examples. If you take the softmax first, a probability can round to 0 for logits near 10,000, and its logarithm is infinite. `min` with a key returns the first of several equal losses, which settles ties.

A temperature never changes which class has the highest score. The accuracy stays the same, and only the confidence changes. Choose the temperature on validation data, not on the test set.

```python
import torch
import torch.nn.functional as F

def solve(logits, targets, temperatures):
    z, y = torch.tensor(logits, dtype=torch.float64), torch.tensor(targets)
    losses = [F.cross_entropy(z / t, y).item() for t in temperatures]
    best = min(range(len(losses)), key=losses.__getitem__)
    return [temperatures[best], losses[best]]
```

## Differentiate a batch loss
id: batch_autograd
difficulty: medium
minutes: 10
concepts: PyTorch, autograd, regularization
summary: Compute a vector gradient with an L2 penalty.

Use PyTorch autograd. Given a nonempty matrix `X` of shape `(n, d)`, targets `y` of length `n`, weights `w` of length `d` and a nonnegative `lam`, return the gradient with respect to `w` as a flat list.

$$L=\frac{1}{n}\sum_i (X_iw-y_i)^2+\lambda\sum_j w_j^2$$

For `X=[[2]]`, `y=[1]`, `w=[3]` and `lam=0.5`, the answer is `[23.0]`. Use double precision.

### Starter
```python
import torch

def solve(X, y, w, lam):
    features = torch.tensor(X, dtype=torch.float64)
    target = torch.tensor(y, dtype=torch.float64)
    weights = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    pass
```

### Solution
```python
import torch

def solve(X, y, w, lam):
    features = torch.tensor(X, dtype=torch.float64)
    target = torch.tensor(y, dtype=torch.float64)
    weights = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    loss = (features @ weights - target).square().mean() + lam * weights.square().sum()
    loss.backward()
    return weights.grad.tolist()
```

### Tests
```python
solve([[2]], [1], [3], 0.5) == [23]
solve([[1, 0], [0, 1]], [1, 3], [2, 1], 0) == [1, -2]
solve([[0, 0, 0]], [5], [1, -1, 2], 0.25) == [0.5, -0.5, 1]
solve([[1], [2], [3]], [1, 2, 3], [1], 0) == [0]
solve([[1.2, 2], [3, -0.4], [1, 5]], [2, -1, 4], [0.3, 1.5], 0.2) == [6.341333333333332, 14.733333333333333]
```

### Hints
- `features @ weights` produces one prediction per row. Keep the targets one-dimensional too.
- Reduce the data term by a mean and the penalty by a sum. Then call `backward()` once.

### Editorial
Form `r = features @ weights - target`. Run `(r.square().mean() + lam * weights.square().sum()).backward()` and return `weights.grad.tolist()`. As a check, the gradient equals $\frac{2}{n}X^\top r+2\lambda w$. When all features vanish, only the penalty survives. The matrix operations take $O(nd)$ time.

## What should an untrained loss be?
id: first_loss
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: cross-entropy, debugging
summary: A check that catches bugs before the first training step.

You build a classifier for 20 classes. Before training, it gives every class nearly the same score. What is **100 times** the cross-entropy loss you should see, rounded to the nearest integer? Use $\ln 2\approx0.6931$ and $\ln 10\approx2.3026$.

### Answer
- 300

### Hints
- What probability does the correct class get?

### Explanation
Each class has probability $1/20$, so the loss is $\ln20=\ln2+\ln10\approx2.9957$. If your first printed loss is far from this, look for a bug in the labels, the reduction or the last layer before you spend time on training.

## The gradient of a ratio
id: ratio_gradient
difficulty: medium
minutes: 3
concepts: autograd, quotient rule
placeholder: e.g. 007

What is 100 times the last entry of `x.grad`?

```python
x = torch.tensor([2., 4., 4.], requires_grad=True)
((x * x).sum() / x.sum()).backward()
```

### Answer
- 044

### Hints
- `x` appears in the numerator and in the denominator.

### Explanation
The numerator is $q=36$ and the denominator is $s=10$. By the quotient rule the gradient is $\frac{2x_i s-q}{s^2}$, which is $\frac{80-36}{100}=0.44$ for the last entry. The answer is 44. If you treat the denominator as a constant, you get 0.8. The first entry has gradient ${0}.04$, so raising the small value hardly changes the ratio.

## One row from each image
id: pick_per_image
difficulty: medium
minutes: 3
concepts: advanced indexing
placeholder: e.g. 007

What is the result?

```python
x = torch.arange(24).reshape(2, 3, 4)
x[torch.arange(2), torch.tensor([2, 0])].sum()
```

### Answer
- 092

### Hints
- The two index lists are read in pairs. Which axis is left?

### Explanation
The pairs are $(0,2)$ and $(1,0)$, so the result has shape (2, 4). It holds row 2 of the first block, 8 to 11, and row 0 of the second, 12 to 15. The sums are 38 and 54, together 92. `x[:, [2, 0]]` is different: it takes both rows from both blocks and has shape (2, 2, 4).

## A small view with a long shadow
id: small_view
difficulty: medium
minutes: 3
concepts: views, storage
placeholder: e.g. 007

A `float32` tensor `x` has shape (200, 1000). You run `row = x[0]` and then `del x`. How many kilobytes does `row` keep in memory? Use 1 kB = 1000 bytes.

### Answer
- 800

### Hints
- Does `x[0]` copy the numbers?

### Explanation
`x[0]` is a view, and the storage lives as long as any tensor uses it. So all ${2}00\cdot1000\cdot4$ bytes stay, 800 kB, although `row` has only 4 kB of its own numbers. `x[0].clone()` copies the row and lets the rest go. The same thing makes memory grow when you collect small slices of large batches in a list.

## Round it, but keep the gradient
id: straight_through
difficulty: medium
minutes: 3
concepts: detach, straight-through
placeholder: e.g. 007

What is `x.grad` after this code?

```python
x = torch.tensor(2.6, requires_grad=True)
q = x + (x.round() - x).detach()
(q ** 3).backward()
```

### Answer
- 027

### Hints
- Find the value of `q` and its derivative separately.

### Explanation
The value of `q` is ${2}.6+(3-2.6)=3$. The detached bracket counts as a constant, so $dq/dx=1$. The gradient is ${3}q^2\cdot1=27$. Without the trick, `x.round()` has derivative 0 almost everywhere and nothing could learn. This straight-through estimator is used to train networks with rounded weights.

## Same shape, different tensor
id: view_or_transpose
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: PyTorch, view, transpose
summary: Two ways to get shape (3, 2), and only one keeps the columns.

What does this print?

```python
import torch
x = torch.arange(6).reshape(2, 3)
print((x.view(3, 2) - x.T).abs().sum().item())
```

### Answer
- 006

### Hints
- Write out both 3 by 2 tables. `view` reads the numbers in storage order.

### Explanation
`x.view(3, 2)` is `[[0, 1], [2, 3], [4, 5]]` and `x.T` is `[[0, 3], [1, 4], [2, 5]]`. The absolute differences are 0, 2, 1, 1, 2 and 0. Using `view` to swap axes mixes up examples and features, and no error tells you.

## Four small batches or one big one
id: micro_batches
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: gradient accumulation, learning rate
summary: Find the hidden change in a memory-saving trick.

A batch of 32 does not fit in memory. You split it into four batches of 8. For each you call `backward()` on its **mean** loss, and then you take a single SGD step with learning rate 0.1. You never clear or rescale the gradient in between. One step on the full batch's mean loss would do the same with a different learning rate. What is **100 times** that learning rate?

### Answer
- 040

### Hints
- Compare the sum of four means with the mean over all 32 examples.

### Explanation
Gradients add up, so the stored gradient is the sum of four batch means. That is four times the full-batch mean. The step equals one with learning rate 0.4. Divide each loss by 4 to get the intended update.

## Two ways to average a masked loss
id: masked_loss_gap
difficulty: medium
minutes: 3
concepts: masking, reductions
placeholder: e.g. 007

A batch has two sequences. The last two positions of the first sequence are padding.

```python
loss = torch.tensor([[2., 4., 5., 9.], [9., 3., 6., 12.]])
mask = torch.tensor([[1., 1., 0., 0.], [1., 1., 1., 1.]])
a = (loss * mask).sum() / mask.sum()
b = (loss * mask).mean()
```

What is 100 × (`a` − `b`)?

### Answer
- 150

### Hints
- Both have the same numerator. By what does each one divide?

### Explanation
The masked losses sum to ${6}+30=36$. `a` divides by the 6 real tokens and gives 6. `b` divides by all 8 positions and gives 4.5, so the answer is 150. With `b`, a batch with more padding looks better and gets smaller gradients, although the model is the same.

## One bias for every entry
id: one_shared_bias
difficulty: medium
minutes: 3
concepts: broadcasting, chain rule
placeholder: e.g. 007

What is `b.grad`?

```python
x = torch.full((4, 3), 2.0)
w = torch.ones(3, requires_grad=True)
b = torch.tensor(1.0, requires_grad=True)
(x * w + b).sum().pow(2).backward()
```

### Answer
- 864

### Hints
- How does the sum change when `b` grows by a small amount?

### Explanation
Every output is 3, so the sum is $s=12\cdot3=36$. The scalar `b` is added to all 12 entries, so $ds/db=12$. The gradient is ${2}s\cdot12=864$. Each entry of `w` touches only the four rows, with $x=2$, and gets ${2}\cdot36\cdot8=576$.

## One score for each pair
id: bilinear_scores
difficulty: medium
minutes: 10
concepts: batched products, einsum

For every row $i$, compute the score $x_i^\top Wy_i$. `x` has shape (n, a), `y` has shape (n, b) and `W` has shape (a, b). Use PyTorch without a loop and return a list of `n` numbers. Do not compute scores for pairs from different rows.

For `x=[[1,2]]`, `W=[[1,0,1],[0,1,0]]` and `y=[[3,4,5]]`, $x^\top W$ is `[1,2,1]`, so return `[16]`.

### Starter
```python
import torch

def solve(x, W, y):
    pass
```

### Solution
```python
import torch

def solve(x, W, y):
    x, W, y = (torch.tensor(v, dtype=torch.float64) for v in (x, W, y))
    return ((x @ W) * y).sum(1).tolist()
```

### Tests
```python
solve([[1,2]],[[1,0,1],[0,1,0]],[[3,4,5]]) == [16]
solve([[1,0],[0,1],[1,1]],[[1,2],[3,4]],[[1,0],[0,1],[1,-1]]) == [1.0, 4.0, -2.0]
solve([[2],[-3]],[[0.5]],[[4],[1]]) == [4.0, -1.5]
solve([[1,2,3],[4,5,6]],[[1],[0],[-1]],[[2],[3]]) == [-4.0, -6.0]
```

### Hints
- `x @ W` has shape (n, b), the same as `y`. What is left to do for each row?

### Editorial
`x @ W` handles the first product for all rows. Multiplying entry by entry with `y` and summing each row finishes it. The version `x @ W @ y.T` also contains the right numbers, on its diagonal, but it computes all $n^2$ pairs. For a batch of 10,000 that is 100 million scores for 10,000 answers.

`torch.einsum("na,ab,nb->n", x, W, y)` states the same thing. Attention with a learned weight between query and key is exactly this score.

```python
import torch

def solve(x, W, y):
    x, W, y = (torch.tensor(v, dtype=torch.float64) for v in (x, W, y))
    return ((x @ W) * y).sum(1).tolist()
```

## A softmax for each group
id: segment_softmax
difficulty: medium
minutes: 10
concepts: scatter, softmax, groups

Entry `i` has the score `scores[i]` and belongs to group `groups[i]`, a number from 0 to `n - 1`. Apply softmax inside each group and return the weights in the original order. Groups have different sizes and may be mixed up in the list or empty. Scores can be as large as 1000. Use PyTorch without a loop.

For `scores=[0,1000,0,1000]`, `groups=[0,1,0,1]` and `n=2`, return `[0.5,0.5,0.5,0.5]`.

### Starter
```python
import torch

def solve(scores, groups, n):
    pass
```

### Solution
```python
import torch

def solve(scores, groups, n):
    s = torch.tensor(scores, dtype=torch.float64)
    g = torch.tensor(groups, dtype=torch.long)
    top = torch.full((n,), -torch.inf, dtype=torch.float64).scatter_reduce(0, g, s, "amax")
    e = (s - top[g]).exp()
    total = torch.zeros(n, dtype=torch.float64).index_add(0, g, e)
    return (e / total[g]).tolist()
```

### Tests
```python
solve([0,1000,0,1000],[0,1,0,1],2) == [0.5,0.5,0.5,0.5]
solve([1,2,3],[0,0,0],1) == [0.09003057317038046, 0.24472847105479764, 0.6652409557748218]
solve([5,1,-1000,2,1],[2,0,2,0,3],4) == [1.0, 0.2689414213699951, 0.0, 0.7310585786300049, 1.0]
solve([-1000,-1001],[1,1],3) == [0.7310585786300049, 0.2689414213699951]
solve([3],[0],1) == [1.0]
```

### Hints
- Build one value per group, then use `value[groups]` to send it back to the entries.
- You need this pattern twice: for the largest score and for the sum of the exponentials.

### Editorial
The pattern is always the same: reduce the entries to one number per group, then index with `groups` to spread it out again. First find the largest score of each group and subtract it, so that no exponential overflows. Then sum the exponentials per group and divide.

One maximum for the whole list is not enough. A group whose scores are all around −1000 would turn into zeros next to a group around 1000, and the division would give `0/0`. Graph attention uses this function, with the receiving node as the group.

```python
import torch

def solve(scores, groups, n):
    s = torch.tensor(scores, dtype=torch.float64)
    g = torch.tensor(groups, dtype=torch.long)
    top = torch.full((n,), -torch.inf, dtype=torch.float64).scatter_reduce(0, g, s, "amax")
    e = (s - top[g]).exp()
    total = torch.zeros(n, dtype=torch.float64).index_add(0, g, e)
    return (e / total[g]).tolist()
```

## The mean so far, with gaps
id: masked_prefix_mean
difficulty: medium
minutes: 10
concepts: cumulative sums, masks

`x` and `mask` are matrices of the same shape. A mask entry of 0 marks a missing number. For each position, return the mean of the present numbers in the same row up to and including this position. If there are none yet, return 0. Use PyTorch without a loop.

For `x=[[9,2,7,4]]` and `mask=[[0,1,0,1]]`, return `[[0,2,2,3]]`.

### Starter
```python
import torch

def solve(x, mask):
    pass
```

### Solution
```python
import torch

def solve(x, mask):
    x = torch.tensor(x, dtype=torch.float64)
    m = torch.tensor(mask, dtype=torch.float64)
    total = (x * m).cumsum(1)
    count = m.cumsum(1)
    return (total / count.clamp(min=1)).tolist()
```

### Tests
```python
solve([[9,2,7,4]],[[0,1,0,1]]) == [[0,2,2,3]]
solve([[1,2,3],[4,5,6]],[[1,1,1],[0,0,1]]) == [[1.0, 1.5, 2.0], [0.0, 0.0, 6.0]]
solve([[5,5]],[[0,0]]) == [[0.0, 0.0]]
solve([[-2,4,6,8]],[[1,0,1,1]]) == [[-2.0, -2.0, 2.0, 4.0]]
solve([[3],[1]],[[1],[0]]) == [[3.0], [0.0]]
```

### Hints
- Divide a running sum by a running count. Which entries belong in each?
- Where nothing has been seen, the sum is 0. Which divisor keeps it 0?

### Editorial
Multiply by the mask before you accumulate, and accumulate the mask as well to count. A plain `cumsum` divided by the position number counts the gaps as zeros. `clamp(min=1)` changes only the places where the count is 0, and there the sum is 0 too, so the result is 0 and not `nan`.

No position uses a later value, so this is a safe feature for predicting the next number in a series. Causal attention with equal scores and a padding mask computes the same thing.

```python
import torch

def solve(x, mask):
    x = torch.tensor(x, dtype=torch.float64)
    m = torch.tensor(mask, dtype=torch.float64)
    total = (x * m).cumsum(1)
    count = m.cumsum(1)
    return (total / count.clamp(min=1)).tolist()
```

## Trace a reused tensor
id: shared_index_grad
difficulty: hard
minutes: 7
concepts: autograd, broadcasting, indexing
placeholder: e.g. 007

Compute the **sum of squares** of the entries of `x.grad` after this code runs.

```python
import torch
x = torch.tensor([1., 2., 3.], requires_grad=True)
a = x[[0, 1, 0]]
b = x[1:].reshape(2, 1)
(a * b).sum().backward()
```

### Answer
- 197

### Hints
- The two arrays broadcast to shape `(2, 3)`. Rewrite the sum as a product of two sums.
- The middle element appears in both factors. Apply the product rule.

### Explanation
The scalar is `(2x₀ + x₁)(x₁ + x₂)`. At the given input the factors are 4 and 5. The three derivatives are 10, 9 and 4, so the requested sum is `100 + 81 + 16 = 197`.

## Reverse a reduction
id: extra_5_reverse_a_reduction
difficulty: hard
minutes: 6
concepts: PyTorch
placeholder: e.g. 007

X is a 3 × 2 tensor of ones requiring gradients. Let `loss = X.sum(0).square().mean()`. Find the sum of squares of all six input gradients.

### Answer
- 054

### Hints
- Track the derivative of the mean of two squares.

### Explanation
Both column sums are 3. The loss is $(s_1^2+s_2^2)/2$, so its derivative in $s_j$ is $s_j=3$. A sum passes this on unchanged to each of the three entries in its column. All six gradients are 3, and ${6}\cdot3^2=54$.

## Follow one entry home
id: transposed_slice
difficulty: hard
minutes: 6
concepts: transpose, strides
placeholder: e.g. 007

What is `y.flatten()[3]`?

```python
x = torch.arange(24).view(4, 6)
y = x.t()[1::2, ::2]
```

### Answer
- 015

### Hints
- Find the shape of `y`. Which row and column of `y` hold entry 3?

### Explanation
`x.t()` has shape (6, 4), and the slice keeps its rows 1, 3, 5 and its columns 0, 2, so `y` has shape (3, 2). Entry 3 is row 1, column 1 of `y`. That is row 3, column 2 of `x.t()`, or `x[2, 3]`, which is ${2}\cdot6+3=15$. `flatten` follows the order of `y`, not the order in memory, and has to copy here.

## Route a maximum
id: extra_5_route_a_maximum
difficulty: hard
minutes: 6
concepts: PyTorch
placeholder: e.g. 007

Let `x = torch.tensor([2., 5., 1.], requires_grad=True)`. With `loss = x.max() * x.sum()`, what is the gradient on the middle entry?

### Answer
- 013

### Hints
- The middle value participates in both factors.

### Explanation
The loss is $m\cdot s$ with $m=5$ and $s=8$. The middle entry is the maximum and is also part of the sum, so its gradient is ${1}\cdot8+5\cdot1=13$. The other two entries only affect the sum and get 5 each.

## Three steps without zero_grad
id: forgotten_zero_grad
difficulty: hard
minutes: 6
concepts: gradient accumulation, SGD
placeholder: e.g. 007

The loss is $w^2/2$ and $w$ starts at 8. You take three steps of plain gradient descent with learning rate 0.5, but you forget `optimizer.zero_grad()`. What is the absolute value of $w$ after the third step?

### Answer
- 007

### Hints
- Keep two numbers: the weight, and the gradient that PyTorch has stored so far.

### Explanation
The gradient of the loss is $w$, and it is added to what is stored. Step 1 stores 8 and $w=4$. Step 2 stores ${8}+4=12$ and $w=-2$. Step 3 stores ${1}2-2=10$ and $w=-7$, so the answer is 7. With `zero_grad()` the weight would go 4, 2, 1. The old gradients act like momentum that never fades, so $w$ swings instead of settling.

## Unfold a sequence
id: transfer_5_unfold_a_sequence
difficulty: hard
minutes: 6
concepts: PyTorch
placeholder: e.g. 007

A length-10 tensor is unfolded into size-four windows with step two. The loss sums all window entries. What is the squared norm of the gradient on the original sequence?

### Answer
- 028

### Hints
- Count window memberships by position.

### Explanation
The windows start at 0, 2, 4 and 6. Positions 0, 1, 8 and 9 are in one window and positions 2 to 7 are in two, so the gradient is $(1,1,2,2,2,2,2,2,1,1)$. Its squared norm is ${4}\cdot1+6\cdot4=28$. As a check, the gradient sums to 16, the number of window entries.

## Differentiate a masked classifier
id: masked_ce
difficulty: hard
minutes: 18
concepts: PyTorch, cross-entropy, autograd

Each row of `logits` represents a classification decision. A boolean table `allowed` with the same shape marks eligible classes. An integer target of −1 means to ignore **that entire row**, which may have no eligible class. Every other target is an eligible zero-based class index.

Use PyTorch on CPU to compute the gradient of the **mean cross-entropy over nonignored rows** with respect to every original logit. Return a nested list shaped like the input. Invalid entries and ignored rows must receive zero gradient. If every row is ignored, return zeros.

The rectangular arrays are nonempty. Logits range from −10,000 to 10,000. For `logits=[[0, 0, 99]]`, `allowed=[[True, True, False]]` and `targets=[0]`, return `[[-0.5, 0.5, 0]]`.

### Starter
```python
import torch
import torch.nn.functional as F

def solve(logits, allowed, targets):
    z = torch.tensor(logits, dtype=torch.float64, requires_grad=True)
    mask = torch.tensor(allowed, dtype=torch.bool)
    y = torch.tensor(targets, dtype=torch.long)
    pass
```

### Solution
```python
import torch
import torch.nn.functional as F

def solve(logits, allowed, targets):
    z = torch.tensor(logits, dtype=torch.float64, requires_grad=True)
    mask = torch.tensor(allowed, dtype=torch.bool)
    y = torch.tensor(targets, dtype=torch.long)
    keep = y != -1
    if not keep.any():
        return torch.zeros_like(z).tolist()
    active = z[keep].masked_fill(mask[keep].logical_not(), -torch.inf)
    loss = F.cross_entropy(active, y[keep])
    return torch.autograd.grad(loss, z)[0].tolist()
```

### Tests
```python
solve([[0, 0, 99]], [[True, True, False]], [0]) == [[-0.5, 0.5, 0]]
solve([[1, 2]], [[False, False]], [-1]) == [[0, 0]]
solve([[3, 3], [7, 9], [1, 1]], [[True, True], [False, False], [True, True]], [0, -1, 1]) == [[-0.25, 0.25], [0, 0], [0.25, -0.25]]
solve([[0, 9, -3]], [[False, True, False]], [1]) == [[0, 0, 0]]
solve([[-10000, 10000]], [[True, True]], [0]) == [[-1, 1]]
solve([[0, 1, 4], [1, 3, 5]], [[True, True, False], [True, True, True]], [1, -1]) == [[0.26894142137, -0.26894142137, 0], [0, 0, 0]]
```

### Hints
- Drop ignored rows before normalizing. Softmax on a row of only negative infinities is undefined.
- Replace forbidden logits with a constant negative infinity. Differentiate the scalar loss with respect to the original tensor.

### Editorial
Let `keep = y != -1`. Handle the all-ignored case before taking a mean. For the other batches, use `masked_fill` on the active rows and feed those logits directly to cross-entropy. Autograd scatters gradients back to their original rows.

To verify by hand, subtract 1 from each target probability, leave other eligible probabilities unchanged and divide by the number of active rows. Each row of the gradient sums to zero.

## Fix the training loop that never learns
id: fix_training_loop
difficulty: hard
minutes: 25
concepts: PyTorch, training loop, debugging
summary: The code runs without an error. Four bugs keep it from learning.

A teammate fits a linear model with PyTorch. The code runs, prints numbers and never complains. The model is wrong. **Find and fix the four bugs.**

`X` has shape `(n, d)` and `y` has length `n`. The function should start from zero weights and a zero bias, take `epochs` full-batch SGD steps on the **mean squared error** and return `[weights, bias, losses]`. The list `losses` holds the loss **before** each step, so it has `epochs` entries.

For `X=[[1], [2]]`, `y=[3, 5]`, `lr=0.1` and `epochs=1`, the correct result is `[[1.3], 0.8, [17.0]]`.

Fix the starter instead of rewriting it. For each bug, say what you would have seen in the printed losses.

### Starter
```python
import torch

def solve(X, y, lr, epochs):
    X = torch.tensor(X, dtype=torch.float64)
    y = torch.tensor(y, dtype=torch.float64)
    w = torch.zeros(X.shape[1], 1, dtype=torch.float64, requires_grad=True)
    b = torch.zeros(1, dtype=torch.float64, requires_grad=True)
    optimizer = torch.optim.SGD([w], lr=lr)
    losses = []
    for epoch in range(1, epochs):
        prediction = X @ w + b
        loss = ((prediction - y) ** 2).mean()
        loss.backward()
        optimizer.step()
        losses.append(loss.item())
    return [w.flatten().tolist(), b.item(), losses]
```

### Solution
```python
import torch

def solve(X, y, lr, epochs):
    X = torch.tensor(X, dtype=torch.float64)
    y = torch.tensor(y, dtype=torch.float64)
    w = torch.zeros(X.shape[1], 1, dtype=torch.float64, requires_grad=True)
    b = torch.zeros(1, dtype=torch.float64, requires_grad=True)
    optimizer = torch.optim.SGD([w, b], lr=lr)
    losses = []
    for epoch in range(epochs):
        prediction = (X @ w + b).squeeze(1)
        loss = ((prediction - y) ** 2).mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(loss.item())
    return [w.flatten().tolist(), b.item(), losses]
```

### Tests
```python
solve([[1], [2]], [3, 5], 0.1, 1) == [[1.3], 0.8, [17.0]]  # one step
solve([[1], [2]], [3, 5], 0.1, 0) == [[0], 0, []]  # no steps
solve([[1], [2]], [3, 5], 0.1, 3) == [[1.84], 1.127, [17.0, 1.6849999999999992, 0.16925000000000018]]  # several steps
solve([[0], [0], [0]], [1, 2, 6], 0.25, 2) == [[0], 2.25, [13.666666666667, 6.916666666667]]  # only the bias can learn
solve([[1, 0], [0, 1], [1, 1], [2, -1]], [1, 2, 3, 0], 0.05, 40) == [[0.33189770246227385, 1.4310489210186987], 0.8372135343501006, [3.5, 2.6198437500000002, 2.0074930664062496, 1.5701256809692385, 1.249727260991707, 1.0094971654016967, 0.8256662750906096, 0.6825535125567279, 0.5695638113170501, 0.4793526497764801, 0.4066937948153775, 0.34777278287044866, 0.29973964896992294, 0.2604207358942221, 0.22812909671615478, 0.20153678518824525, 0.17958661316147884, 0.16142956120928642, 0.14637923630678978, 0.1338779389998733, 0.1234708447392018, 0.11478600614392345, 0.10751863620950214, 0.10141861181017604, 0.09628044762155621, 0.09193519650926921, 0.08824387222682764, 0.08509208765678077, 0.082385671472785, 0.08004707716666805, 0.07801243669715971, 0.07622914034185406, 0.0746538471595168, 0.07325084848010747, 0.07199072120426145, 0.07084921924604329, 0.06980636080190084, 0.06884567673088815, 0.06795359153456039, 0.06711891349998723]]  # two features
solve([[2]], [4], 0.1, 5) == [[1.6], 0.8, [16.0, 0.0, 0.0, 0.0, 0.0]]  # one example
```

### Hints
- Print `prediction.shape`, `y.shape` and `(prediction - y).shape`. How many numbers does the loss average?
- Which parameters does the optimizer know about?
- Run two steps by hand on one example. What is in `w.grad` at the start of the second step?

### Editorial
1. **Broadcasting.** `prediction` has shape `(n, 1)` and `y` has shape `(n,)`, so their difference is an `(n, n)` table. The model learns to predict the mean of `y` for every row. Use `.squeeze(1)`.
2. **A forgotten parameter.** The optimizer received only `w`, so the bias stays at zero.
3. **Old gradients.** Without `optimizer.zero_grad()`, each step uses the sum of all gradients so far. The loss swings or blows up.
4. **A missing step.** `range(1, epochs)` runs one time too few.

None of these raises an error. Three habits catch them. Check that the prediction and the target have the same shape, overfit a single tiny batch before training on everything, and confirm that every parameter changes after one step.

## Boss · Build your own autograd
id: tiny_autograd
difficulty: hard
minutes: 40
concepts: autograd, computation graph, backpropagation
summary: Write the engine inside loss.backward() in about 25 lines.

You have called `backward()` many times. Now write it, in plain Python or NumPy. The grader rejects `import torch`.

A computation is a list of numbers followed by a list of operations. `values` holds the inputs, which are nodes 0, 1, 2 and so on. Each entry of `ops` creates the next node from earlier ones.

| Operation | Value | Example |
| --- | --- | --- |
| `["add", i, j]` | node `i` + node `j` | `["add", 0, 1]` |
| `["mul", i, j]` | node `i` × node `j` | `["mul", 2, 2]` squares node 2 |
| `["relu", i]` | max(0, node `i`) | slope 0 at zero |
| `["tanh", i]` | tanh of node `i` | |

The last node is the output. Return `[output, grads]`, where `grads` has the derivative of the output with respect to every **input**. An input that the output does not depend on has gradient 0.

For `values=[3, 2]` and `ops=[["mul", 0, 1], ["add", 2, 0]]`, the output is ${3}\cdot2+3=9$ and the gradients are 3 and 3. Return `[9, [3, 3]]`.

A graph can have 20,000 operations, and one node can feed many others.

### Starter
```python
import math

def solve(values, ops):
    pass
```

### Solution
```python
import math

def solve(values, ops):
    v = list(values)
    for op, *at in ops:
        a = v[at[0]]
        if op == "add":
            v.append(a + v[at[1]])
        elif op == "mul":
            v.append(a * v[at[1]])
        elif op == "relu":
            v.append(max(0, a))
        else:
            v.append(math.tanh(a))
    g = [0.0] * len(v)
    g[-1] = 1.0
    for n in range(len(ops) - 1, -1, -1):
        op, *at = ops[n]
        out = len(values) + n
        up, i = g[out], at[0]
        if op == "add":
            g[i] += up
            g[at[1]] += up
        elif op == "mul":
            j = at[1]
            left, right = v[i], v[j]
            g[i] += up * right
            g[j] += up * left
        elif op == "relu":
            g[i] += up * (v[i] > 0)
        else:
            g[i] += up * (1 - v[out] ** 2)
    return [v[-1], g[:len(values)]]
```

### Files
```python file=problem.py
import ast
import math
import signal
from pathlib import Path

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail a case that runs far longer than one pass over the graph needs."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: visit each node once, not each path")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def reference(values, ops):
    v = list(values)
    for op, *at in ops:
        a = v[at[0]]
        v.append(a + v[at[1]] if op == "add" else a * v[at[1]] if op == "mul" else max(0, a) if op == "relu" else math.tanh(a))
    g = [0.0] * len(v)
    g[-1] = 1.0
    for n in range(len(ops) - 1, -1, -1):
        op, *at = ops[n]
        out = len(values) + n
        up, i = g[out], at[0]
        if op == "add":
            g[i] += up
            g[at[1]] += up
        elif op == "mul":
            left, right = v[i], v[at[1]]
            g[i] += up * right
            g[at[1]] += up * left
        elif op == "relu":
            g[i] += up * (v[i] > 0)
        else:
            g[i] += up * (1 - v[out] ** 2)
    return [v[-1], g[:len(values)]]


def cases():
    chain = [["add", 0, 1]] + [["add", n, 1] for n in range(2, 20_001)]
    doubling = [["add", 0, 0]] + [["add", n, n] for n in range(1, 40)]
    neuron = [["mul", 0, 1], ["mul", 2, 3], ["add", 5, 6], ["add", 7, 4], ["tanh", 8], ["mul", 9, 9]]
    return [
        {"_name": "example", "values": [3, 2], "ops": [["mul", 0, 1], ["add", 2, 0]]},
        {"_name": "square", "values": [5], "ops": [["mul", 0, 0]]},
        {"_name": "unused input", "values": [1, 4, 2], "ops": [["mul", 0, 2]]},
        {"_name": "closed gate", "values": [-2, 3], "ops": [["relu", 0], ["mul", 2, 1], ["add", 3, 1]]},
        {"_name": "gate at zero", "values": [0, 3], "ops": [["relu", 0], ["mul", 2, 1]]},
        {"_name": "one neuron", "values": [0.5, -1, 2, 0.25, 0.1], "ops": neuron},
        {"_name": "node used after it fed another", "values": [2, 3], "ops": [["mul", 0, 1], ["mul", 2, 0], ["add", 2, 3], ["mul", 4, 2]]},
        {"_name": "no operations", "values": [7], "ops": []},
        {"_name": "a trillion paths", "values": [1], "ops": doubling},
        {"_name": "20,000 steps deep", "values": [1, 0.001], "ops": chain},
    ]


def call(module, args):
    for node in ast.walk(ast.parse(Path(module.__file__).read_text())):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        assert not any(n.split(".")[0] in ("torch", "jax", "tensorflow", "autograd") for n in names), "write the backward pass yourself: no autograd library"
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="tiny_autograd", title="Boss · Build your own autograd", difficulty="hard",
                   summary="reverse-mode differentiation", params=["values", "ops"],
                   reference=reference, functional_cases=cases, call=call)
```

### Hints
- First compute and keep every node's value. The backward pass needs them.
- Give the last node gradient 1. In which order can you visit the nodes so that a node's gradient is complete before you pass it on?
- Add into a gradient with `+=`. A node that feeds two others receives two contributions. What happens for `["mul", i, i]`?

### Editorial
Each operation only uses earlier nodes, so the list is already in a valid order. Walk it backward. When you reach a node, everything that depends on it has already sent its share, so its gradient is final. Pass it to the node's inputs, multiplied by the local slope.

- `add` passes the gradient unchanged to both inputs.
- `mul` multiplies it by the **other** input's value.
- `relu` passes it if the input was positive.
- `tanh` multiplies it by $1-\text{output}^2$.

Adding instead of assigning handles shared nodes, including `["mul", i, i]`, which gets both halves of ${2}x$.

A recursive solution that follows every path gives the right derivative on small graphs. It then takes $2^{40}$ steps on the doubling case and exceeds Python's recursion limit on the deep chain. Visiting each node once is what makes backpropagation cost about the same as the forward pass, for networks with millions of weights.

# Deep learning foundations
boss: moons_from_scratch
Trace a multilayer perceptron by hand and implement its backward pass.

## Follow the active paths
id: network_lesson
minutes: 7
concepts: MLP, ReLU, parameters
summary: See what a hidden unit computes and count the weights in a network.

A **neuron** takes a weighted sum, adds a bias and often applies an extra rule called an **activation function**. A **hidden layer** is a group of neurons between the input and output. A multilayer perceptron (MLP) connects each input of a layer to every neuron in the next one.

<figure class="diagram">
<svg role="img" aria-label="Two inputs connect to three hidden units, which connect to one output. Six plus three weights and four biases give thirteen trainable values." viewBox="0 0 340 196" width="520" text-anchor="middle">
<text class="d-text d-bold" x="39" y="18">Inputs</text>
<text class="d-text d-bold" x="168" y="18">Hidden layer</text>
<text class="d-text d-bold" x="301" y="18">Output</text>
<path class="d-line" d="M59 65L146 46"/>
<path class="d-line" d="M59 65L146 98"/>
<path class="d-line" d="M59 65L146 150"/>
<path class="d-line" d="M59 131L146 46"/>
<path class="d-line" d="M59 131L146 98"/>
<path class="d-line" d="M59 131L146 150"/>
<path class="d-line" d="M190 46L279 98"/>
<path class="d-line" d="M190 98L279 98"/>
<path class="d-line" d="M190 150L279 98"/>
<rect class="d-a" x="15" y="47" width="44" height="36" rx="5"/><text class="d-text d-bold" x="37" y="69.5">x₁</text>
<rect class="d-a" x="15" y="113" width="44" height="36" rx="5"/><text class="d-text d-bold" x="37" y="135.5">x₂</text>
<rect class="d-b" x="146" y="29" width="44" height="34" rx="5"/><text class="d-text d-bold" x="168" y="50.5">h₁</text>
<rect class="d-b" x="146" y="81" width="44" height="34" rx="5"/><text class="d-text d-bold" x="168" y="102.5">h₂</text>
<rect class="d-b" x="146" y="133" width="44" height="34" rx="5"/><text class="d-text d-bold" x="168" y="154.5">h₃</text>
<rect class="d-c" x="279" y="81" width="44" height="34" rx="5"/><text class="d-text d-bold" x="301" y="102.5">p</text>
<text class="d-text d-bold" x="170" y="190">9 connections + 4 biases = 13 parameters</text>
</svg>
<figcaption>Each connecting line has one weight. Give each hidden and output unit its own bias. The input values come from the data.</figcaption>
</figure>

For a layer with $d$ input features and $m$ output units, count $dm$ weights and $m$ biases. This gives $m(d+1)$ trainable values, also called **parameters**.

#### Why introduce a nonlinearity?

Two straight-line rules still give a straight line. For instance, applying $g(u)=3u+1$ after $f(x)=2x$ gives ${6}x+1$. **ReLU**, short for rectified linear unit, introduces a bend by replacing negative values with zero. Positive values pass through unchanged.

Try one hidden unit with $x=2$, weight 3 and bias −1. Its weighted input is $z=3x-1=5$. Its output is $h=\max(0,z)=5$. If the final weight is 2 and the output bias is zero, the prediction is $p=2h=10$. This calculation from input to prediction is the **forward pass**.

#### Why can predictions change between runs?

**Dropout** randomly turns off some activations during training. If half are dropped, the surviving values double to keep the average unchanged over many trials. **Batch normalization** uses the batch's mean and variance to standardize values during training, then applies a learned scale and offset.

Use `model.eval()` for validation. It switches off dropout and makes default batch normalization use stored averages. Separately, `torch.no_grad()` saves work by skipping gradient recording. Call `model.train()` when you resume training.

**Try it.** For the one-unit example, change the input to 0. What happens to the prediction?

<details><summary>Check your reasoning</summary>

The weighted input becomes −1. ReLU outputs zero, so the prediction is zero. Small changes around this input still produce zero. That flat region will matter in the backward pass.

</details>

## Walk through two gates
id: gate_walk
difficulty: easy
minutes: 4
concepts: ReLU, forward pass, slope
summary: One forward pass, then one step backward.

A tiny network has two inputs, two hidden units and one output.

$$h_1=\max(0,\;x_1+2x_2-3),\qquad h_2=\max(0,\;-x_1+x_2),\qquad y=2h_1-4h_2+1$$

### Blanks
At $x=(1,3)$ the hidden values are $h_1=$ [[4]] and $h_2=$ [[2]], so the output is $y=$ [[1]]. If you increase $x_1$ a tiny bit, $y$ changes [[6]] times as fast. If you move the input to $x=(3,1)$ instead, $h_2$ becomes [[0]].

### Hints
- For the slope, follow both paths from $x_1$ to $y$ and add them.

### Explanation
$h_1=1+6-3=4$, $h_2=-1+3=2$ and $y=8-8+1=1$. The path through $h_1$ contributes ${2}\cdot1$ and the path through $h_2$ contributes $-4\cdot(-1)$, for a total slope of 6. At $(3,1)$ the second gate sees −2 and closes.

## Count the trainable values
id: mlp_size
difficulty: easy
minutes: 3
placeholder: e.g. 007
concepts: MLP, parameter count
summary: Account for weights and biases in a two-layer network.

An MLP maps 6 inputs to 8 hidden units, applies ReLU, then maps to 3 logits. Both linear layers have a bias for every output. How many trainable scalars are there?

### Answer
- 083

### Hints
- A linear layer with input width $d$ and output width $m$ has $m(d+1)$ parameters with bias.

### Explanation
Each output needs one weight per input and a bias. That is ${8}\cdot(6+1)=56$ for the first layer and ${3}\cdot(8+1)=27$ for the second, 83 in total. ReLU has nothing to train.

## Trace the error backward
id: backward_paths
minutes: 8
concepts: backpropagation, chain rule, transpose
summary: Multiply slopes along a path and add contributions where paths meet.

Use the same one-unit network. The prediction is 10 and the target is 7. With half-squared error, the loss is $L=(10-7)^2/2=4.5$. The first slope on the way back is $p-y=3$.

<figure class="diagram">
<svg role="img" aria-label="Forward pass reads left to right from input 2 to prediction 10. Backward pass reads right to left from slope 3 to input gradient 18." viewBox="0 0 340 177" width="520" text-anchor="middle">
<text class="d-text d-bold" x="170" y="17">Forward values →</text>
<rect class="d-a" x="3" y="30" width="61" height="33" rx="5"/><text class="d-text d-bold" x="33.5" y="51">x = 2</text>
<rect class="d-a" x="94" y="30" width="61" height="33" rx="5"/><text class="d-text d-bold" x="124.5" y="51">z = 5</text>
<rect class="d-a" x="185" y="30" width="61" height="33" rx="5"/><text class="d-text d-bold" x="215.5" y="51">h = 5</text>
<rect class="d-a" x="276" y="30" width="61" height="33" rx="5"/><text class="d-text d-bold" x="306.5" y="51">p = 10</text>
<path class="d-line" d="M67 46L91 46M86 43L91 46L86 49"/>
<path class="d-line" d="M158 46L182 46M177 43L182 46L177 49"/>
<path class="d-line" d="M249 46L273 46M268 43L273 46L268 49"/>
<text class="d-text d-bold" x="170" y="87">← Backward slopes</text>
<rect class="d-b" x="3" y="100" width="61" height="33" rx="5"/><text class="d-text d-bold" x="33.5" y="121">18</text>
<rect class="d-b" x="94" y="100" width="61" height="33" rx="5"/><text class="d-text d-bold" x="124.5" y="121">6</text>
<rect class="d-b" x="185" y="100" width="61" height="33" rx="5"/><text class="d-text d-bold" x="215.5" y="121">6</text>
<rect class="d-b" x="276" y="100" width="61" height="33" rx="5"/><text class="d-text d-bold" x="306.5" y="121">3</text>
<path class="d-line" d="M91 116L67 116M72 119L67 116L72 113"/>
<path class="d-line" d="M182 116L158 116M163 119L158 116L163 113"/>
<path class="d-line" d="M273 116L249 116M254 119L249 116L254 113"/>
<text class="d-text" x="79" y="154">× 3</text>
<text class="d-text" x="170" y="154">× 1</text>
<text class="d-text" x="261" y="154">× 2</text>
</svg>
<figcaption>Start at the right of the lower row. Multiply by the output weight, then the ReLU slope, then the input weight.</figcaption>
</figure>

**Backpropagation** applies the chain rule in reverse order. At each operation, multiply the slope arriving from the right by the operation's own slope.

1. $p=2h$. Multiply the incoming 3 by 2 to get 6.
2. $h=\max(0,z)$. Here $z$ is positive, so the slope is 1. Keep 6. For negative values the slope is 0. In these exercises we also use 0 at exactly zero.
3. $z=wx+b$. To find the input gradient, multiply 6 by $w=3$ to get 18. For the **weight** gradient, multiply 6 by $x=2$ to get 12 instead.

#### What changes with two hidden units?

Suppose the two weighted inputs are $z_1=2x_1+x_2$ and $z_2=-x_1+3x_2$. The slopes arriving at them after the ReLU step are 4 and 5. Both depend on $x_1$, so add the two paths.

- For $x_1$, collect its coefficients 2 and −1. The gradient is ${2}\cdot4-1\cdot5=3$.
- For $x_2$, collect 1 and 3. The gradient is ${1}\cdot4+3\cdot5=19$.

The weights of a hidden unit occupy one row of $W$. The coefficients for a single input occupy a **column**. Transposing turns columns into rows, so `W.T @ dz` computes both sums in one line. Here `dz` means the list of slopes at the weighted inputs.

```python
import numpy as np
W = np.array([[2, 1], [-1, 3]])
dz = np.array([4, 5])
print(W.T @ dz)  # [ 3 19]
```

**Try it.** If the second unit was inactive, so its incoming slope became 0, what would the two input gradients be?

<details><summary>Check your reasoning</summary>

Only the first row contributes. Multiply its weights by 4 to get `[8, 4]`. You can verify this by changing `dz` to `[4, 0]`.

</details>

## One batch, then evaluation
id: running_stats
difficulty: medium
minutes: 3
concepts: batch normalization, running statistics

What does this print?

```python
bn = torch.nn.BatchNorm1d(1, eps=1e-9, momentum=0.5, affine=False)
bn(torch.tensor([[1.], [2.], [6.]]))
bn.eval()
print(round(bn(torch.tensor([[15.5]])).item()))
```

The running mean starts at 0 and the running variance at 1. Each update moves them halfway to the batch statistics. For the running variance, PyTorch uses the batch variance that divides by $n-1$.

### Answer
- 007

### Hints
- Update both running values by hand. Evaluation uses only these.

### Explanation
The batch has mean 3 and variance $(4+1+9)/2=7$. The running mean becomes $\frac{0+3}2=1.5$, and the running variance $\frac{1+7}2=4$. In evaluation mode the output is $(15.5-1.5)/\sqrt4=7$. In training mode this call would fail, because one value has no spread to divide by.

## Add the paths
id: shared_gradient
difficulty: medium
minutes: 3
placeholder: e.g. 007
concepts: backpropagation, ReLU
summary: Add a direct gradient to the contributions from hidden units.

Let $r(z)=\max(0,z)$ and $p=3r(2x-1)+5r(1-x)+x$. The loss is $L=(p-8)^2/2$. Find $dL/dx$ at $x=2$.

### Answer
- 021

### Hints
- Evaluate each gate before differentiating it.
- Remember the direct $+x$ term.

### Explanation
The two activations are 3 and 0, so $p=11$. The derivative of the output is ${3}\cdot2+0+1=7$. Multiplying by the residual 3 gives 21.

## How noisy is this neuron?
id: noisy_neuron
difficulty: medium
minutes: 3
concepts: dropout, variance
placeholder: e.g. 007

A neuron has the inputs 2, 1 and 3, the weights 1, −4 and 2, and the bias 5. During training each input is dropped independently with probability 0.2, and the others are divided by 0.8. What is the variance of the neuron's output before the activation?

### Answer
- 014

### Hints
- Find the variance of one input times its weight. The signs and the bias need a moment of thought.

### Explanation
A term $a$ becomes $a/0.8$ with probability 0.8 and 0 otherwise. Its variance is $a^2\left(\frac1{0.8}-1\right)=\frac{a^2}4$. The terms are 2, −4 and 6, whose squares add up to 56, so the variance is 14. The bias shifts the output and adds no noise. The mean stays at ${2}-4+6+5=9$, but the noise has a standard deviation of 3.7.

## Backpropagate through a hidden layer
id: manual_backprop
difficulty: medium
minutes: 12
concepts: backpropagation, NumPy, ReLU
summary: Compute the gradient of a scalar loss with respect to a feature vector.

Implement the backward pass in NumPy without autograd. For a single input vector `x` of length `d`, `W` has shape `(h, d)`. The hidden bias `b` and output weights `v` each have length `h`. The target `y` is a scalar.

$$z=Wx+b,\quad p=v^\top\operatorname{ReLU}(z),\quad L=(p-y)^2/2$$

Return $\nabla_x L$ as a flat list. When a value going into ReLU is exactly zero, use a derivative of zero. For `x=[2]`, `W=[[3]]`, `b=[-1]`, `v=[2]` and `y=7`, return `[18]`.

### Starter
```python
import numpy as np

def solve(x, W, b, v, y):
    W = np.asarray(W, dtype=float)
    v = np.asarray(v, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(x, W, b, v, y):
    W = np.asarray(W, dtype=float)
    v = np.asarray(v, dtype=float)
    z = W @ x + b
    p = v @ np.maximum(z, 0)
    return (W.T @ ((p-y)*v*(z > 0))).tolist()
```

### Tests
```python
solve([2], [[3]], [-1], [2], 7) == [18]
solve([1, 2], [[1, 1], [-1, 0], [2, -1]], [0, 0, 0], [2, 5, 8], 4) == [4, 4]
solve([0, 1], [[1, 2], [3, 0]], [0, 1], [1, -1], 3) == [4, -4]
solve([1], [[-1], [2]], [-1, -2], [4, 1], 19) == [0]
solve([1, -2, 0.5], [[1, 2, 3], [0, -1, 2]], [0.5, 0], [2, -3], 4) == [0.0, -39.0, 78.0]
```

### Hints
- Save the pre-activation `z` from the forward pass and compute a boolean mask `z > 0`.
- The gradient at the hidden pre-activation is the residual times `v` times that mask. Map it back to the input dimension.

### Editorial
Compute `z = W @ x + b` and `p = v @ np.maximum(z, 0)`. The loss sends `p-y` into the output. Each active unit multiplies by its own output weight. The transpose adds the paths into each input coordinate.

```python
dz = (p - y) * v * (z > 0)
return (W.T @ dz).tolist()
```

Both passes take $O(hd)$ time. The saved pre-activations require $O(h)$ space. Using `>=` at zero violates the chosen derivative convention.

## Keep the signal alive
id: signal_lesson
difficulty: medium
minutes: 8
concepts: initialization, residual connections, momentum
summary: See why deep networks explode or fade, and three standard repairs.

Stack 20 layers with random weights. If each layer makes the signal a little larger, the output is huge. If each makes it a little smaller, nothing arrives. The gradient has the same problem on its way back.

#### Choose the size of the weights

One output is a sum over $n$ inputs, $z=\sum_i w_ix_i$. With independent weights of mean 0 and variance $s^2$, the variances of the terms add up:

$$E[z^2]=n\,s^2\,E[x^2]$$

So a layer multiplies the mean square by $ns^2$. With $n=100$ and a standard deviation of 0.1, the factor is 1. Doubling the weights makes it 4.

<figure class="diagram">
<svg role="img" aria-label="Mean square after five layers on a logarithmic scale. Factor 4 per layer reaches 1024, factor 1 stays at 1 and factor one quarter falls to about 0.001." viewBox="0 0 340 170" width="520" text-anchor="middle">
<path class="d-line" d="M40 85H270M40 14V156"/>
<path d="M40 85L260 20" fill="none" stroke="var(--d-c-ink)" stroke-width="3"/>
<path d="M40 85L260 85" fill="none" stroke="var(--d-a-ink)" stroke-width="3"/>
<path d="M40 85L260 150" fill="none" stroke="var(--d-b-ink)" stroke-width="3"/>
<text class="d-text d-bold" x="298" y="24">1,024</text><text class="d-text d-bold" x="298" y="89">1</text><text class="d-text d-bold" x="298" y="154">0.001</text>
<text class="d-text" x="132" y="38">s = 0.2</text><text class="d-text" x="180" y="78">s = 0.1</text><text class="d-text" x="132" y="142">s = 0.05</text>
</svg>
<figcaption>Five layers with 100 inputs each, on a logarithmic scale. A factor of two in the weights decides between a dead and an exploding network.</figcaption>
</figure>

ReLU sets the negative half to zero. If $z$ is symmetric around 0, that halves the mean square, so the weights need twice the variance.

#### Give the gradient a shortcut

A **residual block** computes $x+F(x)$. Its slope is ${1}+F'(x)$. Three layers with slope 0.1 pass on a gradient of ${0}.1^3=0.001$. As residual blocks they pass on ${1}.1^3\approx1.33$. Even a block that has learned nothing lets the gradient through.

#### Start the backward pass right

For softmax followed by cross-entropy, the gradient with respect to the scores is $p-y$, the probabilities minus the target. With $p=(0.7,0.3)$ and the second class correct, it is $(0.7,-0.7)$. It is large when the model is wrong and fades when it is right. No slope of a saturated function gets in the way.

#### Steady the steps

**Momentum** keeps a velocity, $v\leftarrow\beta v+g$, and moves the weights by $-\eta v$. Gradients that keep their direction add up. For a constant gradient, $v$ approaches $g/(1-\beta)$, so $\beta=0.9$ makes the steps up to ten times longer. Gradients that change their sign cancel.

**Try it.** A layer has 50 inputs and is followed by ReLU. Which weight variance keeps the mean square the same from layer to layer?

<details><summary>Check your reasoning</summary>

The layer multiplies the mean square by ${50}s^2$, and ReLU halves it. The product is 1 for $s^2=2/50=0.04$, a standard deviation of 0.2. This choice is called He initialization, and PyTorch offers it as `kaiming_normal_`.

</details>

## Keep the signal the same size
id: init_scale
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: initialization, variance
summary: Choose the spread of random weights so that a deep network neither explodes nor fades.

A linear layer has 400 inputs and no bias. The inputs are independent with mean 0 and variance 1. The weights are drawn independently with mean 0 and standard deviation $\sigma$. You want every output to have variance 1 as well. What is **1,000 times** $\sigma$?

### Answer
- 050

### Hints
- The variance of a product of independent zero-mean variables is the product of the variances. How many products add up?

### Explanation
Each output adds 400 independent products, each with variance $\sigma^2$, so its variance is ${400}\sigma^2$. Setting that to 1 gives $\sigma=1/20=0.05$. With $\sigma=0.1$ every layer would double the typical size, and 20 layers would multiply it by about a million.

## Where three kinks lead
id: sum_of_relus
difficulty: medium
minutes: 3
concepts: ReLU, piecewise linear
placeholder: e.g. 007

A network computes $f(x)=2\,\mathrm{ReLU}(x)-3\,\mathrm{ReLU}(x-4)+\mathrm{ReLU}(x-10)$. What is $f(500)$?

### Answer
- 002

### Hints
- What is the slope of $f$ to the right of the last kink?

### Explanation
The slopes add up from left to right: 2, then ${2}-3=-1$, then $-1+1=0$. So $f$ rises to 8 at $x=4$, falls to 2 at $x=10$, and stays there. The answer is 2. Reading slopes this way lets you draw any network with one hidden layer, or design one for a given shape.

## A network that shares its weights
id: tied_weights
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: parameter count, weight sharing
summary: Count what the optimizer actually stores.

An autoencoder squeezes 30 inputs into 12 hidden values and expands them back to 30. The second layer uses the **transpose of the first layer's weight matrix**. Each layer has its own bias vector. How many trainable numbers are there?

### Answer
- 402

### Hints
- A shared matrix is stored once, however often it is used.

### Explanation
The matrix holds ${30}\cdot12=360$ numbers. The biases add 12 and 30. The total is 402. Separate matrices would need 762.

## A silent unit
id: dead_gate
difficulty: medium
minutes: 3
concepts: A silent unit

A hidden unit has strictly negative preactivations for every example and standard ReLU. What is the gradient from this data-loss path to its bias?

### Choices
- [ ] One
- [ ] Always negative
- [ ] Equal to its weight
- [ ] Infinite
- [x] Zero

### Hints
- Look at the slope on the negative half-line.

### Explanation
For a negative input, ReLU outputs 0 and its slope is 0, so no example passes any gradient to the bias. The unit is dead: gradient descent on this loss can't bring it back. A leaky ReLU keeps a small slope there and avoids this.

## Dropped twice
id: double_dropout
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: dropout, variance
summary: Two dropout layers in a row are one stronger dropout layer.

An activation equal to 4 passes through two inverted dropout layers in a row during training. The first drops values with probability 0.5 and the second with probability 0.2, independently. What is the variance of the result?

### Answer
- 024

### Hints
- What is the probability of surviving both layers, and how large is a survivor?

### Explanation
A value survives both with probability ${0.5}\cdot0.8=0.4$ and becomes ${4}/0.4=10$. The mean stays 4. The variance is ${0.4}\cdot100-16=24$.

## How long does the last unit fire?
id: active_interval
difficulty: medium
minutes: 3
concepts: ReLU, activation regions
placeholder: e.g. 007

A small network computes $h_1=\mathrm{ReLU}(x)$, $h_2=\mathrm{ReLU}(x-4)$ and the output $\mathrm{ReLU}(h_1-2h_2-1)$. The output is positive exactly on one interval of $x$. How long is it?

### Answer
- 006

### Hints
- Write $h_1-2h_2$ without ReLUs, once for ${0}\le x\le4$ and once for $x>4$.

### Explanation
Between 0 and 4 the inner value is $x-1$, which is positive for $x>1$. Beyond 4 it is $x-2(x-4)-1=7-x$, which is positive for $x<7$. The interval from 1 to 7 has length 6. A second layer can switch on for a bounded region, which a single ReLU of $x$ never does.

## One dead block
id: skip_rescue
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: residual connections, chain rule
summary: See what a skip connection saves.

Three layers are applied in a row. At the current input their own slopes are 1, 0 and 4. Without skip connections the slope of the whole stack is their product, 0, and nothing before the stack learns. Now wrap each layer in a skip connection, so that each block computes $x+F(x)$. What is the slope of the whole stack?

### Answer
- 010

### Hints
- What is the slope of $x+F(x)$ when the slope of $F$ is 0?

### Explanation
Each block has slope $1+F'$, giving 2, 1 and 5. Their product is 10. The dead layer passes the gradient through unchanged. This is the main reason that networks with 100 layers can be trained.

## Cool down a confident model
id: temperature_odds
difficulty: medium
minutes: 3
concepts: softmax, temperature
placeholder: e.g. 007

A model with two classes gives the winner a probability of 90%. You divide both logits by a temperature of 2 and apply softmax again. What is the winner's probability in percent?

### Answer
- 075

### Hints
- Work with odds. What does halving a logit difference do to them?

### Explanation
Odds of ${0}.9:0.1$ are 9, which is $e^{\Delta}$ for the logit difference $\Delta$. Halving $\Delta$ takes the square root, so the new odds are 3 and the probability is ${3}/4=75\%$. The winner stays the same, only the confidence changes. This is why temperature scaling can repair calibration without changing the accuracy.

## Two weights step together
id: simultaneous_step
difficulty: medium
minutes: 3
concepts: gradient descent, chain rule
placeholder: e.g. 007

A tiny network predicts $p=ab$ with $a=2$ and $b=3$. The target is 4 and the loss is $(p-4)^2$. You take one gradient descent step with learning rate 0.1 on both weights. What is 100 times the new prediction?

### Answer
- 176

### Hints
- Compute both gradients before you change either weight.

### Explanation
The residual is 2, so $dL/da=2\cdot2\cdot3=12$ and $dL/db=2\cdot2\cdot2=8$. The new weights are ${2}-1.2=0.8$ and ${3}-0.8=2.2$, and the prediction is 1.76. The answer is 176. The step overshoots: the error grows from 2 to 2.24 in size, although each weight moved in the right direction. The learning rate is too large.

## Backpropagate through a smooth gate
id: swish_backward
difficulty: medium
minutes: 9
concepts: chain rule, activations

The activation $f(z)=z\cdot\sigma(z)$ is called SiLU or Swish, where $\sigma$ is the sigmoid. `upstream` holds the derivative of the loss with respect to each output. Return the derivative with respect to each `z`. Inputs can be as large as 1000 in size, and `math.exp` must not overflow.

For `z=[0]` and `upstream=[4]`, the slope is $\sigma(0)=0.5$, so return `[2]`.

### Starter
```python
import math

def solve(z, upstream):
    pass
```

### Solution
```python
import math

def solve(z, upstream):
    def sigmoid(v):
        if v >= 0:
            return 1 / (1 + math.exp(-v))
        e = math.exp(v)
        return e / (1 + e)
    out = []
    for v, g in zip(z, upstream):
        s = sigmoid(v)
        out.append(g * (s + v * s * (1 - s)))
    return out
```

### Tests
```python
solve([0],[4]) == [2]
solve([1,-1,3],[1,1,-2]) == [0.9276705118714867, 0.07232948812851325, -2.176208212030339]
solve([1000,-1000],[2,2]) == [2.0, 0.0]
solve([-1.2784645427610738],[1]) == [-2.7755575615628914e-17]
solve([],[]) == []
solve([0.5,-6],[0,10]) == [0.0, -0.12326432591525514]
```

### Hints
- $z$ appears twice in $z\cdot\sigma(z)$, so you need the product rule.
- $\sigma'=\sigma(1-\sigma)$. For very negative $z$, write $\sigma$ with $e^{z}$ instead of $e^{-z}$.

### Editorial
The product rule gives $f'(z)=\sigma(z)+z\,\sigma(z)(1-\sigma(z))$. For large positive inputs it tends to 1, for large negative ones to 0, much like ReLU. Near $z=-1.278$ the slope is 0, and below that it is slightly negative: the function goes down before it goes up.

`math.exp(1000)` raises an error, so the sigmoid needs two forms. Both are equal on paper, and each is used where its exponential is at most 1.

```python
import math

def solve(z, upstream):
    def sigmoid(v):
        if v >= 0:
            return 1 / (1 + math.exp(-v))
        e = math.exp(v)
        return e / (1 + e)
    out = []
    for v, g in zip(z, upstream):
        s = sigmoid(v)
        out.append(g * (s + v * s * (1 - s)))
    return out
```

## Batch normalization at inference
id: batch_shift
difficulty: medium
minutes: 9
concepts: Batch normalization at inference

At inference, batch normalization uses stored statistics. For column `j`, subtract `mean[j]`, divide by the square root of `var[j]`, multiply by `gamma[j]` and add `beta[j]`. All variances are positive and there is no epsilon. Return the transformed rows of `x`.

For `x=[[4,1]]`, `mean=[2,1]`, `var=[4,1]`, `gamma=[3,5]` and `beta=[1,2]`, return `[[4,2]]`.

### Starter
```python
def solve(x, mean, var, gamma, beta):
    pass
```

### Solution
```python
def solve(x, mean, var, gamma, beta):
    return [[(v-mean[j])/var[j]**0.5*gamma[j]+beta[j] for j,v in enumerate(row)] for row in x]
```

### Tests
```python
solve([[4,1]],[2,1],[4,1],[3,5],[1,2]) == [[4,2]]
solve([[1],[3]],[1],[2],[2],[-3]) == [[-3.0], [-0.17157287525381015]]
solve([[0,2],[4,0]],[0,0],[1,1],[0,1],[2,3]) == [[2.0, 5.0], [2.0, 3.0]]
solve([[4]],[3],[4],[-1],[0]) == [[-0.5]]
solve([[1,2,3],[4,5,6]],[1,1,1],[1,4,9],[2,2,2],[0,1,0]) == [[0.0, 2.0, 1.3333333333333333], [6.0, 5.0, 3.3333333333333335]]
```

### Hints
- Use column statistics for every row, including a one-row batch.

### Editorial
The input arrives as variances, so forgetting the root is the usual mistake. Each row is treated on its own. That is the reason for stored statistics: normalizing a single row by its own batch would turn every feature into 0, and a prediction must not depend on which other examples happen to be in the batch.

```python
def solve(x, mean, var, gamma, beta):
    return [[(v-mean[j])/var[j]**0.5*gamma[j]+beta[j] for j,v in enumerate(row)] for row in x]
```

## Back through a residual stack
id: residual_backward
difficulty: medium
minutes: 9
concepts: residual networks, backpropagation

A network applies one block per weight $w$ in `weights`. Each block replaces every component $v$ by $v+\mathrm{ReLU}(wv)$. The loss is the sum of the final components. Return the gradient of the loss with respect to each input component. The slope of ReLU at 0 is 0. Do not use autograd.

For `x=[1,-1]` and `weights=[2,-1]`, the first component becomes 3 and stays 3, with gradient 3. The second stays −1 in the first block and becomes 0 in the second, also with gradient 0. Return `[3,0]`.

### Starter
```python
def solve(x, weights):
    pass
```

### Solution
```python
def solve(x, weights):
    out = []
    for v in x:
        grad = 1
        for w in weights:
            if w * v > 0:
                grad *= 1 + w
                v += w * v
        out.append(grad)
    return out
```

### Tests
```python
solve([1,-1],[2,-1]) == [3,0]
solve([5,-5,0],[1,1,1]) == [8, 1, 1]
solve([1,2],[]) == [1, 1]
solve([-1],[-3,2,-0.5]) == [-6]
solve([-2,3],[-0.5,0.5,-2]) == [-0.5, 1.5]
solve([1,-1],[-1,-1]) == [1, 0]
```

### Hints
- What is the slope of $v+\mathrm{ReLU}(wv)$ when the gate is open, and when it is closed?
- The gate of each block depends on the value that arrives there, not on the input `x`.

### Editorial
An open block has slope ${1}+w$ and a closed one has slope 1, thanks to the skip path. The chain rule multiplies the slopes of all blocks. Because each component runs on its own, you can multiply on the way forward and need no second pass. This works for any chain with one input. With many inputs and one loss, going backward is cheaper.

Follow the sign of the current value. In `x=[-1]` with the weights −3 and 2, the first block turns −1 into 2, so the second gate is open although the input was negative. Without skips, one closed gate would make the whole gradient 0.

```python
def solve(x, weights):
    out = []
    for v in x:
        grad = 1
        for w in weights:
            if w * v > 0:
                grad *= 1 + w
                v += w * v
        out.append(grad)
    return out
```

## Track momentum
id: momentum_path
difficulty: medium
minutes: 9
concepts: Track momentum

Gradient descent with momentum keeps a velocity that starts at 0. For each gradient $g$ it first sets $v\leftarrow\text{decay}\cdot v+g$ and then moves the parameter by $-\text{rate}\cdot v$. Return the parameter after every step.

For `start=5`, `gradients=[2,0]`, `rate=1` and `decay=0.5`, return `[3,2]`. The second gradient is zero, but the parameter still moves.

### Starter
```python
def solve(start, gradients, rate, decay):
    pass
```

### Solution
```python
def solve(start, gradients, rate, decay):
    v = 0
    out = []
    for g in gradients:
        v = decay*v + g
        start -= rate*v
        out.append(start)
    return out
```

### Tests
```python
solve(5,[2,0],1,0.5) == [3,2]
solve(0,[],1,0) == []
solve(1,[1,-2,4],0.5,0) == [0.5, 1.5, -0.5]
solve(2,[1,1,1],0.1,0.9) == [1.9, 1.71, 1.439]
solve(0,[1,-1,1,-1],1,0.5) == [-1.0, -0.5, -1.25, -0.625]
```

### Hints
- Both state variables must survive between updates.

### Editorial
Update the velocity before the parameter, and carry both to the next step. With a constant gradient $g$ the velocity approaches $g/(1-\text{decay})$, so a decay of 0.9 makes steps up to ten times larger. With gradients that alternate in sign the steps mostly cancel. This is PyTorch's convention. Some textbooks also multiply $g$ by ${1}-\text{decay}$.

```python
def solve(start, gradients, rate, decay):
    v = 0
    out = []
    for g in gradients:
        v = decay*v + g
        start -= rate*v
        out.append(start)
    return out
```

## Affine layer backward
id: weight_grad
difficulty: medium
minutes: 9
concepts: Affine layer backward

A linear layer computes $Y=XW+b$, with one example per row of $X$. `upstream` is the derivative of the loss with respect to $Y$ and has the same shape as $Y$. Use NumPy to return the derivative with respect to $W$ as nested lists.

For `x=[[1,2],[3,4]]` and `upstream=[[1],[2]]`, return `[[7],[10]]`.

### Starter
```python
import numpy as np

def solve(x, upstream):
    pass
```

### Solution
```python
def solve(x, upstream):
    import numpy as np
    return (np.asarray(x).T @ np.asarray(upstream)).tolist()
```

### Tests
```python
solve([[1,2],[3,4]],[[1],[2]]) == [[7],[10]]
solve([[0]],[[3,2]]) == [[0, 0]]
solve([[1,-1]],[[3,-2]]) == [[3, -2], [-3, 2]]
solve([[2],[3]],[[1,2],[3,4]]) == [[11, 16]]
solve([[1,0,2],[0,1,-1]],[[1,2],[3,4]]) == [[1, 2], [3, 4], [-1, 0]]
```

### Hints
- Each weight accumulates input times output derivative over the batch.

### Editorial
$W_{jk}$ multiplies feature $j$ and feeds output $k$, so its gradient is $\sum_i X_{ij}G_{ik}$, which is $X^\top G$. The shapes confirm it: $(d,n)$ times $(n,k)$ is $(d,k)$, the shape of $W$. The matrix product already sums over the examples. If the loss is a mean, the factor ${1}/n$ is already in `upstream`.

```python
def solve(x, upstream):
    import numpy as np
    return (np.asarray(x).T @ np.asarray(upstream)).tolist()
```

## Cross-entropy that never overflows
id: stable_cross_entropy
difficulty: medium
minutes: 9
concepts: log-sum-exp, cross-entropy

Return the mean cross-entropy of a batch. `logits` has one row per example, and `targets` gives the index of the true class. Entries can be as large as 1000 in size. A confident mistake must give a large loss, not infinity or an error.

For `logits=[[1000,0],[0,0]]` and `targets=[1,0]`, the losses are 1000 and $\ln2$, so return `500.34657359027997`.

### Starter
```python
import math

def solve(logits, targets):
    pass
```

### Solution
```python
import math

def solve(logits, targets):
    total = 0
    for row, t in zip(logits, targets):
        top = max(row)
        total += top + math.log(sum(math.exp(v - top) for v in row)) - row[t]
    return total / len(logits)
```

### Tests
```python
solve([[1000,0],[0,0]],[1,0]) == 500.34657359027997
solve([[1,2,3]],[2]) == 0.4076059644443806
solve([[-1000,-1001]],[0]) == 0.3132616875182066
solve([[0,0,0,0]],[3]) == 1.3862943611198906
solve([[5,-5],[-5,5],[700,-700]],[0,0,1]) == 470.0000302659328
solve([[3]],[0]) == 0.0
```

### Hints
- Write $-\log\frac{e^{x_t}}{\sum_j e^{x_j}}$ as a difference before you compute anything.
- What can you subtract from every logit of a row without changing the probabilities?

### Editorial
The loss is $\log\sum_je^{x_j}-x_t$. With $m=\max x$, the first term is $m+\log\sum_je^{x_j-m}$. The largest exponent is then 0, so nothing overflows and the sum is at least 1.

Computing the softmax first and the logarithm second fails even with a safe softmax. In the first example the true class has the probability $e^{-1000}$, which rounds to 0, and `log(0)` is an error. The information is lost before the logarithm sees it. This is why PyTorch's `cross_entropy` takes logits and not probabilities.

```python
import math

def solve(logits, targets):
    total = 0
    for row, t in zip(logits, targets):
        top = max(row)
        total += top + math.log(sum(math.exp(v - top) for v in row)) - row[t]
    return total / len(logits)
```

## One weight in two layers
id: shared_weight
difficulty: hard
minutes: 7
concepts: backpropagation, weight sharing
placeholder: e.g. 007

A network reuses the same scalar $w$ in two layers. Let $h=\max(0,wx-1)$, $p=wh+x$ and $L=(p-y)^2/2$. Use $x=3$, $y=8$ and $w=2$.

Find $\partial L/\partial w$.

### Answer
- 055

### Hints
- Draw two paths from the weight to the output. The hidden value changes with the same weight.
- For an active unit the output slope is `h + w × x`.

### Explanation
The hidden value is 5 and the prediction is 13. The residual is 5. The direct path contributes 5 to the output slope, and the path through the hidden unit adds ${2}\cdot3=6$. Multiply 11 by the residual to get 55.

## Sum over a residual block
id: extra_6_sum_over_a_residual_block
difficulty: hard
minutes: 6
concepts: backpropagation
placeholder: e.g. 007

Define h = x + 2 × ReLU(3x − 1). Let L = h²/2. At x = 2 find dL/dx.

### Answer
- 084

### Hints
- Include both paths to h.

### Explanation
At $x=2$ the ReLU is open with value 5, so $h=2+2\cdot5=12$. The slope is ${1}+2\cdot3=7$, one for the skip path and six for the ReLU path. Since $dL/dh=h$, the answer is ${1}2\cdot7=84$. Without the skip path both numbers would be smaller, $h=10$ and slope 6.

## Fold the line five times
id: folded_lines
difficulty: hard
minutes: 6
concepts: depth, linear regions
placeholder: e.g. 007

The tent function $g(x)=2\,\mathrm{ReLU}(x)-4\,\mathrm{ReLU}(x-\frac12)$ needs two ReLU units. It maps the interval from 0 to 1 onto itself. A network applies $g$ five times in a row. How many straight pieces does its graph have between 0 and 1?

### Answer
- 032

### Hints
- Draw $g(g(x))$. What happens to each straight piece when $g$ is applied once more?

### Explanation
$g$ rises from 0 to 1 and falls back to 0. Each straight piece of the current graph runs over the whole range from 0 to 1, so another $g$ folds it in two. Five folds give ${2}^5=32$ pieces from only 10 units. A network with one hidden layer needs a unit for each kink, 31 of them. This is a clean example of what depth buys.

## Compare dropout masks
id: extra_6_compare_dropout_masks
difficulty: hard
minutes: 6
concepts: dropout, variance
placeholder: e.g. 007

Two activations each equal 2. A single shared mask drops both together half the time. Inverted scaling doubles each survivor. What is the variance of their sum?

### Answer
- 016

### Hints
- Enumerate the possible sums.

### Explanation
Each survivor becomes 4, so the sum is 8 or 0 with equal chance. The mean is 4, as it was without dropout, and the variance is ${4}^2=16$. With separate masks the two variances of 4 would add to only 8. Sharing a mask adds noise because both units fail together.

## Use smoothed labels
id: extra_6_use_smoothed_labels
difficulty: hard
minutes: 6
concepts: cross-entropy
placeholder: e.g. 007

For four classes, mix a one-hot label with a uniform distribution using weights 0.8 and 0.2. At equal logits, what is 100 times the absolute cross-entropy gradient on the target logit?

### Answer
- 060

### Hints
- Compute the target probability before subtracting.

### Explanation
The smoothed target is ${0}.8+0.2\cdot\frac14=0.85$. Equal logits give a probability of 0.25, so the gradient is ${0}.25-0.85=-0.6$ and the answer is 60. The common slip is a target of 0.8, which forgets that the uniform part also covers the true class.

## Unroll a recurrence
id: extra_6_unroll_a_recurrence
difficulty: hard
minutes: 6
concepts: backpropagation
placeholder: e.g. 007

Starting at h₀ = 1, use hₜ = w × hₜ₋₁ + 1 three times. At w = 2, find the derivative of h₃ with respect to w.

### Answer
- 017

### Hints
- Expand the recurrence.

### Explanation
Unrolling gives $h_3=w^3+w^2+w+1$, so the derivative is ${3}w^2+2w+1=17$ at $w=2$. Going step by step, $h'_t=h_{t-1}+w\,h'_{t-1}$ gives 1, 5 and 17. The growing powers of $w$ are why gradients of long recurrent networks explode for $|w|>1$ and vanish for $|w|<1$.

## Backpropagate through normalization
id: norm_backward
difficulty: hard
minutes: 20
concepts: chain rule, normalization, NumPy

A network normalizes one feature across a batch of $n$ samples. For a nonempty vector `x`, define

$$\mu=\frac1n\sum_i x_i,\qquad s=\sqrt{\frac1n\sum_i(x_i-\mu)^2+\epsilon},\qquad z_i=\frac{x_i-\mu}{s}.$$

The vector `g` of the same length gives the derivatives of a scalar loss with respect to `z`. Given `x`, `g` and a positive `eps` ($\epsilon$), return the derivatives with respect to `x` as a list. Both the mean and the scale depend on every input.

Use NumPy and the chain rule. Aim for linear time and space. Skip automatic differentiation and numerical approximations.

For `x=[2, 2]`, `g=[1, 3]` and `eps=1`, return `[-1, 1]`. Before you code, predict the sum of the derivatives if shifting every input by the same amount leaves the output unchanged.

### Starter
```python
import numpy as np

def solve(x, g, eps):
    x = np.asarray(x, dtype=float)
    g = np.asarray(g, dtype=float)
    pass
```

### Solution
```python
import numpy as np

def solve(x, g, eps):
    x = np.asarray(x, dtype=float)
    g = np.asarray(g, dtype=float)
    c = x - x.mean()
    s = np.sqrt((c*c).mean() + eps)
    z = c / s
    return ((g - g.mean() - z * (g*z).mean()) / s).tolist()
```

### Tests
```python
solve([2, 2], [1, 3], 1) == [-1, 1]
solve([9], [-4], 0.001) == [0]
solve([-1, 1], [-2, 2], 3) == [-0.75, 0.75]
solve([3, 0, 5], [2, 2, 2], 0.1) == [0, 0, 0]
solve([12, -3, 4, 9], [0, -2, 1, 3], 0.001) == [-0.3187247840483763, -0.13855878248901796, 0.1412778160297344, 0.31600575050765983]
solve([5, 5, 5], [-1, 3, 7], 0.25) == [-8, 0, 8]
```

### Hints
- First pretend the centered values `c` are independent. How does a change in one of them affect the scale?
- Differentiate `sum(g * z)`. After finding the gradient with respect to `c`, subtract its mean to account for centering.

### Editorial
Write $c_i=x_i-\mu$. Differentiating the square root gives $\partial s/\partial c_i=c_i/(ns)$. The direct path from $c_i$ to $z_i$ contributes $g_i/s$. The shared scale contributes $-z_i\,\mathrm{mean}(gz)/s$, where the product is elementwise.

Now pass both terms through centering. Subtract their mean. Since the mean of $z$ is zero, the final result is

$$\frac{g_i-\mathrm{mean}(g)-z_i\,\mathrm{mean}(gz)}{s}.$$

The entries sum to zero. Adding the same offset to every input leaves all centered values unchanged.

## Draw a square ring with neurons
id: ring_network
difficulty: hard
minutes: 35
concepts: MLP, step function, decision regions
summary: Set every weight by hand so that a network lights up only inside a ring.

No training this time. **You choose every weight.** The network must output 1 inside a square ring and 0 everywhere else.

The ring is centered at `(cx, cy)`. A point belongs to it when it is inside the large square, `max(|x-cx|, |y-cy|) < outer`, and outside the small one, `max(|x-cx|, |y-cy|) > inner`.

<figure class="diagram">
<svg role="img" aria-label="A shaded square ring. Points in the shaded band output 1. The hole and the outside output 0." viewBox="0 0 340 150" width="420" text-anchor="middle">
<rect class="d-a" x="110" y="15" width="120" height="120"/>
<rect class="d-box" x="145" y="50" width="50" height="50"/>
<text class="d-text d-bold" x="170" y="80">0</text>
<text class="d-text d-bold" x="170" y="37">1</text>
<text class="d-text d-bold" x="127" y="80">1</text>
<text class="d-text d-bold" x="60" y="80">0</text>
</svg>
<figcaption>A single neuron can only separate the plane with one straight line. How do you combine lines into a ring?</figcaption>
</figure>

Return a list of layers. Each layer is `[W, b]`, with one row of `W` and one entry of `b` per unit. **Every** unit in every layer uses the step function, so it outputs 1 when its weighted sum plus bias is at least 0, and 0 otherwise. The first layer reads `[x, y]`, each later layer reads the outputs of the one before, and the last layer has one unit.

You may use at most **11 units** in total, counting the output. A solution with 9 exists. The grader checks a grid of points and skips those within 0.01 of an edge. For one layer that fires when `x > 2`, you would return `[[[[1, 0]], [-2]]]`.

### Starter
```python
def solve(cx, cy, inner, outer):
    # One unit that fires when x is to the right of the ring's left side.
    return [[[[1, 0]], [-(cx - outer)]]]
```

### Solution
```python
def solve(cx, cy, inner, outer):
    W, b = [], []
    for half in (outer, inner):
        W += [[1, 0], [-1, 0], [0, 1], [0, -1]]
        b += [half - cx, half + cx, half - cy, half + cy]
    return [[W, b], [[[10] * 4 + [-1] * 4], [-36.5]]]
```

### Files
```python file=problem.py
import math

from gymkit.spec import Problem

LIMIT = 11


def run(layers, point):
    h = point
    for W, b in layers:
        h = [1 if sum(w * v for w, v in zip(row, h)) + c >= 0 else 0 for row, c in zip(W, b)]
    return h[0]


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and got, "return a list of layers, each [W, b]"
    width, units = 2, 0
    for n, layer in enumerate(got, 1):
        assert isinstance(layer, (list, tuple)) and len(layer) == 2, f"layer {n} must be [W, b]"
        W, b = layer
        assert isinstance(W, (list, tuple)) and isinstance(b, (list, tuple)) and len(W) == len(b) and W, \
            f"layer {n} needs one row of W and one bias per unit"
        for row in W:
            assert isinstance(row, (list, tuple)) and len(row) == width, f"layer {n}: every row of W needs {width} weights"
        assert all(isinstance(v, (int, float)) and math.isfinite(v) for row in [*W, b] for v in row), f"layer {n}: use finite numbers"
        width = len(W)
        units += width
    assert width == 1, "the last layer must have exactly one unit"
    assert units <= LIMIT, f"{units} units used, at most {LIMIT} allowed"
    cx, cy, inner, outer = (case[k] for k in ("cx", "cy", "inner", "outer"))
    for i in range(-24, 25):
        for j in range(-24, 25):
            x, y = cx + outer * i / 15 + 0.003, cy + outer * j / 15 - 0.002
            r = max(abs(x - cx), abs(y - cy))
            if min(abs(r - inner), abs(r - outer)) < 0.01:
                continue
            truth = int(inner < r < outer)
            out = run(got, [x, y])
            place = "in the ring" if truth else "in the hole" if r < inner else "outside the ring"
            assert out == truth, f"the point ({x:.3f}, {y:.3f}) is {place}, so the network should output {truth}, not {out}"


def reference(cx, cy, inner, outer):
    return "any network that is 1 in the ring and 0 elsewhere"


def cases():
    return [
        {"_name": "centered", "cx": 0, "cy": 0, "inner": 1, "outer": 2},
        {"_name": "moved", "cx": 3, "cy": -5, "inner": 1, "outer": 4},
        {"_name": "thin ring", "cx": -2, "cy": 0.5, "inner": 2.5, "outer": 3},
        {"_name": "tiny hole", "cx": 10, "cy": 10, "inner": 0.5, "outer": 6},
    ]


def build():
    return Problem(slug="ring_network", title="Draw a square ring with neurons", difficulty="hard",
                   summary="design an MLP by hand", params=["cx", "cy", "inner", "outer"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Start with a filled square. Four units test one side each. What weighted sum tells you that all four fired?
- “Inside the large square and **not** inside the small one” is one more unit on top of two squares.
- To get down to 9 units, connect all eight side tests straight to the output. Inside the large square all four outer tests fire. How many inner tests fire in the hole, and how many in the ring?

### Editorial
Each first-layer unit tests one side. For the right side of a square with half-width $s$, use weights $(-1,0)$ and bias $s+c_x$, which fires when $x\le c_x+s$. Eight units cover the two squares.

**With 11 units.** An AND of four units has weights 1 and bias −3.5. Build one for each square. The output unit combines them with weights $(1,-1)$ and bias −0.5, which means “large and not small.”

**With 9 units.** Skip the middle layer. In the ring all four outer tests fire and at most three inner ones do. In the hole all eight fire. Outside the large square at most three outer tests fire. Weight the outer tests by 10 and the inner ones by −1.

- Ring, at least ${40}-3=37$
- Hole, exactly ${40}-4=36$
- Outside, at most 30

A bias of −36.5 separates them. One hidden layer can draw any shape you can describe with enough half-planes. A second layer often makes the design easier to find and to read.

## Boss · Train a network with nothing but NumPy
id: moons_from_scratch
difficulty: hard
minutes: 60
concepts: backpropagation, gradient descent, NumPy, MLP
summary: Two tangled crescents, 16 hidden units and no autograd.

Two classes form interlocking crescents that no straight line can separate. Train a small network on them, writing the forward pass, the backward pass and the updates yourself.

`X` holds 300 points `[x, y]` and `labels` holds 0 or 1. Return the trained weights `[W1, b1, W2, b2]`. The grader computes

$$h=\max(0,\;XW_1+b_1),\qquad \text{score}=hW_2+b_2$$

and predicts class 1 when the score is positive. With $m$ hidden units the shapes are `W1` `(2, m)`, `b1` `(m,)`, `W2` `(m, 1)` and `b2` `(1,)`. Use at most **16 hidden units**.

- You need at least **95% accuracy** on hidden points from the same two crescents, on three data sets.
- Import only NumPy and `math`. The grader rejects anything else.
- Each data set has a 30-second limit. A good solution needs about a second.

The best straight line gets about 87%. Print the loss every few hundred steps. If it does not fall, compare one gradient entry with a centered difference before you change anything else.

### Starter
```python
import numpy as np

def solve(X, labels):
    X = np.asarray(X, dtype=float)
    y = np.asarray(labels, dtype=float)[:, None]
    rng = np.random.default_rng(0)
    m = 16
    W1, b1 = rng.normal(size=(2, m)), np.zeros(m)
    W2, b2 = rng.normal(size=(m, 1)) * 0.1, np.zeros(1)
    # Train W1, b1, W2 and b2 here.
    return [W1.tolist(), b1.tolist(), W2.tolist(), b2.tolist()]
```

### Solution
```python
import numpy as np

def solve(X, labels):
    X = np.asarray(X, dtype=float)
    y = np.asarray(labels, dtype=float)[:, None]
    n, m = len(X), 16
    rng = np.random.default_rng(0)
    W1, b1 = rng.normal(size=(2, m)), rng.normal(size=m) * 0.5
    W2, b2 = rng.normal(size=(m, 1)) * 0.25, np.zeros(1)
    params = [W1, b1, W2, b2]
    velocity = [np.zeros_like(p) for p in params]
    for step in range(3000):
        z = X @ W1 + b1
        h = np.maximum(z, 0)
        p = 1 / (1 + np.exp(-np.clip(h @ W2 + b2, -50, 50)))
        d = (p - y) / n
        back = (d @ W2.T) * (z > 0)
        grads = [X.T @ back, back.sum(axis=0), h.T @ d, d.sum(axis=0)]
        for q, v, g in zip(params, velocity, grads):
            v *= 0.9
            v += g
            q -= 0.1 * v
    return [p.tolist() for p in params]
```

### Files
```python file=problem.py
import ast
import signal
from pathlib import Path

import numpy as np

from gymkit.spec import Problem

NEED = 0.95


def _limited(fn, seconds=30):
    """Stop a training run that would hold the grader."""
    def stop(*_):
        raise TimeoutError(f"still training after {seconds} s: use fewer steps, and matrix products instead of loops over points")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def moons(n, seed):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, size=n)
    t = rng.uniform(0, np.pi, size=n)
    x = np.where(y == 0, np.cos(t), 1 - np.cos(t))
    v = np.where(y == 0, np.sin(t), 0.5 - np.sin(t))
    return np.round(np.stack([x, v], axis=1) + rng.normal(scale=0.14, size=(n, 2)), 4), y


SEEDS = {"data set 1": 5, "data set 2": 17, "data set 3": 23}


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 4, "return [W1, b1, W2, b2]"
    W1, b1, W2, b2 = (np.asarray(p, dtype=float) for p in got)
    m = len(b1) if b1.ndim == 1 else 0
    assert 1 <= m <= 16, "b1 must be a list with 1 to 16 entries, one per hidden unit"
    for name, p, shape in (("W1", W1, (2, m)), ("W2", W2, (m, 1)), ("b2", b2, (1,))):
        assert p.shape == shape, f"{name} has shape {p.shape}, expected {shape}"
    assert all(np.isfinite(p).all() for p in (W1, b1, W2, b2)), "the weights contain nan or inf: training diverged, try a smaller learning rate"
    X, y = moons(1000, SEEDS[case["_name"]] + 1000)
    score = np.maximum(X @ W1 + b1, 0) @ W2 + b2
    accuracy = ((score[:, 0] > 0) == (y == 1)).mean()
    print(f"{case['_name']}: accuracy {accuracy:.1%}")
    assert accuracy >= NEED, f"accuracy on hidden points is {accuracy:.1%}, need at least {NEED:.0%}"


def reference(X, labels):
    return f"any weights with hidden accuracy of at least {NEED:.0%}"


def cases():
    out = []
    for name, seed in SEEDS.items():
        X, y = moons(300, seed)
        out.append({"_name": name, "X": X.tolist(), "labels": y.tolist()})
    return out


def call(module, args):
    for node in ast.walk(ast.parse(Path(module.__file__).read_text())):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        for name in names:
            assert name.split(".")[0] in ("numpy", "math"), f"import only NumPy and math, not {name}"
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="moons_from_scratch", title="Boss · Train a network with nothing but NumPy", difficulty="hard",
                   summary="train an MLP with hand-written backpropagation", params=["X", "labels"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- Turn the score into a probability with a sigmoid. With binary cross-entropy, the slope at the score is $(p-y)/n$.
- Going back through the hidden layer, multiply by `W2.T`, then zero the entries where the ReLU input was not positive.
- Compute all four gradients before you update anything. With full batches, a learning rate near 0.1 with momentum 0.9 and a few thousand steps works.

### Editorial
The gradients follow from two matrix products going backward.

```python
z = X @ W1 + b1
h = np.maximum(z, 0)
p = 1 / (1 + np.exp(-(h @ W2 + b2)))
d = (p - y) / n                  # slope at the score
back = (d @ W2.T) * (z > 0)      # slope at the hidden input
grads = [X.T @ back, back.sum(axis=0), h.T @ d, d.sum(axis=0)]
```

Three mistakes account for most failed runs.

- **All weights start at zero.** Every hidden unit then computes the same thing and gets the same gradient, so 16 units behave like one. Start with random weights.
- **Shapes that broadcast.** If `y` has shape `(n,)` and `p` has shape `(n, 1)`, then `p - y` is an `(n, n)` table. Keep `y` as a column.
- **Updating too early.** If you change `W2` before computing `back`, the first layer gets the wrong gradient.

To check a gradient, move one weight by $10^{-5}$ in both directions and divide the difference of the losses by ${2}\cdot10^{-5}$. It should match to about six digits.

# Convolutional neural networks
boss: shifted_shapes
Trace one filter across an image, count shared parameters and build a small classifier.

## What a filter sees
id: cnn_lesson
minutes: 7
concepts: CNN, convolution, filters, pooling
summary: Slide a small filter across a grayscale image and follow the numbers.

A grayscale image is a grid of brightness values. How could you detect a change from dark on the left to bright on the right? Subtract the left pixel from the right pixel. Do it on two adjacent rows and add the differences.

A **convolutional neural network (CNN)** learns small grids of weights called **filters** or **kernels**. The example below uses a fixed filter so you can do the arithmetic by hand.

<figure class="diagram">
<svg role="img" aria-label="In a three by three image the top left two by two patch contains 1, 3, 2, 5. Applying the filter gives 5. Moving right gives minus 3." viewBox="0 0 340 264" width="520" text-anchor="middle">
<text class="d-text d-bold" x="51" y="17">Image</text>
<text class="d-text d-bold" x="170" y="17">Filter</text>
<text class="d-text d-bold" x="287" y="17">Output</text>
<rect class="d-a" x="4" y="27" width="29" height="29" rx="5"/><text class="d-text d-bold" x="18.5" y="46">1</text><rect class="d-a" x="36" y="27" width="29" height="29" rx="5"/><text class="d-text d-bold" x="50.5" y="46">3</text><rect class="d-fill" x="68" y="27" width="29" height="29" rx="5"/><text class="d-text d-bold" x="82.5" y="46">2</text>
<rect class="d-a" x="4" y="59" width="29" height="29" rx="5"/><text class="d-text d-bold" x="18.5" y="78">2</text><rect class="d-a" x="36" y="59" width="29" height="29" rx="5"/><text class="d-text d-bold" x="50.5" y="78">5</text><rect class="d-fill" x="68" y="59" width="29" height="29" rx="5"/><text class="d-text d-bold" x="82.5" y="78">3</text>
<rect class="d-fill" x="4" y="91" width="29" height="29" rx="5"/><text class="d-text d-bold" x="18.5" y="110">1</text><rect class="d-fill" x="36" y="91" width="29" height="29" rx="5"/><text class="d-text d-bold" x="50.5" y="110">2</text><rect class="d-fill" x="68" y="91" width="29" height="29" rx="5"/><text class="d-text d-bold" x="82.5" y="110">5</text>
<text class="d-text d-bold" x="115" y="77">×</text>
<rect class="d-b" x="136" y="43" width="33" height="30" rx="5"/><text class="d-text d-bold" x="152.5" y="62.5">−1</text><rect class="d-b" x="172" y="43" width="33" height="30" rx="5"/><text class="d-text d-bold" x="188.5" y="62.5">1</text>
<rect class="d-b" x="136" y="76" width="33" height="30" rx="5"/><text class="d-text d-bold" x="152.5" y="95.5">−1</text><rect class="d-b" x="172" y="76" width="33" height="30" rx="5"/><text class="d-text d-bold" x="188.5" y="95.5">1</text>
<path class="d-line" d="M214 74L242 74M237 71L242 74L237 77"/>
<rect class="d-a" x="252" y="43" width="34" height="30" rx="5"/><text class="d-text d-bold" x="269" y="62.5">5</text><rect class="d-fill" x="289" y="43" width="34" height="30" rx="5"/><text class="d-text d-bold" x="306" y="62.5">−3</text>
<rect class="d-fill" x="252" y="76" width="34" height="30" rx="5"/><text class="d-text d-bold" x="269" y="95.5">4</text><rect class="d-fill" x="289" y="76" width="34" height="30" rx="5"/><text class="d-text d-bold" x="306" y="95.5">1</text>
<text class="d-text d-bold" x="51" y="149">Image</text>
<text class="d-text d-bold" x="170" y="149">Filter</text>
<text class="d-text d-bold" x="287" y="149">Output</text>
<rect class="d-fill" x="4" y="159" width="29" height="29" rx="5"/><text class="d-text d-bold" x="18.5" y="178">1</text><rect class="d-a" x="36" y="159" width="29" height="29" rx="5"/><text class="d-text d-bold" x="50.5" y="178">3</text><rect class="d-a" x="68" y="159" width="29" height="29" rx="5"/><text class="d-text d-bold" x="82.5" y="178">2</text>
<rect class="d-fill" x="4" y="191" width="29" height="29" rx="5"/><text class="d-text d-bold" x="18.5" y="210">2</text><rect class="d-a" x="36" y="191" width="29" height="29" rx="5"/><text class="d-text d-bold" x="50.5" y="210">5</text><rect class="d-a" x="68" y="191" width="29" height="29" rx="5"/><text class="d-text d-bold" x="82.5" y="210">3</text>
<rect class="d-fill" x="4" y="223" width="29" height="29" rx="5"/><text class="d-text d-bold" x="18.5" y="242">1</text><rect class="d-fill" x="36" y="223" width="29" height="29" rx="5"/><text class="d-text d-bold" x="50.5" y="242">2</text><rect class="d-fill" x="68" y="223" width="29" height="29" rx="5"/><text class="d-text d-bold" x="82.5" y="242">5</text>
<text class="d-text d-bold" x="115" y="209">×</text>
<rect class="d-b" x="136" y="175" width="33" height="30" rx="5"/><text class="d-text d-bold" x="152.5" y="194.5">−1</text><rect class="d-b" x="172" y="175" width="33" height="30" rx="5"/><text class="d-text d-bold" x="188.5" y="194.5">1</text>
<rect class="d-b" x="136" y="208" width="33" height="30" rx="5"/><text class="d-text d-bold" x="152.5" y="227.5">−1</text><rect class="d-b" x="172" y="208" width="33" height="30" rx="5"/><text class="d-text d-bold" x="188.5" y="227.5">1</text>
<path class="d-line" d="M214 206L242 206M237 203L242 206L237 209"/>
<rect class="d-fill" x="252" y="175" width="34" height="30" rx="5"/><text class="d-text d-bold" x="269" y="194.5">5</text><rect class="d-a" x="289" y="175" width="34" height="30" rx="5"/><text class="d-text d-bold" x="306" y="194.5">−3</text>
<rect class="d-fill" x="252" y="208" width="34" height="30" rx="5"/><text class="d-text d-bold" x="269" y="227.5">4</text><rect class="d-fill" x="289" y="208" width="34" height="30" rx="5"/><text class="d-text d-bold" x="306" y="227.5">1</text>
<path class="d-line" d="M4 127H336"/>
</svg>
<figcaption>Each highlighted square of four input pixels produces one highlighted output. The second step reuses the same filter one column to the right.</figcaption>
</figure>

- **First position.** Top row gives `3 − 1 = 2`. Bottom row gives `5 − 2 = 3`. Add them to get 5.
- **Second position.** The differences are `2 − 3 = −1` and `3 − 5 = −2`. The result is −3.

PyTorch uses the filter in the orientation shown. This operation is called **cross-correlation**. If the filter has a bias, add it once to each output. The grid of responses is a **feature map**.

#### How many values fit?

**Stride** is the number of pixels between successive starts. **Padding** adds a border, usually zeros. For an input of length $L$, a kernel of width $K$, padding $P$ on each side and stride $S$, count the starting positions. Assume adjacent kernel entries touch adjacent pixels, called dilation one.

$$\text{length}=\left\lfloor\frac{L+2P-K}{S}\right\rfloor+1$$

For a length of 8, width 3, no padding and stride 2, valid starts are 0, 2 and 4. Starting at 6 would need a ninth pixel. The floor brackets drop any incomplete step. The extra 1 counts the starting position at zero. Use the formula separately for height and width.

**Try it.** Slide to the bottom-right patch in the diagram. Then apply ReLU to the full output and take its largest value. What do you get?

<details><summary>Check your reasoning</summary>

The last patch gives `(3 − 5) + (5 − 2) = 1`. ReLU replaces −3 with 0. The largest remaining value is 5. Keeping just that maximum is called max pooling.

</details>

## Pool an image patch
id: pool_check
difficulty: easy
minutes: 2
concepts: max pooling, ReLU
placeholder: e.g. 007

A filter produces `[[-3, 1], [4, -8]]`. Apply ReLU, then max pooling over the whole patch. What single value remains?

### Answer
- 004

### Hints
- Replace negative entries with zero first.

### Explanation
ReLU turns the patch into `[[0, 1], [4, 0]]`, and its largest entry is 4. The −8 has the largest absolute value, but it disappears in the ReLU. The order of the two steps doesn't matter here, because ReLU never decreases when its input grows.

## Count the stops
id: count_stops
difficulty: easy
minutes: 4
concepts: stride, padding, output size
summary: Slide one filter over one image in four ways.

A 3 × 3 filter with a bias slides over a 7 × 7 grayscale image. Sketch one row of seven pixels and mark where the filter can start.

### Blanks
With stride 1 and no padding, each side of the output has [[5]] values. With stride 2 it has [[3]]. With stride 1 and one ring of zeros around the image it has [[7]]. The layer has [[10]] trainable numbers in all three cases.

### Hints
- With no padding, the starts are 0, 1, 2 and so on, up to the last one where the filter still fits.

### Explanation
The last valid start is position 4, giving starts 0 to 4. Stride 2 keeps 0, 2 and 4. The ring of zeros makes the row nine long, with seven starts. The filter always has nine weights and one bias.

## Pick the edge detector
id: pick_the_edge
difficulty: easy
minutes: 3
concepts: filters, edges
summary: Match a filter to the pattern it responds to.

You want the largest positive output where an image is **dark above and bright below**. Bright pixels have large values, and the filter is applied without flipping. Which 2 × 2 filter do you choose?

### Choices
- [ ] `[[-1, 1], [-1, 1]]`
- [ ] `[[1, 1], [-1, -1]]`
- [x] `[[-1, -1], [1, 1]]`
- [ ] `[[1, -1], [-1, 1]]`
- [ ] `[[1, 1], [1, 1]]`

### Hints
- Try each filter on the patch `[[0, 0], [9, 9]]`, then on an evenly bright patch.

### Explanation
Negative weights on the dark row and positive weights on the bright row give 18 on the test patch and 0 on an even one. The first choice finds dark-left, bright-right edges, and the second finds the opposite of what you want. The last one also gives 18, but it responds even more to a plain bright area.

## From pixels to a prediction
id: cnn_context
minutes: 7
concepts: receptive field, pooling, PyTorch
summary: Count the pixels that influence one output and follow the shapes in the notebook.

Stacking filters lets a network combine small patterns into larger ones. The **receptive field** of an output is the region of the original image that can affect it. Track just one row to see how it grows.

<figure class="diagram">
<svg role="img" aria-label="Two width three windows share one pixel. The first covers 0 to 2 and the second 2 to 4. An output using both can see five pixels." viewBox="0 0 340 197" width="520" text-anchor="middle">
<text class="d-text d-bold" x="170" y="17">Original pixel positions</text>
<rect class="d-fill" x="14" y="28" width="60" height="31" rx="5"/><text class="d-text d-bold" x="44" y="48">0</text><rect class="d-fill" x="77" y="28" width="60" height="31" rx="5"/><text class="d-text d-bold" x="107" y="48">1</text><rect class="d-c" x="140" y="28" width="60" height="31" rx="5"/><text class="d-text d-bold" x="170" y="48">2</text><rect class="d-fill" x="203" y="28" width="60" height="31" rx="5"/><text class="d-text d-bold" x="233" y="48">3</text><rect class="d-fill" x="266" y="28" width="60" height="31" rx="5"/><text class="d-text d-bold" x="296" y="48">4</text>
<path class="d-line" d="M22 65V72H192V65 M149 76V83H317V76"/>
<path class="d-line" d="M108 72L108 98M111 93L108 98L105 93"/>
<path class="d-line" d="M233 83L233 98M236 93L233 98L230 93"/>
<rect class="d-a" x="44" y="102" width="128" height="30" rx="5"/><text class="d-text d-bold" x="108" y="121.5">Pixels 0 to 2</text>
<rect class="d-b" x="181" y="102" width="128" height="30" rx="5"/><text class="d-text d-bold" x="245" y="121.5">Pixels 2 to 4</text>
<path class="d-line" d="M108 134L151 155M148 150L151 155L145 156"/>
<path class="d-line" d="M233 134L190 155M196 156L190 155L193 150"/>
<rect class="d-c" x="70" y="158" width="200" height="32" rx="5"/><text class="d-text d-bold" x="170" y="178.5">Pixels 0 to 4</text>
</svg>
<figcaption>A width-three filter with stride two produces two overlapping windows. A second filter combining both sees five distinct pixels. Count the shared pixel only once.</figcaption>
</figure>

#### Follow one image through the final project

PyTorch commonly uses shape `(N, C, H, W)`. The letters stand for batch size, channels, height and width. A grayscale image has one channel. A color image often has three, one for red, green and blue.

For a standard convolution, each filter spans every input channel. Each filter produces **one** output channel. Four filters looking at a grayscale image can learn four different patterns.

<figure class="diagram">
<svg role="img" aria-label="One grayscale image becomes four feature maps, then four average values, then two class scores." viewBox="0 0 340 161" width="520" text-anchor="middle">
<text class="d-text d-bold" x="40" y="19">Image</text>
<text class="d-text d-bold" x="141" y="19">4 maps</text>
<text class="d-text d-bold" x="233" y="19">Means</text>
<text class="d-text d-bold" x="303" y="19">Scores</text>
<rect class="d-fill" x="9" y="48" width="62" height="62" rx="5"/>
<rect class="d-a" x="15" y="73" width="50" height="10" rx="2"/>
<path class="d-line" d="M76 79L93 79M88 76L93 79L88 82"/>
<rect class="d-c" x="98" y="37" width="63" height="63" rx="5"/>
<rect class="d-a" x="107" y="45" width="63" height="63" rx="5"/>
<rect class="d-b" x="116" y="53" width="63" height="63" rx="5"/>
<rect class="d-a" x="125" y="61" width="63" height="63" rx="5"/>
<path class="d-line" d="M194 79L212 79M207 76L212 79L207 82"/>
<rect class="d-b" x="219" y="34" width="26" height="19" rx="3"/>
<rect class="d-b" x="219" y="58" width="26" height="19" rx="3"/>
<rect class="d-b" x="219" y="82" width="26" height="19" rx="3"/>
<rect class="d-b" x="219" y="106" width="26" height="19" rx="3"/>
<path class="d-line" d="M253 79L276 79M271 76L276 79L271 82"/>
<rect class="d-c" x="282" y="47" width="46" height="29" rx="5"/><text class="d-text d-bold" x="305" y="66">H</text>
<rect class="d-c" x="282" y="82" width="46" height="29" rx="5"/><text class="d-text d-bold" x="305" y="101">V</text>
<text class="d-text" x="40" y="145">1 × 8 × 8</text>
<text class="d-text" x="142" y="145">4 × 8 × 8</text>
<text class="d-text" x="232" y="145">4</text>
<text class="d-text" x="305" y="145">2</text>
</svg>
<figcaption>The batch dimension stays unchanged. Each of the two scores represents one class, horizontal or vertical.</figcaption>
</figure>

1. **Convolve.** A 3 by 3 filter with padding 1 and stride 1 keeps both sides at 8. Four filters have ${4}(1\cdot3\cdot3+1)=40$ parameters, including biases. Reusing them at every location saves weights.
2. **Apply ReLU.** Keep the positive responses. The shape stays the same.
3. **Pool and flatten.** Max pooling keeps the strongest response in each window. The project instead averages each entire map to measure how strongly the pattern appears overall. Flatten the four separate averages into a vector.
4. **Classify.** Two output units each use four weights and one bias. That adds 10 parameters for a total of 50.

**Try it.** Keep all four filters and use a 16 by 16 grayscale image. Does the trainable parameter count change?

<details><summary>Check your reasoning</summary>

It stays at 50. Each filter still has nine weights and a bias. Averaging each whole map still produces four numbers. More locations increase the computation, while the same weights are reused.

</details>

<details><summary>Try a filter in PyTorch before coding</summary>

```python
import torch
import torch.nn.functional as F
x = torch.tensor([[1., 3., 2.],
                  [2., 5., 3.],
                  [1., 2., 5.]])
w = torch.tensor([[-1., 1.], [-1., 1.]])
z = F.conv2d(x[None, None], w[None, None])
print(z.shape)               # (1, 1, 2, 2)
print(z[0, 0])               # the map from the lesson
print(z.relu().mean().item()) # 2.5
```

The two `None` indices add batch and channel axes to the image. For the weights they mean one output channel and one input channel. Compare the average 2.5 to the maximum 5.

</details>

## Count the output channels
id: channels
difficulty: easy
minutes: 2
concepts: CNN, channels

A standard convolution applies five filters to each RGB image in a batch of eight. How many output channels does **one** image have?

### Choices
- [ ] 1
- [ ] 3
- [x] 5
- [ ] 8
- [ ] 15

### Hints
- Each filter combines information from all input channels.

### Explanation
Each filter reads all three color channels and produces one map, so five filters give five output channels. The batch size only says how many images are processed at once. The color channels are summed inside each filter, so 15 would be wrong too.

## See more with fewer weights
id: wide_view_lesson
difficulty: medium
minutes: 8
concepts: receptive field, dilation, 1x1 convolution, cost
summary: Count weights and multiplications, and track how far a stack of layers can see.

A convolution has two prices. The weights take memory and data to learn. The multiplications take time. They do not move together.

#### Count both

A $k\times k$ convolution from $C$ to $D$ channels has $k^2CD$ weights, plus $D$ if it has biases. It uses all of them at **every output position**. Halving both sides of the output with stride 2 leaves the weights alone and divides the multiplications by four.

A **1 × 1 convolution** looks at one pixel and mixes only channels. Two cheap designs use it.

| From 32 to 32 channels | Weights |
| --- | --- |
| One 3 × 3 convolution | 9 · 32 · 32 = 9,216 |
| Down to 8 channels, 3 × 3, back to 32 | 256 + 576 + 256 = 1,088 |
| One 3 × 3 filter per channel, then 1 × 1 | 288 + 1,024 = 1,312 |

#### Track how far it sees

Go through the layers and keep two numbers. $R$ is the receptive field, and $J$ is the distance in the input between neighboring positions of the current map. Both start at 1. A layer with kernel $k$ and stride $s$ does

$$R\leftarrow R+(k-1)\,J,\qquad J\leftarrow J\,s$$

Kernel 5, then kernel 3 with stride 2, then kernel 3 gives

- $R=1+4\cdot1=5$ and $J=1$
- $R=5+2\cdot1=7$ and $J=2$
- $R=7+2\cdot2=11$ and $J=2$

Pooling counts like any other layer. A stride helps only the layers **after** it.

#### Skip pixels on purpose

**Dilation** $d$ leaves gaps of $d-1$ between the pixels of a filter. A kernel of width $k$ then covers $d(k-1)+1$ pixels with the same number of weights. In the rule above, replace $k-1$ by $d(k-1)$.

<figure class="diagram">
<svg role="img" aria-label="Two layers of width 3 with dilation 1 and 2. One output reaches seven neighboring inputs." viewBox="0 0 340 150" width="520" text-anchor="middle">
<path class="d-line" d="M170 24L90 74M170 24V74M170 24L250 74M90 74L50 124M90 74V124M90 74L130 124M170 74L130 124M170 74V124M170 74L210 124M250 74L210 124M250 74V124M250 74L290 124"/>
<circle class="d-b" cx="170" cy="24" r="9"/>
<circle class="d-a" cx="90" cy="74" r="9"/><circle class="d-fill" cx="130" cy="74" r="9"/><circle class="d-a" cx="170" cy="74" r="9"/><circle class="d-fill" cx="210" cy="74" r="9"/><circle class="d-a" cx="250" cy="74" r="9"/>
<circle class="d-a" cx="50" cy="124" r="9"/><circle class="d-a" cx="90" cy="124" r="9"/><circle class="d-a" cx="130" cy="124" r="9"/><circle class="d-a" cx="170" cy="124" r="9"/><circle class="d-a" cx="210" cy="124" r="9"/><circle class="d-a" cx="250" cy="124" r="9"/><circle class="d-a" cx="290" cy="124" r="9"/>
<text class="d-text" x="236" y="28">dilation 2</text><text class="d-text" x="304" y="78">dilation 1</text>
</svg>
<figcaption>The output at the top reaches 1 + 2 + 4 = 7 inputs with only six weights. No input between them is skipped.</figcaption>
</figure>

For signals over time, put all the padding on the left. Then no output can see the future.

**Try it.** Three layers have kernel size 2 and dilations 1, 2 and 4. How many inputs does one output see? How many layers without dilation would you need?

<details><summary>Check your reasoning</summary>

Each layer adds its dilation, so $R=1+1+2+4=8$. Without dilation every layer adds one input, and you would need seven layers.

</details>

## How wide may the bottleneck be?
id: bottleneck_width
difficulty: medium
minutes: 3
concepts: convolution, parameter budget
placeholder: e.g. 007

A 3 × 3 convolution maps 48 channels to 48. You replace it by three layers. A 1 × 1 convolution reduces the channels to $b$, a 3 × 3 convolution keeps $b$ channels, and a 1 × 1 convolution goes back to 48. Nothing has a bias. What is the largest $b$ for which the new block has at most a quarter of the weights?

### Answer
- 019

### Hints
- Write the weights of the block as a function of $b$. Two of the terms are linear and one is quadratic.

### Explanation
The original has ${9}\cdot48^2=20{,}736$ weights, so the budget is 5,184. The block has ${4}8b+9b^2+48b=9b^2+96b$. For $b=19$ this is 5,073 and for $b=20$ it is 5,520, so 19 is the largest. Shrinking the channels to 40% cuts the weights to a quarter, since the expensive 3 × 3 layer shrinks with the square of $b$.

## Which pixel is it looking at?
id: look_at_pixel
difficulty: medium
minutes: 3
concepts: receptive field, stride
placeholder: e.g. 007

A one-dimensional signal passes through a convolution with kernel size 5 and stride 2, and then through one with kernel size 3 and stride 2. There is no padding, and positions count from 0. Which input position is at the center of the receptive field of output position 5?

### Answer
- 024

### Hints
- Go backward through one layer at a time. Where is the center of the window that starts at position ${2}i$?

### Explanation
In the second layer, output 5 reads positions 10 to 12, with center 11. In the first layer, output 11 reads positions 22 to 26, with center 24. In general the center is at ${4}i+4$. The factor 4 is the product of the strides. The offset comes from the missing padding, and ignoring it shifts every heat map or box by 4 pixels.

## Two layers of context
id: receptive_field
difficulty: medium
minutes: 3
concepts: receptive field, stride
summary: Track how a second layer combines overlapping regions.

Two consecutive convolutions each use a 3 by 3 kernel, no padding and dilation one. The first has stride 2 and the second stride 1. What is the side length of the receptive field of one final activation in the original image?

### Choices
- [ ] 3
- [ ] 5
- [ ] 6
- [x] 7
- [ ] 9

### Hints
- Along one axis, mark the original input positions covered by first-layer outputs 0, 1 and 2.

### Explanation
The three windows cover positions 0–2, 2–4 and 4–6. Their union spans seven positions. The same calculation holds on both axes.

## Convolve, activate and pool
id: pooled_filter
difficulty: medium
minutes: 12
concepts: CNN, PyTorch, pooling
summary: Turn a grayscale image into a pooled feature map.

Use PyTorch on CPU. `image` and `kernel` are rectangular lists, each representing a single channel. Apply the kernel without flipping it, with stride 1, no padding and scalar bias `bias`. Apply ReLU, then **2 by 2 max pooling with stride 2**. Drop any incomplete pooling windows. Return a two-dimensional nested list, even for a single output pixel.

The convolution result has at least two rows and columns. For `image=[[1,3,2],[2,5,3],[1,2,5]]`, `kernel=[[-1,1],[-1,1]]` and zero bias, return `[[5]]`.

### Starter
```python
import torch
import torch.nn.functional as F

def solve(image, kernel, bias):
    x = torch.tensor(image, dtype=torch.float64)
    w = torch.tensor(kernel, dtype=torch.float64)
    pass
```

### Solution
```python
import torch
import torch.nn.functional as F

def solve(image, kernel, bias):
    x = torch.tensor(image, dtype=torch.float64)[None, None]
    w = torch.tensor(kernel, dtype=torch.float64)[None, None]
    z = F.conv2d(x, w) + bias
    return F.max_pool2d(F.relu(z), 2, stride=2)[0, 0].tolist()
```

### Tests
```python
solve([[1,3,2],[2,5,3],[1,2,5]], [[-1,1],[-1,1]], 0) == [[5]]
solve([[1,2,3,4],[4,3,2,1]], [[1]], -3) == [[1,1]]
solve([[1,2,99],[3,4,99],[99,99,99]], [[1]], 0) == [[4]]
solve([[1,2],[3,4]], [[-1]], -1) == [[0]]
solve([[1,3,2,0,5],[4,3,1,6,2]], [[-1,1]], 0.5) == [[2.5,5.5]]
solve([[2,3,1,5],[3,6,2,0],[1,4,9,1],[7,2,0,5],[1,5,4,6]], [[1,-2],[0,1]], -0.25) == [[10.75], [7.75]]
```

### Hints
- Add singleton batch and channel axes with `x[None, None]`. Reshape the filter analogously.
- `F.conv2d` performs cross-correlation. Index the batch and channel axes explicitly after pooling.

### Editorial
The input and kernel both need four dimensions. Add the bias before the activation.

```python
z = F.conv2d(x[None, None], w[None, None]) + bias
pooled = F.max_pool2d(z.relu(), kernel_size=2, stride=2)
return pooled[0, 0].tolist()
```

A plain `squeeze()` can also erase a height or width of one. Direct convolution takes work proportional to the number of output pixels times the kernel area, and pooling makes a single pass.

## From image to flat vector
id: flatten_size
difficulty: medium
placeholder: e.g. 007
minutes: 3
concepts: CNN, output size, pooling
summary: Find the number you need for the first linear layer.

A 28 × 28 grayscale image goes through a 5 × 5 convolution with 8 filters, 2 × 2 max pooling with stride 2, a 5 × 5 convolution with 16 filters, and another 2 × 2 max pooling with stride 2. The convolutions use stride 1 and no padding. The result is flattened. How many inputs must the next linear layer accept?

### Answer
- 256

### Hints
- Track the side length after each of the four steps. Only the last convolution decides the number of channels.

### Explanation
The side length goes 28, 24, 12, 8, 4. Sixteen channels of ${4}\cdot4$ values give 256. The number of filters in the first layer does not matter here.

## The smallest image that fits
id: smallest_input
difficulty: medium
minutes: 3
concepts: output size, floor
placeholder: e.g. 007

A convolution with kernel 5, stride 2 and padding 1 on each side is followed by 2 × 2 max pooling with stride 2. The final map is 7 pixels wide. What is the smallest possible width of the input?

### Answer
- 029

### Hints
- Go backward. Each layer rounds down, so ask for the smallest width that still works.

### Explanation
The pooling layer needs at least 14 pixels. The convolution gives $\lfloor(n+2-5)/2\rfloor+1=14$ for $\lfloor(n-3)/2\rfloor=13$, so $n$ is 29 or 30, and the smaller one is 29. With 28 the convolution gives 13 pixels, and pooling leaves only 6.

## Never look ahead
id: causal_padding
difficulty: medium
minutes: 3
concepts: dilation, causal convolution
placeholder: e.g. 007

Four 1D convolutions with kernel size 3 and dilations 1, 2, 4 and 8 are stacked. Each layer is padded with zeros on the left only, so that its output has the same length as its input and never depends on later values. How many zeros are added in all four layers together?

### Answer
- 030

### Hints
- How far back does the oldest tap of one layer reach?

### Explanation
A layer with dilation $d$ reaches back ${2}d$ positions, so it needs ${2}d$ zeros on the left. Together that is ${2}(1+2+4+8)=30$. The last output therefore sees 31 inputs: itself and the 30 before it. Padding both sides with $d$ zeros would also keep the length, but it would let the model read the future.

## Count multiplications, not weights
id: count_products
difficulty: medium
minutes: 3
concepts: convolution cost
placeholder: e.g. 007

A 3 × 3 convolution maps 4 channels to 10. The image is 20 × 20, with padding 1 and stride 2. How many **thousand** multiplications does the layer need?

### Answer
- 036

### Hints
- How many output values are there, and what does each one cost?

### Explanation
The output is $\lfloor(20+2-3)/2\rfloor+1=10$ pixels wide and high, so it has ${1}0\cdot10\cdot10=1000$ values. Each needs ${3}\cdot3\cdot4=36$ products, which makes 36 thousand. The layer has only 360 weights, and each is used 100 times. With stride 1 the cost would be four times higher with the same weights.

## Slide a whole network
id: slide_the_network
difficulty: medium
minutes: 3
concepts: fully convolutional, stride
placeholder: e.g. 007

A network without padding turns a 28 × 28 image into a single score. All its strides multiply to 4. You feed it a 60 × 60 image instead. How many scores does it return?

### Answer
- 081

### Hints
- Treat the whole network as one large filter. What are its size and its stride?

### Explanation
The network acts like a single filter of size 28 with stride 4. It fits $\lfloor(60-28)/4\rfloor+1=9$ times in each direction, so there are 81 scores. Early object detectors used this trick. One pass over the large image shares all the work between overlapping windows, instead of running the network 81 times.

## Reach far with few layers
id: doubling_dilation
difficulty: medium
minutes: 3
concepts: receptive field, dilation
placeholder: e.g. 007

An output should see at least 100 input positions. You stack 1D convolutions with kernel size 3 and stride 1. Design A uses no dilation. Design B doubles the dilation in every layer: 1, 2, 4 and so on. How many layers fewer does B need?

### Answer
- 044

### Hints
- Each layer adds two times its dilation to the reach.

### Explanation
Design A sees ${1}+2L$ positions and needs 50 layers. Design B sees ${1}+2(2^L-1)$ positions. Five layers give 63 and six give 127, so it needs 6. The difference is 44. The reach of B grows exponentially while its number of weights grows linearly. WaveNet used this for sound.

## Average or maximum first?
id: pool_order
difficulty: medium
minutes: 3
concepts: pooling
placeholder: e.g. 007

A 4 × 4 image holds the numbers 0 to 15 row by row. Path A applies 2 × 2 average pooling with stride 2 and then takes the maximum of the result. Path B applies 2 × 2 max pooling with stride 2 and then takes the average. What is 10 × (A − B)?

### Answer
- 025

### Hints
- Write down the four blocks. The first one holds 0, 1, 4 and 5.

### Explanation
The block averages are 2.5, 4.5, 10.5 and 12.5, so A is 12.5. The block maxima are 5, 7, 13 and 15, so B is 10. The answer is 25. The order matters because a maximum is not linear. Two average poolings, or two max poolings, can be merged into one.

## Move the cat
id: move_the_cat
difficulty: medium
minutes: 3
concepts: translation, global max pooling
summary: What happens to a CNN's features when the object moves?

A network applies one convolution (stride 1, no padding), ReLU and then **global max pooling**, which keeps the largest value of each whole map. A linear layer reads those values. You move a small object 3 pixels to the right on a black background. It stays fully inside the image, with room for the filters around it. What happens to the class scores?

### Choices
- [x] They stay exactly the same.
- [ ] They change, because the linear layer has a separate weight for each position.
- [ ] They become zero, because the filters were trained for the old position.
- [ ] They stay the same only if the shift is a multiple of the filter width.
- [ ] They change unless the image was padded.

### Hints
- The same filter visits every position. Which numbers appear in the feature map after the move, and where?

### Explanation
The feature map moves with the object, so it contains the same values 3 columns to the right. The maximum of the map does not depend on where it occurs. If you flatten the map instead, the linear layer does see different positions, and the scores change.

## Two filters in one
id: two_filters_one
difficulty: medium
minutes: 3
concepts: convolution, linearity
placeholder: e.g. 007

A signal passes through the filter $[1,2,1]$ and then through $[1,0,-1]$, both without padding and with stride 1. One single filter gives the same output. What is the sum of the squares of its weights?

### Answer
- 010

### Hints
- Send a signal through both filters by hand. Which inputs reach one output, and how strongly?

### Explanation
The combined filter is $[1,2,1]$ minus the same filter moved by two places: $[1,2,0,-2,-1]$. Its squares sum to 10. Two convolutions without an activation between them are always one longer convolution, so the second layer adds reach but no new kind of function. This one first smooths and then finds edges.

## Edges in both directions
id: edge_strength
difficulty: medium
minutes: 10
concepts: filters, gradients

For each pixel that is not on the border, compute the horizontal difference $g_x$ = right − left and the vertical difference $g_y$ = below − above. Return the grid of $\sqrt{g_x^2+g_y^2}$. The image has at least three rows and three columns, so the result has two rows and two columns less.

For the image `[[0,0,0],[0,5,3],[0,4,0]]`, the only inner pixel has the differences 3 and 4, so return `[[5]]`.

### Starter
```python
def solve(image):
    pass
```

### Solution
```python
def solve(image):
    h, w = len(image), len(image[0])
    return [[((image[r][c + 1] - image[r][c - 1]) ** 2 + (image[r + 1][c] - image[r - 1][c]) ** 2) ** 0.5
             for c in range(1, w - 1)] for r in range(1, h - 1)]
```

### Tests
```python
solve([[0,0,0],[0,5,3],[0,4,0]]) == [[5]]
solve([[1,2,3,4],[1,2,3,4],[1,2,3,4]]) == [[2.0, 2.0]]
solve([[0,0,0],[0,9,0],[0,0,0]]) == [[0.0]]
solve([[1,0,2],[3,1,4],[1,5,9],[2,6,5]]) == [[5.0990195135927845], [9.433981132056603]]
solve([[0,0,1,1,1],[0,0,1,1,1],[0,0,1,1,1],[5,5,5,5,5]]) == [[1.0, 1.0, 0.0], [5.0990195135927845, 4.123105625617661, 4.0]]
```

### Hints
- The value of the pixel itself does not appear in either difference.

### Editorial
Each inner pixel reads its four neighbors. Combining both differences finds edges in every direction, while one filter alone misses the edges that run along it. The square root of the sum of squares does not depend on the sign, so a change from dark to bright counts as much as the reverse.

A single bright pixel in the middle gives 0 at its own position, because its neighbors on both sides are equal. The response appears next to it instead. The Sobel filter averages three such differences to reduce noise.

```python
def solve(image):
    h, w = len(image), len(image[0])
    return [[((image[r][c + 1] - image[r][c - 1]) ** 2 + (image[r + 1][c] - image[r - 1][c]) ** 2) ** 0.5
             for c in range(1, w - 1)] for r in range(1, h - 1)]
```

## Pool, then put it back
id: max_unpool
difficulty: medium
minutes: 10
concepts: max pooling, routing gradients

Split `image` into 2 by 2 blocks from the top left and ignore an incomplete last row or column. Return `[pooled, back]`. `pooled` holds the largest value of each block. `back` has the size of the image. It holds each maximum at its original position and 0 everywhere else. If a maximum occurs twice in a block, use the first position in reading order.

For `image=[[1,7,5],[3,7,5]]`, return `[[[7]],[[0,7,0],[0,0,0]]]`.

### Starter
```python
def solve(image):
    pass
```

### Solution
```python
def solve(image):
    h, w = len(image), len(image[0])
    back = [[0] * w for _ in range(h)]
    pooled = []
    for r in range(0, h - 1, 2):
        row = []
        for c in range(0, w - 1, 2):
            cells = [(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)]
            i, j = max(cells, key=lambda p: image[p[0]][p[1]])
            back[i][j] = image[i][j]
            row.append(image[i][j])
        pooled.append(row)
    return [pooled, back]
```

### Tests
```python
solve([[1,7,5],[3,7,5]]) == [[[7]],[[0,7,0],[0,0,0]]]
solve([[-3,-1],[-4,-2]]) == [[[-1]], [[0, -1], [0, 0]]]
solve([[1,2,3,4],[8,6,2,1],[0,0,5,5],[0,0,5,5]]) == [[[8, 4], [0, 5]], [[0, 0, 0, 4], [8, 0, 0, 0], [0, 0, 5, 0], [0, 0, 0, 0]]]
solve([[2,2],[2,2],[9,9]]) == [[[2]], [[2, 0], [0, 0], [0, 0]]]
solve([[4,1,9,8],[0,5,7,9]]) == [[[5, 9]], [[0, 0, 9, 0], [0, 5, 0, 0]]]
```

### Hints
- Search for the position of the maximum, not only for its value.
- Python's `max` returns the first of several equal elements.

### Editorial
Keep the position, because the value alone does not tell you where it came from. With `max` over the four cells in reading order, ties go to the first one. Negative blocks still have a maximum, so a search that starts at 0 fails on them.

`back` shows where the gradient goes: max pooling sends each gradient to the winner, and the other three pixels get nothing. PyTorch offers the same pair as `max_pool2d(..., return_indices=True)` and `max_unpool2d`. Early segmentation networks used it to restore sharp borders.

```python
def solve(image):
    h, w = len(image), len(image[0])
    back = [[0] * w for _ in range(h)]
    pooled = []
    for r in range(0, h - 1, 2):
        row = []
        for c in range(0, w - 1, 2):
            cells = [(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)]
            i, j = max(cells, key=lambda p: image[p[0]][p[1]])
            back[i][j] = image[i][j]
            row.append(image[i][j])
        pooled.append(row)
    return [pooled, back]
```

## A full one-dimensional convolution
id: channel_conv
difficulty: medium
minutes: 10
concepts: convolution, channels, padding

`x` is a signal with one list per input channel. `kernels[k][c]` is the filter of output channel `k` for input channel `c`, and `bias[k]` is its bias. Add `padding` zeros at both ends of each input channel. Then compute a cross-correlation with the given `stride` and return one list per output channel. At least one window fits.

For `x=[[1,2,3],[0,1,0]]`, `kernels=[[[1,1],[2,0]]]`, `bias=[10]`, `stride=1` and `padding=0`, the windows give ${1}+2+0$ and ${2}+3+2$, so return `[[13,17]]`.

### Starter
```python
def solve(x, kernels, bias, stride, padding):
    pass
```

### Solution
```python
def solve(x, kernels, bias, stride, padding):
    x = [[0] * padding + row + [0] * padding for row in x]
    size = len(kernels[0][0])
    starts = range(0, len(x[0]) - size + 1, stride)
    return [[b + sum(w * row[s + j] for f, row in zip(kernel, x) for j, w in enumerate(f)) for s in starts]
            for kernel, b in zip(kernels, bias)]
```

### Tests
```python
solve([[1,2,3],[0,1,0]],[[[1,1],[2,0]]],[10],1,0) == [[13,17]]
solve([[1,2,3,4,5]],[[[1,0,-1]]],[0],2,1) == [[-2, -2, 4]]
solve([[1,2],[3,4],[5,6]],[[[1],[0],[0]],[[1],[1],[1]]],[0,-1],1,0) == [[1, 2], [8, 11]]
solve([[1,-1,2,0]],[[[1,2]],[[-1,3]]],[1,2],3,1) == [[3, 3], [5, 0]]
solve([[4]],[[[1,2,3]]],[0],1,1) == [[8]]
```

### Hints
- Pad every channel first. Then each output is one sum over all input channels and all taps.
- The bias is added once per output value, not once per input channel.

### Editorial
An output channel has one filter for each input channel, and their results are added together. This is how a layer mixes channels. The number of outputs is $\lfloor(n+2p-k)/s\rfloor+1$, which `range` with a step produces by itself.

The two typical mistakes are to add the bias inside the sum over channels, and to pair output channel `k` with input channel `k` only. The second one is a depthwise convolution. Compare your result with `torch.nn.functional.conv1d`, which expects the same layout with a batch axis in front.

```python
def solve(x, kernels, bias, stride, padding):
    x = [[0] * padding + row + [0] * padding for row in x]
    size = len(kernels[0][0])
    starts = range(0, len(x[0]) - size + 1, stride)
    return [[b + sum(w * row[s + j] for f, row in zip(kernel, x) for j, w in enumerate(f)) for s in starts]
            for kernel, b in zip(kernels, bias)]
```

## Count real pixels at the border
id: border_field
difficulty: hard
minutes: 7
concepts: padding, receptive field, pooling
placeholder: e.g. 007

A single 12 × 12 grayscale image goes through three operations in order.

1. A 3 × 3 convolution with stride 2 and one zero of padding on every side
2. A 2 × 2 max pool with stride 2 and no padding
3. A 2 × 2 convolution with stride 1 and no padding

How many distinct **original image pixels** can potentially influence the top-left output? Count all possible paths through max pooling. Ignore padded zeros and assume nonzero filter weights.

### Answer
- 064

### Hints
- Work backward along one axis. The last convolution uses pooled positions 0 and 1.
- Map the first four convolution positions back to their input windows. Remember to discard negative indices.

### Explanation
The first two pooled positions cover convolution indices 0 through 3. Their windows span original positions −1 through 7. Drop the padded −1 and keep 0 through 7, giving eight positions per side. The answer is `8 × 8 = 64`.

## Track effective spacing
id: extra_7_track_effective_spacing
difficulty: hard
minutes: 6
concepts: CNN
placeholder: e.g. 007

Three successive layers have kernel sizes 3, 2 and 3, strides 2, 2 and 1, and unit dilation. What is the nominal receptive field width of a final output?

### Answer
- 013

### Hints
- Scale each new gap by the preceding strides.

### Explanation
Each layer adds $(k-1)$ times the product of all earlier strides. That is ${2}\cdot1$, then ${1}\cdot2$, then ${2}\cdot4$, so the width grows from 1 to 3, 5 and 13. The stride of the last layer plays no role, because it only spaces the outputs.

## Find a missing pixel
id: extra_7_find_a_missing_pixel
difficulty: hard
minutes: 6
concepts: CNN
placeholder: e.g. 007

A valid size-three filter with dilation two is followed by a valid size-two filter with dilation four. Both strides are one. How many distinct input positions can influence the first final output?

### Answer
- 005

### Hints
- List actual taps instead of the span.

### Explanation
The first output reads hidden positions 0 and 4. These read the inputs $\{0,2,4\}$ and $\{4,6,8\}$, which makes 5 distinct positions. The receptive field formula reports a width of 9, but the four odd positions in it are never read. Stacked dilations can leave such holes.

## Three small filters or a large one
id: three_small_kernels
difficulty: hard
minutes: 6
concepts: parameters, receptive field
placeholder: e.g. 007

A 7 × 7 convolution maps 4 channels to 4. You replace it by a stack of 3 × 3 convolutions with stride 1 and 4 channels everywhere, and use as many as you need for the same receptive field. All layers have biases. How many parameters do you save?

### Answer
- 344

### Hints
- How much does each 3 × 3 layer add to the receptive field?

### Explanation
Each 3 × 3 layer adds 2 to the width, so three layers see ${1}+3\cdot2=7$ pixels. The large layer has ${4}9\cdot16+4=788$ parameters. The stack has ${3}\cdot(9\cdot16+4)=444$, so you save 344. You also get an activation after each layer. The price is memory, because training must keep three feature maps instead of one.

## Separate spatial mixing
id: extra_7_separate_spatial_mixing
difficulty: hard
minutes: 6
concepts: CNN
placeholder: e.g. 007

Use one 3 × 3 filter per input channel on an eight-channel image, then mix channels with 12 pointwise filters. Without biases, how many weights are saved compared with a standard 3 × 3 layer mapping eight channels to twelve?

### Answer
- 696

### Hints
- Subtract both factor costs.

### Explanation
The standard layer has ${8}\cdot12\cdot9=864$ weights. The separated version has ${8}\cdot9=72$ for the spatial part and ${8}\cdot12=96$ for the channel mixing, together 168. The saving is 696, about 80%. Most of what is left sits in the ${1}\times1$ part.

## Backpropagate a pool
id: extra_7_backpropagate_a_pool
difficulty: hard
minutes: 6
concepts: CNN
placeholder: e.g. 007

A length-five signal [1, 4, 2, 3, 0] uses max pooling of width three and stride one. The loss weights the outputs by [2, 5, 3]. What is the squared norm of the input gradient?

### Answer
- 058

### Hints
- Accumulate contributions where the same maximum wins.

### Explanation
The three windows have maxima 4, 4 and 3. The 4 at index 1 wins twice and collects ${2}+5=7$, and the 3 at index 3 collects 3. The gradient is $(0,7,0,3,0)$ and its squared norm is ${4}9+9=58$. Entries that never win get no gradient at all.

## Audit stride ambiguity
id: extra_7_audit_stride_ambiguity
difficulty: hard
minutes: 6
concepts: CNN
placeholder: e.g. 007

A valid size-four convolution with stride three produces five positions. What is the sum of all possible positive integer input lengths?

### Answer
- 051

### Hints
- Use both floor bounds.

### Explanation
You need $\lfloor(L-4)/3\rfloor=4$, so ${1}2\le L-4\le14$ and $L$ is 16, 17 or 18. The sum is 51. Several input lengths share an output length, so a transposed convolution cannot know which one to restore. This is the reason for PyTorch's `output_padding`.

## Which layer made this map?
id: which_layer
difficulty: hard
minutes: 8
concepts: feature maps, output size, channels
summary: Someone shuffled the feature maps. Put them back.

A color image of size 64 × 64 goes through five layers. The order of the layers is known, but the saved outputs were mixed up.

| Layer | What it does |
| --- | --- |
| 1 | 7 × 7 convolution, 16 filters, stride 2, padding 3 |
| 2 | 2 × 2 max pooling, stride 2 |
| 3 | 3 × 3 convolution, 32 filters, stride 1, padding 1 |
| 4 | 3 × 3 convolution, 32 filters, stride 2, padding 0 |
| 5 | Global average pooling |

Match each saved output, written as channels × height × width, to its layer.

### Match
| Saved output | Layer |
| --- | --- |
| 32 × 7 × 7 | Layer 4 |
| 16 × 16 × 16 | Layer 2 |
| 32 × 1 × 1 | Layer 5 |
| 16 × 32 × 32 | Layer 1 |
| 32 × 16 × 16 | Layer 3 |
|  | None, it is the input |

### Hints
- Pooling never changes the number of channels.
- Use the size formula with the floor for layer 4.

### Explanation
Layer 1 gives $\lfloor(64+6-7)/2\rfloor+1=32$. Pooling halves it to 16 and keeps 16 channels. Layer 3 keeps the size and doubles the channels. Layer 4 gives $\lfloor(16-3)/2\rfloor+1=7$. Global pooling leaves one number per channel. Real feature maps give the same clues. Early maps are large and look like edges of the photo, and late ones are small and abstract.

## Rebuild a ResNet block's budget
id: bottleneck_budget
difficulty: hard
minutes: 10
concepts: ResNet, parameter count, 1x1 convolution
summary: Count every parameter in a real network block by hand.

This is the first block of ResNet-50. A 64-channel input goes through three convolutions **without biases**, and each is followed by batch normalization, which learns two numbers per channel.

1. 1 × 1 convolution, 64 to 64 channels
2. 3 × 3 convolution, 64 to 64 channels
3. 1 × 1 convolution, 64 to 256 channels

The skip connection needs a matching shape, so it has its own 1 × 1 convolution from 64 to 256 channels, without bias, followed by batch normalization.

### Blanks
The three convolutions have [[4096 | 4,096]], [[36864 | 36,864]] and [[16384 | 16,384]] weights. The skip connection's convolution has [[16384 | 16,384]]. The four normalization layers learn [[1280 | 1,280]] numbers together. The whole block has [[75008 | 75,008]] trainable parameters.

### Hints
- A convolution without bias has (input channels) × (output channels) × (kernel area) weights.
- The normalization layers follow outputs with 64, 64, 256 and 256 channels.

### Explanation
The weights are ${64}\cdot64=4096$, then ${64}\cdot64\cdot9=36864$, then ${64}\cdot256=16384$ twice. Normalization adds ${2}(64+64+256+256)=1280$. The total is 75,008. A plain 3 × 3 convolution from 256 to 256 channels alone would cost 589,824. Shrinking to 64 channels first is what makes the design affordable.

## Find the pixels that change a score
id: pixel_gradient
difficulty: hard
minutes: 18
concepts: CNN, stride, overlapping windows

A grayscale image has height `H` and width `W`. Slide a rectangular kernel over it from the top left with the same positive integer stride on both axes. Use no padding. Each complete patch gives one output by multiplying matching entries and summing, without flipping the kernel.

A later layer sends back `grad`, a rectangular table of loss derivatives, one per output. Return the gradient with respect to the original pixels as an `H` by `W` nested list. Use NumPy and accumulate all contributions. The kernel fits in the image. The supplied gradient has the correct shape.

For a 3 × 3 image with stride 1, a 2 × 2 kernel of ones and a 2 × 2 gradient of ones, the center pixel participates in four windows. Return `[[1, 2, 1], [2, 4, 2], [1, 2, 1]]`. What changes when the stride exceeds the kernel width?

### Starter
```python
import numpy as np

def solve(H, W, kernel, stride, grad):
    dx = np.zeros((H, W))
    pass
```

### Solution
```python
import numpy as np

def solve(H, W, kernel, stride, grad):
    dx = np.zeros((H, W))
    k = np.asarray(kernel, dtype=float)
    h, w = k.shape
    for i, row in enumerate(grad):
        for j, value in enumerate(row):
            r, c = i * stride, j * stride
            dx[r:r+h, c:c+w] += value * k
    return dx.tolist()
```

### Tests
```python
solve(3, 3, [[1, 1], [1, 1]], 1, [[1, 1], [1, 1]]) == [[1, 2, 1], [2, 4, 2], [1, 2, 1]]
solve(1, 4, [[1, -2]], 1, [[2, 3, -1]]) == [[2, -1, -7, 2]]
solve(3, 4, [[2]], 2, [[1, 2], [3, 4]]) == [[2, 0, 4, 0], [0, 0, 0, 0], [6, 0, 8, 0]]
solve(2, 3, [[1, -2], [0, 4]], 2, [[0.5]]) == [[0.5, -1, 0], [0, 2, 0]]
solve(5, 6, [[1, 2], [-1, 2], [3, 0]], 2, [[2, -4, 0], [5, 3, 1]]) == [[2.0, 4.0, -4.0, -8.0, 0.0, 0.0], [-2.0, 4.0, 4.0, -8.0, 0.0, 0.0], [11.0, 10.0, -9.0, 6.0, 1.0, 2.0], [-5.0, 10.0, -3.0, 6.0, -1.0, 2.0], [15.0, 0.0, 9.0, 0.0, 3.0, 0.0]]
```

### Hints
- Each output depends linearly on its input patch. Which coefficient multiplies each pixel?
- Scatter each output gradient back onto its patch. Use `+=` when two windows overlap.

### Editorial
A single output has the kernel itself as its gradient with respect to the patch. Multiply that array by the derivative arriving from the next layer. The output at `(i, j)` contributes to the patch starting at `(i * stride, j * stride)`.

Add contributions into an initially zero array. Shared pixels collect several terms. Pixels skipped between windows or outside the last complete window keep a zero gradient. Check your orientation with an asymmetric kernel such as `[[1, -2]]`.

## Design a filter that finds one symbol
id: symbol_filter
difficulty: hard
minutes: 25
concepts: convolution, matched filter, bias
summary: Choose nine weights and a bias that fire on one pattern and nothing else.

A scanner produces black-and-white images of zeros and ones. You want one 3 × 3 filter with a bias whose output is **positive exactly where a given symbol appears**. No training.

`pattern` is a 3 × 3 table of zeros and ones. Scans are imperfect, so a window still counts as the symbol when at most `flips` of its nine pixels differ from the pattern.

Return `[kernel, bias]`. The output for a window is the sum of the matching products plus the bias. It must be greater than 0 for every window with at most `flips` differences and below 0 for every other one. The grader tries all 512 possible windows.

For a plus sign with `flips=0`, a filter with ones on the plus and zeros elsewhere also fires on a completely white window. How do you stop that?

### Starter
```python
def solve(pattern, flips):
    kernel = [[float(v) for v in row] for row in pattern]
    return [kernel, 0.0]
```

### Solution
```python
def solve(pattern, flips):
    kernel = [[1 if v else -1 for v in row] for row in pattern]
    ones = sum(map(sum, pattern))
    return [kernel, flips + 0.5 - ones]
```

### Files
```python file=problem.py
import itertools
import math

from gymkit.spec import Problem


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 2, "return [kernel, bias]"
    kernel, bias = got
    assert isinstance(kernel, (list, tuple)) and len(kernel) == 3 and all(isinstance(r, (list, tuple)) and len(r) == 3 for r in kernel), \
        "the kernel must be 3 by 3"
    weights = [w for row in kernel for w in row]
    assert all(isinstance(v, (int, float)) and math.isfinite(v) for v in [*weights, bias]), "use finite numbers"
    target = [v for row in case["pattern"] for v in row]
    for window in itertools.product((0, 1), repeat=9):
        out = sum(w * v for w, v in zip(weights, window)) + bias
        wrong = sum(a != b for a, b in zip(window, target))
        shown = [list(window[i:i + 3]) for i in (0, 3, 6)]
        if wrong <= case["flips"]:
            assert out > 0, f"window {shown} differs in {wrong} pixels and should fire, but the output is {out:.4g}"
        else:
            assert out < 0, f"window {shown} differs in {wrong} pixels and should stay silent, but the output is {out:.4g}"


def reference(pattern, flips):
    return "any kernel and bias that fire on the right windows"


def cases():
    plus, cross = [[0, 1, 0], [1, 1, 1], [0, 1, 0]], [[1, 0, 1], [0, 1, 0], [1, 0, 1]]
    return [
        {"_name": "plus, exact", "pattern": plus, "flips": 0},
        {"_name": "cross, exact", "pattern": cross, "flips": 0},
        {"_name": "plus, one flipped pixel", "pattern": plus, "flips": 1},
        {"_name": "corner, two flipped pixels", "pattern": [[1, 1, 1], [1, 0, 0], [1, 0, 0]], "flips": 2},
        {"_name": "empty window", "pattern": [[0, 0, 0], [0, 0, 0], [0, 0, 0]], "flips": 0},
        {"_name": "full window", "pattern": [[1, 1, 1], [1, 1, 1], [1, 1, 1]], "flips": 3},
    ]


def build():
    return Problem(slug="symbol_filter", title="Design a filter that finds one symbol", difficulty="hard",
                   summary="matched filter with a threshold", params=["pattern", "flips"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Pixels that should be dark need a penalty when they are bright.
- With weights 1 and −1, what is the output for a perfect match? How much does each wrong pixel take away, wherever it is?

### Editorial
Give weight 1 to pixels that are on in the pattern and −1 to pixels that are off. A perfect match scores $n$, the number of ones. Turning off a pixel that should be on loses 1. Turning on a pixel that should be off also loses 1. So the score is $n$ minus the number of differences.

Fire when the number of differences is at most `flips`. The threshold belongs halfway between $n-\text{flips}$ and $n-\text{flips}-1$, so the bias is $\text{flips}+0.5-n$.

The dot product counts agreement and the bias sets how picky the unit is. A trained first layer learns its own version of the same thing.

## Colab project · Read a noisy signal
id: colab_project
difficulty: hard
minutes: 30
concepts: Colab, PyTorch, CNN, evaluation
summary: Train a small CPU classifier and explain what it learned.

[Download the practice notebook](/static/usaaio-round-1.ipynb), then open [Google Colab](https://colab.research.google.com/) and upload it. Keep the runtime on CPU. The notebook generates synthetic images, so you need no dataset or credentials for the data.

Complete the functions, run the checks and write your conclusions in a text cell. If you get stuck, revisit **Convolve, activate and pool** or **Why predictions change**. Mark each item after verifying it yourself.

### Checklist
- My model maps each batch of grayscale images to two logits per image.
- My training loop updates the parameters and passes the notebook checks.
- I evaluated held-out images and compared the result with a constant prediction.
- I wrote the parameter count as a rendered equation and discussed one possible failure case.

### Hints
- A padded 3 by 3 filter preserves the image size. Adaptive average pooling can reduce each channel to a single feature.
- If loss stays flat, inspect gradients before the optimizer step and confirm that you pass logits directly to cross-entropy.

## Boss · Recognize a shape where you never saw it
id: shifted_shapes
difficulty: hard
minutes: 60
concepts: CNN, PyTorch, translation, generalization
summary: Every training shape sits on the left. Every test shape sits on the right.

Each 10 × 16 grayscale image contains one small shape on a noisy background, either a plus (label 0) or a diagonal cross (label 1). In all 120 **training** images the shape is in the **left** half. In all 200 hidden **test** images it is in the **right** half.

Return one label per test image. You need at least **95% accuracy** on two data sets, in under 60 seconds each on a CPU.

A classifier that gives every pixel its own weight learns nothing about the right half and scores close to 50%. Before you code, decide which layers make the answer independent of position.

### Starter
```python
import torch
import torch.nn.functional as F

def solve(X_train, y_train, X_test):
    X = torch.tensor(X_train, dtype=torch.float32)   # (120, 10, 16)
    y = torch.tensor(y_train)
    T = torch.tensor(X_test, dtype=torch.float32)    # (200, 10, 16)
    torch.manual_seed(0)
    # This model has one weight per pixel. Replace it.
    model = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(160, 2))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.02)
    for step in range(200):
        loss = F.cross_entropy(model(X), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return model(T).argmax(dim=1).tolist()
```

### Solution
```python
import torch
import torch.nn.functional as F

def solve(X_train, y_train, X_test):
    X = torch.tensor(X_train, dtype=torch.float32)[:, None]
    y = torch.tensor(y_train)
    T = torch.tensor(X_test, dtype=torch.float32)[:, None]
    torch.manual_seed(0)
    conv = torch.nn.Conv2d(1, 8, 3)
    head = torch.nn.Linear(8, 2)
    optimizer = torch.optim.Adam([*conv.parameters(), *head.parameters()], lr=0.02)

    def model(images):
        return head(F.relu(conv(images)).amax(dim=(2, 3)))

    for step in range(400):
        loss = F.cross_entropy(model(X), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        return model(T).argmax(dim=1).tolist()
```

### Files
```python file=problem.py
import signal

import numpy as np

from gymkit.spec import Problem

NEED = 0.95
SHAPES = np.array([[[0, 1, 0], [1, 1, 1], [0, 1, 0]], [[1, 0, 1], [0, 1, 0], [1, 0, 1]]], dtype=float)


def _limited(fn, seconds=60):
    """Stop a training run that would hold the grader."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: use a smaller model or fewer steps")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def images(n, seed, left):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, size=n)
    X = rng.normal(scale=0.2, size=(n, 10, 16))
    for i, c in enumerate(y):
        r, col = rng.integers(0, 8), rng.integers(0, 6) + (0 if left else 8)
        X[i, r:r + 3, col:col + 3] += SHAPES[c]
    return np.round(X, 3), y


SEEDS = {"data set 1": 3, "data set 2": 8}


def compare(got, want, case):
    truth = images(200, SEEDS[case["_name"]] + 100, left=False)[1].tolist()
    got = got.tolist() if hasattr(got, "tolist") else got
    assert isinstance(got, (list, tuple)) and len(got) == len(truth), f"return one label per test image, {len(truth)} in total"
    accuracy = sum(int(a) == b for a, b in zip(got, truth)) / len(truth)
    print(f"{case['_name']}: accuracy {accuracy:.1%}")
    assert accuracy >= NEED, f"accuracy on the right half is {accuracy:.1%}, need at least {NEED:.0%}"


def reference(X_train, y_train, X_test):
    return f"any labels with accuracy of at least {NEED:.0%}"


def cases():
    out = []
    for name, seed in SEEDS.items():
        X, y = images(120, seed, left=True)
        T, _ = images(200, seed + 100, left=False)
        out.append({"_name": name, "X_train": X.tolist(), "y_train": y.tolist(), "X_test": T.tolist()})
    return out


def call(module, args):
    import torch

    # Such a small model trains faster on one thread, and a busy machine cannot stall it.
    threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        return _limited(lambda: module.solve(*args))
    finally:
        torch.set_num_threads(threads)


def build():
    return Problem(slug="shifted_shapes", title="Boss · Recognize a shape where you never saw it", difficulty="hard",
                   summary="train a translation-invariant CNN", params=["X_train", "y_train", "X_test"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- The exercise **Move the cat** describes the network you need.
- `conv(images).relu().amax(dim=(2, 3))` leaves one number per filter, whatever the position.
- Add the channel axis with `X[:, None]`. Eight filters and a few hundred Adam steps are plenty.

### Editorial
A 3 × 3 convolution applies the same nine weights everywhere, so a filter that learned the plus on the left also fires on the right. Global max pooling then removes the position. Only eight numbers reach the linear layer, and none of them says where the shape was.

```python
features = F.relu(conv(images)).amax(dim=(2, 3))   # (n, 8)
scores = head(features)
```

The starter fails for the opposite reason. Its weights for the right half only ever saw noise. More training makes the training loss smaller and does not help the test score.

You can also solve this without training. Use the two filters from **Design a filter that finds one symbol** and compare their largest outputs. Both routes put the same assumption into the model, that a shape means the same thing everywhere. When a contest gives you little data, an assumption like that is worth more than extra parameters.
