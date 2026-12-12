---
id: usaaio-round-1
title: USAAIO Round 1 prep
publish: upload
langs: python
gpu: false
order: 9
levels: Basics, Advanced, Expert
---

Work from a first Colab cell to a small image classifier. Learn with diagrams in Basics, try a timed mock in Advanced or tackle multi-step challenges in Expert. All seven topics run on CPU.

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

**First visit?** Start with this five-minute exercise. You only need familiar ideas like averages and equations of a line. Each lesson has a question you can try before opening the explanation. Use **Contents** to switch topics and **Submit** to record your answers.

#### Pick a challenge

- **Basics** · Read a diagram, cover the explanation and predict the result. Can you explain it to a friend in one sentence?
- **Advanced** · Set a 60-minute timer for the 20 questions. Then give yourself 75 minutes for the eight coding tasks. Use the activity filter to practice each part separately.
- **Expert** · Try a problem without hints. Before submitting code, invent a tiny input that could break it. Finish by testing an image classifier in Colab.

Choose a level on the [course page](#/gym/usaaio-round-1). Each level covers all seven topics. You can switch at any time.

**New to Python?** After Colab, visit [From records to arrays](#/gym/usaaio-round-1/coding_lesson) and [From a table to a decision](#/gym/usaaio-round-1/data_tools). Both include short examples you can run. Then return to [the math track](#/gym/usaaio-round-1/math_lesson).

#### Make a tiny model

Imagine a bike rental costs one dollar to unlock plus two dollars per hour. For three hours, the cost is `2 × 3 + 1 = 7`. We can write that rule as $\hat y=wx+b$. Read the hat as “predicted.” Here $x$ is hours, $w$ is the hourly rate and $b$ is the fixed fee.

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

**Try it.** Change the rental to four hours in the code cell. What else needs editing?

<details><summary>Check your reasoning</summary>

The code prints 9. Change the worked calculation in the text cell to `$\hat{y}(4)=2\cdot4+1=9$`. The general rule stays the same.

</details>

<details><summary>Returning for timed practice?</summary>

Use the [2027 format](https://www.usaaio.org/usa-na-aio/2027) as a guide. Select **Advanced** and **Questions** on the course page. Set a 60-minute timer for the 20 Choice and Answer questions. Enter numeric answers as three digits, including leading zeros. Record first attempts before checking them. Score 7.5 points per correct answer, 1.5 per blank and zero per mistake.

Switch to **Coding** and set 75 minutes for the eight coding problems on CPU. These are original practice problems. GymHub tracks completion separately from your timed score.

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

## Audit a derivation in Colab
id: audit_derivation
difficulty: hard
minutes: 12
concepts: Colab, Markdown, derivatives

A teammate claims that the gradient of the **mean** squared residual is zero whenever the residuals sum to zero. Test that claim in a fresh Colab notebook.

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
Connect linear algebra, probability, statistics and optimization to computations you can check by hand.

## How a model combines features
id: math_lesson
minutes: 7
concepts: linear algebra, vectors, eigenvalues
summary: Predict with a weighted sum and see how a matrix changes a vector.

#### From a price to a vector

Suppose a bike shop also rents helmets. For two bike hours and one helmet, write the **features** (the measurements you know) as a list $x=(2,1)$. The prices are the **weights** $w=(3,4)$. A list of numbers in a fixed order is a **vector**.

<figure class="diagram">
<svg role="img" aria-label="Two bike hours at three dollars give six. One helmet at four dollars gives four. Their sum is ten." viewBox="0 0 340 159" width="520" text-anchor="middle">
<text class="d-text d-bold" x="56" y="18">Feature</text>
<text class="d-text d-bold" x="170" y="18">Weight</text>
<text class="d-text d-bold" x="284" y="18">Cost</text>
<rect class="d-a" x="5" y="29" width="102" height="30" rx="5"/><text class="d-text d-bold" x="56" y="48.5">2 hours</text>
<text class="d-text" x="119" y="49">×</text>
<rect class="d-fill" x="132" y="29" width="76" height="30" rx="5"/><text class="d-text d-bold" x="170" y="48.5">3</text>
<text class="d-text" x="221" y="49">=</text>
<rect class="d-b" x="234" y="29" width="100" height="30" rx="5"/><text class="d-text d-bold" x="284" y="48.5">6</text>
<rect class="d-a" x="5" y="67" width="102" height="30" rx="5"/><text class="d-text d-bold" x="56" y="86.5">1 helmet</text>
<text class="d-text" x="119" y="87">×</text>
<rect class="d-fill" x="132" y="67" width="76" height="30" rx="5"/><text class="d-text d-bold" x="170" y="86.5">4</text>
<text class="d-text" x="221" y="87">=</text>
<rect class="d-b" x="234" y="67" width="100" height="30" rx="5"/><text class="d-text d-bold" x="284" y="86.5">4</text>
<path class="d-line" d="M234 106H334"/>
<text class="d-text" x="154" y="136">Dot product</text>
<rect class="d-c" x="234" y="115" width="100" height="30" rx="5"/><text class="d-text d-bold" x="284" y="134.5">10</text>
</svg>
<figcaption>Pair each quantity with its own price, multiply, then add. Changing the order of just one list changes the bill.</figcaption>
</figure>

That multiply-and-add calculation is the **dot product**. You will see it as $w^\top x$ in math and `w @ x` for NumPy vectors. Adding a fixed fee, called a **bias** $b$, gives an **affine** rule $\hat y=w^\top x+b$. If the prediction is 11 and the actual bill is 9, the prediction minus the actual bill is 2. We call that difference the **residual**. A **loss** turns that error into a penalty. We will use it to adjust the weights shortly.

#### What does a matrix do?

A **matrix** is a rectangular table. Each row acts like a separate price list. Multiply each row by the same input vector to get one number per row.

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

## How a model learns from a mistake
id: loss_slope
minutes: 8
concepts: gradient descent, derivatives, chain rule
summary: Use a slope to choose the direction and size of an update.

Suppose the actual bill is 4. Call the prediction $p$. A useful loss is $L=(p-4)^2/2$. Squaring makes errors in either direction costly. Dividing by two keeps the derivative simple.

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

#### Work backward to the prices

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

## Predict a rental bill
id: bill
difficulty: easy
minutes: 2
concepts: affine functions
match: text
placeholder: Three digits, e.g. 007

A bike rental costs 3 dollars per hour plus a one-time fee of 4 dollars. What is the total in dollars for five hours? Enter three digits.

### Answer
- 019

### Hints
- The fixed fee is charged once.

### Explanation
Five hours cost 15 dollars. Adding the fee gives 19 dollars, entered as `019`.

## Count the false alarms
id: false_alarm
difficulty: easy
minutes: 2
concepts: conditional probability
match: text
placeholder: Three digits, e.g. 007

A model flags 40 samples. Of those flags, 30 are correct. What percentage of the flags are false alarms? Enter three digits.

### Answer
- 025

### Hints
- Find the number of incorrect flags, then divide by all flags.

### Explanation
Ten of the 40 flags are false. That is one quarter, or 25%. The entry is `025`.

## A direction that survives a transform
id: eigen_direction
difficulty: medium
minutes: 3
concepts: eigenvectors, linear algebra
summary: Recognize an eigenvector from the action of a matrix.

Let $A=\begin{pmatrix}4&1\\1&4\end{pmatrix}$ and $v=(2,-2)^\top$. What is the eigenvalue associated with $v$?

### Choices
- [ ] −3
- [x] 3
- [ ] 4
- [ ] 5
- [ ] 15

### Hints
- Multiply by each row. How many copies of the original vector do you get?

### Explanation
The product is $(6,-6)^\top=3v$. The other diagonal direction $(1,1)^\top$ would give 5. The determinant 15 is the product of the two eigenvalues.

## A rare label
id: posterior
difficulty: medium
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: Bayes rule, conditional probability
summary: Reverse a conditional probability using counts.

Of 1,000 photos, 100 contain a fox. A detector flags 90% of fox photos and 10% of the remaining photos. What percentage of flagged photos contain a fox? Enter the whole percentage as three digits.

### Answer
- 050

### Hints
- Count true and false alarms separately.
- Divide the true alarms by all alarms.

### Explanation
The detector flags 90 fox photos and 90 other photos. The fraction is ${90}/180=0.5$, or 50%. The three-digit entry is `050`.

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
match: text
placeholder: Three digits, e.g. 007
concepts: derivatives, chain rule
summary: Differentiate a loss with a regularization penalty.

For $L(u,v)=(uv-2)^2+u^2$, find $\partial L/\partial u$ at $(u,v)=(3,4)$. Enter three digits.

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
match: text
placeholder: Three digits, e.g. 007

A model predicts $wx$ without a bias. Two training pairs are $(1,5)$ and $(2,8)$. The loss is the **sum** of squared errors plus ${2}w^2$. What value of $w$ minimizes it? Enter three digits.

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
solve([-3, 0, 2], [1, 2, 4], -0.5, 0.25, 0.02)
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

## Reconstruct a point from one direction
id: projection_error
difficulty: hard
minutes: 7
concepts: projection, PCA, residual
match: text
placeholder: Three digits, e.g. 007

A compressor centers each point by subtracting $\mu=(1,2,-1)$, then keeps only its projection onto the line through the origin in direction $v=(2,-1,2)$. To reconstruct the point, it adds the mean back.

For $x=(6,1,1)$, find **nine times the squared Euclidean distance** between the original and reconstructed points. Enter three digits.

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
match: text
placeholder: Three digits, e.g. 007

Consider $L(w)=\tfrac12 w^\top A w$ with $A=\begin{pmatrix}6&2\\2&6\end{pmatrix}$. Every step replaces $w$ by $w-\eta Aw$. The learning rate is $\eta=m/100$ for a positive integer $m$.

What is the largest $m$ that guarantees convergence to zero from **every** starting vector? Enter three digits.

### Answer
- 024

### Hints
- Along an eigenvector with eigenvalue λ, one step multiplies the vector by `1 − ηλ`.
- An alternating sign is acceptable only if the magnitude shrinks.

### Explanation
The directions $(1,1)$ and $(1,-1)$ have eigenvalues 8 and 4. Both step multipliers must have magnitude strictly below 1. The tighter bound is ${0}<\eta<2/8=0.25$. At 0.25 the first direction flips sign forever. The largest allowed hundredth is 0.24, so enter `024`.

# Basic coding
Move from Python lists to table operations and vectorized NumPy code.

## From records to arrays
id: coding_lesson
minutes: 6
concepts: Python, NumPy, broadcasting
summary: Read a table by rows or columns and predict an array's shape.

A school recorded two quiz scores per student. A Python **list** keeps values in order. A list of lists can store a table. Try these lines in a Colab code cell.

```python
rows = [[1, 4], [3, 2], [5, 0]]
print(rows[0])      # first student, [1, 4]
print(rows[0][1])   # second quiz, 4
for row in rows:
    print(sum(row) / len(row))
```

Indices start at zero. The loop takes one row at a time. All three averages are 2.5. What if you want the average for each quiz?

<figure class="diagram">
<svg role="img" aria-label="A three by two score table. Down each column the means are three and two. Across each row the mean is two point five." viewBox="0 0 340 212" width="520" text-anchor="middle">
<text class="d-text d-bold" x="68" y="17">Quiz 1</text>
<text class="d-text d-bold" x="137" y="17">Quiz 2</text>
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
<figcaption>Read down for a quiz average and across for a student average. The axis you average over disappears unless you ask to keep it.</figcaption>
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

**Try it.** What shape should the student averages have to subtract one average from each row of `X`?

<details><summary>Check your reasoning</summary>

Use `(3, 1)`. The single column stretches across both quizzes. A shape of `(3,)` would align 3 with the last dimension 2, which fails. Try both in Colab.

</details>

## Broadcasting a column
id: broadcast_size
difficulty: easy
minutes: 2
match: text
placeholder: Three digits, e.g. 007
concepts: broadcasting, NumPy
summary: Predict how many values a broadcast expression produces.

NumPy arrays `a` and `b` have shapes `(4, 1, 3)` and `(1, 5, 1)`. How many scalar entries does `(a + b).sum(axis=2)` contain? Enter three digits.

### Answer
- 020

### Hints
- Align the shapes from the right. A dimension of size one can expand.

### Explanation
The sum before reduction has shape `(4, 5, 3)`. Summing over the last axis leaves `(4, 5)`, containing 20 numbers.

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

The symbol `&` means both conditions must hold for a row. Put parentheses around each comparison. Only the blue team member passes both tests.

<figure class="diagram">
<svg role="img" aria-label="Scatterplot of first and second quiz scores with points at (1,4), (3,2) and (5,0)." viewBox="0 0 340 174" width="520" text-anchor="middle">
<text class="d-text d-bold" x="78" y="14">Second quiz</text>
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
<text class="d-text d-bold" x="175" y="171">First quiz</text>
</svg>
<figcaption>Each dot represents a student. Both teams average 3 on quiz one. The plot also shows that higher first scores go with lower second scores in this tiny sample.</figcaption>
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
solve([3, 2, 3, 1, 0, 2], [1, 0, 3, 1, 3, 2], 4)
```

### Hints
- Allocate each row independently. `[[0]*k]*k` shares one row.
- Iterate over `zip(truth, pred)` and update one cell per pair.

### Editorial
Build rows with `[[0]*k for _ in range(k)]`. For each pair `(i, j)`, increment `table[i][j]`. The sum of row `i` should equal `truth.count(i)` and the diagonal counts correct predictions. Initialization takes $O(k^2)$ time and storage. Counting takes $O(n)$ time.

## Keep rows or flatten?
id: boolean_axes
difficulty: medium
minutes: 3
concepts: NumPy, masking

Let `X` have shape `(6, 4)`. Exactly three rows have positive sums, and exactly ten entries are positive. What is the shape of `X[X.sum(axis=1) > 0, :2]`?

### Choices
- [ ] `(10,)`
- [ ] `(6, 2)`
- [ ] `(3, 4)`
- [ ] `(2, 3)`
- [x] `(3, 2)`

### Hints
- Identify how many booleans the comparison produces.

### Explanation
The sum reduces each row to one value. Three of the six rows pass. The second index keeps columns 0 and 1, so the shape is `(3, 2)`.

## Scale a held-out batch
id: standardize
difficulty: medium
minutes: 8
concepts: NumPy, standardization, leakage
summary: Standardize features with training statistics and guard constant columns.

`train` and `test` are nonempty rectangular lists of numbers with the same feature count. Using NumPy, return the transformed **test** rows as a nested list. For each column subtract the training mean and divide by its training population standard deviation (`ddof=0`). Use a divisor of 1 for a constant training column.

For `train=[[1, 8], [3, 8]]` and `test=[[4, 5]]`, return `[[2.0, -3.0]]`.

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
    Z = np.asarray(test, dtype=float)
    std = X.std(axis=0)
    return ((Z - X.mean(axis=0)) / np.where(np.ptp(X, axis=0) == 0, 1, std)).tolist()
```

### Tests
```python
solve([[1, 8], [3, 8]], [[4, 5]]) == [[2.0, -3.0]]
solve([[3, 2, 1]], [[4, 5, 6], [0, 0, 0]]) == [[1, 3, 5], [-3, -2, -1]]
solve([[-2], [2]], [[0], [4], [-1]]) == [[0], [2], [-0.5]]
solve([[1, 2], [3, 6], [6, 6]], [[2, 2], [1, 1]])
solve([[0.1], [0.1], [0.1]], [[1.1]]) == [[1.0]]
```

### Hints
- Reduce along axis zero to get one mean per feature.
- Detect constant columns by comparing each maximum with its minimum. Floating-point roundoff can make their computed standard deviations tiny.

### Editorial
Use `mu = X.mean(axis=0)` and `scale = X.std(axis=0)`. Replace entries where `np.ptp(X, axis=0) == 0` with one. Broadcasting `(Z - mu) / scale` reuses those vectors on every test row. This takes linear time in the total entries. Fitting a second scaler on the test batch would map every single-row test to zero.

## Center only the observed entries
id: center_mask
difficulty: medium
minutes: 6
concepts: NumPy, masking

Each row of `X` contains at least one number. A boolean table `seen` of the same shape marks which entries were observed. Subtract each row's **observed mean** from its observed entries. Return zero in every missing position, including rows with no observations. Return a nested list. Both tables are nonempty and rectangular.

For `X=[[2, 99, 6]]` and `seen=[[True, False, True]]`, return `[[-2, 0, 2]]`.

### Starter
```python
import numpy as np

def solve(X, seen):
    x = np.asarray(X, dtype=float)
    mask = np.asarray(seen, dtype=bool)
    pass
```

### Solution
```python
import numpy as np

def solve(X, seen):
    x = np.asarray(X, dtype=float)
    mask = np.asarray(seen, dtype=bool)
    counts = mask.sum(axis=1, keepdims=True)
    means = (x * mask).sum(axis=1, keepdims=True) / np.maximum(counts, 1)
    return np.where(mask, x - means, 0).tolist()
```

### Tests
```python
solve([[2, 99, 6]], [[True, False, True]]) == [[-2, 0, 2]]
solve([[9], [4]], [[False], [True]]) == [[0], [0]]
solve([[1, 2], [3, 4]], [[True, True], [False, False]]) == [[-0.5, 0.5], [0, 0]]
solve([[-2, 3, 8], [4, 1, 0]], [[True, True, True], [True, False, True]]) == [[-5, 0, 5], [2, 0, -2]]
```

### Hints
- Keep the row dimension when you count the observed entries.
- Use a divisor of one for an empty row. Mask the result again after subtracting.

### Editorial
Multiply by the mask before the row sum. Keep `counts` and `means` shaped `(rows, 1)` to broadcast them across the columns. For an empty row the sum is zero. Dividing by one and applying `np.where(mask, x - means, 0)` keeps that row zero.

## Accumulate repeated indices
id: repeat_indices
difficulty: hard
minutes: 7
concepts: NumPy, indexing
match: text
placeholder: Three digits, e.g. 007

Run this mentally. What is the final integer printed? Enter three digits.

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

# Machine learning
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

Suppose each student takes two similar quizzes. Students who do well on one tend to do well on the other. Subtract each quiz's mean so that the center is at zero. **Principal component analysis (PCA)** asks which direction captures the most spread if we project every point onto a line.

<figure class="diagram">
<svg role="img" aria-label="Five centered points lie near an upward diagonal. A dashed perpendicular shows the shortest path from a point to the diagonal." viewBox="0 0 340 207" width="520" text-anchor="middle">
<path class="d-line" d="M70 102H270 M170 9V195"/>
<text class="d-text" x="295" y="106">Quiz 1</text>
<text class="d-text" x="205" y="15">Quiz 2</text>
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

Take a covariance matrix with 4 on the diagonal and 2 elsewhere. Each quiz contributes 4 units of variance. The total is 8. Multiply the matrix by $(1,1)$ and you get $(6,6)$. Multiply by $(1,-1)$ and you get $(2,-2)$. The eigenvalues are 6 and 2. The first direction therefore explains ${6}/8=75\%$ of the variance.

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
print(Z @ directions[:, -1])     # one number per student
```

</details>

## Choose a model for the job
id: choose_model
minutes: 7
concepts: kNN, model selection, bias and variance
summary: Compare a local vote with a fitted rule and test a model in Colab.

A model that estimates a number such as a rental fee performs **regression**. Predicting a category such as a bird species is **classification**. One way to classify is to find the $k$ closest labeled examples and let them vote. This is **k-nearest neighbors**, or kNN.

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

## Count the missed calls
id: recall_check
difficulty: easy
minutes: 2
concepts: recall
match: text
placeholder: Three digits, e.g. 007

A bird detector finds 18 of the 24 robin calls in a recording. It also raises six false alarms. What is its recall as a whole percentage? Enter three digits.

### Answer
- 075

### Hints
- Recall starts with all actual robin calls.

### Explanation
The detector found 18 out of 24 calls, or 75%. False alarms affect precision. They do not change the number of real robin calls.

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
match: text
placeholder: Three digits, e.g. 007
concepts: precision, recall, F1
summary: Combine missed detections and false alarms.

A classifier has 24 true positives, 8 false positives and 4 false negatives. What is 100 times its F1 score? Enter three digits.

### Answer
- 080

### Hints
- F1 is the harmonic mean of precision and recall.
- Use $F_1=2TP/(2TP+FP+FN)$.

### Explanation
The numerator is 48 and the denominator is 60. The result is 0.8, so the requested entry is `080`. True negatives play no role in F1.

## One k-means iteration
id: cluster_update
difficulty: medium
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: k-means
summary: Perform an assignment and a center update by hand.

The points are `[0, 2, 4, 10, 14]` on a line. Initial centers are 0 and 12. Assign by Euclidean distance, then recompute both centers once. What is the distance between the new centers? Enter three digits.

### Answer
- 010

### Hints
- Locate the midpoint between the original centers first.

### Explanation
The boundary is 6. The left cluster has mean 2, and the right cluster has mean 12. Their separation is 10.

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

## Average unequal validation folds
id: pooled_folds
difficulty: medium
minutes: 3
concepts: cross-validation, accuracy
match: text
placeholder: Three digits, e.g. 007

Three disjoint validation folds have 5, 15 and 30 cases. The model gets 4, 12 and 18 correct respectively. What is the accuracy as a whole percentage if every **case** has equal weight? Enter three digits.

### Answer
- 068

### Hints
- Find the total number correct before dividing.

### Explanation
The combined count is 34 correct out of 50, or 68%. An unweighted average of fold percentages would give the smallest fold as much influence as the largest.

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

## Compare two decision thresholds
id: split_scores
difficulty: hard
minutes: 7
concepts: F1, model selection
match: text
placeholder: Three digits, e.g. 007

Three groups of predictions share scores within each group. At a threshold of `t`, predict positive when the score is **at least** `t`.

| Score | Actual positives | Actual negatives |
| --- | --- | --- |
| 0.9 | 6 | 1 |
| 0.6 | 3 | 5 |
| 0.3 | 1 | 14 |

Among the three listed thresholds, choose the one that maximizes F1. What is **100 times the recall** at that threshold? Enter three digits.

### Answer
- 090

### Hints
- For each threshold count positives in every included group.
- Use `2 × TP / (number predicted positive + number actually positive)`.

### Explanation
There are ten actual positives. The F1 values are `12/17`, `18/25` and `20/40`. The middle threshold narrowly wins. It finds nine of ten positives, giving 90% recall.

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

# Advanced coding for deep learning in PyTorch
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

## Two backward calls
id: accumulated_grad
difficulty: medium
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: autograd, gradients
summary: Track what stays in a leaf tensor between computations.

What integer does this print? Enter three digits.

```python
import torch
x = torch.tensor(3., requires_grad=True)
(x**2).backward()
(4*x + 1).backward()
print(int(x.grad.item()))
```

### Answer
- 010

### Hints
- Each expression builds a fresh graph connected to the same leaf tensor.

### Explanation
The first derivative is 6. The second is 4. Gradients accumulate in `x.grad`, so the stored result is 10. Clearing the gradient between calls would leave only 4.

## Catch a silent broadcast
id: batch_broadcast
difficulty: medium
minutes: 3
concepts: PyTorch, broadcasting
match: text
placeholder: Three digits, e.g. 007

A PyTorch model returns `p = torch.tensor([[1.], [4.]])`. The labels are `y = torch.tensor([1., 4.])`. What integer does `int(((p - y)**2).sum().item())` return? Enter three digits.

### Answer
- 018

### Hints
- Align the shapes `(2, 1)` and `(2,)` from the right.

### Explanation
Subtraction produces `[[0, -3], [3, 0]]`. Squaring and adding gives 18. Use `p.squeeze(1)` before subtracting to compare corresponding samples only.

## Score the true class
id: true_class_probability
difficulty: medium
minutes: 8
concepts: PyTorch, softmax, indexing
summary: Extract one stable probability per example.

Use PyTorch to convert a nonempty list of rows of logits to probabilities. Return a flat list containing each row's probability for its given zero-based target. Each row has the same positive number of classes. Logits can have magnitude up to 10,000.

For `logits=[[0, 0], [0, 1]]` and `targets=[1, 0]`, return approximately `[0.5, 0.26894142]`.

### Starter
```python
import torch

def solve(logits, targets):
    z = torch.tensor(logits, dtype=torch.float64)
    y = torch.tensor(targets, dtype=torch.long)
    pass
```

### Solution
```python
import torch

def solve(logits, targets):
    z = torch.tensor(logits, dtype=torch.float64)
    y = torch.tensor(targets, dtype=torch.long)
    return z.softmax(dim=1)[torch.arange(len(y)), y].tolist()
```

### Tests
```python
solve([[0, 0], [0, 1]], [1, 0]) == [0.5, 0.26894142137]
solve([[10000, 10000, 10000]], [2]) == [0.333333333333]
solve([[-9999, -10000], [10000, 9999]], [0, 0]) == [0.73105857863, 0.73105857863]
solve([[0], [-40]], [0, 0]) == [1, 1]
solve([[1, 2, 3], [-2, 4, 0], [3, 9, 7]], [0, 2, 1])
```

### Hints
- Use the built-in softmax for numerical stability.
- Pair a range of row indices with the target indices, or use `gather`.

### Editorial
One way to select a column per row is

```python
p = z.softmax(dim=-1)
return p.gather(1, y[:, None]).squeeze(1).tolist()
```

The gather produces a batch by one matrix. Squeezing just dimension 1 preserves the batch when it contains a single example. Computing all probabilities costs $O(BC)$ time and space for $B$ rows and $C$ classes.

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
solve([[1.2, 2], [3, -0.4], [1, 5]], [2, -1, 4], [0.3, 1.5], 0.2)
```

### Hints
- `features @ weights` produces one prediction per row. Keep the targets one-dimensional too.
- Reduce the data term by a mean and the penalty by a sum. Then call `backward()` once.

### Editorial
Form `r = features @ weights - target`. Run `(r.square().mean() + lam * weights.square().sum()).backward()` and return `weights.grad.tolist()`. As a check, the gradient equals $\frac{2}{n}X^\top r+2\lambda w$. When all features vanish, only the penalty survives. The matrix operations take $O(nd)$ time.

## Trace a reused tensor
id: shared_index_grad
difficulty: hard
minutes: 7
concepts: autograd, broadcasting, indexing
match: text
placeholder: Three digits, e.g. 007

Compute the **sum of squares** of the entries of `x.grad` after this code runs. Enter three digits.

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

# Deep learning foundations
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

## Count the trainable values
id: mlp_size
difficulty: easy
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: MLP, parameter count
summary: Account for weights and biases in a two-layer network.

An MLP maps 6 inputs to 8 hidden units, applies ReLU, then maps to 3 logits. Both linear layers have a bias for every output. How many trainable scalars are there? Enter three digits.

### Answer
- 083

### Hints
- A linear layer with input width $d$ and output width $m$ has $m(d+1)$ parameters with bias.

### Explanation
The first layer contributes ${8}(6+1)=56$, the second ${3}(8+1)=27$. ReLU adds no parameters. Total 83.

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

## Why predictions change
id: eval_mode
difficulty: medium
minutes: 3
concepts: dropout, batch normalization
summary: Distinguish evaluation mode from gradient tracking.

You validate a PyTorch classifier containing dropout and default batch normalization. The model is still in training mode. Which action both disables dropout and uses running statistics without updating them?

### Choices
- [ ] Wrap the forward pass only in `torch.no_grad()`.
- [ ] Call `optimizer.zero_grad()`.
- [x] Call `model.eval()` before the forward pass.
- [ ] Set the learning rate to zero.
- [ ] Set `requires_grad=False` on every parameter.

### Hints
- Look for the operation that changes how modules behave in the forward pass.

### Explanation
Evaluation mode changes the behavior of both modules. Disabling gradient tracking only changes whether autograd records operations. Restore `model.train()` when training resumes.

## Add the paths
id: shared_gradient
difficulty: medium
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: backpropagation, ReLU
summary: Add a direct gradient to the contributions from hidden units.

Let $r(z)=\max(0,z)$ and $p=3r(2x-1)+5r(1-x)+x$. The loss is $L=(p-8)^2/2$. Find $dL/dx$ at $x=2$. Enter three digits.

### Answer
- 021

### Hints
- Evaluate each gate before differentiating it.
- Remember the direct $+x$ term.

### Explanation
The two activations are 3 and 0, so $p=11$. The derivative of the output is ${3}\cdot2+0+1=7$. Multiplying by the residual 3 gives 21.

## Measure dropout noise
id: dropout_variance
difficulty: medium
minutes: 3
concepts: dropout, variance
match: text
placeholder: Three digits, e.g. 007

An activation of 6 passes through inverted dropout with drop probability 0.25 during training. The surviving activation is divided by the probability of survival. What is the variance of the output? Enter three digits.

### Answer
- 012

### Hints
- The output is zero with probability 0.25 and 8 otherwise.
- Find the expected squared distance from the mean.

### Explanation
The mean is 6. The variance is `0.25 × (0 − 6)² + 0.75 × (8 − 6)² = 12`. The rescaling preserves the mean while adding randomness.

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
solve([1, -2, 0.5], [[1, 2, 3], [0, -1, 2]], [0.5, 0], [2, -3], 4)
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

## One weight in two layers
id: shared_weight
difficulty: hard
minutes: 7
concepts: backpropagation, weight sharing
match: text
placeholder: Three digits, e.g. 007

A network reuses the same scalar $w$ in two layers. Let $h=\max(0,wx-1)$, $p=wh+x$ and $L=(p-y)^2/2$. Use $x=3$, $y=8$ and $w=2$.

Find $\partial L/\partial w$. Enter three digits.

### Answer
- 055

### Hints
- Draw two paths from the weight to the output. The hidden value changes with the same weight.
- For an active unit the output slope is `h + w × x`.

### Explanation
The hidden value is 5 and the prediction is 13. The residual is 5. The direct path contributes 5 to the output slope, and the path through the hidden unit adds ${2}\cdot3=6$. Multiply 11 by the residual to get 55.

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
solve([12, -3, 4, 9], [0, -2, 1, 3], 0.001)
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

# Convolutional neural networks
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

## Pool an image patch
id: pool_check
difficulty: easy
minutes: 2
concepts: max pooling, ReLU
match: text
placeholder: Three digits, e.g. 007

A filter produces `[[-3, 1], [4, -8]]`. Apply ReLU, then max pooling over the whole patch. What single value remains? Enter three digits.

### Answer
- 004

### Hints
- Replace negative entries with zero first.

### Explanation
The surviving entries are 0, 1, 4 and 0. The largest is 4, so enter `004`.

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
Each filter produces one map per image. Five filters give five maps regardless of the batch size.

## Fit the last window
id: conv_size
difficulty: medium
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: CNN, stride, padding
summary: Count output activations when a stride leaves a remainder.

A single image has height 10 and width 12. A layer has four output channels, square kernels of size 3, padding 1 on all sides, stride 2 and dilation 1. How many scalar activations does the layer produce for that image? Enter three digits.

### Answer
- 120

### Hints
- Compute height and width separately. Discard any incomplete final window.

### Explanation
The height is $\lfloor(10+2-3)/2\rfloor+1=5$ and the width is 6. Four channels give ${4}\cdot5\cdot6=120$ activations.

## How many weights and biases?
id: conv_weights
difficulty: medium
minutes: 3
match: text
placeholder: Three digits, e.g. 007
concepts: CNN, parameters
summary: Count filter weights across input and output channels.

A standard convolution (`groups=1`) maps a 32 by 32 RGB image to eight channels with 3 by 3 filters and one bias per output channel. How many trainable scalars are in the layer? Enter three digits.

### Answer
- 224

### Hints
- Count the coefficients for one filter across all three color channels.

### Explanation
Each filter contains ${3}\cdot3\cdot3=27$ weights and one bias. Eight filters require ${8}\cdot28=224$ parameters. Changing image size leaves this count unchanged.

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
solve([[2,3,1,5],[3,6,2,0],[1,4,9,1],[7,2,0,5],[1,5,4,6]], [[1,-2],[0,1]], -0.25)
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

## Count real pixels at the border
id: border_field
difficulty: hard
minutes: 7
concepts: padding, receptive field, pooling
match: text
placeholder: Three digits, e.g. 007

A single 12 × 12 grayscale image goes through three operations in order.

1. A 3 × 3 convolution with stride 2 and one zero of padding on every side
2. A 2 × 2 max pool with stride 2 and no padding
3. A 2 × 2 convolution with stride 1 and no padding

How many distinct **original image pixels** can potentially influence the top-left output? Count all possible paths through max pooling. Ignore padded zeros and assume nonzero filter weights. Enter three digits.

### Answer
- 064

### Hints
- Work backward along one axis. The last convolution uses pooled positions 0 and 1.
- Map the first four convolution positions back to their input windows. Remember to discard negative indices.

### Explanation
The first two pooled positions cover convolution indices 0 through 3. Their windows span original positions −1 through 7. Drop the padded −1 and keep 0 through 7, giving eight positions per side. The answer is `8 × 8 = 64`.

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
solve(5, 6, [[1, 2], [-1, 2], [3, 0]], 2, [[2, -4, 0], [5, 3, 1]])
```

### Hints
- Each output depends linearly on its input patch. Which coefficient multiplies each pixel?
- Scatter each output gradient back onto its patch. Use `+=` when two windows overlap.

### Editorial
A single output has the kernel itself as its gradient with respect to the patch. Multiply that array by the derivative arriving from the next layer. The output at `(i, j)` contributes to the patch starting at `(i * stride, j * stride)`.

Add contributions into an initially zero array. Shared pixels collect several terms. Pixels skipped between windows or outside the last complete window keep a zero gradient. Check your orientation with an asymmetric kernel such as `[[1, -2]]`.

## Finish in Colab · Read a noisy signal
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
