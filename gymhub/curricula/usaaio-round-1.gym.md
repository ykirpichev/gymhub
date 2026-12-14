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
- **Advanced** · Set a 60-minute timer for the 20 questions. Then give yourself 75 minutes for the eight coding tasks. Choose **Timed mock** for these two sections. The other Advanced activities are extra practice.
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

Use the [2027 format](https://www.usaaio.org/usa-na-aio/2027) as a guide. Choose **Timed mock** on the course page for the fixed competition set. Set a 60-minute timer for the 20 Choice and Answer questions. Enter numeric answers as three digits, including leading zeros. Record first attempts before checking them. Score 7.5 points per correct answer, 1.5 per blank and zero per mistake.

Start the coding section and allow 75 minutes for the eight coding problems on CPU. These are original practice problems. GymHub tracks completion separately from your timed score.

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

## Heading hierarchy
id: extra_1_heading_hierarchy
difficulty: easy
minutes: 3
concepts: Colab, Heading hierarchy

In Colab, complete this notebook task. Create a notebook title and two sections named Data and Results. Use Markdown headings.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The title is larger than both section headings.
- I can explain the key step in my own words.

### Hints
- Use one hash for the title and two for each section, with a space before the words.

## Highlight a variable
id: extra_1_highlight_a_variable
difficulty: easy
minutes: 3
concepts: Colab, Highlight a variable

In Colab, complete this notebook task. Show `loss_rate` as literal code and emphasize its meaning in bold inside one paragraph.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The underscore is visible and the explanation looks heavier.
- I can explain the key step in my own words.

### Hints
- Use backticks around the name and double asterisks around the meaning.

## Reproducible steps
id: extra_1_reproducible_steps
difficulty: easy
minutes: 3
concepts: Colab, Reproducible steps

In Colab, complete this notebook task. Write a numbered list for loading data, fitting a model and checking accuracy. Add a bullet naming the metric under the last step.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Three numbered steps appear and the metric is nested under step three.
- I can explain the key step in my own words.

### Hints
- Indent the bullet beneath the text of the third step.

## Link to a source
id: extra_1_link_to_a_source
difficulty: easy
minutes: 3
concepts: Colab, Link to a source

In Colab, complete this notebook task. Link the words Official practice to `https://contest.usaaio.org/practice` without displaying the address.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The words open the correct page.
- I can explain the key step in my own words.

### Hints
- Use square brackets for the words and parentheses for the address.

## Greek symbols
id: extra_1_greek_symbols
difficulty: easy
minutes: 3
concepts: Colab, Greek symbols

In Colab, complete this notebook task. Write a sentence containing the Greek letters alpha and beta as inline math and give each a numeric value.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Both symbols render on the same line as the sentence.
- I can explain the key step in my own words.

### Hints
- Place `\alpha=2` and `\beta=3` inside separate pairs of dollar signs.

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

## Show raw math
id: extra_1_show_raw_math
difficulty: medium
minutes: 6
concepts: Colab, Show raw math

In Colab, complete this notebook task. Teach a classmate how to write a fraction. Show the source for three quarters literally, then render the equation below it.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The source shows both brace groups. The rendered fraction has a horizontal bar.
- I can explain the key step in my own words.

### Hints
- Use a code span for the source and double dollar signs for the rendered expression.

## Trace a loop
id: extra_1_trace_a_loop
difficulty: medium
minutes: 6
concepts: Colab, Trace a loop

In Colab, complete this notebook task. Show a fenced Python loop that adds the integers 1 through 4. Run it separately and explain the endpoint of `range`.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The source preserves indentation and the executable version prints 10.
- I can explain the key step in my own words.

### Hints
- The stop value is excluded. Use `range(1, 5)`.

## A table of errors
id: extra_1_a_table_of_errors
difficulty: medium
minutes: 6
concepts: Colab, A table of errors

In Colab, complete this notebook task. Make a Markdown table with columns Target, Prediction and Absolute error. Use pairs (2, 5) and (8, 6). Report the mean below.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The two errors are 3 and 2 and the mean is 2.5.
- I can explain the key step in my own words.

### Hints
- Separate the header from the data with a row of dashes and use vertical bars between cells.

## Format a vector
id: extra_1_format_a_vector
difficulty: medium
minutes: 6
concepts: Colab, Format a vector

In Colab, complete this notebook task. Typeset (3, 4) as a column vector. Show how to compute its length and verify it in Python.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The vector has two rows. The length is 5.
- I can explain the key step in my own words.

### Hints
- Use `\begin{pmatrix}3\\4\end{pmatrix}` and the square root of a sum of squares.

## Index a sum
id: extra_1_index_a_sum
difficulty: medium
minutes: 6
concepts: Colab, Index a sum

In Colab, complete this notebook task. Write the sum of the squares of the first four positive integers with both bounds on a sigma. Check it with a Python expression.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Your display equation and code both evaluate to 30.
- I can explain the key step in my own words.

### Hints
- Use `\sum_{i=1}^{4} i^2` and include 4 in the Python range.

## Debug precedence
id: extra_1_debug_precedence
difficulty: medium
minutes: 6
concepts: Colab, Debug precedence

In Colab, complete this notebook task. A text cell shows (a+b) divided by two. A code cell uses `a + b / 2`. Show the discrepancy for 6 and 10, then fix it.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- You report the original 11, the intended 8 and the corrected source.
- I can explain the key step in my own words.

### Hints
- Use parentheses to match the numerator group in your typeset fraction.

## Make a counterexample
id: extra_1_make_a_counterexample
difficulty: medium
minutes: 6
concepts: Colab, Make a counterexample

In Colab, complete this notebook task. Explain why squaring a mean can give a different result from averaging the squares. Use two opposite values.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Your text cell renders both expressions. The code verifies unequal values.
- I can explain the key step in my own words.

### Hints
- Try −2 and 2. Their mean is zero but their mean square is 4.

## Transpose a matrix
id: extra_1_transpose_a_matrix
difficulty: medium
minutes: 6
concepts: Colab, Transpose a matrix

In Colab, complete this notebook task. Typeset a 2 × 3 matrix and its transpose. Verify both shapes using NumPy.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Rows of the original appear as columns of the second matrix.
- I can explain the key step in my own words.

### Hints
- Use ampersands for columns inside a matrix. Compare with `A.T`.

## Write a piecewise rule
id: extra_1_write_a_piecewise_rule
difficulty: medium
minutes: 6
concepts: Colab, Write a piecewise rule

In Colab, complete this notebook task. Typeset a rule returning 1 for a score of at least 0.6 and 0 otherwise. Test 0.59, 0.6 and 0.61.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Your display has two cases and the output list is [0, 1, 1].
- I can explain the key step in my own words.

### Hints
- A cases environment can align conditions. Use `\ge` to include equality.

## Reset stale state
id: extra_1_reset_stale_state
difficulty: medium
minutes: 6
concepts: Colab, Reset stale state

In Colab, complete this notebook task. Create two cells defining a price and calculating a total. Change the price and rerun just the definition. Explain why the old total is visible.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Running all cells in order displays the new total and your note explains the stale output.
- I can explain the key step in my own words.

### Hints
- Printed output is a snapshot. Rerun every cell that consumes a changed value.

## Escape Markdown
id: extra_1_escape_markdown
difficulty: medium
minutes: 6
concepts: Colab, Escape Markdown

In Colab, complete this notebook task. Explain what `**x**` and `x_1` mean in prose, code spans and math. Show the literal source next to its rendering.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Bold text and a subscript appear only where intended. The literal examples keep their punctuation.
- I can explain the key step in my own words.

### Hints
- Use inline code to quote markup. Enter math mode before using a subscript.

## Line up two equations
id: align_math
difficulty: medium
minutes: 3
concepts: Line up two equations

In a Colab math block with an aligned environment, which marker sets the alignment point before each equals sign?

### Choices
- [ ] A single space
- [x] An ampersand
- [ ] A comma
- [ ] An underscore
- [ ] A hash

### Hints
- Alignment tabs belong at the same logical point in every row.

### Explanation
An ampersand marks the shared column boundary inside aligned.

## Quote a backtick
id: literal_tick
difficulty: medium
minutes: 3
concepts: Quote a backtick

A short Markdown code span must display a single backtick inside the text. What delimiter handles that internal character?

### Choices
- [ ] Dollar signs
- [ ] Underscores
- [x] Double backticks
- [ ] Two spaces
- [ ] Single asterisks

### Hints
- Use a delimiter longer than the longest run inside.

### Explanation
Matching pairs of double backticks allow a single backtick inside the span.

## Mix code and math
id: render_formula
difficulty: medium
minutes: 3
concepts: Mix code and math

A report must display a rendered equation containing an index and a Python statement with its literal underscores. What belongs in the Markdown cell?

### Choices
- [x] Dollar-delimited math and a backtick code span
- [ ] A single code span around both
- [ ] An image link to the variable
- [ ] A heading for each underscore
- [ ] A Python comment with both expressions

### Hints
- Use separate delimiters for the two kinds of notation.

### Explanation
Math delimiters invoke equation rendering and the code span preserves literal punctuation.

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

## Audit an accuracy claim
id: extra_1_audit_an_accuracy_claim
difficulty: hard
minutes: 10
concepts: Colab, Audit an accuracy claim

In Colab, complete this notebook task. A classifier predicts negative on all 50 items. Only two are positive. Use a confusion table and equations to critique the claim that it detects positives well.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Your notebook distinguishes 96% accuracy from zero recall and explains the undefined precision denominator.
- I can explain the key step in my own words.

### Hints
- There are no predicted positives. Show the numerator and denominator of every metric before simplifying.

## Typeset a gradient check
id: extra_1_typeset_a_gradient_check
difficulty: hard
minutes: 10
concepts: Colab, Typeset a gradient check

In Colab, complete this notebook task. For loss (w²−1)², derive the slope and check it at w=2 with a centered difference. Compare three step sizes.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- You report the analytic slope 24, three numerical estimates and the error of each.
- I can explain the key step in my own words.

### Hints
- Compare h of 0.1, 0.01 and 0.001. Differentiate the outer square first.

## Explain stable softmax
id: extra_1_explain_stable_softmax
difficulty: hard
minutes: 10
concepts: Colab, Explain stable softmax

In Colab, complete this notebook task. Compare a direct and a shifted softmax for logits 1000 and 1001 using NumPy float64. Prove in a text cell why the shift preserves the ratio.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- The proof cancels a common factor. The stable probabilities are about 0.269 and 0.731.
- I can explain the key step in my own words.

### Hints
- Subtract the maximum before exponentiating. Use a local NumPy error context to inspect overflow.

## Document an ablation
id: extra_1_document_an_ablation
difficulty: hard
minutes: 10
concepts: Colab, Document an ablation

In Colab, complete this notebook task. Fit a line to targets 3, 5 and 7 at inputs 1, 2 and 3. Compare slope 2 with bias 1 against slope 2 with bias 0.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- A results table shows mean squared losses 0 and 1 and identifies the one changed setting.
- I can explain the key step in my own words.

### Hints
- Fix the dataset and slope. Show the signed residuals before squaring.

## Report uncertainty
id: extra_1_report_uncertainty
difficulty: hard
minutes: 10
concepts: Colab, Report uncertainty

In Colab, complete this notebook task. Two evaluations score 8 of 10 and 81 of 90. Derive pooled accuracy and mean run accuracy in separate display equations.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Your values are 89% and 85%. You explain which weighting answers each question.
- I can explain the key step in my own words.

### Hints
- Weighting each trial equally differs from weighting each run equally.

## Catch an indexing bug
id: extra_1_catch_an_indexing_bug
difficulty: hard
minutes: 10
concepts: Colab, Catch an indexing bug

In Colab, complete this notebook task. Typeset the first three terms of a one-based weighted sum with weights 1, 2 and 3. Compare to a zero-based loop on values 2, 4 and 6.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- A table traces both loops. The corrected sum is 28 and the mistaken sum is 16.
- I can explain the key step in my own words.

### Hints
- Use `enumerate(values, start=1)` for the weights.

## Compare two norms
id: transfer_1_compare_two_norms
difficulty: hard
minutes: 10
concepts: Colab, Compare two norms

In Colab, complete this notebook task. Derive the L1 and L2 distances between (2, −3) and (−1, 1). Show what happens if both points are translated by (10, 5).

### Checklist
- I rendered the text cell and checked the result against the instructions.
- Both calculations return 7 and 5 before and after translation. Your equations explain the invariance.
- I can explain the key step in my own words.

### Hints
- The common translation cancels inside the difference.

## Finale · A tiny model report
id: finale_1_a_tiny_model_report
difficulty: hard
minutes: 10
concepts: Colab, Finale · A tiny model report

In Colab, complete this notebook task. Build a reproducible notebook for a threshold classifier on scores 0.2, 0.5, 0.8 and 0.9 with labels 0, 1, 0 and 1. Compare thresholds 0.5 and 0.85 using an inclusive cutoff.

### Checklist
- I rendered the text cell and checked the result against the instructions.
- A formatted table, a displayed F1 formula and a rerunnable code cell justify choosing 0.5 for F1 and 0.85 for precision.
- I can explain the key step in my own words.

### Hints
- The two F1 scores are 4/5 and 2/3. The stricter threshold removes one true positive along with the false positive.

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

## Count feature pairs
id: extra_2_count_feature_pairs
difficulty: easy
minutes: 2
concepts: Math, Count feature pairs
match: text
placeholder: Three digits, e.g. 007

How many scalar entries are in a matrix with 12 rows and five columns? Enter three digits.

### Answer
- 060

### Hints
- Count five entries per row.

### Explanation
Count five entries per row. There are 12 × 5 = 60 in total.

## Measure displacement
id: extra_2_measure_displacement
difficulty: easy
minutes: 2
concepts: Math, Measure displacement
match: text
placeholder: Three digits, e.g. 007

What is the Euclidean distance from (1, 2) to (7, 10)? Enter three digits.

### Answer
- 010

### Hints
- Find the horizontal and vertical differences.

### Explanation
Find the horizontal and vertical differences. Their squares sum to 36 + 64 = 100, whose square root is 10.

## Use a sample mean
id: extra_2_use_a_sample_mean
difficulty: easy
minutes: 2
concepts: Math, Use a sample mean
match: text
placeholder: Three digits, e.g. 007

The average of four scores is 13. Three scores are 9, 14 and 10. What is the fourth? Enter three digits.

### Answer
- 019

### Hints
- Recover the total first.

### Explanation
Recover the total first. Subtract 33 from 52.

## Chance of red
id: extra_2_chance_of_red
difficulty: easy
minutes: 2
concepts: Math, Chance of red
match: text
placeholder: Three digits, e.g. 007

A bag holds six red and nine blue tokens. What percentage of single uniform draws are red? Enter three digits.

### Answer
- 040

### Hints
- Use all tokens as the denominator.

### Explanation
Use all tokens as the denominator. Six of fifteen is 40%.

## Dot two arrows
id: extra_2_dot_two_arrows
difficulty: easy
minutes: 2
concepts: Math, Dot two arrows
match: text
placeholder: Three digits, e.g. 007

Compute the dot product of (2, −1, 3) and (4, 5, 2). Enter three digits.

### Answer
- 009

### Hints
- Multiply entries at matching positions.

### Explanation
Multiply entries at matching positions. The sum is 8 − 5 + 6 = 9.

## Read a slope
id: extra_2_read_a_slope
difficulty: easy
minutes: 2
concepts: Math, Read a slope
match: text
placeholder: Three digits, e.g. 007

A straight line goes through (2, 9) and (6, 29). What is its slope? Enter three digits.

### Answer
- 005

### Hints
- Divide the rise by the run.

### Explanation
Divide the rise by the run. The ratio is 20/4.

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

## Chain matrix shapes
id: extra_2_chain_matrix_shapes
difficulty: medium
minutes: 3
concepts: Math, Chain matrix shapes
match: text
placeholder: Three digits, e.g. 007

A, B and C have shapes (3, 4), (4, 8) and (8, 7). How many scalar entries are in ABC? Enter three digits.

### Answer
- 021

### Hints
- Check the matching inner dimensions.

### Explanation
Check the matching inner dimensions. The outer dimensions give 3 × 7.

## Weighted spread
id: extra_2_weighted_spread
difficulty: medium
minutes: 3
concepts: Math, Weighted spread
match: text
placeholder: Three digits, e.g. 007

A variable takes 2 with probability 0.75 and 10 otherwise. What is its variance? Enter three digits.

### Answer
- 012

### Hints
- Find its expected value before calculating deviations.

### Explanation
Find its expected value before calculating deviations. The mean is 4, so the weighted squares give 3 + 9 = 12.

## Without replacement
id: extra_2_without_replacement
difficulty: medium
minutes: 3
concepts: Math, Without replacement
match: text
placeholder: Three digits, e.g. 007

Three green and two gray cards are shuffled. What is the probability in percent that the first two are both green? Enter three digits.

### Answer
- 030

### Hints
- Update both counts after the first card.

### Explanation
Update both counts after the first card. Multiply 3/5 by 2/4 to get 30%.

## Invert a test
id: extra_2_invert_a_test
difficulty: medium
minutes: 3
concepts: Math, Invert a test
match: text
placeholder: Three digits, e.g. 007

Of 200 devices, 40 are faulty. A detector flags 30 faulty and 20 working devices. What percent of flagged devices are faulty? Enter three digits.

### Answer
- 060

### Hints
- Restrict the population to flagged devices.

### Explanation
Restrict the population to flagged devices. Thirty of the fifty flags are correct.

## Two independent retries
id: extra_2_two_independent_retries
difficulty: medium
minutes: 3
concepts: Math, Two independent retries
match: text
placeholder: Three digits, e.g. 007

A run succeeds with probability 0.7. What is the chance in percent of at least one success in two independent runs? Enter three digits.

### Answer
- 091

### Hints
- Count the complement.

### Explanation
Count the complement. Both attempts fail with probability 0.09.

## Project a vector
id: extra_2_project_a_vector
difficulty: medium
minutes: 3
concepts: Math, Project a vector
match: text
placeholder: Three digits, e.g. 007

Find the squared length of the projection of (7, 1) onto the line spanned by (1, 1). Enter three digits.

### Answer
- 032

### Hints
- Divide the squared dot product by the direction’s squared length.

### Explanation
Divide the squared dot product by the direction’s squared length. The result is 64/2.

## Scale a determinant
id: extra_2_scale_a_determinant
difficulty: medium
minutes: 3
concepts: Math, Scale a determinant
match: text
placeholder: Three digits, e.g. 007

A 3 × 3 matrix has determinant 4. What is the determinant after multiplying every entry by 3? Enter three digits.

### Answer
- 108

### Hints
- Each row contributes a scale factor.

### Explanation
Each row contributes a scale factor. Multiply 4 by 3³.

## Trace a quadratic
id: extra_2_trace_a_quadratic
difficulty: medium
minutes: 3
concepts: Math, Trace a quadratic
match: text
placeholder: Three digits, e.g. 007

For f(x,y) = 2x² + 3xy + y², find its partial derivative with respect to x at (2, 5). Enter three digits.

### Answer
- 023

### Hints
- Treat y as fixed.

### Explanation
Treat y as fixed. The derivative 4x + 3y is 8 + 15.

## Solve two constraints
id: extra_2_solve_two_constraints
difficulty: medium
minutes: 3
concepts: Math, Solve two constraints
match: text
placeholder: Three digits, e.g. 007

A line predicts 11 at x = 2 and 23 at x = 5. What does it predict at x = 9? Enter three digits.

### Answer
- 039

### Hints
- Find the slope from the two observations.

### Explanation
Find the slope from the two observations. The slope is 4 and the intercept is 3.

## Mean squared error
id: extra_2_mean_squared_error
difficulty: medium
minutes: 3
concepts: Math, Mean squared error
match: text
placeholder: Three digits, e.g. 007

Predictions are 2, 8 and 11. Targets are 5, 5 and 8. What is the mean squared error? Enter three digits.

### Answer
- 009

### Hints
- Square before averaging.

### Explanation
Square before averaging. Every absolute residual is 3.

## Count possible subsets
id: extra_2_count_possible_subsets
difficulty: medium
minutes: 3
concepts: Math, Count possible subsets
match: text
placeholder: Three digits, e.g. 007

From seven labeled features, choose three distinct features without regard to order. How many choices are there? Enter three digits.

### Answer
- 035

### Hints
- Count ordered choices then remove permutations.

### Explanation
Count ordered choices then remove permutations. The count is 7 × 6 × 5 divided by 6.

## Vector projection
id: project_onto
difficulty: medium
minutes: 8
concepts: Vector projection

Return the projection of vector x onto a nonzero axis of the same length. Return a list.

### Starter
```python
def solve(x, axis):
    pass
```

### Solution
```python
def solve(x, axis):
    scale = sum(a*b for a,b in zip(x,axis)) / sum(a*a for a in axis)
    return [scale*a for a in axis]
```

### Tests
```python
solve([3,1],[1,1]) == [2,2]
solve([2,-1],[0,3])
solve([-4],[2])
solve([0,1,1],[3,0,0])
```

### Hints
- Divide the dot product by the squared axis length to find the multiplier.

### Editorial
Divide the dot product by the squared axis length to find the multiplier.

```python
def solve(x, axis):
    scale = sum(a*b for a,b in zip(x,axis)) / sum(a*a for a in axis)
    return [scale*a for a in axis]
```

## Update a distribution
id: bayes_weights
difficulty: medium
minutes: 8
concepts: Update a distribution

Return normalized posterior probabilities from aligned nonnegative prior weights and likelihoods. If all products vanish return all zeros.

### Starter
```python
def solve(prior, likelihood):
    pass
```

### Solution
```python
def solve(prior, likelihood):
    w = [p*l for p,l in zip(prior,likelihood)]
    return [x/(sum(w) or 1) for x in w]
```

### Tests
```python
solve([1,3],[2,2]) == [0.25,0.75]
solve([0,1],[1,0])
solve([1,1,1],[1,2,0])
solve([7],[8])
```

### Hints
- Multiply corresponding weights and divide each product by the sum.

### Editorial
Multiply corresponding weights and divide each product by the sum.

```python
def solve(prior, likelihood):
    w = [p*l for p,l in zip(prior,likelihood)]
    return [x/(sum(w) or 1) for x in w]
```

## Feature covariance
id: cov_pair
difficulty: medium
minutes: 8
concepts: Feature covariance

Return population covariance between equal-length nonempty vectors. Divide by the sample count.

### Starter
```python
def solve(x, y):
    pass
```

### Solution
```python
def solve(x, y):
    n = len(x)
    a,b = sum(x)/n,sum(y)/n
    return sum((v-a)*(w-b) for v,w in zip(x,y))/n
```

### Tests
```python
solve([1,3],[4,8]) == 2
solve([5],[3])
solve([2,4,9],[9,4,2])
solve([0,0],[1,4])
```

### Hints
- Center each variable using its own mean before multiplying.

### Editorial
Center each variable using its own mean before multiplying.

```python
def solve(x, y):
    n = len(x)
    a,b = sum(x)/n,sum(y)/n
    return sum((v-a)*(w-b) for v,w in zip(x,y))/n
```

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

## Reverse a covariance
id: extra_2_reverse_a_covariance
difficulty: hard
minutes: 6
concepts: Math, Reverse a covariance
match: text
placeholder: Three digits, e.g. 007

X and Y have variances 4 and 9. The variance of X + Y is 19. What is the variance of 2X − Y? Enter three digits.

### Answer
- 013

### Hints
- Recover the covariance from the variance of the sum.

### Explanation
Recover the covariance from the variance of the sum. Twice the covariance is 6, so the result is 16 + 9 − 12.

## Find a null space
id: extra_2_find_a_null_space
difficulty: hard
minutes: 6
concepts: Math, Find a null space
match: text
placeholder: Three digits, e.g. 007

A linear map sends 11 input features to seven outputs. Exactly two output rows are redundant and the other five are independent. What is the dimension of the kernel? Enter three digits.

### Answer
- 006

### Hints
- Use rank plus nullity.

### Explanation
Use rank plus nullity. Rank 5 leaves 11 − 5 = 6 free directions.

## Rotate a quadratic
id: extra_2_rotate_a_quadratic
difficulty: hard
minutes: 6
concepts: Math, Rotate a quadratic
match: text
placeholder: Three digits, e.g. 007

A symmetric matrix has eigenvalues 2 and 5. A vector has coordinates 3 and 4 along the corresponding orthonormal eigenvectors. Compute the quadratic form vᵀAv. Enter three digits.

### Answer
- 098

### Hints
- Work in the eigenbasis.

### Explanation
Work in the eigenbasis. The weighted squared coordinates give 2 × 9 + 5 × 16.

## Follow two steps
id: extra_2_follow_two_steps
difficulty: hard
minutes: 6
concepts: Math, Follow two steps
match: text
placeholder: Three digits, e.g. 007

Start at (4, 8) on L = x² + 2y². Take two gradient steps with learning rate 0.25. Find the final squared distance to the origin. Enter three digits.

### Answer
- 001

### Hints
- Compute a separate multiplier for each coordinate.

### Explanation
Compute a separate multiplier for each coordinate. Each step halves x and zeros y, leaving (1, 0).

## Combine two sensors
id: extra_2_combine_two_sensors
difficulty: hard
minutes: 6
concepts: Math, Combine two sensors
match: text
placeholder: Three digits, e.g. 007

A hidden bit is equally likely to be zero or one. Two sensors independently report it correctly 75% of the time given the bit. Both report one. What is the posterior probability of one in percent? Enter three digits.

### Answer
- 090

### Hints
- Compare both sensors being right with both being wrong.

### Explanation
Compare both sensors being right with both being wrong. The likelihood ratio is 9 to 1.

## Bound a deviation
id: extra_2_bound_a_deviation
difficulty: hard
minutes: 6
concepts: Math, Bound a deviation
match: text
placeholder: Three digits, e.g. 007

A sample mean uses 25 independent observations, each with variance 9. What percentage upper bound does Chebyshev’s inequality give for a deviation of at least 3 from the mean’s expectation? Enter three digits.

### Answer
- 004

### Hints
- The variance of a mean shrinks with sample size.

### Explanation
The variance of a mean shrinks with sample size. Divide 9/25 by 3² to obtain 0.04.

## Optimize multiplication order
id: transfer_2_optimize_multiplication_order
difficulty: hard
minutes: 6
concepts: Math, Optimize multiplication order
match: text
placeholder: Three digits, e.g. 007

Multiply matrices with shapes (4, 10), (10, 2) and (2, 6). Using ordinary dense multiplication, how many scalar multiplications does the cheaper parenthesization require? Enter three digits.

### Answer
- 128

### Hints
- Compute the two intermediate shapes.

### Explanation
Compute the two intermediate shapes. Left first costs 80 + 48, right first costs 120 + 240.

## Finale · A regularized fit
id: finale_2_a_regularized_fit
difficulty: hard
minutes: 6
concepts: Math, Finale · A regularized fit
match: text
placeholder: Three digits, e.g. 007

Fit y = wx to pairs (1, 4) and (2, 7) by minimizing the sum of squared errors plus w². What is the squared prediction error on the held-out pair (5, 11)? Enter three digits.

### Answer
- 016

### Hints
- Differentiate using only training pairs.

### Explanation
Differentiate using only training pairs. The minimizer is 18/(5+1) = 3. The test prediction is 15 and the squared error is 16.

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

## Index from the end
id: extra_3_index_from_the_end
difficulty: easy
minutes: 2
concepts: NumPy and Python, Index from the end
match: text
placeholder: Three digits, e.g. 007

For `x = [2, 5, 8, 13]`, what is `x[-2]`? Enter three digits.

### Answer
- 008

### Hints
- Count backward starting at −1.

### Explanation
Count backward starting at −1. The second entry from the end is 8.

## Stop before the bound
id: extra_3_stop_before_the_bound
difficulty: easy
minutes: 2
concepts: NumPy and Python, Stop before the bound
match: text
placeholder: Three digits, e.g. 007

Find `sum(range(2, 10, 2))`. Enter three digits.

### Answer
- 020

### Hints
- The stop is exclusive.

### Explanation
The stop is exclusive. Add 2, 4, 6 and 8.

## Select odd labels
id: extra_3_select_odd_labels
difficulty: easy
minutes: 2
concepts: NumPy and Python, Select odd labels
match: text
placeholder: Three digits, e.g. 007

How many elements does `[x for x in range(12) if x % 2]` contain? Enter three digits.

### Answer
- 006

### Hints
- A nonzero remainder passes.

### Explanation
A nonzero remainder passes. Six odd numbers occur from 0 through 11.

## Group repeated tags
id: extra_3_group_repeated_tags
difficulty: easy
minutes: 2
concepts: NumPy and Python, Group repeated tags
match: text
placeholder: Three digits, e.g. 007

What is `len(set([3, 1, 3, 4, 1, 3]))`? Enter three digits.

### Answer
- 003

### Hints
- A set keeps distinct values.

### Explanation
A set keeps distinct values. Only 1, 3 and 4 remain.

## Check a shape
id: extra_3_check_a_shape
difficulty: easy
minutes: 2
concepts: NumPy and Python, Check a shape
match: text
placeholder: Three digits, e.g. 007

What is `np.arange(24).reshape(3, -1).shape[1]`? Enter three digits.

### Answer
- 008

### Hints
- Keep the number of elements fixed.

### Explanation
Keep the number of elements fixed. Divide 24 by 3 rows.

## Trace a dictionary
id: extra_3_trace_a_dictionary
difficulty: easy
minutes: 2
concepts: NumPy and Python, Trace a dictionary
match: text
placeholder: Three digits, e.g. 007

Let `d = {"a": 5, "b": 2}`. What is `d.get("c", 4) + d["b"]`? Enter three digits.

### Answer
- 006

### Hints
- The missing key uses the fallback.

### Explanation
The missing key uses the fallback. Add 4 and 2.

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

## Share a list
id: extra_3_share_a_list
difficulty: medium
minutes: 3
concepts: NumPy and Python, Share a list
match: text
placeholder: Three digits, e.g. 007

Run `a = [[0]*3]*4` and then `a[2][1] = 7`. What is `sum(map(sum, a))`? Enter three digits.

### Answer
- 028

### Hints
- Check whether the rows are independent.

### Explanation
Check whether the rows are independent. All four reference the same list containing one 7.

## Find a reversed stride
id: extra_3_find_a_reversed_stride
difficulty: medium
minutes: 3
concepts: NumPy and Python, Find a reversed stride
match: text
placeholder: Three digits, e.g. 007

For `x = list(range(12))`, find `sum(x[10:1:-3])`. Enter three digits.

### Answer
- 021

### Hints
- Start at index 10 and stop before 1.

### Explanation
Start at index 10 and stop before 1. The entries are 10, 7 and 4.

## Wrap around
id: extra_3_wrap_around
difficulty: medium
minutes: 3
concepts: NumPy and Python, Wrap around
match: text
placeholder: Three digits, e.g. 007

A circular buffer has 17 slots numbered from zero. Starting at slot 13, advance 51 times by four slots. Where do you finish? Enter three digits.

### Answer
- 013

### Hints
- Reduce the displacement modulo 17.

### Explanation
Reduce the displacement modulo 17. The 204 slots make exactly 12 laps.

## Broadcast a batch
id: extra_3_broadcast_a_batch
difficulty: medium
minutes: 3
concepts: NumPy and Python, Broadcast a batch
match: text
placeholder: Three digits, e.g. 007

Arrays of shapes (3, 1, 5) and (4, 1) are added. How many elements are in the output? Enter three digits.

### Answer
- 060

### Hints
- Right-align the axes.

### Explanation
Right-align the axes. The result has shape (3, 4, 5).

## Unravel an index
id: extra_3_unravel_an_index
difficulty: medium
minutes: 3
concepts: NumPy and Python, Unravel an index
match: text
placeholder: Three digits, e.g. 007

A row-major array of shape (4, 3, 5) uses zero-based indexing. What is the flat index of entry (2, 1, 4)? Enter three digits.

### Answer
- 039

### Hints
- Count complete blocks and rows.

### Explanation
Count complete blocks and rows. The offset is 2 × 15 + 5 + 4.

## Reduce two axes
id: extra_3_reduce_two_axes
difficulty: medium
minutes: 3
concepts: NumPy and Python, Reduce two axes
match: text
placeholder: Three digits, e.g. 007

X has shape (5, 3, 2, 7). Find the number of elements in `X.mean(axis=(1, 3), keepdims=True)`. Enter three digits.

### Answer
- 010

### Hints
- Replace reduced dimensions with 1.

### Explanation
Replace reduced dimensions with 1. The result is shaped (5, 1, 2, 1).

## Sort by two keys
id: extra_3_sort_by_two_keys
difficulty: medium
minutes: 3
concepts: NumPy and Python, Sort by two keys
match: text
placeholder: Three digits, e.g. 007

Records (id, score) are (4, 8), (7, 9), (2, 9), (1, 8). Sort by descending score then ascending id. Which id comes second? Enter three digits.

### Answer
- 007

### Hints
- Break ties only after comparing scores.

### Explanation
Break ties only after comparing scores. The first two records have IDs 2 and 7, in that order.

## Count a join
id: extra_3_count_a_join
difficulty: medium
minutes: 3
concepts: NumPy and Python, Count a join
match: text
placeholder: Three digits, e.g. 007

Table A has keys [a, a, b, c]. Table B has keys [a, a, a, b, b]. How many rows result from an inner join on key? Enter three digits.

### Answer
- 008

### Hints
- Count matching pairs per key.

### Explanation
Count matching pairs per key. The a rows contribute six and the b rows contribute two.

## Read an accumulator
id: extra_3_read_an_accumulator
difficulty: medium
minutes: 3
concepts: NumPy and Python, Read an accumulator
match: text
placeholder: Three digits, e.g. 007

Find `sum(i*j for i in range(4) for j in range(i))`. Enter three digits.

### Answer
- 011

### Hints
- Group terms by i.

### Explanation
Group terms by i. The contributions are 0, 0, 2 and 9.

## Compare paired arrays
id: extra_3_compare_paired_arrays
difficulty: medium
minutes: 3
concepts: NumPy and Python, Compare paired arrays
match: text
placeholder: Three digits, e.g. 007

Let `x = np.arange(12).reshape(3,4)`. Compute `x[[0, 2], [3, 1]].sum()`. Enter three digits.

### Answer
- 012

### Hints
- Pair the indices element by element.

### Explanation
Pair the indices element by element. The selected entries are 3 and 9.

## Compute a running total
id: extra_3_compute_a_running_total
difficulty: medium
minutes: 3
concepts: NumPy and Python, Compute a running total
match: text
placeholder: Three digits, e.g. 007

Let `x = np.array([[2,1],[4,3],[1,5]])`. What is `x.cumsum(axis=0)[1].sum()`? Enter three digits.

### Answer
- 010

### Hints
- Accumulate down the rows.

### Explanation
Accumulate down the rows. The second cumulative row is [6, 4].

## Window totals
id: stride_windows
difficulty: medium
minutes: 9
concepts: Window totals

Return sums of full windows starting at 0, stride, twice stride and so on. Both size arguments are positive. Ignore incomplete tails.

### Starter
```python
def solve(xs, width, stride):
    pass
```

### Solution
```python
def solve(xs, width, stride):
    return [sum(xs[i:i+width]) for i in range(0,len(xs)-width+1,stride)]
```

### Tests
```python
solve([1,2,3,4,5],3,2) == [6,12]
solve([],2,1)
solve([-1,2,-3,9],2,1)
solve([1],2,3)
```

### Hints
- The last valid start is the list length minus the width.

### Editorial
The last valid start is the list length minus the width.

```python
def solve(xs, width, stride):
    return [sum(xs[i:i+width]) for i in range(0,len(xs)-width+1,stride)]
```

## Recover original ranks
id: stable_ranks
difficulty: medium
minutes: 9
concepts: Recover original ranks

Assign positions starting at zero after sorting in ascending order. Equal values get consecutive ranks in input order. Return ranks in the original order.

### Starter
```python
def solve(xs):
    pass
```

### Solution
```python
def solve(xs):
    out = [0]*len(xs)
    for rank,i in enumerate(sorted(range(len(xs)),key=xs.__getitem__)):
        out[i] = rank
    return out
```

### Tests
```python
solve([5,1,5]) == [1,0,2]
solve([])
solve([-2,-2,0,-3])
solve([7,6,5,4])
```

### Hints
- Sort original indices stably and write each rank back to its index.

### Editorial
Sort original indices stably and write each rank back to its index.

```python
def solve(xs):
    out = [0]*len(xs)
    for rank,i in enumerate(sorted(range(len(xs)),key=xs.__getitem__)):
        out[i] = rank
    return out
```

## Join repeated IDs
id: merge_streams
difficulty: medium
minutes: 9
concepts: Join repeated IDs

For each ID return the sum of values whose key matches, or zero if absent. Repeated IDs should repeat the same total. Keys and values have equal length.

### Starter
```python
def solve(ids, keys, values):
    pass
```

### Solution
```python
def solve(ids, keys, values):
    totals = {}
    for k,v in zip(keys,values):
        totals[k] = totals.get(k,0)+v
    return [totals.get(i,0) for i in ids]
```

### Tests
```python
solve([3,1,2,3],[3,3,1],[4,7,-1]) == [11,-1,0,11]
solve([0],[],[])
solve([],[1],[2])
solve([1,2],[2,1,2],[5,7,-6])
```

### Hints
- Build a dictionary of totals, then look up IDs in output order.

### Editorial
Build a dictionary of totals, then look up IDs in output order.

```python
def solve(ids, keys, values):
    totals = {}
    for k,v in zip(keys,values):
        totals[k] = totals.get(k,0)+v
    return [totals.get(i,0) for i in ids]
```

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

## Map a view
id: extra_3_map_a_view
difficulty: hard
minutes: 6
concepts: NumPy and Python, Map a view
match: text
placeholder: Three digits, e.g. 007

Run `x = np.arange(20).reshape(4,5)`, then `y = x.T[1::2]` and `y[:] = 0`. What is `x.sum()` now? Enter three digits.

### Answer
- 114

### Hints
- A transpose and basic slice share memory.

### Explanation
A transpose and basic slice share memory. Columns 1 and 3 originally sum to 34 and 42. Subtract both from 190.

## Separate copies
id: extra_3_separate_copies
difficulty: hard
minutes: 6
concepts: NumPy and Python, Separate copies
match: text
placeholder: Three digits, e.g. 007

Run `x = np.arange(10)`, `a = x[::2]`, `b = x[[0,2,4,6,8]]`, `a += 1` and `b *= 2` in order. What is `x.sum() + b.sum()`? Enter three digits.

### Answer
- 090

### Hints
- One selection is a view and the other is a copy.

### Explanation
One selection is a view and the other is a copy. The updated x sums to 50 and the independent b sums to 40.

## Count loop work
id: extra_3_count_loop_work
difficulty: hard
minutes: 6
concepts: NumPy and Python, Count loop work
match: text
placeholder: Three digits, e.g. 007

Start n at 100. While n is positive, do n units of work and replace n with `n // 2`. How many units are performed? Enter three digits.

### Answer
- 197

### Hints
- List the successive sizes.

### Explanation
List the successive sizes. Add 100, 50, 25, 12, 6, 3 and 1.

## Inspect byte strides
id: extra_3_inspect_byte_strides
difficulty: hard
minutes: 6
concepts: NumPy and Python, Inspect byte strides
match: text
placeholder: Three digits, e.g. 007

A C-contiguous NumPy array of float64 values has shape (3, 4, 5). For `x.transpose(2,0,1)[:,::2,:]` what is the byte stride on axis 1? Enter three digits.

### Answer
- 320

### Hints
- That axis was the original first axis.

### Explanation
That axis was the original first axis. Each block spans 20 eight-byte values and the slice skips every other block.

## Track a rolling sum
id: extra_3_track_a_rolling_sum
difficulty: hard
minutes: 6
concepts: NumPy and Python, Track a rolling sum
match: text
placeholder: Three digits, e.g. 007

Sum every consecutive length-four window in [1, 3, 2, 8, 5, 4, 7]. What is the sum of those window sums? Enter three digits.

### Answer
- 075

### Hints
- Count how often each position appears.

### Explanation
Count how often each position appears. The four sums are 14, 18, 19 and 24.

## Count triangular pairs
id: extra_3_count_triangular_pairs
difficulty: hard
minutes: 6
concepts: NumPy and Python, Count triangular pairs
match: text
placeholder: Three digits, e.g. 007

For integers 0 ≤ i < j < 16, how many pairs have an even sum? Enter three digits.

### Answer
- 056

### Hints
- Both indices must have the same parity.

### Explanation
Both indices must have the same parity. Each of two groups of eight supplies 28 pairs.

## Find collisions
id: transfer_3_find_collisions
difficulty: hard
minutes: 6
concepts: NumPy and Python, Find collisions
match: text
placeholder: Three digits, e.g. 007

For keys 0 through 19, set the bucket to `(3*k+1) % 5`. Count unordered pairs of distinct keys assigned to the same bucket. Enter three digits.

### Answer
- 030

### Hints
- The five buckets receive four keys each.

### Explanation
The five buckets receive four keys each. Each bucket contributes six pairs.

## Finale · Mask a classifier
id: finale_3_mask_a_classifier
difficulty: hard
minutes: 6
concepts: NumPy and Python, Finale · Mask a classifier
match: text
placeholder: Three digits, e.g. 007

Rows of a confusion matrix are actual labels, columns are predictions. For `C = np.array([[6,1,1],[0,4,2],[1,0,5]])`, what is accuracy as a whole percentage? Enter three digits.

### Answer
- 075

### Hints
- Use a diagonal reduction for the correct count.

### Explanation
Use a diagonal reduction for the correct count. The trace is 15 out of 20 samples.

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

## A constant baseline
id: extra_4_a_constant_baseline
difficulty: easy
minutes: 2
concepts: Machine learning, A constant baseline
match: text
placeholder: Three digits, e.g. 007

A set contains 84 blue and 36 green images. What percentage accuracy does an always-blue classifier achieve? Enter three digits.

### Answer
- 070

### Hints
- Divide correct predictions by total images.

### Explanation
Divide correct predictions by total images. The ratio is 84/120.

## Training budget
id: extra_4_training_budget
difficulty: easy
minutes: 2
concepts: Machine learning, Training budget
match: text
placeholder: Three digits, e.g. 007

Set aside 15% of 240 samples for validation and 10% for testing. How many remain for training? Enter three digits.

### Answer
- 180

### Hints
- The three splits do not overlap.

### Explanation
The three splits do not overlap. The remaining 75% of 240 is 180.

## Correct rejections
id: extra_4_correct_rejections
difficulty: easy
minutes: 2
concepts: Machine learning, Correct rejections
match: text
placeholder: Three digits, e.g. 007

A spam filter rejects 18 of 20 spam messages and accepts 72 of 80 legitimate messages. Treat spam as positive. How many true negatives are there? Enter three digits.

### Answer
- 072

### Hints
- Look only at legitimate messages.

### Explanation
Look only at legitimate messages. The 72 accepted legitimate messages are true negatives.

## Find a centroid
id: extra_4_find_a_centroid
difficulty: easy
minutes: 2
concepts: Machine learning, Find a centroid
match: text
placeholder: Three digits, e.g. 007

One cluster contains the one-dimensional values 3, 6, 9 and 18. Where should k-means put its center? Enter three digits.

### Answer
- 009

### Hints
- Minimize squared distance using the arithmetic mean.

### Explanation
Minimize squared distance using the arithmetic mean. Divide 36 by four.

## Measure a residual
id: extra_4_measure_a_residual
difficulty: easy
minutes: 2
concepts: Machine learning, Measure a residual
match: text
placeholder: Three digits, e.g. 007

A regressor predicts 27 when the target is 19. What is the squared error? Enter three digits.

### Answer
- 064

### Hints
- Subtract before squaring.

### Explanation
Subtract before squaring. The residual is 8 and its square is 64.

## Smallest neighbor
id: extra_4_smallest_neighbor
difficulty: easy
minutes: 2
concepts: Machine learning, Smallest neighbor
match: text
placeholder: Three digits, e.g. 007

A query at x = 5 has training points at 1, 4 and 9 with labels 7, 2 and 6 respectively. Which label wins for one nearest neighbor? Enter three digits.

### Answer
- 002

### Hints
- Compare absolute distances.

### Explanation
Compare absolute distances. Point 4 is one unit away and has label 2.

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

## Calculate specificity
id: extra_4_calculate_specificity
difficulty: medium
minutes: 3
concepts: Machine learning, Calculate specificity
match: text
placeholder: Three digits, e.g. 007

A model produces 42 true negatives, 8 false positives, 21 true positives and 9 false negatives. What is specificity as a whole percentage? Enter three digits.

### Answer
- 084

### Hints
- Use the actual negatives as the denominator.

### Explanation
Use the actual negatives as the denominator. The ratio is 42/50.

## Balance two classes
id: extra_4_balance_two_classes
difficulty: medium
minutes: 3
concepts: Machine learning, Balance two classes
match: text
placeholder: Three digits, e.g. 007

Recall is 90% for one class and 50% for the other. What is balanced accuracy in percent? Enter three digits.

### Answer
- 070

### Hints
- Give both recalls equal weight.

### Explanation
Give both recalls equal weight. Their average is 70%.

## Reverse an F1 score
id: extra_4_reverse_an_f1_score
difficulty: medium
minutes: 3
concepts: Machine learning, Reverse an F1 score
match: text
placeholder: Three digits, e.g. 007

A detector has 24 true positives and 8 false positives. Its F1 score is 0.6. How many false negatives are there? Enter three digits.

### Answer
- 024

### Hints
- Solve for the F1 denominator.

### Explanation
Solve for the F1 denominator. It must be 48/0.6 = 80. Subtract 48 and 8.

## Split by group
id: extra_4_split_by_group
difficulty: medium
minutes: 3
concepts: Machine learning, Split by group
match: text
placeholder: Three digits, e.g. 007

There are 18 patients with five records each. Hold out four whole patients. How many records remain? Enter three digits.

### Answer
- 070

### Hints
- Remove patients before counting rows.

### Explanation
Remove patients before counting rows. Fourteen groups of five remain.

## Update two centers
id: extra_4_update_two_centers
difficulty: medium
minutes: 3
concepts: Machine learning, Update two centers
match: text
placeholder: Three digits, e.g. 007

Centers start at 0 and 10. Assign [1, 3, 6, 8, 10] to the nearest center and update once. What is the distance between the new centers? Enter three digits.

### Answer
- 006

### Hints
- The boundary is at 5.

### Explanation
The boundary is at 5. The new centers are the means 2 and 8.

## Score a tree leaf
id: extra_4_score_a_tree_leaf
difficulty: medium
minutes: 3
concepts: Machine learning, Score a tree leaf
match: text
placeholder: Three digits, e.g. 007

A leaf contains nine positive and three negative examples. What is its positive fraction in percent after adding one synthetic example of each class? Give the nearest integer. Enter three digits.

### Answer
- 071

### Hints
- Increase both the positive count and total.

### Explanation
Increase both the positive count and total. The estimate becomes 10/14, about 71.43%.

## Scale an outlier
id: extra_4_scale_an_outlier
difficulty: medium
minutes: 3
concepts: Machine learning, Scale an outlier
match: text
placeholder: Three digits, e.g. 007

Training values have mean 12 and standard deviation 4. A test value is 30. What is ten times its standardized value? Enter three digits.

### Answer
- 045

### Hints
- Use training statistics only.

### Explanation
Use training statistics only. The standardized value is 18/4 = 4.5.

## Choose a component count
id: extra_4_choose_a_component_count
difficulty: medium
minutes: 3
concepts: Machine learning, Choose a component count
match: text
placeholder: Three digits, e.g. 007

PCA eigenvalues are 12, 5, 2 and 1. What is the smallest number of leading components retaining at least 90% of variance? Enter three digits.

### Answer
- 003

### Hints
- Sum eigenvalues in descending order.

### Explanation
Sum eigenvalues in descending order. Two retain 17/20 and three retain 19/20.

## Avoid a learning leak
id: extra_4_avoid_a_learning_leak
difficulty: medium
minutes: 3
concepts: Machine learning, Avoid a learning leak
match: text
placeholder: Three digits, e.g. 007

A five-fold validation experiment compares four settings. Each setting fits one full pipeline per fold, and the winner is refit once. How many pipeline fits occur? Enter three digits.

### Answer
- 021

### Hints
- Count validation fits and final training separately.

### Explanation
Count validation fits and final training separately. Four times five plus one equals 21.

## Vote with weights
id: extra_4_vote_with_weights
difficulty: medium
minutes: 3
concepts: Machine learning, Vote with weights
match: text
placeholder: Three digits, e.g. 007

Three nearest neighbors have labels 1, 0, 0 at distances 1, 2 and 4. Weight each vote by inverse distance. What is 100 times the winning margin in total vote weight? Enter three digits.

### Answer
- 025

### Hints
- Compare sums rather than counts.

### Explanation
Compare sums rather than counts. Class 1 has weight 1 versus 0.75, so the difference is 0.25.

## Score a ranking
id: extra_4_score_a_ranking
difficulty: medium
minutes: 3
concepts: Machine learning, Score a ranking
match: text
placeholder: Three digits, e.g. 007

Two positive samples have scores 0.9 and 0.4. Two negative samples have scores 0.7 and 0.2. What percentage of positive-negative pairs rank the positive higher? Enter three digits.

### Answer
- 075

### Hints
- Compare every positive with every negative.

### Explanation
Compare every positive with every negative. The first wins twice and the second wins once out of four pairs.

## Fit an imputer
id: median_fill
difficulty: medium
minutes: 10
concepts: Fit an imputer

Negative one means missing. Compute the median of the nonmissing training values and use it to replace missing test values. Return the test list. Training contains at least one valid value.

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
solve([8,1,6],[0,-1,-1])
solve([3],[])
solve([1,2],[-1])
```

### Hints
- For even counts average the middle pair after sorting.

### Editorial
For even counts average the middle pair after sorting.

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

Predict 1 for scores at least t. Among the distinct observed scores, return the smallest threshold maximizing correct predictions. Inputs are nonempty, aligned and labels are binary.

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
solve([2,2,2],[1,0,1])
solve([-3,2,7],[1,0,1])
solve([3,1,5,6],[0,0,0,1])
```

### Hints
- Scan thresholds in ascending order. Replace the best only on strict improvement.

### Editorial
Scan thresholds in ascending order. Replace the best only on strict improvement.

```python
def solve(scores, labels):
    def hits(t):
        return sum((v >= t) == y for v,y in zip(scores,labels))
    return max(sorted(set(scores)), key=hits)
```

## Hinge loss
id: hinge_mean
difficulty: medium
minutes: 10
concepts: Hinge loss

Return the mean binary hinge loss for a nonempty batch with labels −1 or 1. The loss is the positive part of one minus the signed margin.

### Starter
```python
def solve(scores, labels):
    pass
```

### Solution
```python
def solve(scores, labels):
    return sum(max(0,1-y*s) for s,y in zip(scores,labels))/len(labels)
```

### Tests
```python
solve([2,-1,0,1],[1,-1,1,-1]) == 0.75
solve([0],[1])
solve([-3,4],[-1,1])
solve([-2,-1,0],[1,1,1])
```

### Hints
- Compute each margin before clipping. Average after clipping.

### Editorial
Compute each margin before clipping. Average after clipping.

```python
def solve(scores, labels):
    return sum(max(0,1-y*s) for s,y in zip(scores,labels))/len(labels)
```

## Cluster assignment
id: nearest_centers
difficulty: medium
minutes: 10
concepts: Cluster assignment

Return the nearest center index for each point by squared Euclidean distance. All vectors share a dimension. There is at least one center. Choose the earliest index on a tie.

### Starter
```python
def solve(points, centers):
    pass
```

### Solution
```python
def solve(points, centers):
    def dist(x,y):
        return sum((a-b)**2 for a,b in zip(x,y))
    return [min(range(len(centers)),key=lambda j:dist(x,centers[j])) for x in points]
```

### Tests
```python
solve([[0],[3],[2]],[[1],[3]]) == [0,1,0]
solve([],[[2]])
solve([[1,2],[-1,2]],[[0,0],[-2,2]])
solve([[4,4]],[[4,4],[4,4]])
```

### Hints
- Minimize over indices to keep the index of the first minimum.

### Editorial
Minimize over indices to keep the index of the first minimum.

```python
def solve(points, centers):
    def dist(x,y):
        return sum((a-b)**2 for a,b in zip(x,y))
    return [min(range(len(centers)),key=lambda j:dist(x,centers[j])) for x in points]
```

## Precision along a ranking
id: pr_curve
difficulty: medium
minutes: 10
concepts: Precision along a ranking

Binary labels arrive from highest to lowest model score. Return precision for every nonempty prefix.

### Starter
```python
def solve(labels):
    pass
```

### Solution
```python
def solve(labels):
    count = 0
    out = []
    for k,y in enumerate(labels,1):
        count += y
        out.append(count/k)
    return out
```

### Tests
```python
solve([1,0,0,1]) == [1,0.5,0.3333333333333333,0.5]
solve([])
solve([0,0,0])
solve([0,1,1,1])
```

### Hints
- Maintain a running count of positives and divide by the current prefix length.

### Editorial
Maintain a running count of positives and divide by the current prefix length.

```python
def solve(labels):
    count = 0
    out = []
    for k,y in enumerate(labels,1):
        count += y
        out.append(count/k)
    return out
```

## Score a decision stump
id: tree_cut
difficulty: medium
minutes: 10
concepts: Score a decision stump

Split binary labels y by whether feature x is strictly below t. Return the weighted mean of the two child Gini impurities. An empty child contributes zero. The parent is nonempty.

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
solve([1,1],[0,1],1)
solve([2],[0],3)
solve([1,2,3],[1,0,1],2)
```

### Hints
- The impurity of a binary node with positive fraction p is 2p(1−p).

### Editorial
The impurity of a binary node with positive fraction p is 2p(1−p).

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

## Tune a cutoff
id: tune_cut
difficulty: medium
minutes: 3
concepts: Tune a cutoff

How should you choose a probability threshold for the highest F1 before a final held-out evaluation?

### Choices
- [ ] Use the test labels twice
- [ ] Use the largest observed test probability
- [ ] Always choose 0.5
- [x] Optimize on a validation split
- [ ] Optimize on all labels together

### Hints
- A final evaluation must stay independent of selection.

### Explanation
Compare candidate thresholds on validation data, freeze the winner and measure once on the test set.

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
The mean and standard deviation both rescale, so standardized values stay unchanged.

## Identical neighbors
id: knn_split
difficulty: medium
minutes: 3
concepts: Identical neighbors

A 1-NN classifier scores perfectly on a training set of distinct points. Which check gives the strongest evidence that it works on unseen patients?

### Choices
- [ ] Evaluate the same rows again
- [ ] Shuffle columns
- [x] Hold out entire patients
- [ ] Use training accuracy rounded up
- [ ] Duplicate each observation

### Hints
- Multiple rows from a patient can be strongly correlated.

### Explanation
Group-held-out patients approximate the target use case and prevent patient overlap.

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

## Trade off costs
id: extra_4_trade_off_costs
difficulty: hard
minutes: 6
concepts: Machine learning, Trade off costs
match: text
placeholder: Three digits, e.g. 007

Positive predictions cost 3 per false alarm. Misses cost 8 each. Scores 0.9, 0.6 and 0.2 have (positive, negative) counts (5,1), (3,4), (1,12). What is the lowest cost among inclusive thresholds at these scores? Enter three digits.

### Answer
- 023

### Hints
- Accumulate predictions from highest score down.

### Explanation
Accumulate predictions from highest score down. The costs are 35, 23 and 51.

## Recover an error rate
id: extra_4_recover_an_error_rate
difficulty: hard
minutes: 6
concepts: Machine learning, Recover an error rate
match: text
placeholder: Three digits, e.g. 007

A model has 80% precision and 60% recall on 100 actual positives among 200 examples. How many predictions are wrong? Enter three digits.

### Answer
- 055

### Hints
- Use recall to get true positives and precision to recover predicted positives.

### Explanation
Use recall to get true positives and precision to recover predicted positives. There are 40 misses and 15 false alarms.

## Combine tied ranks
id: extra_4_combine_tied_ranks
difficulty: hard
minutes: 6
concepts: Machine learning, Combine tied ranks
match: text
placeholder: Three digits, e.g. 007

Positive scores are [4, 2] and negative scores are [4, 3, 2, 1]. Award a point per win and half per tie across all positive-negative pairs. What percentage of possible points is earned? Round halves up. Enter three digits.

### Answer
- 063

### Hints
- Each positive plays four times.

### Explanation
Each positive plays four times. The scores 3.5 and 1.5 total 5 of 8, or 62.5%.

## Decompose squared loss
id: extra_4_decompose_squared_loss
difficulty: hard
minutes: 6
concepts: Machine learning, Decompose squared loss
match: text
placeholder: Three digits, e.g. 007

Predictions of three equally likely models are 2, 5 and 8. The true target is 7. What is the mean squared prediction error across models? Enter three digits.

### Answer
- 010

### Hints
- Separate squared bias from spread.

### Explanation
Separate squared bias from spread. The mean prediction is 5, giving bias squared 4 and variance 6.

## Estimate the rare class
id: extra_4_estimate_the_rare_class
difficulty: hard
minutes: 6
concepts: Machine learning, Estimate the rare class
match: text
placeholder: Three digits, e.g. 007

One percent of a population is positive. Recall is 90% and the false positive rate is 1%. In 10000 examples with those exact rates, what is precision as a percentage rounded to the nearest integer? Enter three digits.

### Answer
- 048

### Hints
- Work with counts.

### Explanation
Work with counts. There are 90 true positives and 99 false positives, giving 90/189.

## Find the best constant
id: extra_4_find_the_best_constant
difficulty: hard
minutes: 6
concepts: Machine learning, Find the best constant
match: text
placeholder: Three digits, e.g. 007

Loss for prediction c is the sum of squared errors on targets 1, 5 and 9 with weights 1, 2 and 5 respectively. What is ten times the minimizing c? Enter three digits.

### Answer
- 070

### Hints
- Differentiate the weighted loss.

### Explanation
Differentiate the weighted loss. The optimum is the weighted mean, 56/8 = 7.

## Scale and project
id: transfer_4_scale_and_project
difficulty: hard
minutes: 6
concepts: Machine learning, Scale and project
match: text
placeholder: Three digits, e.g. 007

The training mean is (2, 5) and feature scales are (2, 1). Standardize (10, 7), then project onto the line in direction (1, 1). What is squared reconstruction error in standardized coordinates? Enter three digits.

### Answer
- 002

### Hints
- Standardize each coordinate before projecting.

### Explanation
Standardize each coordinate before projecting. The point (4, 2) projects to (3, 3) with residual (1, −1).

## Finale · Select a deployment rule
id: finale_4_select_a_deployment_rule
difficulty: hard
minutes: 6
concepts: Machine learning, Finale · Select a deployment rule
match: text
placeholder: Three digits, e.g. 007

Model A has precision 0.8 and recall 0.8. Model B has precision 0.6 and recall 0.9. There are 120 actual positives and 380 negatives. Misses cost 5 and false alarms cost 1. What is the lower total cost? Enter three digits.

### Answer
- 132

### Hints
- Recover true positives, then predicted positives for each model.

### Explanation
Recover true positives, then predicted positives for each model. A costs 24 × 5 + 24 = 144. B costs 12 × 5 + 72 = 132.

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

## A tensor’s size
id: extra_5_a_tensor_s_size
difficulty: easy
minutes: 2
concepts: PyTorch, A tensor’s size
match: text
placeholder: Three digits, e.g. 007

A minibatch tensor has shape (8, 3, 4, 4). What does `x.numel()` return? Enter three digits.

### Answer
- 384

### Hints
- Multiply the four dimensions.

### Explanation
Multiply the four dimensions. Eight images each contain 48 values.

## Choose a dimension
id: extra_5_choose_a_dimension
difficulty: easy
minutes: 2
concepts: PyTorch, Choose a dimension
match: text
placeholder: Three digits, e.g. 007

Scores have shape (16, 10). How many entries are in `scores.argmax(dim=1)`? Enter three digits.

### Answer
- 016

### Hints
- The class axis disappears.

### Explanation
The class axis disappears. Each image produces one index.

## Flatten features
id: extra_5_flatten_features
difficulty: easy
minutes: 2
concepts: PyTorch, Flatten features
match: text
placeholder: Three digits, e.g. 007

A tensor has shape (5, 2, 3, 4). What is the feature width after `x.flatten(1)`? Enter three digits.

### Answer
- 024

### Hints
- Keep the batch dimension.

### Explanation
Keep the batch dimension. Multiply 2 by 3 by 4.

## Fill a tensor
id: extra_5_fill_a_tensor
difficulty: easy
minutes: 2
concepts: PyTorch, Fill a tensor
match: text
placeholder: Three digits, e.g. 007

What is the sum of `torch.ones(3, 5) * 4`? Enter three digits.

### Answer
- 060

### Hints
- Count entries before scaling.

### Explanation
Count entries before scaling. Fifteen entries each become 4.

## Pick a class
id: extra_5_pick_a_class
difficulty: easy
minutes: 2
concepts: PyTorch, Pick a class
match: text
placeholder: Three digits, e.g. 007

A tensor row is [−2, 5, 8, 4]. Which zero-based class index does argmax return? Enter three digits.

### Answer
- 002

### Hints
- Return the position of the maximum.

### Explanation
Return the position of the maximum. The largest value 8 is at index 2.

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

## Softmax symmetry
id: extra_5_softmax_symmetry
difficulty: medium
minutes: 3
concepts: PyTorch, Softmax symmetry
match: text
placeholder: Three digits, e.g. 007

A classifier gives five classes equal logits of −200. What is each class probability as a percentage? Enter three digits.

### Answer
- 020

### Hints
- Equal scores imply equal probabilities.

### Explanation
Equal scores imply equal probabilities. Divide 100 by five.

## Mean gradient
id: extra_5_mean_gradient
difficulty: medium
minutes: 3
concepts: PyTorch, Mean gradient
match: text
placeholder: Three digits, e.g. 007

For `x = torch.tensor([2., 4., 6.], requires_grad=True)`, call `(x*x).mean().backward()`. What is the sum of the gradients? Enter three digits.

### Answer
- 008

### Hints
- A mean divides each contribution by three.

### Explanation
A mean divides each contribution by three. Add 4, 8 and 12, then divide by three.

## Gather one per row
id: extra_5_gather_one_per_row
difficulty: medium
minutes: 3
concepts: PyTorch, Gather one per row
match: text
placeholder: Three digits, e.g. 007

Gather columns [2, 0, 1] from successive rows of `torch.arange(12).reshape(3,4)`. What is their sum? Enter three digits.

### Answer
- 015

### Hints
- Offset each row by four.

### Explanation
Offset each row by four. The values are 2, 4 and 9.

## Expand a singleton
id: extra_5_expand_a_singleton
difficulty: medium
minutes: 3
concepts: PyTorch, Expand a singleton
match: text
placeholder: Three digits, e.g. 007

A contiguous tensor of shape (1, 6) is expanded to (9, 6) without copying. How many distinct original storage elements are referenced? Enter three digits.

### Answer
- 006

### Hints
- Expansion reuses a row.

### Explanation
Expansion reuses a row. There are 54 positions but only six original entries.

## Detach a factor
id: extra_5_detach_a_factor
difficulty: medium
minutes: 3
concepts: PyTorch, Detach a factor
match: text
placeholder: Three digits, e.g. 007

Scalar x equals 5 and requires gradients. For `y = x * x.detach() + 3*x`, what gradient does `y.backward()` produce for x? Enter three digits.

### Answer
- 008

### Hints
- One copy of x acts as a constant.

### Explanation
One copy of x acts as a constant. The gradient is 5 + 3.

## Transpose before multiplication
id: extra_5_transpose_before_multiplication
difficulty: medium
minutes: 3
concepts: PyTorch, Transpose before multiplication
match: text
placeholder: Three digits, e.g. 007

X is shaped (12, 5) and W is shaped (7, 5). How many scalar outputs does `X @ W.T` produce? Enter three digits.

### Answer
- 084

### Hints
- Match the feature dimension.

### Explanation
Match the feature dimension. The output shape is (12, 7).

## A short last batch
id: extra_5_a_short_last_batch
difficulty: medium
minutes: 3
concepts: PyTorch, A short last batch
match: text
placeholder: Three digits, e.g. 007

A loader has 103 samples, batch size 16 and `drop_last=False`. How many samples are in the final batch? Enter three digits.

### Answer
- 007

### Hints
- Count complete batches first.

### Explanation
Count complete batches first. Six batches use 96 samples, leaving seven.

## Normalize over time
id: extra_5_normalize_over_time
difficulty: medium
minutes: 3
concepts: PyTorch, Normalize over time
match: text
placeholder: Three digits, e.g. 007

A tensor of shape (2, 4, 7) is passed through `softmax(dim=1)`. What is the sum of all output values in exact arithmetic? Enter three digits.

### Answer
- 014

### Hints
- Each slice along dimension 1 sums to one.

### Explanation
Each slice along dimension 1 sums to one. The two remaining dimensions define 14 slices.

## Broadcast a bias
id: extra_5_broadcast_a_bias
difficulty: medium
minutes: 3
concepts: PyTorch, Broadcast a bias
match: text
placeholder: Three digits, e.g. 007

A learned three-entry bias is added to each row of a (9, 3) tensor. The loss sums every output. What is the sum of all entries in the bias gradient? Enter three digits.

### Answer
- 027

### Hints
- Each bias value is reused nine times.

### Explanation
Each bias value is reused nine times. Three gradients of nine sum to 27.

## Trace a mask
id: extra_5_trace_a_mask
difficulty: medium
minutes: 3
concepts: PyTorch, Trace a mask
match: text
placeholder: Three digits, e.g. 007

X equals `torch.arange(12).reshape(3,4)`. What is `X[X % 3 == 1].sum().item()`? Enter three digits.

### Answer
- 022

### Hints
- Look for remainder one.

### Explanation
Look for remainder one. The selected numbers are 1, 4, 7 and 10.

## Accumulate minibatches
id: extra_5_accumulate_minibatches
difficulty: medium
minutes: 3
concepts: PyTorch, Accumulate minibatches
match: text
placeholder: Three digits, e.g. 007

Two calls to backward contribute scalar gradients 12 and −4. An optimizer then takes one plain SGD step with learning rate 0.25 from weight 10. What is the new weight? Enter three digits.

### Answer
- 008

### Hints
- Add gradients before stepping.

### Explanation
Add gradients before stepping. The net gradient is 8, so subtract 2.

## Batch outer products
id: torch_outer
difficulty: medium
minutes: 10
concepts: Batch outer products

Each matrix has one vector per row and both have the same number of rows. Use PyTorch to return one outer product per pair as nested lists with x indexing rows and y columns.

### Starter
```python
def solve(x, y):
    pass
```

### Solution
```python
def solve(x, y):
    import torch
    return (torch.tensor(x).unsqueeze(2)*torch.tensor(y).unsqueeze(1)).tolist()
```

### Tests
```python
solve([[2,3]],[[4,5]]) == [[[8,10],[12,15]]]
solve([[1],[2]],[[3,-4],[1,2]])
solve([[1,0,-1]],[[3]])
solve([[0]],[[0]])
```

### Hints
- Insert a trailing singleton on x and a middle singleton on y.

### Editorial
Insert a trailing singleton on x and a middle singleton on y.

```python
def solve(x, y):
    import torch
    return (torch.tensor(x).unsqueeze(2)*torch.tensor(y).unsqueeze(1)).tolist()
```

## Sum bins
id: torch_scatter
difficulty: medium
minutes: 10
concepts: Sum bins

Use PyTorch to add values into n bins by integer ID in [0,n). Return all bins, including zeros. Inputs are aligned and n is positive.

### Starter
```python
def solve(ids, values, n):
    pass
```

### Solution
```python
def solve(ids, values, n):
    import torch
    out = torch.zeros(n,dtype=torch.float64)
    return out.scatter_add_(0,torch.tensor(ids,dtype=torch.long),torch.tensor(values,dtype=torch.float64)).tolist()
```

### Tests
```python
solve([1,0,1],[3,5,-2],3) == [5,1,0]
solve([],[],2)
solve([0,0,0],[0.5,1,3],1)
solve([3,1],[-4,0],4)
```

### Hints
- Use scatter_add_ so repeated IDs accumulate.

### Editorial
Use scatter_add_ so repeated IDs accumulate.

```python
def solve(ids, values, n):
    import torch
    out = torch.zeros(n,dtype=torch.float64)
    return out.scatter_add_(0,torch.tensor(ids,dtype=torch.long),torch.tensor(values,dtype=torch.float64)).tolist()
```

## Prefix means
id: torch_cumsum
difficulty: medium
minutes: 10
concepts: Prefix means

Use PyTorch to compute running means independently across each row of a nonempty rectangular matrix. Return a nested list.

### Starter
```python
def solve(x):
    pass
```

### Solution
```python
def solve(x):
    import torch
    a = torch.tensor(x,dtype=torch.float64)
    return (a.cumsum(1)/torch.arange(1,a.shape[1]+1)).tolist()
```

### Tests
```python
solve([[2,6],[1,3]]) == [[2,4],[1,2]]
solve([[3]])
solve([[1,-1,6],[0,3,4]])
solve([[-2],[7]])
```

### Hints
- Divide row-wise cumulative sums by column counts starting at one.

### Editorial
Divide row-wise cumulative sums by column counts starting at one.

```python
def solve(x):
    import torch
    a = torch.tensor(x,dtype=torch.float64)
    return (a.cumsum(1)/torch.arange(1,a.shape[1]+1)).tolist()
```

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

## Reverse a reduction
id: extra_5_reverse_a_reduction
difficulty: hard
minutes: 6
concepts: PyTorch, Reverse a reduction
match: text
placeholder: Three digits, e.g. 007

X is a 3 × 2 tensor of ones requiring gradients. Let `loss = X.sum(0).square().mean()`. Find the sum of squares of all six input gradients. Enter three digits.

### Answer
- 054

### Hints
- Track the derivative of the mean of two squares.

### Explanation
Track the derivative of the mean of two squares. Both column sums are 3, so all six derivatives are 3 and their squares total 54.

## A repeated embedding
id: extra_5_a_repeated_embedding
difficulty: hard
minutes: 6
concepts: PyTorch, A repeated embedding
match: text
placeholder: Three digits, e.g. 007

One scalar parameter w = 2 supplies four identical embedding lookups. Loss is the square of the sum of the four lookups. What is the gradient with respect to w? Enter three digits.

### Answer
- 064

### Hints
- Differentiate the sum before expanding indices.

### Explanation
Differentiate the sum before expanding indices. The loss is (4w)², with derivative 32w.

## Inspect a permuted stride
id: extra_5_inspect_a_permuted_stride
difficulty: hard
minutes: 6
concepts: PyTorch, Inspect a permuted stride
match: text
placeholder: Three digits, e.g. 007

X is contiguous with shape (2, 3, 5, 7). Let `Y = X.permute(2,0,3,1)`. What is `Y.stride(1)` in elements? Enter three digits.

### Answer
- 105

### Hints
- Identify the original axis at position 1.

### Explanation
Identify the original axis at position 1. It was axis 0, which advances 3 × 5 × 7 elements.

## Route a maximum
id: extra_5_route_a_maximum
difficulty: hard
minutes: 6
concepts: PyTorch, Route a maximum
match: text
placeholder: Three digits, e.g. 007

Let `x = torch.tensor([2., 5., 1.], requires_grad=True)`. With `loss = x.max() * x.sum()`, what is the gradient on the middle entry? Enter three digits.

### Answer
- 013

### Hints
- The middle value participates in both factors.

### Explanation
The middle value participates in both factors. The product rule gives 8 + 5.

## Weight uneven batches
id: extra_5_weight_uneven_batches
difficulty: hard
minutes: 6
concepts: PyTorch, Weight uneven batches
match: text
placeholder: Three digits, e.g. 007

A loss averages four per-example losses. The gradient of the first three examples’ mean is 6 and that of the last example is 2. What is ten times the correct combined gradient? Enter three digits.

### Answer
- 050

### Hints
- Weight the means by their batch sizes.

### Explanation
Weight the means by their batch sizes. Divide 18 + 2 by four and scale by ten.

## Cross-entropy with ignored rows
id: extra_5_cross_entropy_with_ignored_rows
difficulty: hard
minutes: 6
concepts: PyTorch, Cross-entropy with ignored rows
match: text
placeholder: Three digits, e.g. 007

A two-class model gives equal logits in every row. Of four rows, two are ignored. Mean cross-entropy uses only valid rows. What is 100 times the squared norm of the gradient over all logits? Enter three digits.

### Answer
- 025

### Hints
- Only four logits have nonzero gradient.

### Explanation
Only four logits have nonzero gradient. Their magnitudes are 0.5 divided by two, so their squares sum to 0.25.

## Unfold a sequence
id: transfer_5_unfold_a_sequence
difficulty: hard
minutes: 6
concepts: PyTorch, Unfold a sequence
match: text
placeholder: Three digits, e.g. 007

A length-10 tensor is unfolded into size-four windows with step two. The loss sums all window entries. What is the squared norm of the gradient on the original sequence? Enter three digits.

### Answer
- 028

### Hints
- Count window memberships by position.

### Explanation
Count window memberships by position. Four positions occur once and six occur twice, giving 4 + 24.

## Finale · Train a shared bias
id: finale_5_train_a_shared_bias
difficulty: hard
minutes: 6
concepts: PyTorch, Finale · Train a shared bias
match: text
placeholder: Three digits, e.g. 007

A scalar b = 1 is added to predictions [1, 3, 5]. Targets are [1, 1, 3]. Compute the sum of squared residuals, then one SGD step on b at learning rate 0.05. What is 100 times the new b? Enter three digits.

### Answer
- 030

### Hints
- Every adjusted prediction depends on b.

### Explanation
Every adjusted prediction depends on b. Residuals 1, 3 and 3 yield derivative 14. Subtract 0.7 from 1.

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

## Pass a ReLU
id: extra_6_pass_a_relu
difficulty: easy
minutes: 2
concepts: Deep learning, Pass a ReLU
match: text
placeholder: Three digits, e.g. 007

What is the sum after applying ReLU to [−4, 1, 0, 9, −2]? Enter three digits.

### Answer
- 010

### Hints
- Keep positive values and replace negatives with zero.

### Explanation
Keep positive values and replace negatives with zero. Only 1 and 9 contribute.

## Count biases
id: extra_6_count_biases
difficulty: easy
minutes: 2
concepts: Deep learning, Count biases
match: text
placeholder: Three digits, e.g. 007

A fully connected layer sends 20 inputs to seven outputs with one bias per output. How many biases does it have? Enter three digits.

### Answer
- 007

### Hints
- Each output needs its own constant term.

### Explanation
Each output needs its own constant term. There are seven outputs.

## Apply a neuron
id: extra_6_apply_a_neuron
difficulty: easy
minutes: 2
concepts: Deep learning, Apply a neuron
match: text
placeholder: Three digits, e.g. 007

A single neuron computes max(0, 3x + 2y − 4). What is its output for x = 5 and y = 2? Enter three digits.

### Answer
- 015

### Hints
- Evaluate the affine expression first.

### Explanation
Evaluate the affine expression first. The value 15 is positive and passes through.

## Find a midpoint
id: extra_6_find_a_midpoint
difficulty: easy
minutes: 2
concepts: Deep learning, Find a midpoint
match: text
placeholder: Three digits, e.g. 007

What is the sigmoid of zero as a percentage? Enter three digits.

### Answer
- 050

### Hints
- Use 1 divided by 1 plus exp(−x).

### Explanation
Use 1 divided by 1 plus exp(−x). At zero the denominator is 2.

## Read a learning curve
id: extra_6_read_a_learning_curve
difficulty: easy
minutes: 2
concepts: Deep learning, Read a learning curve
match: text
placeholder: Three digits, e.g. 007

Training loss falls from 80 to 20. What is the percentage decrease? Enter three digits.

### Answer
- 075

### Hints
- Measure the change relative to the start.

### Explanation
Measure the change relative to the start. The drop is 60/80.

## Count updates
id: extra_6_count_updates
difficulty: easy
minutes: 2
concepts: Deep learning, Count updates
match: text
placeholder: Three digits, e.g. 007

A dataset has 128 samples. Training uses batches of 16 and one update per batch for five epochs. How many updates occur? Enter three digits.

### Answer
- 040

### Hints
- Count batches per epoch.

### Explanation
Count batches per epoch. Eight batches times five epochs gives 40 updates.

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

## Collapse two linear layers
id: extra_6_collapse_two_linear_layers
difficulty: medium
minutes: 3
concepts: Deep learning, Collapse two linear layers
match: text
placeholder: Three digits, e.g. 007

The first layer computes h = 4x + 3. The next computes y = 5h − 2. What is the effective bias of the combined line? Enter three digits.

### Answer
- 013

### Hints
- Evaluate at input zero.

### Explanation
Evaluate at input zero. The first bias is scaled by five before subtracting 2.

## Count a small MLP
id: extra_6_count_a_small_mlp
difficulty: medium
minutes: 3
concepts: Deep learning, Count a small MLP
match: text
placeholder: Three digits, e.g. 007

A network has widths 6, 8 and 3. Each dense layer includes a bias. How many trainable numbers are there? Enter three digits.

### Answer
- 083

### Hints
- Include the constant for every output unit.

### Explanation
Include the constant for every output unit. Add 7 × 8 and 9 × 3.

## Train with dropout
id: extra_6_train_with_dropout
difficulty: medium
minutes: 3
concepts: Deep learning, Train with dropout
match: text
placeholder: Three digits, e.g. 007

An activation of 9 survives inverted dropout with drop probability 0.25. What value goes forward during training? Enter three digits.

### Answer
- 012

### Hints
- Divide by the survival probability.

### Explanation
Divide by the survival probability. The output is 9/0.75.

## An inactive path
id: extra_6_an_inactive_path
difficulty: medium
minutes: 3
concepts: Deep learning, An inactive path
match: text
placeholder: Three digits, e.g. 007

The network computes 7 × ReLU(2x − 9) + 3x. What is its slope at x = 4? Enter three digits.

### Answer
- 003

### Hints
- Check the sign at the ReLU input.

### Explanation
Check the sign at the ReLU input. The hidden path is flat, leaving only the direct slope 3.

## A softmax ratio
id: extra_6_a_softmax_ratio
difficulty: medium
minutes: 3
concepts: Deep learning, A softmax ratio
match: text
placeholder: Three digits, e.g. 007

Two logits differ by the natural logarithm of 4. What is the larger class probability in percent when there are only these two classes? Enter three digits.

### Answer
- 080

### Hints
- Exponentiating gives odds of four to one.

### Explanation
Exponentiating gives odds of four to one. Four of five equal parts make 80%.

## Propagate a residual
id: extra_6_propagate_a_residual
difficulty: medium
minutes: 3
concepts: Deep learning, Propagate a residual
match: text
placeholder: Three digits, e.g. 007

For prediction p = 3w + 1 and loss (p − 5)², what is the derivative with respect to w at w = 2? Enter three digits.

### Answer
- 012

### Hints
- Multiply the output derivative by the prediction slope.

### Explanation
Multiply the output derivative by the prediction slope. The residual is 2, giving 2 × 2 × 3.

## Binary loss slope
id: extra_6_binary_loss_slope
difficulty: medium
minutes: 3
concepts: Deep learning, Binary loss slope
match: text
placeholder: Three digits, e.g. 007

For sigmoid output p and target y, the derivative of binary cross-entropy with respect to the logit is p − y. At p = 0.72 and y = 1, what is 100 times the magnitude of the derivative? Enter three digits.

### Answer
- 028

### Hints
- Take the absolute difference.

### Explanation
Take the absolute difference. The size of the error is 0.28.

## Normalize a feature
id: extra_6_normalize_a_feature
difficulty: medium
minutes: 3
concepts: Deep learning, Normalize a feature
match: text
placeholder: Three digits, e.g. 007

A batch contains 2, 2, 6 and 6. Use population variance and no epsilon. After normalization, multiply by 3 and add 5. What is the transformed value of 6? Enter three digits.

### Answer
- 008

### Hints
- Center and divide by the standard deviation.

### Explanation
Center and divide by the standard deviation. Six becomes 1 before scaling and shifting.

## An optimizer with memory
id: extra_6_an_optimizer_with_memory
difficulty: medium
minutes: 3
concepts: Deep learning, An optimizer with memory
match: text
placeholder: Three digits, e.g. 007

Velocity follows v = 0.5 × previous velocity + gradient. Start from zero and observe gradients 8, 2 and 3. What is the final velocity? Enter three digits.

### Answer
- 006

### Hints
- Update sequentially.

### Explanation
Update sequentially. The velocities are 8, then 6, then 6 again.

## Schedule a learning rate
id: extra_6_schedule_a_learning_rate
difficulty: medium
minutes: 3
concepts: Deep learning, Schedule a learning rate
match: text
placeholder: Three digits, e.g. 007

An initial learning rate of 0.16 halves after every three completed epochs. What is 1000 times the learning rate used during epoch 8, numbering from one? Enter three digits.

### Answer
- 040

### Hints
- Count reductions before the epoch starts.

### Explanation
Count reductions before the epoch starts. Two halvings leave 0.04.

## Clip a gradient
id: extra_6_clip_a_gradient
difficulty: medium
minutes: 3
concepts: Deep learning, Clip a gradient
match: text
placeholder: Three digits, e.g. 007

A gradient (6, 8) is rescaled to have Euclidean length 5. What is the sum of its new coordinates? Enter three digits.

### Answer
- 007

### Hints
- Compute the original length.

### Explanation
Compute the original length. Scaling by one half produces (3, 4).

## Leaky gate backward
id: leaky_grad
difficulty: medium
minutes: 9
concepts: Leaky gate backward

For each entry return the incoming derivative times the local derivative of a leaky ReLU. Use slope at zero and for negatives. Inputs are aligned lists and a scalar.

### Starter
```python
def solve(z, upstream, slope):
    pass
```

### Solution
```python
def solve(z, upstream, slope):
    return [g if x > 0 else slope*g for x,g in zip(z,upstream)]
```

### Tests
```python
solve([-1,0,1],[2,4,3],0.5) == [1,2,3]
solve([],[],0.1)
solve([3,-1],[-1,7],0)
solve([-2,-9],[3,-4],0.25)
```

### Hints
- Only strictly positive entries have local derivative one.

### Editorial
Only strictly positive entries have local derivative one.

```python
def solve(z, upstream, slope):
    return [g if x > 0 else slope*g for x,g in zip(z,upstream)]
```

## Batch normalization at inference
id: batch_shift
difficulty: medium
minutes: 9
concepts: Batch normalization at inference

Return normalized rows using the supplied feature vectors. For each column subtract its mean, divide by the square root of its strictly positive variance, multiply by gamma and add beta. Use no epsilon.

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
solve([[1],[3]],[1],[2],[2],[-3])
solve([[0,2],[4,0]],[0,0],[1,1],[0,1],[2,3])
solve([[4]],[3],[4],[-1],[0])
```

### Hints
- Use column statistics for every row, including a one-row batch.

### Editorial
Use column statistics for every row, including a one-row batch.

```python
def solve(x, mean, var, gamma, beta):
    return [[(v-mean[j])/var[j]**0.5*gamma[j]+beta[j] for j,v in enumerate(row)] for row in x]
```

## Residual computation
id: residual_stack
difficulty: medium
minutes: 9
concepts: Residual computation

For each scalar w replace every component v by v + max(0, wv) before moving to the next layer. Return the final vector.

### Starter
```python
def solve(x, weights):
    pass
```

### Solution
```python
def solve(x, weights):
    for w in weights:
        x = [v+max(0,w*v) for v in x]
    return x
```

### Tests
```python
solve([-2,3],[1,-1]) == [0,6]
solve([1,2,3],[])
solve([-2,1,0],[-2,3])
solve([1,-4],[0,0.5])
```

### Hints
- Save the output of each layer as the next input.

### Editorial
Save the output of each layer as the next input.

```python
def solve(x, weights):
    for w in weights:
        x = [v+max(0,w*v) for v in x]
    return x
```

## Track momentum
id: momentum_path
difficulty: medium
minutes: 9
concepts: Track momentum

Begin with velocity zero. For each gradient g set velocity to decay times the previous velocity plus g, then subtract rate times velocity from the parameter. Return the parameter after every update.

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
solve(0,[],1,0)
solve(1,[1,-2,4],0.5,0)
solve(2,[1,1,1],0.1,0.9)
```

### Hints
- Both state variables must survive between updates.

### Editorial
Both state variables must survive between updates.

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

Rows are examples. Given input matrix x and derivatives with respect to the output of xW + b, return the gradient matrix for W summed over examples. Use NumPy.

### Starter
```python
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
solve([[0]],[[3,2]])
solve([[1,-1]],[[3,-2]])
solve([[2],[3]],[[1,2],[3,4]])
```

### Hints
- Each weight accumulates input times output derivative over the batch.

### Editorial
Each weight accumulates input times output derivative over the batch.

```python
def solve(x, upstream):
    import numpy as np
    return (np.asarray(x).T @ np.asarray(upstream)).tolist()
```

## Stable log normalizer
id: stable_logsum
difficulty: medium
minutes: 9
concepts: Stable log normalizer

Return the natural logarithm of the sum of exponentials of the nonempty list of finite logits. Values can be as large as 1000 in magnitude.

### Starter
```python
def solve(xs):
    pass
```

### Solution
```python
def solve(xs):
    import math
    m = max(xs)
    return m + math.log(sum(math.exp(x-m) for x in xs))
```

### Tests
```python
solve([1000]) == 1000
solve([1000,1000])
solve([-1000,-999,-998])
solve([0,1,-1])
```

### Hints
- Subtract the maximum before exponentiating and add it back after taking the logarithm.

### Editorial
Subtract the maximum before exponentiating and add it back after taking the logarithm.

```python
def solve(xs):
    import math
    m = max(xs)
    return m + math.log(sum(math.exp(x-m) for x in xs))
```

## A running average
id: norm_switch
difficulty: medium
minutes: 3
concepts: A running average

Which PyTorch layer normally uses saved running statistics at evaluation and minibatch statistics in training?

### Choices
- [x] BatchNorm1d with tracking
- [ ] ReLU
- [ ] Linear
- [ ] Dropout
- [ ] Flatten

### Hints
- Look for statistics that track batches over time.

### Explanation
BatchNorm with tracking enabled estimates running moments while training.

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
The local slope is zero, so every example contributes zero through this unit.

## Residual derivative
id: skip_flow
difficulty: medium
minutes: 3
concepts: Residual derivative

At a point where the derivative of a scalar branch F is zero, what is the derivative of x + F(x)?

### Choices
- [ ] Zero
- [ ] Undefined
- [ ] F(x)
- [x] One
- [ ] x

### Hints
- Differentiate the identity path too.

### Explanation
The derivative of x is one, and the branch adds zero.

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

## Sum over a residual block
id: extra_6_sum_over_a_residual_block
difficulty: hard
minutes: 6
concepts: Deep learning, Sum over a residual block
match: text
placeholder: Three digits, e.g. 007

Define h = x + 2 × ReLU(3x − 1). Let L = h²/2. At x = 2 find dL/dx. Enter three digits.

### Answer
- 084

### Hints
- Include both paths to h.

### Explanation
Include both paths to h. Its value is 12 and its slope is 7, giving 84.

## Shared versus separate weights
id: extra_6_shared_versus_separate_weights
difficulty: hard
minutes: 6
concepts: Deep learning, Shared versus separate weights
match: text
placeholder: Three digits, e.g. 007

An encoder maps width 12 to 5. A decoder uses the transpose of the encoder matrix. Both layers have independent biases. How many unique trainable scalars exist? Enter three digits.

### Answer
- 077

### Hints
- Count the shared matrix only once.

### Explanation
Count the shared matrix only once. Add 60 weights, five encoder biases and twelve decoder biases.

## A dead second layer
id: extra_6_a_dead_second_layer
difficulty: hard
minutes: 6
concepts: Deep learning, A dead second layer
match: text
placeholder: Three digits, e.g. 007

Let h = ReLU(2x+1), z = ReLU(3−h), and p = h + 4z. At x = 3, what is dp/dx? Enter three digits.

### Answer
- 002

### Hints
- Check each gate after the forward pass.

### Explanation
Check each gate after the forward pass. The hidden value is 7, so z is locally constant and only h contributes.

## Compare dropout masks
id: extra_6_compare_dropout_masks
difficulty: hard
minutes: 6
concepts: Deep learning, Compare dropout masks
match: text
placeholder: Three digits, e.g. 007

Two activations each equal 2. A single shared mask drops both together half the time. Inverted scaling doubles each survivor. What is the variance of their sum? Enter three digits.

### Answer
- 016

### Hints
- Enumerate the possible sums.

### Explanation
Enumerate the possible sums. Zero and 8 are equally likely, each four units from the mean.

## Use smoothed labels
id: extra_6_use_smoothed_labels
difficulty: hard
minutes: 6
concepts: Deep learning, Use smoothed labels
match: text
placeholder: Three digits, e.g. 007

For four classes, mix a one-hot label with a uniform distribution using weights 0.8 and 0.2. At equal logits, what is 100 times the absolute cross-entropy gradient on the target logit? Enter three digits.

### Answer
- 060

### Hints
- Compute the target probability before subtracting.

### Explanation
Compute the target probability before subtracting. Its smoothed value is 0.85 while the model gives 0.25.

## Unroll a recurrence
id: extra_6_unroll_a_recurrence
difficulty: hard
minutes: 6
concepts: Deep learning, Unroll a recurrence
match: text
placeholder: Three digits, e.g. 007

Starting at h₀ = 1, use hₜ = w × hₜ₋₁ + 1 three times. At w = 2, find the derivative of h₃ with respect to w. Enter three digits.

### Answer
- 017

### Hints
- Expand the recurrence.

### Explanation
Expand the recurrence. The cubic w³ + w² + w + 1 has derivative 3w² + 2w + 1.

## Pass through a bottleneck
id: transfer_6_pass_through_a_bottleneck
difficulty: hard
minutes: 6
concepts: Deep learning, Pass through a bottleneck
match: text
placeholder: Three digits, e.g. 007

Compress a 30-by-20 weight matrix into a 30-by-r matrix times an r-by-20 matrix. Ignoring biases, what is the largest integer r giving a strict reduction in parameter count? Enter three digits.

### Answer
- 011

### Hints
- Compare the sum of the factor sizes with the original.

### Explanation
Compare the sum of the factor sizes with the original. The inequality 50r < 600 excludes r = 12.

## Finale · Distill a model
id: finale_6_distill_a_model
difficulty: hard
minutes: 6
concepts: Deep learning, Finale · Distill a model
match: text
placeholder: Three digits, e.g. 007

A teacher predicts probabilities (0.7, 0.2, 0.1). A student predicts (0.3, 0.4, 0.3). The loss is cross-entropy against the teacher. Its logit gradient is student minus teacher. What is 100 times the squared gradient norm? Enter three digits.

### Answer
- 024

### Hints
- Subtract corresponding entries before squaring.

### Explanation
Subtract corresponding entries before squaring. The differences −0.4, 0.2 and 0.2 have squared sum 0.24.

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

## Count an RGB patch
id: extra_7_count_an_rgb_patch
difficulty: easy
minutes: 2
concepts: CNNs, Count an RGB patch
match: text
placeholder: Three digits, e.g. 007

How many scalar channel values are in a 4 × 4 RGB patch? Enter three digits.

### Answer
- 048

### Hints
- Allow three values per location.

### Explanation
Allow three values per location. Multiply 16 by three.

## Choose a maximum
id: extra_7_choose_a_maximum
difficulty: easy
minutes: 2
concepts: CNNs, Choose a maximum
match: text
placeholder: Three digits, e.g. 007

Max pooling covers the four values [−8, −1, −3, −5] without a preceding activation. What is the absolute value of its output? Enter three digits.

### Answer
- 001

### Hints
- Choose the largest signed value first.

### Explanation
Choose the largest signed value first. It is −1, with magnitude 1.

## Average a patch
id: extra_7_average_a_patch
difficulty: easy
minutes: 2
concepts: CNNs, Average a patch
match: text
placeholder: Three digits, e.g. 007

Average pooling covers [3, 5, 7, 9]. What is the output? Enter three digits.

### Answer
- 006

### Hints
- Sum the four entries and divide by four.

### Explanation
Sum the four entries and divide by four. The total is 24.

## Pad a square
id: extra_7_pad_a_square
difficulty: easy
minutes: 2
concepts: CNNs, Pad a square
match: text
placeholder: Three digits, e.g. 007

A 10 × 10 image gets two rows or columns of zeros on each side. What is its new width? Enter three digits.

### Answer
- 014

### Hints
- Padding is added on both ends.

### Explanation
Padding is added on both ends. Add four columns to ten.

## Compute a valid width
id: extra_7_compute_a_valid_width
difficulty: easy
minutes: 2
concepts: CNNs, Compute a valid width
match: text
placeholder: Three digits, e.g. 007

A width-five kernel slides with stride one over a width-13 signal without padding. How many starts fit? Enter three digits.

### Answer
- 009

### Hints
- The final start is index 8.

### Explanation
The final start is index 8. Count positions from zero through eight.

## Apply a tiny filter
id: extra_7_apply_a_tiny_filter
difficulty: easy
minutes: 2
concepts: CNNs, Apply a tiny filter
match: text
placeholder: Three digits, e.g. 007

An image patch is [[1, 2], [3, 4]]. Multiply matching entries by [[1, 0], [0, 2]] and sum. What is the result? Enter three digits.

### Answer
- 009

### Hints
- Only diagonal positions contribute.

### Explanation
Only diagonal positions contribute. The sum is 1 + 8.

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

## Count padded values
id: extra_7_count_padded_values
difficulty: medium
minutes: 3
concepts: CNNs, Count padded values
match: text
placeholder: Three digits, e.g. 007

A 6 × 8 single-channel image is padded by one on every side. How many new scalar positions are added? Enter three digits.

### Answer
- 032

### Hints
- Subtract the original area from the padded area.

### Explanation
Subtract the original area from the padded area. Compute 8 × 10 − 6 × 8.

## Set the stride
id: extra_7_set_the_stride
difficulty: medium
minutes: 3
concepts: CNNs, Set the stride
match: text
placeholder: Three digits, e.g. 007

A length-17 signal passes through a size-five filter without padding. Which positive integer stride yields exactly seven outputs? Enter three digits.

### Answer
- 002

### Hints
- Match the last complete window to the boundary.

### Explanation
Match the last complete window to the boundary. Starts 0 through 12 in steps of two give seven positions.

## Preserve spatial size
id: extra_7_preserve_spatial_size
difficulty: medium
minutes: 3
concepts: CNNs, Preserve spatial size
match: text
placeholder: Three digits, e.g. 007

A 7 × 7 kernel uses unit stride and dilation one. What symmetric padding per side keeps a 21 × 21 image the same size? Enter three digits.

### Answer
- 003

### Hints
- Split the lost width evenly.

### Explanation
Split the lost width evenly. Six lost positions need three on each side.

## Count a pointwise layer
id: extra_7_count_a_pointwise_layer
difficulty: medium
minutes: 3
concepts: CNNs, Count a pointwise layer
match: text
placeholder: Three digits, e.g. 007

A 1 × 1 convolution maps 12 input channels to seven output channels with bias. How many parameters does it have? Enter three digits.

### Answer
- 091

### Hints
- Each output mixes all input channels.

### Explanation
Each output mixes all input channels. There are 12 weights and one bias per output.

## Track two filters
id: extra_7_track_two_filters
difficulty: medium
minutes: 3
concepts: CNNs, Track two filters
match: text
placeholder: Three digits, e.g. 007

A length-20 input goes through a size-three convolution at stride two followed by a size-three convolution at stride one. Both are valid with dilation one. How many outputs remain? Enter three digits.

### Answer
- 007

### Hints
- Apply the size formula twice.

### Explanation
Apply the size formula twice. The first layer gives 9 positions and the second gives 7.

## Dilate a filter
id: extra_7_dilate_a_filter
difficulty: medium
minutes: 3
concepts: CNNs, Dilate a filter
match: text
placeholder: Three digits, e.g. 007

A one-dimensional kernel has five taps with dilation three. What is the distance from the first tapped index to the last, plus one? Enter three digits.

### Answer
- 013

### Hints
- Count gaps between taps.

### Explanation
Count gaps between taps. Four gaps of length three span 12 steps, or 13 positions.

## Pool an odd edge
id: extra_7_pool_an_odd_edge
difficulty: medium
minutes: 3
concepts: CNNs, Pool an odd edge
match: text
placeholder: Three digits, e.g. 007

A 7 × 9 map uses a 2 × 2 pooling window and stride two. Ignore partial windows. How many original positions go unused? Enter three digits.

### Answer
- 015

### Hints
- Find the fully covered rectangle.

### Explanation
Find the fully covered rectangle. Only 6 × 8 of the original 63 positions are covered.

## Global average pooling
id: extra_7_global_average_pooling
difficulty: medium
minutes: 3
concepts: CNNs, Global average pooling
match: text
placeholder: Three digits, e.g. 007

A batch of five examples with eight 6 × 6 maps each is globally averaged over space. How many scalar outputs remain across the batch? Enter three digits.

### Answer
- 040

### Hints
- Collapse only the spatial dimensions.

### Explanation
Collapse only the spatial dimensions. Five groups of eight values remain.

## Reverse a kernel
id: extra_7_reverse_a_kernel
difficulty: medium
minutes: 3
concepts: CNNs, Reverse a kernel
match: text
placeholder: Three digits, e.g. 007

A 1D layer uses cross-correlation on [2, 1, 5] with weights [1, 2, 3]. What is the absolute difference between that result and the result with reversed weights? Enter three digits.

### Answer
- 006

### Hints
- Compute both dot products.

### Explanation
Compute both dot products. The forward order gives 19 and the reversed order gives 13.

## Count pooling overlaps
id: extra_7_count_pooling_overlaps
difficulty: medium
minutes: 3
concepts: CNNs, Count pooling overlaps
match: text
placeholder: Three digits, e.g. 007

On a 5 × 5 map, use all complete 3 × 3 windows with stride one. How many windows contain the center pixel? Enter three digits.

### Answer
- 009

### Hints
- Along either axis all three starts include the center.

### Explanation
Along either axis all three starts include the center. Multiply three by three.

## Build a classifier head
id: extra_7_build_a_classifier_head
difficulty: medium
minutes: 3
concepts: CNNs, Build a classifier head
match: text
placeholder: Three digits, e.g. 007

After pooling, an image has six maps of size 3 × 3. Flatten them and connect to four logits with biases. Count trainable parameters in this head. Enter three digits.

### Answer
- 220

### Hints
- Count inputs per logit.

### Explanation
Count inputs per logit. Each of the four outputs needs 54 weights and a bias.

## Detect horizontal changes
id: edge_map
difficulty: medium
minutes: 10
concepts: Detect horizontal changes

Apply the horizontal filter [-1, 0, 1] as valid cross-correlation at stride one to each row of the image. Each row has at least three entries. Return the response grid.

### Starter
```python
def solve(image):
    pass
```

### Solution
```python
def solve(image):
    return [[c-a for a,c in zip(row,row[2:])] for row in image]
```

### Tests
```python
solve([[1,5,3,2]]) == [[2,-3]]
solve([[0,0,0],[2,-3,1]])
solve([[4,2,8,5,3]])
solve([[-1,0,1]])
```

### Hints
- At each start subtract the left value from the one two places later.

### Editorial
At each start subtract the left value from the one two places later.

```python
def solve(image):
    return [[c-a for a,c in zip(row,row[2:])] for row in image]
```

## Pool odd edges
id: maxpool_grid
difficulty: medium
minutes: 10
concepts: Pool odd edges

For a rectangular image at least 2 by 2, return non-overlapping 2 by 2 maximum pools from the top left. Drop incomplete windows.

### Starter
```python
def solve(image):
    pass
```

### Solution
```python
def solve(image):
    return [[max(image[r][c:c+2]+image[r+1][c:c+2]) for c in range(0,len(image[0])-1,2)] for r in range(0,len(image)-1,2)]
```

### Tests
```python
solve([[1,2,99],[3,4,99]]) == [[4]]
solve([[-3,-1],[-4,-2]])
solve([[1,2,3,4],[8,6,2,1],[99,99,99,99]])
solve([[0,0],[1,1],[2,2],[3,3]])
```

### Hints
- Step by two and stop before a lone bottom row or right column.

### Editorial
Step by two and stop before a lone bottom row or right column.

```python
def solve(image):
    return [[max(image[r][c:c+2]+image[r+1][c:c+2]) for c in range(0,len(image[0])-1,2)] for r in range(0,len(image)-1,2)]
```

## Dilated cross-correlation
id: dilated_corr
difficulty: medium
minutes: 10
concepts: Dilated cross-correlation

Return the valid stride-one cross-correlation of a signal x with nonempty filter k. Tap j reads position start + j times dilation. Dilation is a positive integer. Return an empty list when the span is too large.

### Starter
```python
def solve(x, k, dilation):
    pass
```

### Solution
```python
def solve(x, k, dilation):
    span = (len(k)-1)*dilation
    return [sum(v*x[i+j*dilation] for j,v in enumerate(k)) for i in range(len(x)-span)]
```

### Tests
```python
solve([1,2,3,4],[1,-1],2) == [-2,-2]
solve([1],[1,1],1)
solve([4,-1],[3],2)
solve([2,3,5,7,11],[1,2,3],2)
```

### Hints
- The distance between first and last taps is dilation times the number of gaps.

### Editorial
The distance between first and last taps is dilation times the number of gaps.

```python
def solve(x, k, dilation):
    span = (len(k)-1)*dilation
    return [sum(v*x[i+j*dilation] for j,v in enumerate(k)) for i in range(len(x)-span)]
```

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

## Track effective spacing
id: extra_7_track_effective_spacing
difficulty: hard
minutes: 6
concepts: CNNs, Track effective spacing
match: text
placeholder: Three digits, e.g. 007

Three successive layers have kernel sizes 3, 2 and 3, strides 2, 2 and 1, and unit dilation. What is the nominal receptive field width of a final output? Enter three digits.

### Answer
- 013

### Hints
- Scale each new gap by the preceding strides.

### Explanation
Scale each new gap by the preceding strides. The width grows from 1 to 3, then 5, then 13.

## Find a missing pixel
id: extra_7_find_a_missing_pixel
difficulty: hard
minutes: 6
concepts: CNNs, Find a missing pixel
match: text
placeholder: Three digits, e.g. 007

A valid size-three filter with dilation two is followed by a valid size-two filter with dilation four. Both strides are one. How many distinct input positions can influence the first final output? Enter three digits.

### Answer
- 005

### Hints
- List actual taps instead of the span.

### Explanation
List actual taps instead of the span. The sets {0, 2, 4} and {4, 6, 8} overlap at 4.

## Count grouped weights
id: extra_7_count_grouped_weights
difficulty: hard
minutes: 6
concepts: CNNs, Count grouped weights
match: text
placeholder: Three digits, e.g. 007

A 3 × 3 convolution has 12 inputs, 16 outputs, four equal groups and biases. How many parameters does it learn? Enter three digits.

### Answer
- 448

### Hints
- Each output sees only three inputs.

### Explanation
Each output sees only three inputs. Sixteen filters with 27 weights and one bias each give 448.

## Separate spatial mixing
id: extra_7_separate_spatial_mixing
difficulty: hard
minutes: 6
concepts: CNNs, Separate spatial mixing
match: text
placeholder: Three digits, e.g. 007

Use one 3 × 3 filter per input channel on an eight-channel image, then mix channels with 12 pointwise filters. Without biases, how many weights are saved compared with a standard 3 × 3 layer mapping eight channels to twelve? Enter three digits.

### Answer
- 696

### Hints
- Subtract both factor costs.

### Explanation
Subtract both factor costs. A full layer needs 864 parameters versus 72 + 96 = 168.

## Backpropagate a pool
id: extra_7_backpropagate_a_pool
difficulty: hard
minutes: 6
concepts: CNNs, Backpropagate a pool
match: text
placeholder: Three digits, e.g. 007

A length-five signal [1, 4, 2, 3, 0] uses max pooling of width three and stride one. The loss weights the outputs by [2, 5, 3]. What is the squared norm of the input gradient? Enter three digits.

### Answer
- 058

### Hints
- Accumulate contributions where the same maximum wins.

### Explanation
Accumulate contributions where the same maximum wins. The gradients at indices 1 and 3 are 7 and 3.

## Audit stride ambiguity
id: extra_7_audit_stride_ambiguity
difficulty: hard
minutes: 6
concepts: CNNs, Audit stride ambiguity
match: text
placeholder: Three digits, e.g. 007

A valid size-four convolution with stride three produces five positions. What is the sum of all possible positive integer input lengths? Enter three digits.

### Answer
- 051

### Hints
- Use both floor bounds.

### Explanation
Use both floor bounds. The possible lengths are 16, 17 and 18.

## Count border contributions
id: transfer_7_count_border_contributions
difficulty: hard
minutes: 6
concepts: CNNs, Count border contributions
match: text
placeholder: Three digits, e.g. 007

A 4 × 4 image is convolved with a 3 × 3 filter at unit stride with padding one. Count all multiplications involving real pixels, ignoring padded zeros. Enter three digits.

### Answer
- 100

### Hints
- Count valid taps along one axis first.

### Explanation
Count valid taps along one axis first. The counts 2, 3, 3 and 2 sum to 10, so the two-dimensional total is 100.

## Finale · Budget a CNN
id: finale_7_budget_a_cnn
difficulty: hard
minutes: 6
concepts: CNNs, Finale · Budget a CNN
match: text
placeholder: Three digits, e.g. 007

An RGB image passes through six 3 × 3 filters with biases. After global averaging, a dense layer maps six numbers to four classes with biases. What is the largest number of extra hidden units a separate 1-input, 1-output dense branch can afford within 250 total parameters? The branch has one hidden layer and every layer uses biases. Enter three digits.

### Answer
- 017

### Hints
- The convolution and classifier use 168 + 28 parameters.

### Explanation
The convolution and classifier use 168 + 28 parameters. A branch of width h needs 3h + 1 more. Solve 197 + 3h ≤ 250.
