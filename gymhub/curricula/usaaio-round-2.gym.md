---
id: usaaio-round-2
title: USAAIO Round 2 prep
publish: upload
langs: python
gpu: false
order: 10
prerequisites: usaaio-round-1
levels: Basics, Advanced, Expert
---

Start with a diagram, predict what changes, then implement the idea. Basics explains the math. Advanced tests speed and accuracy. Expert asks you to defend a design or catch a failure. Review [Round 1](#/gym/usaaio-round-1) for Python, NumPy, calculus and CNN foundations.

Try [Find my starting point](#/gym/usaaio-round-2/diagnostic/start) before practicing. Save the [timed mock](#/gym/usaaio-round-2/diagnostic/mock) for a fresh attempt. Its questions and coding tasks also appear in Advanced.

The [2027 format](https://www.usaaio.org/usa-na-aio/2027) covers the [full syllabus](https://www.usaaio.org/usa-na-aio/syllabus). This independent practice course grades small examples on CPU. For larger experiments, [download the PyTorch notebook](/static/usaaio-round-2.ipynb) and open it in [Colab](https://colab.research.google.com/). Choose a GPU runtime if available. Use synthetic data and compare your CPU and GPU results.

# Responsible experiments and Colab
Design an experiment with a reproducible result.

## Can we trust this score?
id: audit
difficulty: easy
minutes: 6
concepts: Responsible experiments and Colab, Can we trust this score?

A binary classifier predicts the negative class for all 100 examples. There are 95 negatives and 5 positives. Its accuracy is 95%. How many positive examples does it detect?

<figure class="diagram">
<svg role="img" aria-label="95 negatives,5 positives,0 detected" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">95 negatives</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">5 positives</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">0 detected</text>
</svg>
<figcaption>Accuracy is 95%, but all five positive examples are false negatives.</figcaption>
</figure>

Count the positive cases first. **Recall** is the fraction you found out of all real positives. Here it is $0/5=0$. **Precision** asks how many flags were real. With no flags its denominator is zero. Report that explicitly.

**Predict before reading on.** If a new rule only adds false alarms, which metric falls?

<details><summary>Check your reasoning</summary>

Precision falls when there were already true positives. Recall stays fixed because no real positive changed status.

</details>

#### Go deeper

Compare a second rule that catches four of the five and raises six false alarms. Recall is 80% and precision is 40%. A human can review the ten flags. Before deployment, compare misses by group, protect private records and offer a way to challenge a decision.

## Restart the notebook and prove it
id: repeat
difficulty: easy
minutes: 6
concepts: Responsible experiments and Colab, Restart the notebook and prove it

A notebook reports 99% accuracy, then 61% after a restart. The first run reused a variable from a different data split. How would you detect this dependency?

<figure class="diagram">
<svg role="img" aria-label="Split by ID,Fit on train,Test once" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Split by ID</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Fit on train</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Test once</text>
</svg>
<figcaption>Use the validation split to choose a model. Reserve the test split for the final claim.</figcaption>
</figure>

Give every independent person one split. Fit scaling and imputation on training rows only. In pandas, check `set(train.id).isdisjoint(test.id)`. Select hyperparameters on validation data. Test only once the recipe is fixed.

**Predict before reading on.** A dataset has ten photos per person. Why can random image splitting overstate accuracy?

<details><summary>Check your reasoning</summary>

The same face can appear on both sides. The score then measures recognition of familiar people.

</details>

#### Go deeper

In a Colab text cell, write `$\bar{x}=\frac{1}{n}\sum_i x_i$`. Put Python in a code cell. Save the split IDs privately, software versions and seed. Restart and run all cells in order. A seed alone cannot fix leakage or guarantee identical GPU arithmetic.

## Flagged cases
id: check_1
difficulty: easy
minutes: 2
concepts: Responsible experiments and Colab, Flagged cases
match: text
placeholder: Three digits, e.g. 007

A filter flags 12 requests. Nine are real. What is precision as a percentage? Enter three digits.

### Answer
- 075

### Hints
- Divide true flags by all flags.

### Explanation
9/12 is 0.75.

## Independent units
id: drill_1_1
difficulty: easy
minutes: 2
concepts: Responsible experiments and Colab, Independent units
match: text
placeholder: Three digits, e.g. 007

There are 15 students with 12 rows each. How many independent student IDs can you assign to folds? Enter three digits.

### Answer
- 015

### Hints
- Count people, even if each contributes many rows.

### Explanation
Count people, even if each contributes many rows. That gives 15 independent people.

## Holdout size
id: drill_1_2
difficulty: easy
minutes: 2
concepts: Responsible experiments and Colab, Holdout size
match: text
placeholder: Three digits, e.g. 007

A held-out set contains one fifth of 350 records. How many records are held out? Enter three digits.

### Answer
- 070

### Hints
- Divide the total into five equal parts.

### Explanation
Divide the total into five equal parts. Calculate `350/5` to get 70.

## Base rate
id: drill_1_3
difficulty: easy
minutes: 2
concepts: Responsible experiments and Colab, Base rate
match: text
placeholder: Three digits, e.g. 007

A rare label occurs 18 times among 300 cases. What percent of cases carry it? Enter three digits.

### Answer
- 006

### Hints
- Divide occurrences by the total.

### Explanation
Divide occurrences by the total. Calculate `100*18/300` to get 6.

## Unwanted flags
id: drill_1_4
difficulty: easy
minutes: 2
concepts: Responsible experiments and Colab, Unwanted flags
match: text
placeholder: Three digits, e.g. 007

A rule marks 46 examples, including 31 true positives. Count its false positives. Enter three digits.

### Answer
- 015

### Hints
- Separate the flags by true label.

### Explanation
Separate the flags by true label. Calculate `46-31` to get 15.

## Duplicate rows
id: drill_1_5
difficulty: easy
minutes: 2
concepts: Responsible experiments and Colab, Duplicate rows
match: text
placeholder: Three digits, e.g. 007

Two lists contain 44 and 35 unique IDs respectively, with 9 shared. How many distinct IDs are in their union? Enter three digits.

### Answer
- 070

### Hints
- The shared IDs were counted twice.

### Explanation
The shared IDs were counted twice. Calculate `44+35-9` to get 70.

## Render an estimator
id: investigate_1_1
difficulty: easy
minutes: 5
concepts: Responsible experiments and Colab, Render an estimator

In Colab, complete this experiment. Typeset a mean with an indexed sum and a fraction. Verify it for 2, 3 and 7.

### Checklist
- I saved my predictions before running the experiment.
- My rendered formula and Python both give 4.
- I explained the result and one limitation in a text cell.

### Hints
- Use braces around the lower and upper limits.

## Clean a tiny table
id: investigate_1_2
difficulty: easy
minutes: 5
concepts: Responsible experiments and Colab, Clean a tiny table

In Colab, complete this experiment. Create a pandas table with one duplicate and one missing age. Count both problems.

### Checklist
- I saved my predictions before running the experiment.
- I showed the counts before changing rows.
- I explained the result and one limitation in a text cell.

### Hints
- Use duplicated and isna separately.

## Unequal misses
id: speed_1_1
difficulty: medium
minutes: 3
concepts: Responsible experiments and Colab, Unequal misses
match: text
placeholder: Three digits, e.g. 007

Group A has 8 misses among 40 positives. Group B has 6 misses among 60 positives. Give the absolute gap in miss rates in percentage points. Enter three digits.

### Answer
- 010

### Hints
- Use real positives in each denominator.

### Explanation
The rates are 20% and 10%. Their gap is 10 points.

## Avoid test leakage
id: speed_1_2
difficulty: medium
minutes: 3
concepts: Responsible experiments and Colab, Avoid test leakage

Which operation is safe before evaluating the final model?

### Choices
- [ ] Scale on all rows
- [ ] Select a threshold on test labels
- [x] Impute test gaps with the training median
- [ ] Tune on test accuracy
- [ ] Split augmented copies independently

### Hints
- Keep held-out outcomes away from all tuning decisions.

### Explanation
The training median can be reused on unseen rows without learning anything from them.

## Weighted evaluation
id: speed_1_3
difficulty: medium
minutes: 3
concepts: Responsible experiments and Colab, Weighted evaluation
match: text
placeholder: Three digits, e.g. 007

Two equally important sites report 92 correct of 100 and 12 correct of 20. Give the macro accuracy as a whole percent. Enter three digits.

### Answer
- 076

### Hints
- Give sites equal weight.

### Explanation
The site percentages are 92 and 60. Their mean is 76.

## Audit recall by group
id: group_hits
difficulty: medium
minutes: 8
concepts: Responsible experiments and Colab, Audit recall by group

The three equally long integer lists contain group IDs (0 or 1), binary truth and binary predictions. Return the two recalls in group order. Use zero for a group with no positives.

### Starter
```python
def solve(groups, labels, flags):
    pass
```

### Solution
```python
def solve(groups, labels, flags):
    totals = [0, 0]
    hits = [0, 0]
    for g, y, flag in zip(groups, labels, flags):
        totals[g] += y
        hits[g] += y * flag
    return [h / n if n else 0 for h, n in zip(hits, totals)]
```

### Tests
```python
solve([0,1,1],[1,1,1],[1,0,1]) == [1,0.5]
solve([],[],[]) == [0,0]
solve([1,0,1],[0,0,1],[1,1,0]) == [0,0]
solve([1,0,1,0],[1,1,1,1],[1,0,1,1]) == [0.5,1]
```

### Hints
- Filter by the true label before counting flags.

### Editorial
Filter by the true label before counting flags. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(groups, labels, flags):
    totals = [0, 0]
    hits = [0, 0]
    for g, y, flag in zip(groups, labels, flags):
        totals[g] += y
        hits[g] += y * flag
    return [h / n if n else 0 for h, n in zip(hits, totals)]
```

## Weighted site score
id: drill_1_6
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Weighted site score
match: text
placeholder: Three digits, e.g. 007

Site A gets 80% of 50 correct. Site B gets 60% of 150 correct. What is the pooled percentage? Enter three digits.

### Answer
- 065

### Hints
- Pool correct counts before dividing.

### Explanation
Pool correct counts before dividing. Calculate `100*(0.8*50+0.6*150)/200` to get 65.

## Balanced accuracy
id: drill_1_7
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Balanced accuracy
match: text
placeholder: Three digits, e.g. 007

Sensitivity is 90%. Of 80 negatives, 56 are correctly rejected. Give balanced accuracy in percent. Enter three digits.

### Answer
- 080

### Hints
- Average sensitivity and specificity.

### Explanation
Average sensitivity and specificity. Calculate `(90+100*56/80)/2` to get 80.

## Error costs
id: drill_1_8
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Error costs
match: text
placeholder: Three digits, e.g. 007

One missed case costs 8 units and one false flag costs 3. Calculate cost with 7 misses and 13 false flags. Enter three digits.

### Answer
- 095

### Hints
- Multiply each type of mistake by its own cost.

### Explanation
Multiply each type of mistake by its own cost. Calculate `7*8+13*3` to get 95.

## Precision target
id: drill_1_9
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Precision target
match: text
placeholder: Three digits, e.g. 007

A system has 32 hits. At most how many false flags can it tolerate for precision at least 80%? Enter three digits.

### Answer
- 008

### Hints
- Find the largest total flag count first.

### Explanation
Find the largest total flag count first. Calculate `32/0.8-32` to get 8.

## Fold bookkeeping
id: drill_1_10
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Fold bookkeeping
match: text
placeholder: Three digits, e.g. 007

With 240 rows, six equal folds and three full repetitions of cross-validation, how often in total is a particular row used for training? Enter three digits.

### Answer
- 015

### Hints
- In each repetition exactly one fold holds the row out.

### Explanation
In each repetition exactly one fold holds the row out. Calculate `3*(6-1)` to get 15.

## Review capacity
id: drill_1_11
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Review capacity
match: text
placeholder: Three digits, e.g. 007

A reviewer can process 75 decisions. A threshold flags 15% of 600. How many flags exceed capacity? Enter three digits.

### Answer
- 015

### Hints
- Convert the rate to a count.

### Explanation
Convert the rate to a count. Calculate `0.15*600-75` to get 15.

## Calibration bins
id: drill_1_12
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Calibration bins
match: text
placeholder: Three digits, e.g. 007

Among 60 cases assigned probability 0.7, only 30 are positive. Give the absolute calibration gap in percentage points. Enter three digits.

### Answer
- 020

### Hints
- Compare predicted and observed rates.

### Explanation
Compare predicted and observed rates. Calculate `70-100*30/60` to get 20.

## Remove a proxy
id: drill_1_13
difficulty: medium
minutes: 4
concepts: Responsible experiments and Colab, Remove a proxy
match: text
placeholder: Three digits, e.g. 007

A table starts with 20 columns including a label, an ID and two location proxies. Remove those four, then replace one remaining feature with six indicators. Find the width. Enter three digits.

### Answer
- 021

### Hints
- The encoded feature itself leaves the table.

### Explanation
The encoded feature itself leaves the table. Calculate `20-4-1+6` to get 21.

## Group-safe splitting
id: investigate_1_3
difficulty: medium
minutes: 10
concepts: Responsible experiments and Colab, Group-safe splitting

In Colab, complete this experiment. Generate 12 people with three rows each. Compare a row split with a group split.

### Checklist
- I saved my predictions before running the experiment.
- I measured how many people appear on both sides.
- I explained the result and one limitation in a text cell.

### Hints
- Compare sets of IDs.

## Plot a misleading score
id: investigate_1_4
difficulty: medium
minutes: 10
concepts: Responsible experiments and Colab, Plot a misleading score

In Colab, complete this experiment. Plot a constant classifier’s accuracy and recall across five class ratios using matplotlib.

### Checklist
- I saved my predictions before running the experiment.
- I labeled both axes and explained when high accuracy hides failure.
- I explained the result and one limitation in a text cell.

### Hints
- Predict the majority class throughout.

## Calibrate by bin
id: investigate_1_5
difficulty: medium
minutes: 10
concepts: Responsible experiments and Colab, Calibrate by bin

In Colab, complete this experiment. Make ten synthetic labels and probabilities. Draw a reliability plot using two bins.

### Checklist
- I saved my predictions before running the experiment.
- I printed bin sizes and observed frequencies.
- I explained the result and one limitation in a text cell.

### Hints
- Plot the diagonal as a reference.

## Keep groups together
id: group_split
difficulty: medium
minutes: 8
concepts: Keep groups together

Return the zero-based indices of all rows whose group is absent from test_ids, preserving order.

### Starter
```python
def solve(ids, test_ids):
    pass
```

### Solution
```python
def solve(ids, test_ids):
    held = set(test_ids)
    return [i for i,g in enumerate(ids) if g not in held]
```

### Tests
```python
solve([1,2,1,3],[1]) == [1,3]
solve([],[])
solve([1,1],[1])
solve([8,2,8,1],[2,2])
```

### Hints
- Make a set for membership tests and scan the original rows once.

### Editorial
Make a set for membership tests and scan the original rows once.

```python
def solve(ids, test_ids):
    held = set(test_ids)
    return [i for i,g in enumerate(ids) if g not in held]
```

## Weighted calibration error
id: calibration_gap
difficulty: medium
minutes: 8
concepts: Weighted calibration error

Use bins equal-width intervals on [0,1]. Each bin includes its left edge, and the last includes 1. Return the count-weighted mean absolute gap between mean prediction and positive rate for aligned nonempty arrays. bins is positive.

### Starter
```python
def solve(prob, y, bins):
    pass
```

### Solution
```python
def solve(prob, y, bins):
    gaps = [0.0]*bins
    for p,t in zip(prob,y):
        gaps[min(int(p*bins),bins-1)] += p-t
    return sum(map(abs,gaps))/len(y)
```

### Tests
```python
solve([0,0.5,1],[0,0,1],2) == 0.16666666666666666
solve([0,1],[1,0],1)
solve([0.25,0.75],[1,0],4)
solve([1],[0],8)
```

### Hints
- Sum prediction minus label within each bin. Take absolute values before combining bins.

### Editorial
Sum prediction minus label within each bin. Take absolute values before combining bins.

```python
def solve(prob, y, bins):
    gaps = [0.0]*bins
    for p,t in zip(prob,y):
        gaps[min(int(p*bins),bins-1)] += p-t
    return sum(map(abs,gaps))/len(y)
```

## Worst group miss rate
id: equal_error
difficulty: medium
minutes: 8
concepts: Worst group miss rate

For binary labels and predictions, return the highest false negative rate among integer groups with at least one positive. Return zero if no such group exists.

### Starter
```python
def solve(groups, truth, pred):
    pass
```

### Solution
```python
def solve(groups, truth, pred):
    stats = {}
    for g,y,p in zip(groups,truth,pred):
        if y:
            pair = stats.setdefault(g,[0,0])
            pair[0] += 1-p
            pair[1] += 1
    return max((a/b for a,b in stats.values()),default=0)
```

### Tests
```python
solve([1,1,9],[1,1,0],[1,0,1]) == 0.5
solve([],[],[])
solve([2,3],[1,1],[0,1])
solve([0],[0],[1])
```

### Hints
- Only true positives and false negatives enter each denominator.

### Editorial
Only true positives and false negatives enter each denominator.

```python
def solve(groups, truth, pred):
    stats = {}
    for g,y,p in zip(groups,truth,pred):
        if y:
            pair = stats.setdefault(g,[0,0])
            pair[0] += 1-p
            pair[1] += 1
    return max((a/b for a,b in stats.values()),default=0)
```

## Audit incentives
id: reward_loophole
difficulty: medium
minutes: 3
concepts: Audit incentives

An automated grader rewards only the number of solved tickets. Its agent closes unresolved requests. What change directly addresses this behavior?

### Choices
- [ ] Shorten the deadline
- [ ] Increase the reward per closure
- [ ] Hide the dashboard
- [x] Require evidence of resolution and audit closures
- [ ] Remove all feedback

### Hints
- Align the recorded outcome with the intended user outcome.

### Explanation
Verified resolution makes empty closures less rewarding. Audit a sample to catch other ways to game the metric.

## A revealing subtotal
id: private_aggregate
difficulty: medium
minutes: 3
concepts: A revealing subtotal

A report hides a lone student’s score but publishes the total and all other scores. Which issue remains?

### Choices
- [ ] No issue remains
- [ ] Class imbalance
- [ ] Vanishing gradients
- [ ] Optimizer bias
- [x] Disclosure by subtraction

### Hints
- Consider subtracting visible entries from the total.

### Explanation
A reader can reconstruct the hidden value exactly from the remaining figures.

## Evaluate a new hospital
id: group_policy
difficulty: medium
minutes: 3
concepts: Evaluate a new hospital

To estimate performance at a previously unseen hospital, how should validation folds be constructed?

### Choices
- [ ] Random pixels
- [x] By hospital
- [ ] By shuffled visit rows
- [ ] By predicted score
- [ ] By file extension

### Hints
- Match the split unit to the intended generalization unit.

### Explanation
Holding out a whole site removes site-specific shortcuts from the training data for that fold.

## Fairness under a budget
id: deep_1
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Fairness under a budget
match: text
placeholder: Three digits, e.g. 007

Two groups have 30 and 50 positives. Reviewing every flag reveals 21 and 30 true cases. How many additional true cases must the second group find to match the first group’s recall, with the first group unchanged? Enter three digits.

### Answer
- 005

### Hints
- Compute the first recall, then the required second count.

### Explanation
21/30 is 70%. The second site needs 35 hits, five more than 30.

## Audit a model card
id: lab_1
difficulty: hard
minutes: 18
concepts: Responsible experiments and Colab, Audit a model card

In Colab, complete this experiment. Build two tiny confusion matrices with identical accuracy and different recall. Write a Colab model card explaining who could be missed and how to appeal.

### Checklist
- I saved my predictions before running the experiment.
- I computed both recalls and removed identifying data.
- I explained the result and one limitation in a text cell.

### Hints
- Start with ten positives and ninety negatives. Swap a false negative for a false positive.

## Base rate reversal
id: drill_1_14
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Base rate reversal
match: text
placeholder: Three digits, e.g. 007

A group has 20 positives and 180 negatives. Sensitivity is 90% and the false positive rate is 10%. What percent of flags are correct? Enter three digits.

### Answer
- 050

### Hints
- Compute true and false flags from different bases.

### Explanation
Compute true and false flags from different bases. Calculate `100*18/(18+18)` to get 50.

## Equal review rates
id: drill_1_15
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Equal review rates
match: text
placeholder: Three digits, e.g. 007

Dataset A flags 45 of 150. B flags 24 of 120. If B keeps its cases and adds flags, how many more flags give identical selection rates? Enter three digits.

### Answer
- 012

### Hints
- Apply A’s selection fraction to B.

### Explanation
Apply A’s selection fraction to B. Calculate `120*45/150-24` to get 12.

## Expected calibration error
id: drill_1_16
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Expected calibration error
match: text
placeholder: Three digits, e.g. 007

Bins of size 40 and 60 have predictions 0.9 and 0.6. Their positive counts are 32 and 24. Give the count-weighted mean absolute gap in percentage points. Enter three digits.

### Answer
- 016

### Hints
- Sum the absolute differences in expected and actual counts, then divide by total cases.

### Explanation
Sum the absolute differences in expected and actual counts, then divide by total cases. Calculate `100*(abs(36-32)+abs(36-24))/100` to get 16.

## Missing labels
id: drill_1_17
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Missing labels
match: text
placeholder: Three digits, e.g. 007

Of 120 records, 90 have labels and 63 predictions match. Report the largest possible overall accuracy in whole percent, rounded down. Enter three digits.

### Answer
- 077

### Hints
- Assume every missing label matches, then take the floor.

### Explanation
Assume every missing label matches, then take the floor. Calculate `(63+30)*100//120` to get 77.

## Challenge a reward
id: investigate_1_6
difficulty: hard
minutes: 18
concepts: Responsible experiments and Colab, Challenge a reward

In Colab, complete this experiment. Design a scoring rule that rewards speed alone. Simulate two strategies, including one that skips hard cases, then revise the rule.

### Checklist
- I saved my predictions before running the experiment.
- I compared task coverage, accuracy and time for both strategies.
- I explained the result and one limitation in a text cell.

### Hints
- Count skipped cases in the denominator.

## Protect a report
id: investigate_1_7
difficulty: hard
minutes: 18
concepts: Responsible experiments and Colab, Protect a report

In Colab, complete this experiment. Using synthetic data, create a group table with a cell of size one. Try inferring that value from totals after hiding the cell.

### Checklist
- I saved my predictions before running the experiment.
- I revised the table to prevent the inference and explained what information was lost.
- I explained the result and one limitation in a text cell.

### Hints
- Removing a single value may leave enough totals to recover it.

## Transfer to moderation
id: transfer_1_18
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Transfer to moderation
match: text
placeholder: Three digits, e.g. 007

Three moderators vote independently. Each is correct with probability 0.8. Give the probability a majority is correct per thousand decisions. Enter three digits.

### Answer
- 896

### Hints
- Add the cases of exactly two and exactly three correct votes.

### Explanation
Add the cases of exactly two and exactly three correct votes. Calculate `1000*(3*0.8**2*0.2+0.8**3)` to get 896.

## Finale · Allocate a review budget
id: finale_1_19
difficulty: hard
minutes: 7
concepts: Responsible experiments and Colab, Finale · Allocate a review budget
match: text
placeholder: Three digits, e.g. 007

There are ten high-risk cases with error probability 0.7 and twenty with probability 0.2. A perfect reviewer takes the twelve cases most likely to be wrong. Give ten times the expected remaining error count. Enter three digits.

### Answer
- 036

### Hints
- All high-risk cases and two others are reviewed.

### Explanation
All high-risk cases and two others are reviewed. Calculate `10*(20-2)*0.2` to get 36.

# Math and machine learning
Derive an estimator, compare models and test a kernel.

## From a loss to a fitted line
id: ridge
difficulty: easy
minutes: 6
concepts: Math and machine learning, From a loss to a fitted line

Fit a line $\hat y=wx$ through the origin to the points $(1,3)$ and $(2,5)$. Which slope $w$ minimizes the sum of squared errors?

<figure class="diagram">
<svg role="img" aria-label="x = 1 and 2,y = 3 and 5,w = 13 / 5" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">x = 1 and 2</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">y = 3 and 5</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">w = 13 / 5</text>
</svg>
<figcaption>The two points imply different slopes, 3 and 2.5. The fitted slope is closer to 2.5 because the second input has greater magnitude.</figcaption>
</figure>

For $L=\sum_i(wx_i-y_i)^2$, the slope of the loss is $2\sum_i x_i(wx_i-y_i)$. Set it to zero and collect terms. Then $w=\sum xy/\sum x^2=13/5$. This is a minimum since the second derivative is positive.

**Predict before reading on.** What if every input $x_i$ is zero and there is no penalty?

<details><summary>Check your reasoning</summary>

Every slope predicts zero for every point, so the loss is independent of $w$. The data cannot determine a unique slope.

</details>

#### Go deeper

Add a penalty $\lambda w^2$ and the denominator becomes $\sum x^2+\lambda$. With multiple features the same steps give $(X^T X+\lambda I)w=X^T y$. Use a linear solver. For logistic classification a sigmoid converts the score to a probability. Its cross-entropy gradient uses probability minus label.

## When is similarity a kernel?
id: kernel
difficulty: easy
minutes: 6
concepts: Math and machine learning, When is similarity a kernel?

A kernel compares two examples without writing down every feature. Can any symmetric similarity table work in a support vector machine?

<figure class="diagram">
<svg role="img" aria-label="Features F,Gram F Fᵀ,Energy ≥ 0" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Features F</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Gram F Fᵀ</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Energy ≥ 0</text>
</svg>
<figcaption>A Gram matrix collects all pairwise dot products.</figcaption>
</figure>

For any vector $v$, $v^T FF^T v=\Vert F^T v\Vert ^2$ is nonnegative. This proves positive semidefiniteness. For $K(x,z)=1+xz$, use features $(1,x)$. A nonlinear feature can turn a curved boundary into a plane in feature space.

**Predict before reading on.** Does a zero eigenvalue invalidate a kernel?

<details><summary>Check your reasoning</summary>

No. Semidefinite allows zero. Duplicate feature rows often create zero eigenvalues.

</details>

#### Go deeper

The support vector machine (SVM) dual uses dot products between training points. Replacing each with a valid kernel lets the dual optimize in the implied feature space. A symmetric matrix with diagonal 1 and off-diagonal 2 fails. Try $v=(1,-1)$ and get −2. For principal component analysis (PCA), center first and maximize projected variance along a unit vector, giving the leading covariance eigenvector.

## Feature dot product
id: check_2
difficulty: easy
minutes: 2
concepts: Math and machine learning, Feature dot product
match: text
placeholder: Three digits, e.g. 007

For a feature map (1,x,x²), find the kernel value at x=2 and z=3. Enter three digits.

### Answer
- 043

### Hints
- Multiply matching coordinates.

### Explanation
1 + 2×3 + 4×9 gives 43.

## Affine map
id: drill_2_1
difficulty: easy
minutes: 2
concepts: Math and machine learning, Affine map
match: text
placeholder: Three digits, e.g. 007

Evaluate 3x−2y+5 at x=4 and y=2. Enter three digits.

### Answer
- 013

### Hints
- Apply the bias once.

### Explanation
Apply the bias once. Calculate `3*4-2*2+5` to get 13.

## Squared distance
id: drill_2_2
difficulty: easy
minutes: 2
concepts: Math and machine learning, Squared distance
match: text
placeholder: Three digits, e.g. 007

Find the squared distance between (1,2) and (4,6). Enter three digits.

### Answer
- 025

### Hints
- Add squared coordinate differences.

### Explanation
Add squared coordinate differences. Calculate `3**2+4**2` to get 25.

## Mean centering
id: drill_2_3
difficulty: easy
minutes: 2
concepts: Math and machine learning, Mean centering
match: text
placeholder: Three digits, e.g. 007

Subtract the mean of 2, 4 and 9 from the largest entry. What remains? Enter three digits.

### Answer
- 004

### Hints
- Find the mean before transforming.

### Explanation
Find the mean before transforming. Calculate `9-(2+4+9)/3` to get 4.

## Tree depth
id: drill_2_4
difficulty: easy
minutes: 2
concepts: Math and machine learning, Tree depth
match: text
placeholder: Three digits, e.g. 007

A complete binary tree has all leaves at depth five. How many leaves are there? Enter three digits.

### Answer
- 032

### Hints
- The root has depth zero. Double at every split.

### Explanation
The root has depth zero. Double at every split. Calculate `2**5` to get 32.

## Directional change
id: drill_2_5
difficulty: easy
minutes: 2
concepts: Math and machine learning, Directional change
match: text
placeholder: Three digits, e.g. 007

For f(x,y)=x²+3y, find the x derivative at (4,7). Enter three digits.

### Answer
- 008

### Hints
- Hold y fixed.

### Explanation
Hold y fixed. Calculate `2*4` to get 8.

## Visualize a line
id: investigate_2_1
difficulty: easy
minutes: 5
concepts: Math and machine learning, Visualize a line

In Colab, complete this experiment. Plot residual segments for three observations and two candidate slopes.

### Checklist
- I saved my predictions before running the experiment.
- My plot identifies the fit with lower squared error.
- I explained the result and one limitation in a text cell.

### Hints
- Each segment is vertical at the original input.

## Trace a tree
id: investigate_2_2
difficulty: easy
minutes: 5
concepts: Math and machine learning, Trace a tree

In Colab, complete this experiment. Fit a depth-two decision tree to eight points with scikit-learn. Trace one decision by hand.

### Checklist
- I saved my predictions before running the experiment.
- My leaf agrees with the model.
- I explained the result and one limitation in a text cell.

### Hints
- Follow the feature and threshold at each node.

## Penalized slope
id: speed_2_1
difficulty: medium
minutes: 3
concepts: Math and machine learning, Penalized slope
match: text
placeholder: Three digits, e.g. 007

Fit y=wx to (1,4) and (3,12) by minimizing summed squared errors plus 10w². Find w. Enter three digits.

### Answer
- 002

### Hints
- Set the derivative to zero.

### Explanation
The numerator is 4+36 and the denominator is 1+9+10. The ratio is 2.

## Test a kernel
id: speed_2_2
difficulty: medium
minutes: 3
concepts: Math and machine learning, Test a kernel

Which two-by-two matrix cannot be a Gram matrix of real vectors?

### Choices
- [ ] Identity
- [ ] All ones
- [ ] All zeros
- [x] Diagonal 1 and off-diagonal 2
- [ ] Diagonal 2 and off-diagonal −1

### Hints
- Test the quadratic form on (1,−1).

### Explanation
The fourth gives −2. The others have nonnegative eigenvalues.

## PCA energy
id: speed_2_3
difficulty: medium
minutes: 3
concepts: Math and machine learning, PCA energy
match: text
placeholder: Three digits, e.g. 007

A covariance matrix has rows (5,3) and (3,5). What percentage of variance lies along its leading eigenvector? Enter three digits.

### Answer
- 080

### Hints
- Try vectors with equal or opposite coordinates.

### Explanation
Eigenvalues 8 and 2 sum to 10. The first explains 8/10.

## Center a Gram matrix
id: center_gram
difficulty: medium
minutes: 10
concepts: Math and machine learning, Center a Gram matrix

Given a nonempty square list of lists, subtract each row and column mean and add the original grand mean once. Return nested lists. Use NumPy.

### Starter
```python
def solve(k):
    pass
```

### Solution
```python
def solve(k):
    import numpy as np
    a = np.asarray(k, dtype=float)
    return (a - a.mean(0, keepdims=True) - a.mean(1, keepdims=True) + a.mean()).tolist()
```

### Tests
```python
solve([[1,0],[0,1]]) == [[0.5,-0.5],[-0.5,0.5]]
solve([[4]]) == [[0]]
solve([[1,2],[2,4]]) == [[0.25,-0.25],[-0.25,0.25]]
solve([[1,1,2],[1,4,3],[2,3,9]])
```

### Hints
- Keep the reduced axes so column and row means broadcast in different directions.

### Editorial
Keep the reduced axes so column and row means broadcast in different directions. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(k):
    import numpy as np
    a = np.asarray(k, dtype=float)
    return (a - a.mean(0, keepdims=True) - a.mean(1, keepdims=True) + a.mean()).tolist()
```

## Bayesian update
id: drill_2_6
difficulty: medium
minutes: 4
concepts: Math and machine learning, Bayesian update
match: text
placeholder: Three digits, e.g. 007

Two equally likely boxes have red fractions 0.8 and 0.2. A random draw is red. Give the posterior percentage for the first box. Enter three digits.

### Answer
- 080

### Hints
- Normalize the two likelihoods since priors match.

### Explanation
Normalize the two likelihoods since priors match. Calculate `100*0.8/(0.8+0.2)` to get 80.

## Nearest neighbors
id: drill_2_7
difficulty: medium
minutes: 4
concepts: Math and machine learning, Nearest neighbors
match: text
placeholder: Three digits, e.g. 007

Three nearest target values are 3, 9 and 12 at distances 1, 2 and 2. Give four times the inverse-distance weighted estimate. Enter three digits.

### Answer
- 027

### Hints
- Normalize the weights 1, 0.5, 0.5.

### Explanation
Normalize the weights 1, 0.5, 0.5. Calculate `4*(3+9/2+12/2)/2` to get 27.

## Cluster update
id: drill_2_8
difficulty: medium
minutes: 4
concepts: Math and machine learning, Cluster update
match: text
placeholder: Three digits, e.g. 007

A cluster holds 8 examples with centroid 6. Two values, 12 and 10, join it. Find the new centroid. Enter three digits.

### Answer
- 007

### Hints
- Recover the old sum from count and mean.

### Explanation
Recover the old sum from count and mean. Calculate `(8*6+12+10)/10` to get 7.

## Split impurity
id: drill_2_9
difficulty: medium
minutes: 4
concepts: Math and machine learning, Split impurity
match: text
placeholder: Three digits, e.g. 007

A node has label proportions 0.7 and 0.3. Give Gini impurity as a percentage. Enter three digits.

### Answer
- 042

### Hints
- Subtract the sum of squared proportions from one.

### Explanation
Subtract the sum of squared proportions from one. Calculate `100*(1-0.7**2-0.3**2)` to get 42.

## Eigenvalue product
id: drill_2_10
difficulty: medium
minutes: 4
concepts: Math and machine learning, Eigenvalue product
match: text
placeholder: Three digits, e.g. 007

For a two-by-two covariance matrix with diagonal 7 and 5 and off-diagonal 3, find the product of its eigenvalues. Enter three digits.

### Answer
- 026

### Hints
- Use the determinant.

### Explanation
Use the determinant. Calculate `7*5-3**2` to get 26.

## Sigmoid odds
id: drill_2_11
difficulty: medium
minutes: 4
concepts: Math and machine learning, Sigmoid odds
match: text
placeholder: Three digits, e.g. 007

A logistic model has logit ln 9. Give its positive class probability as a percentage. Enter three digits.

### Answer
- 090

### Hints
- Exponentiating a logit gives odds.

### Explanation
Exponentiating a logit gives odds. Calculate `100*9/(1+9)` to get 90.

## Variance reduction
id: drill_2_12
difficulty: medium
minutes: 4
concepts: Math and machine learning, Variance reduction
match: text
placeholder: Three digits, e.g. 007

Average nine unbiased independent estimators, each with variance 36. What is the variance of their mean? Enter three digits.

### Answer
- 004

### Hints
- Add variances then divide by the squared count.

### Explanation
Add variances then divide by the squared count. Calculate `9*36/9**2` to get 4.

## Projected descent
id: drill_2_13
difficulty: medium
minutes: 4
concepts: Math and machine learning, Projected descent
match: text
placeholder: Three digits, e.g. 007

On [0,8], minimize (x−12)². Starting at 4 with learning rate 0.5, what is the projected iterate after one step? Enter three digits.

### Answer
- 008

### Hints
- Clip the unconstrained step to the interval.

### Explanation
Clip the unconstrained step to the interval. Calculate `min(8,4-0.5*2*(4-12))` to get 8.

## K-means from scratch
id: investigate_2_3
difficulty: medium
minutes: 10
concepts: Math and machine learning, K-means from scratch

In Colab, complete this experiment. Implement two assignment and update rounds on points 0, 2, 7 and 9 with centers 0 and 2.

### Checklist
- I saved my predictions before running the experiment.
- I recorded cluster membership and squared errors after each update.
- I explained the result and one limitation in a text cell.

### Hints
- Break ties consistently and handle empty clusters.

## Cross-validate kNN
id: investigate_2_4
difficulty: medium
minutes: 10
concepts: Math and machine learning, Cross-validate kNN

In Colab, complete this experiment. Compare k=1, 3 and 5 on synthetic two-feature data with strongly different scales.

### Checklist
- I saved my predictions before running the experiment.
- I fitted a fresh scaler inside each fold and compared mean scores.
- I explained the result and one limitation in a text cell.

### Hints
- Use a pipeline to keep each validation fold unseen.

## Test a kernel numerically
id: investigate_2_5
difficulty: medium
minutes: 10
concepts: Math and machine learning, Test a kernel numerically

In Colab, complete this experiment. Construct a polynomial Gram matrix and a symmetric matrix with a negative eigenvalue.

### Checklist
- I saved my predictions before running the experiment.
- I gave an explicit vector with negative quadratic form for the invalid case.
- I explained the result and one limitation in a text cell.

### Hints
- Use the eigenvector for a negative eigenvalue.

## Solve ridge regression
id: ridge_vector
difficulty: medium
minutes: 9
concepts: Solve ridge regression

Use NumPy to solve least squares with a positive penalty times the squared weight norm. x is a nonempty design matrix and y is a vector. Use summed errors and no intercept. Return a weight vector.

### Starter
```python
def solve(x, y, penalty):
    pass
```

### Solution
```python
def solve(x, y, penalty):
    import numpy as np
    a = np.asarray(x,dtype=float)
    return np.linalg.solve(a.T@a + penalty*np.eye(a.shape[1]),a.T@y).tolist()
```

### Tests
```python
solve([[1,0],[0,1]],[4,6],1) == [2,3]
solve([[1,1],[2,2]],[2,4],2)
solve([[0],[0]],[1,3],1)
solve([[1,2,3]],[8],2)
```

### Hints
- Add the penalty to the Gram matrix diagonal, then solve the normal equations.

### Editorial
Add the penalty to the Gram matrix diagonal, then solve the normal equations.

```python
def solve(x, y, penalty):
    import numpy as np
    a = np.asarray(x,dtype=float)
    return np.linalg.solve(a.T@a + penalty*np.eye(a.shape[1]),a.T@y).tolist()
```

## Principal variance fractions
id: pca_energy
difficulty: medium
minutes: 9
concepts: Principal variance fractions

Rows are samples. Center each column and use NumPy to return fractions of total variance along principal axes, largest first, one per feature. For a constant matrix return zeros.

### Starter
```python
def solve(x):
    pass
```

### Solution
```python
def solve(x):
    import numpy as np
    a = np.array(x,dtype=float)
    a -= a.mean(axis=0)
    v = np.maximum(np.linalg.eigvalsh(a.T@a)[::-1],0)
    return (v/(v.sum() or 1)).tolist()
```

### Tests
```python
solve([[1,1],[2,2],[3,3]]) == [1,0]
solve([[2,2],[2,2]])
solve([[0,0],[1,2],[3,-1]])
solve([[3,5,2]])
```

### Hints
- Use the eigenvalues of the centered Gram matrix. A common scale cancels in the ratios.

### Editorial
Use the eigenvalues of the centered Gram matrix. A common scale cancels in the ratios.

```python
def solve(x):
    import numpy as np
    a = np.array(x,dtype=float)
    a -= a.mean(axis=0)
    v = np.maximum(np.linalg.eigvalsh(a.T@a)[::-1],0)
    return (v/(v.sum() or 1)).tolist()
```

## Kernel decision scores
id: kernel_predict
difficulty: medium
minutes: 9
concepts: Kernel decision scores

Given support vectors, signed weights and query vectors, return one decision score per query. Add the bias to the weighted sum of kernel values. Use kernel (1 + dot product) squared.

### Starter
```python
def solve(support, weights, queries, bias):
    pass
```

### Solution
```python
def solve(support, weights, queries, bias):
    def kernel(u,v):
        return (1+sum(a*b for a,b in zip(u,v)))**2
    return [bias+sum(w*kernel(s,q) for w,s in zip(weights,support)) for q in queries]
```

### Tests
```python
solve([[2]],[3],[[1],[0]],1) == [28,4]
solve([[1,2],[3,1]],[1,-1],[[2,1]],0)
solve([],[],[[1]],3)
solve([[2]],[4],[],-1)
```

### Hints
- Compute one dot product per support-query pair before squaring.

### Editorial
Compute one dot product per support-query pair before squaring.

```python
def solve(support, weights, queries, bias):
    def kernel(u,v):
        return (1+sum(a*b for a,b in zip(u,v)))**2
    return [bias+sum(w*kernel(s,q) for w,s in zip(weights,support)) for q in queries]
```

## Dual margin
id: deep_2
difficulty: hard
minutes: 7
concepts: Math and machine learning, Dual margin
match: text
placeholder: Three digits, e.g. 007

A hard-margin linear SVM in one dimension has nearest opposite-class points at −3 and 5. In canonical scaling their scores are −1 and 1. Give 100 times the absolute weight. Enter three digits.

### Answer
- 025

### Hints
- Subtract the two affine equations to eliminate the intercept.

### Explanation
The score changes by 2 over distance 8, so the slope is 0.25.

## PCA without a shortcut
id: lab_2
difficulty: hard
minutes: 18
concepts: Math and machine learning, PCA without a shortcut

In Colab, complete this experiment. Use NumPy to center a two-feature dataset, compute its covariance and project onto the leading eigenvector. Compare with scikit-learn PCA.

### Checklist
- I saved my predictions before running the experiment.
- My projections agree up to sign and I reported the explained fraction.
- I explained the result and one limitation in a text cell.

### Hints
- Use eigh for a symmetric matrix. Compare absolute correlations.

## Hoeffding sample size
id: drill_2_14
difficulty: hard
minutes: 7
concepts: Math and machine learning, Hoeffding sample size
match: text
placeholder: Three digits, e.g. 007

For independent Bernoulli samples use the bound 2 exp(−2nε²). With ε=0.1, find the smallest n making the bound at most 0.05. Use ln 40 ≈ 3.689. Enter three digits.

### Answer
- 185

### Hints
- Take logs and round the required sample count up.

### Explanation
Take logs and round the required sample count up. Calculate `ceil(3.689/(2*0.1**2))` to get 185.

## Primal constraint
id: drill_2_15
difficulty: hard
minutes: 7
concepts: Math and machine learning, Primal constraint
match: text
placeholder: Three digits, e.g. 007

Minimize x²+4y² subject to x+y=10. Find the minimum objective value. Enter three digits.

### Answer
- 080

### Hints
- Substitute y=10−x. The stationary point has x=4y.

### Explanation
Substitute y=10−x. The stationary point has x=4y. Calculate `8**2+4*2**2` to get 80.

## Bias variance and noise
id: drill_2_16
difficulty: hard
minutes: 7
concepts: Math and machine learning, Bias variance and noise
match: text
placeholder: Three digits, e.g. 007

A target mean is 10. A predictor takes values 6 and 10 equally often. Independent target noise has variance 3. Find expected squared error. Enter three digits.

### Answer
- 011

### Hints
- Add squared bias, prediction variance and noise variance.

### Explanation
Add squared bias, prediction variance and noise variance. Calculate `(8-10)**2+4+3` to get 11.

## Correlated votes
id: drill_2_17
difficulty: hard
minutes: 7
concepts: Math and machine learning, Correlated votes
match: text
placeholder: Three digits, e.g. 007

Four estimators have variance 16 and every distinct pair has covariance 4. Find variance of their average. Enter three digits.

### Answer
- 007

### Hints
- Include both orders of each pair in the variance of a sum.

### Explanation
Include both orders of each pair in the variance of a sum. Calculate `(4*16+12*4)/16` to get 7.

## Trace bias and variance
id: investigate_2_6
difficulty: hard
minutes: 18
concepts: Math and machine learning, Trace bias and variance

In Colab, complete this experiment. Fit decision trees of three depths to twenty noisy versions of the same curve. Use a fixed evaluation grid.

### Checklist
- I saved my predictions before running the experiment.
- I graphed squared bias and variance separately.
- I explained the result and one limitation in a text cell.

### Hints
- Average predictions across runs before calculating bias.

## Derive the dual
id: investigate_2_7
difficulty: hard
minutes: 18
concepts: Math and machine learning, Derive the dual

In Colab, complete this experiment. For minimizing x² subject to x≥3, derive the Lagrangian and maximize its lower bound over nonnegative multipliers.

### Checklist
- I saved my predictions before running the experiment.
- I recovered the primal optimum and checked complementary slackness.
- I explained the result and one limitation in a text cell.

### Hints
- Write the constraint as 3−x≤0 and minimize over x first.

## Transfer to polynomial features
id: transfer_2_18
difficulty: hard
minutes: 7
concepts: Math and machine learning, Transfer to polynomial features
match: text
placeholder: Three digits, e.g. 007

For a homogeneous quadratic kernel in 12 variables, how many distinct degree-two monomials are needed when symmetric cross terms are combined? Enter three digits.

### Answer
- 078

### Hints
- Count squares plus unordered pairs.

### Explanation
Count squares plus unordered pairs. Calculate `12+12*11/2` to get 78.

## Finale · Choose a projection
id: finale_2_19
difficulty: hard
minutes: 7
concepts: Math and machine learning, Finale · Choose a projection
match: text
placeholder: Three digits, e.g. 007

Centered data has covariance with diagonal 9,4,1 and zero off-diagonals. Project onto the unit vector (1,1,0)/√2. Give twice the mean squared reconstruction error summed over coordinates, using population covariance. Enter three digits.

### Answer
- 015

### Hints
- Subtract retained directional variance from total variance.

### Explanation
Subtract retained directional variance from total variance. Calculate `2*(14-(9+4)/2)` to get 15.

# PyTorch and optimization
Trace gradients through a network and debug training.

## Two paths to the same weight
id: backward
difficulty: easy
minutes: 6
concepts: PyTorch and optimization, Two paths to the same weight

A parameter appears twice in a program. Will the optimizer notice both uses? Trace $y=w^2+3w$ at $w=2$.

<figure class="diagram">
<svg role="img" aria-label="w = 2,4 + 6,y = 10" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">w = 2</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">4 + 6</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">y = 10</text>
</svg>
<figcaption>The square contributes 4 to the derivative and the linear path contributes 3.</figcaption>
</figure>

The chain rule multiplies derivatives along each path. Add the paths at a shared input. Here $dy/dw=2w+3=7$. For half squared loss with target 8, multiply by the residual 2 to get 14.

**Predict before reading on.** What gradient reaches a weight behind a strictly negative ReLU input?

<details><summary>Check your reasoning</summary>

Zero through that path. The output stays at zero under a small input change. Other paths may still contribute.

</details>

#### Go deeper

Try `w = torch.tensor(2., requires_grad=True)` and `(w*w + 3*w).backward()`. Inspect `w.grad`. Start a training step with `optimizer.zero_grad()`, compute loss, run `loss.backward()`, then `optimizer.step()`. PyTorch accumulates derivatives across backward calls until cleared.

## Why evaluation changes the answer
id: batch
difficulty: easy
minutes: 6
concepts: PyTorch and optimization, Why evaluation changes the answer

An image gets a different prediction when you change its neighbors in a batch. Check whether normalization is still using training statistics.

<figure class="diagram">
<svg role="img" aria-label="Batch 1 and 3,Mean 2,Outputs ±1" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Batch 1 and 3</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Mean 2</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Outputs ±1</text>
</svg>
<figcaption>Center each value and divide by the batch standard deviation, ignoring the small stabilizer here.</figcaption>
</figure>

For 1 and 3, the mean squared deviation is 1. Batch normalization divides centered values by $\sqrt{v+\epsilon}$ and then learns a scale and shift. With tracking enabled, evaluation uses running statistics. Layer normalization instead groups features within an example.

**Predict before reading on.** Why could two training passes disagree even with identical inputs?

<details><summary>Check your reasoning</summary>

Dropout can sample a fresh mask. For evaluation, disable training behavior and check preprocessing too.

</details>

#### Go deeper

Inverted dropout with probability 0.25 multiplies retained values by $1/0.75$ during training. That preserves the expected activation. Call `model.eval()` before measuring accuracy. Use `torch.no_grad()` separately to save memory. It does not switch layer behavior.

## Shared parameter
id: check_3
difficulty: easy
minutes: 2
concepts: PyTorch and optimization, Shared parameter
match: text
placeholder: Three digits, e.g. 007

At w=3, what is the derivative of w²+4w? Enter three digits.

### Answer
- 010

### Hints
- Differentiate each term.

### Explanation
2w + 4 evaluates to 10.

## Tensor storage
id: drill_3_1
difficulty: easy
minutes: 2
concepts: PyTorch and optimization, Tensor storage
match: text
placeholder: Three digits, e.g. 007

How many values are in a tensor of shape (3,4,5)? Enter three digits.

### Answer
- 060

### Hints
- Multiply all axis sizes.

### Explanation
Multiply all axis sizes. Calculate `3*4*5` to get 60.

## Broadcast shape
id: drill_3_2
difficulty: easy
minutes: 2
concepts: PyTorch and optimization, Broadcast shape
match: text
placeholder: Three digits, e.g. 007

Add a (4,1,3) tensor to a (1,5,3) tensor. Count result entries. Enter three digits.

### Answer
- 060

### Hints
- Choose the larger compatible length on each axis.

### Explanation
Choose the larger compatible length on each axis. Calculate `4*5*3` to get 60.

## Frozen weights
id: drill_3_3
difficulty: easy
minutes: 2
concepts: PyTorch and optimization, Frozen weights
match: text
placeholder: Three digits, e.g. 007

A layer has 42 parameters. Its six biases stay trainable and all weights are frozen. How many parameters receive updates? Enter three digits.

### Answer
- 006

### Hints
- Count only the biases.

### Explanation
Count only the biases. Calculate `6` to get 6.

## Activation gate
id: drill_3_4
difficulty: easy
minutes: 2
concepts: PyTorch and optimization, Activation gate
match: text
placeholder: Three digits, e.g. 007

Sum ReLU outputs on −3, 5, 0 and 7. Enter three digits.

### Answer
- 012

### Hints
- Discard negative values.

### Explanation
Discard negative values. Calculate `5+7` to get 12.

## Minibatch count
id: drill_3_5
difficulty: easy
minutes: 2
concepts: PyTorch and optimization, Minibatch count
match: text
placeholder: Three digits, e.g. 007

Use batches of 16 on 105 examples without dropping the last batch. How many steps? Enter three digits.

### Answer
- 007

### Hints
- Include the final short batch.

### Explanation
Include the final short batch. Calculate `ceil(105/16)` to get 7.

## Inspect strides
id: investigate_3_1
difficulty: easy
minutes: 5
concepts: PyTorch and optimization, Inspect strides

In Colab, complete this experiment. Transpose a 2 by 3 tensor and print its shape and strides before and after.

### Checklist
- I saved my predictions before running the experiment.
- I verified a matching entry in both layouts.
- I explained the result and one limitation in a text cell.

### Hints
- Swap row and column indices.

## Track gradients
id: investigate_3_2
difficulty: easy
minutes: 5
concepts: PyTorch and optimization, Track gradients

In Colab, complete this experiment. Evaluate a scalar square and print its gradient before and after backward.

### Checklist
- I saved my predictions before running the experiment.
- I compared with twice the input.
- I explained the result and one limitation in a text cell.

### Hints
- Use a floating-point leaf with requires_grad.

## Two gradient paths
id: speed_3_1
difficulty: medium
minutes: 3
concepts: PyTorch and optimization, Two gradient paths
match: text
placeholder: Three digits, e.g. 007

Let y=w²+w and loss be (y−2)²/2. Evaluate the derivative of loss with respect to w at w=2. Enter three digits.

### Answer
- 020

### Hints
- Multiply the residual by the inner derivative.

### Explanation
y is 6. The derivative is (6−2)×5.

## One bias per unit
id: speed_3_2
difficulty: medium
minutes: 3
concepts: PyTorch and optimization, One bias per unit
match: text
placeholder: Three digits, e.g. 007

An MLP has biased affine layers of widths 6 to 8 to 3. Between them is batch normalization with learned scale and shift for 8 features. Count all trainable scalars. Enter three digits.

### Answer
- 099

### Hints
- Exclude running statistics.

### Explanation
The first layer has 56, normalization has 16 and the last has 27.

## Dropout variance
id: speed_3_3
difficulty: medium
minutes: 3
concepts: PyTorch and optimization, Dropout variance
match: text
placeholder: Three digits, e.g. 007

A constant activation 6 passes through inverted dropout with drop probability 0.5. Find the variance of the resulting value. Enter three digits.

### Answer
- 036

### Hints
- List the two equally likely outputs.

### Explanation
Zero and 12 both deviate by 6 from their mean.

## Gradient of a shared shift
id: broadcast_grad
difficulty: medium
minutes: 10
concepts: PyTorch and optimization, Gradient of a shared shift

Use PyTorch to add a trainable bias vector b to every row of a nonempty matrix x. Return the gradient with respect to b of the mean of all squared shifted entries as a list.

### Starter
```python
def solve(x, b):
    pass
```

### Solution
```python
def solve(x, b):
    import torch
    shift = torch.tensor(b, dtype=torch.float64, requires_grad=True)
    loss = (torch.tensor(x, dtype=torch.float64) + shift).square().mean()
    loss.backward()
    return shift.grad.tolist()
```

### Tests
```python
solve([[1,2],[3,4]],[1,-1]) == [3,2]
solve([[0]],[3]) == [6]
solve([[1,2,3]],[-1,-2,-3]) == [0,0,0]
solve([[-1,2],[1,4],[6,0]],[3,2])
```

### Hints
- Build a float64 leaf tensor for the bias and differentiate the scalar mean.

### Editorial
Build a float64 leaf tensor for the bias and differentiate the scalar mean. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(x, b):
    import torch
    shift = torch.tensor(b, dtype=torch.float64, requires_grad=True)
    loss = (torch.tensor(x, dtype=torch.float64) + shift).square().mean()
    loss.backward()
    return shift.grad.tolist()
```

## Gradient accumulation
id: drill_3_6
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Gradient accumulation
match: text
placeholder: Three digits, e.g. 007

Two mean losses from equal batches yield gradients 4 and 10. What is the full-batch mean gradient? Enter three digits.

### Answer
- 007

### Hints
- Weight each batch equally.

### Explanation
Weight each batch equally. Calculate `(4+10)/2` to get 7.

## Chain of layers
id: drill_3_7
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Chain of layers
match: text
placeholder: Three digits, e.g. 007

For positive x define y=3 ReLU(4x+1). Find dy/dx. Enter three digits.

### Answer
- 012

### Hints
- The active ReLU contributes a derivative of one.

### Explanation
The active ReLU contributes a derivative of one. Calculate `3*4` to get 12.

## Running statistic
id: drill_3_8
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Running statistic
match: text
placeholder: Three digits, e.g. 007

The old running mean is 8. Give 25% weight to a new batch mean of 20. Find the updated value. Enter three digits.

### Answer
- 011

### Hints
- Use complementary weights.

### Explanation
Use complementary weights. Calculate `0.75*8+0.25*20` to get 11.

## Momentum buffer
id: drill_3_9
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Momentum buffer
match: text
placeholder: Three digits, e.g. 007

With velocity v←0.8v+g, old velocity 15 and new gradient −3, find the new velocity. Enter three digits.

### Answer
- 009

### Hints
- Decay the old buffer before adding the gradient.

### Explanation
Decay the old buffer before adding the gradient. Calculate `0.8*15-3` to get 9.

## Microbatch memory
id: drill_3_10
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Microbatch memory
match: text
placeholder: Three digits, e.g. 007

A float32 activation has shape (8,16,32,32). Find its size in KiB. Enter three digits.

### Answer
- 512

### Hints
- Multiply by four bytes then divide by 1024.

### Explanation
Multiply by four bytes then divide by 1024. Calculate `8*16*32**2*4/1024` to get 512.

## Clip the norm
id: drill_3_11
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Clip the norm
match: text
placeholder: Three digits, e.g. 007

A gradient (6,8) is scaled to length 5. What is its new second coordinate? Enter three digits.

### Answer
- 004

### Hints
- Multiply by the ratio of desired to current length.

### Explanation
Multiply by the ratio of desired to current length. Calculate `8*5/10` to get 4.

## Shared embedding
id: drill_3_12
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Shared embedding
match: text
placeholder: Three digits, e.g. 007

IDs 2, 2 and 5 are looked up and summed. Each occurrence receives upstream derivative 7 on one coordinate. Find that coordinate of row 2’s gradient. Enter three digits.

### Answer
- 014

### Hints
- Repeated indices accumulate.

### Explanation
Repeated indices accumulate. Calculate `2*7` to get 14.

## Optimizer steps
id: drill_3_13
difficulty: medium
minutes: 4
concepts: PyTorch and optimization, Optimizer steps
match: text
placeholder: Three digits, e.g. 007

Train 160 examples with batches of 8. Update every four batches and run six epochs. How many updates? Enter three digits.

### Answer
- 030

### Hints
- Group batches into accumulation windows.

### Explanation
Group batches into accumulation windows. Calculate `160/8/4*6` to get 30.

## Compare normalizers
id: investigate_3_3
difficulty: medium
minutes: 10
concepts: PyTorch and optimization, Compare normalizers

In Colab, complete this experiment. Apply LayerNorm and BatchNorm1d to a two-feature minibatch with distinct columns.

### Checklist
- I saved my predictions before running the experiment.
- I identified which means become nearly zero in training mode.
- I explained the result and one limitation in a text cell.

### Hints
- Disable affine parameters to isolate normalization.

## Measure dropout
id: investigate_3_4
difficulty: medium
minutes: 10
concepts: PyTorch and optimization, Measure dropout

In Colab, complete this experiment. Pass 2,000 ones through dropout at probability 0.4 and compare training and evaluation outputs.

### Checklist
- I saved my predictions before running the experiment.
- I reported the zero fraction and mean in both modes.
- I explained the result and one limitation in a text cell.

### Hints
- Training rescales retained entries.

## Audit Adam state
id: investigate_3_5
difficulty: medium
minutes: 10
concepts: PyTorch and optimization, Audit Adam state

In Colab, complete this experiment. Train a tiny linear layer for three steps with Adam and inspect the first and second moment tensors.

### Checklist
- I saved my predictions before running the experiment.
- I compared their shapes to parameter shapes.
- I explained the result and one limitation in a text cell.

### Hints
- Inspect optimizer state after a step.

## Normalize token features
id: norm_rows
difficulty: medium
minutes: 10
concepts: Normalize token features

Use PyTorch to normalize each row independently to centered values divided by the square root of population variance plus positive eps. Return nested lists.

### Starter
```python
def solve(x, eps):
    pass
```

### Solution
```python
def solve(x, eps):
    import torch
    a = torch.tensor(x,dtype=torch.float64)
    z = a-a.mean(-1,keepdim=True)
    return (z/(z.square().mean(-1,keepdim=True)+eps).sqrt()).tolist()
```

### Tests
```python
solve([[3,3]],1) == [[0,0]]
solve([[1,3],[4,8]],0.01)
solve([[-3],[1]],0.2)
solve([[1,9,3]],1)
```

### Hints
- Keep the last dimension during reductions and use the biased variance estimate.

### Editorial
Keep the last dimension during reductions and use the biased variance estimate.

```python
def solve(x, eps):
    import torch
    a = torch.tensor(x,dtype=torch.float64)
    z = a-a.mean(-1,keepdim=True)
    return (z/(z.square().mean(-1,keepdim=True)+eps).sqrt()).tolist()
```

## Clip a gradient batch
id: global_clip
difficulty: medium
minutes: 10
concepts: Clip a gradient batch

Using PyTorch, treat all entries of a rectangular matrix as one gradient vector. If its Euclidean norm exceeds the nonnegative limit, scale to that norm. Return the original shape as nested lists.

### Starter
```python
def solve(grads, limit):
    pass
```

### Solution
```python
def solve(grads, limit):
    import torch
    a = torch.tensor(grads,dtype=torch.float64)
    size = a.norm().item()
    return (a*(limit/size if size>limit else 1)).tolist()
```

### Tests
```python
solve([[3],[4]],2.5) == [[1.5],[2]]
solve([[0,0]],0)
solve([[1,-2],[2,1]],10)
solve([[1,2]],0)
```

### Hints
- Compute one norm for the whole tensor. Leave a zero tensor unchanged.

### Editorial
Compute one norm for the whole tensor. Leave a zero tensor unchanged.

```python
def solve(grads, limit):
    import torch
    a = torch.tensor(grads,dtype=torch.float64)
    size = a.norm().item()
    return (a*(limit/size if size>limit else 1)).tolist()
```

## Differentiate softmax
id: softmax_vjp
difficulty: medium
minutes: 10
concepts: Differentiate softmax

Compute the gradient of the dot product of softmax(logits) with upstream with respect to the input logits. Use PyTorch float64 and return a list. Inputs are aligned nonempty vectors.

### Starter
```python
def solve(logits, upstream):
    pass
```

### Solution
```python
def solve(logits, upstream):
    import torch
    x = torch.tensor(logits,dtype=torch.float64,requires_grad=True)
    g = torch.tensor(upstream,dtype=torch.float64)
    (x.softmax(0)*g).sum().backward()
    return x.grad.tolist()
```

### Tests
```python
solve([0,0],[2,4]) == [-0.5,0.5]
solve([3],[7])
solve([1000,998,-1000],[3,-1,5])
solve([0,2,1],[1,1,1])
```

### Hints
- Differentiate the scalar dot product so autograd combines all output paths.

### Editorial
Differentiate the scalar dot product so autograd combines all output paths.

```python
def solve(logits, upstream):
    import torch
    x = torch.tensor(logits,dtype=torch.float64,requires_grad=True)
    g = torch.tensor(upstream,dtype=torch.float64)
    (x.softmax(0)*g).sum().backward()
    return x.grad.tolist()
```

## Finite differences
id: deep_3
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Finite differences
match: text
placeholder: Three digits, e.g. 007

For f(w)=w³, the centered derivative estimate uses w=4 and h=2. Give the absolute difference between the estimate and the exact derivative. Enter three digits.

### Answer
- 004

### Hints
- Subtract the exact slope from the symmetric secant slope.

### Explanation
The estimate is (216−8)/4=52 and the true slope is 48.

## Check your backpropagation
id: lab_3
difficulty: hard
minutes: 18
concepts: PyTorch and optimization, Check your backpropagation

In Colab, complete this experiment. Build a two-layer network using only PyTorch tensor operations. Compare a hand-derived derivative against autograd and a centered finite difference in float64.

### Checklist
- I saved my predictions before running the experiment.
- I reported three values for the same weight and repeated at another step size.
- I explained the result and one limitation in a text cell.

### Hints
- Use tanh so the check avoids a ReLU corner.

## Unequal microbatches
id: drill_3_14
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Unequal microbatches
match: text
placeholder: Three digits, e.g. 007

Mean gradients 5 and 17 came from batches of sizes 9 and 3. What is the correctly pooled mean gradient? Enter three digits.

### Answer
- 008

### Hints
- Recover each batch sum before combining.

### Explanation
Recover each batch sum before combining. Calculate `(5*9+17*3)/12` to get 8.

## Batch variance
id: drill_3_15
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Batch variance
match: text
placeholder: Three digits, e.g. 007

Input values 1,3,5 train a PyTorch BatchNorm layer. With momentum one, what unbiased variance is stored for this feature? Enter three digits.

### Answer
- 004

### Hints
- Use the sample denominator for the running variance.

### Explanation
Use the sample denominator for the running variance. Calculate `(4+0+4)/2` to get 4.

## Cross-entropy signal
id: drill_3_16
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Cross-entropy signal
match: text
placeholder: Three digits, e.g. 007

Softmax probabilities are 0.1, 0.2 and 0.7. The second class is correct. Give 100 times the sum of absolute logit gradients of a single cross-entropy loss. Enter three digits.

### Answer
- 160

### Hints
- Subtract the one-hot target from probabilities.

### Explanation
Subtract the one-hot target from probabilities. Calculate `100*(0.1+0.8+0.7)` to get 160.

## Residual depth
id: drill_3_17
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Residual depth
match: text
placeholder: Three digits, e.g. 007

Each of four scalar residual blocks maps x to x+2x. Find the derivative of the stack with respect to x. Enter three digits.

### Answer
- 081

### Hints
- Each block multiplies a derivative by three.

### Explanation
Each block multiplies a derivative by three. Calculate `3**4` to get 81.

## Debug a silent detach
id: investigate_3_6
difficulty: hard
minutes: 18
concepts: PyTorch and optimization, Debug a silent detach

In Colab, complete this experiment. Intentionally detach a hidden activation in a two-layer network. Compare parameter gradients with and without the break.

### Checklist
- I saved my predictions before running the experiment.
- I identified exactly which parameters lose gradients.
- I explained the result and one limitation in a text cell.

### Hints
- Start each run with fresh gradient buffers.

## Control memory
id: investigate_3_7
difficulty: hard
minutes: 18
concepts: PyTorch and optimization, Control memory

In Colab, complete this experiment. Compare gradient accumulation over two chunks to one full batch using the same weights and mean loss.

### Checklist
- I saved my predictions before running the experiment.
- I verified agreement for unequal chunk sizes and explained a failure with BatchNorm.
- I explained the result and one limitation in a text cell.

### Hints
- Weight each chunk by its share of examples.

## Transfer to tied layers
id: transfer_3_18
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Transfer to tied layers
match: text
placeholder: Three digits, e.g. 007

A positive scalar w is used in three consecutive bias-free layers. Input 2, w=2 and target 10. For half squared error find the weight gradient. Enter three digits.

### Answer
- 144

### Hints
- Differentiate 2w³, then multiply by prediction minus target.

### Explanation
Differentiate 2w³, then multiply by prediction minus target. Calculate `(2*2**3-10)*6*2**2` to get 144.

## Finale · Unequal masks
id: finale_3_19
difficulty: hard
minutes: 7
concepts: PyTorch and optimization, Finale · Unequal masks
match: text
placeholder: Three digits, e.g. 007

Two sequences contain 2 and 6 real tokens. Their mean token gradients are −4 and 8. Add L2 penalty 0.5w² at w=3 to the pooled token loss. Find the total gradient. Enter three digits.

### Answer
- 008

### Hints
- Pool tokens first and differentiate the penalty once.

### Explanation
Pool tokens first and differentiate the penalty once. Calculate `(-4*2+8*6)/8+3` to get 8.

# Transformers and graphs
Build attention from scores and adapt it to images and graphs.

## Which word should I listen to?
id: attention
difficulty: easy
minutes: 6
concepts: Transformers and graphs, Which word should I listen to?

In “the dog chased its tail”, the word “its” needs context. Imagine it can look at just two earlier words. A query asks a question, keys describe matches and values carry content.

<figure class="diagram">
<svg role="img" aria-label="Scores 0 and ln 3,Weights ¼ and ¾,Output 8" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Scores 0 and ln 3</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Weights ¼ and ¾</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Output 8</text>
</svg>
<figcaption>Values 2 and 10 give 0.25 × 2 + 0.75 × 10 = 8.</figcaption>
</figure>

Compute $S=QK^T/\sqrt{d_k}$. Each row belongs to one query. Softmax exponentiates and divides by the row sum. Here the exponentials are 1 and 3. Multiply the row by the values. Scaling keeps wide dot products from making softmax too sharp.

**Predict before reading on.** If both scores rise by 100, does the output change?

<details><summary>Check your reasoning</summary>

No. Both exponentials pick up the same factor, which cancels.

</details>

#### Go deeper

A causal mask sets future scores to negative infinity **before** softmax. Keep at least one valid key. In PyTorch use `scores.masked_fill(~allowed, -torch.inf).softmax(dim=-1)`. Subtracting a row maximum makes exponentiation stable and leaves the probabilities unchanged.

## One block, three kinds of tokens
id: blocks
difficulty: easy
minutes: 6
concepts: Transformers and graphs, One block, three kinds of tokens

A Transformer can process words, image tiles or nodes. What changes when you swap a sentence for a picture?

<figure class="diagram">
<svg role="img" aria-label="Token vectors,Attention,MLP per token" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Token vectors</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Attention</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">MLP per token</text>
</svg>
<figcaption>Residual connections add each sublayer’s input back to its output.</figcaption>
</figure>

In a pre-normalized block, form $u=x+\mathrm{Attn}(\mathrm{LN}(x))$ and $y=u+\mathrm{MLP}(\mathrm{LN}(u))$. Heads use different projections. Concatenating four heads of width 8 recovers width 32. The residual branches must have matching shapes.

**Predict before reading on.** What if the image side doubles while patch size stays fixed?

<details><summary>Check your reasoning</summary>

Four times as many patch tokens give sixteen times as many pairwise scores, ignoring special tokens.

</details>

#### Go deeper

A vision Transformer divides a 32 by 32 image into sixteen 8 by 8 patches and projects each into one vector. Position information distinguishes locations. On a graph, mask out non-neighbors and let allowed nodes exchange messages. Two such layers can move information across two edges.

## One attention row
id: check_4
difficulty: easy
minutes: 2
concepts: Transformers and graphs, One attention row
match: text
placeholder: Three digits, e.g. 007

A query gives weights 0.25 and 0.75 to values 4 and 12. Find the output. Enter three digits.

### Answer
- 010

### Hints
- Take a weighted sum.

### Explanation
One quarter of 4 plus three quarters of 12 is 10.

## Head width
id: drill_4_1
difficulty: easy
minutes: 2
concepts: Transformers and graphs, Head width
match: text
placeholder: Three digits, e.g. 007

A width-96 model divides its channels among six equal heads. How wide is each head? Enter three digits.

### Answer
- 016

### Hints
- Split the channels evenly.

### Explanation
Split the channels evenly. Calculate `96/6` to get 16.

## Key count
id: drill_4_2
difficulty: easy
minutes: 2
concepts: Transformers and graphs, Key count
match: text
placeholder: Three digits, e.g. 007

A cross-attention layer has four queries and eleven keys. How many logits appear in a single head? Enter three digits.

### Answer
- 044

### Hints
- Every query compares with every key.

### Explanation
Every query compares with every key. Calculate `4*11` to get 44.

## Uniform weights
id: drill_4_3
difficulty: easy
minutes: 2
concepts: Transformers and graphs, Uniform weights
match: text
placeholder: Three digits, e.g. 007

Five allowed keys have identical scores. What percent of attention does one receive? Enter three digits.

### Answer
- 020

### Hints
- Softmax treats ties equally.

### Explanation
Softmax treats ties equally. Calculate `100/5` to get 20.

## Patch width
id: drill_4_4
difficulty: easy
minutes: 2
concepts: Transformers and graphs, Patch width
match: text
placeholder: Three digits, e.g. 007

Flatten an 8 by 8 RGB patch. How many scalars are in its input vector? Enter three digits.

### Answer
- 192

### Hints
- Keep all color channels.

### Explanation
Keep all color channels. Calculate `8*8*3` to get 192.

## Graph reach
id: drill_4_5
difficulty: easy
minutes: 2
concepts: Transformers and graphs, Graph reach
match: text
placeholder: Three digits, e.g. 007

On a nine-node path without shortcuts, how many edges separate the first and last nodes? Enter three digits.

### Answer
- 008

### Hints
- Count the gaps between adjacent nodes.

### Explanation
Count the gaps between adjacent nodes. Calculate `9-1` to get 8.

## Draw a causal mask
id: investigate_4_1
difficulty: easy
minutes: 5
concepts: Transformers and graphs, Draw a causal mask

In Colab, complete this experiment. Draw a 5 by 5 lower triangle with seaborn and label the queries and keys.

### Checklist
- I saved my predictions before running the experiment.
- I read the number of visible keys for the third query.
- I explained the result and one limitation in a text cell.

### Hints
- Number positions from left to right.

## Trace a head
id: investigate_4_2
difficulty: easy
minutes: 5
concepts: Transformers and graphs, Trace a head

In Colab, complete this experiment. Multiply a two-row query matrix by two keys and normalize by hand. Check with PyTorch.

### Checklist
- I saved my predictions before running the experiment.
- Both probability rows sum to one.
- I explained the result and one limitation in a text cell.

### Hints
- Transpose the keys before multiplication.

## Mask the future
id: speed_4_1
difficulty: medium
minutes: 3
concepts: Transformers and graphs, Mask the future
match: text
placeholder: Three digits, e.g. 007

How many positions are allowed across a causal attention matrix with 12 tokens and self-attention on the diagonal allowed? Enter three digits.

### Answer
- 078

### Hints
- Count the allowed cells in successive rows.

### Explanation
The triangular sum is 12×13/2.

## A vision sequence
id: speed_4_2
difficulty: medium
minutes: 3
concepts: Transformers and graphs, A vision sequence
match: text
placeholder: Three digits, e.g. 007

A 48 by 48 image is split into non-overlapping 12 by 12 patches. Add a class token. How many entries are in one dense attention score matrix? Enter three digits.

### Answer
- 289

### Hints
- Include the extra token before squaring.

### Explanation
There are 16+1 tokens, so the matrix has 17² entries.

## Scaling a head
id: speed_4_3
difficulty: medium
minutes: 3
concepts: Transformers and graphs, Scaling a head
match: text
placeholder: Three digits, e.g. 007

The model width is 128 divided evenly among 8 heads. One head has query-key dot product 72. What is its scaled score? Enter three digits.

### Answer
- 018

### Hints
- Use the square root of the head width.

### Explanation
Each head has width 16, so divide by 4.

## Causal attention from logits
id: masked_mean
difficulty: medium
minutes: 12
concepts: Transformers and graphs, Causal attention from logits

Use PyTorch. Given an n by n matrix of finite logits and n scalar values, return the causal attention outputs. Row i can see indices 0 through i. Normalize allowed logits by softmax. Use float64.

### Starter
```python
def solve(scores, values):
    pass
```

### Solution
```python
def solve(scores, values):
    import torch
    a = torch.tensor(scores, dtype=torch.float64)
    future = torch.ones_like(a, dtype=torch.bool).triu(1)
    weights = a.masked_fill(future, -torch.inf).softmax(-1)
    return (weights @ torch.tensor(values, dtype=torch.float64)).tolist()
```

### Tests
```python
solve([[0,99],[0,0]],[4,8]) == [4,6]
solve([[-800]],[5]) == [5]
solve([[1,2,3],[2,2,9],[9,9,9]],[1,3,5]) == [1,2,3]
solve([[0,900],[999,1000]],[-4,8])
```

### Hints
- Mask future entries with negative infinity before row-wise softmax.

### Editorial
Mask future entries with negative infinity before row-wise softmax. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(scores, values):
    import torch
    a = torch.tensor(scores, dtype=torch.float64)
    future = torch.ones_like(a, dtype=torch.bool).triu(1)
    weights = a.masked_fill(future, -torch.inf).softmax(-1)
    return (weights @ torch.tensor(values, dtype=torch.float64)).tolist()
```

## Softmax odds
id: drill_4_6
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Softmax odds
match: text
placeholder: Three digits, e.g. 007

Scores are 0, ln 2 and ln 7. Give the largest weight as a percentage. Enter three digits.

### Answer
- 070

### Hints
- Normalize the exponentials 1, 2 and 7.

### Explanation
Normalize the exponentials 1, 2 and 7. Calculate `100*7/10` to get 70.

## All heads
id: drill_4_7
difficulty: medium
minutes: 4
concepts: Transformers and graphs, All heads
match: text
placeholder: Three digits, e.g. 007

Two sequences of length 6 each use eight full self-attention heads. Count all logits across the batch. Enter three digits.

### Answer
- 576

### Hints
- Count a separate square for each head and sample.

### Explanation
Count a separate square for each head and sample. Calculate `2*8*6**2` to get 576.

## Cache growth
id: drill_4_8
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Cache growth
match: text
placeholder: Three digits, e.g. 007

One decoder layer caches both keys and values of width 16 for 20 tokens. How many numbers are stored? Enter three digits.

### Answer
- 640

### Hints
- Store two vectors per token.

### Explanation
Store two vectors per token. Calculate `2*16*20` to get 640.

## Sliding window
id: drill_4_9
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Sliding window
match: text
placeholder: Three digits, e.g. 007

Causal attention allows the current token and up to two previous tokens. Across 10 positions, how many query-key pairs are allowed? Enter three digits.

### Answer
- 027

### Hints
- The first two windows are short.

### Explanation
The first two windows are short. Calculate `1+2+8*3` to get 27.

## Graph message
id: drill_4_10
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Graph message
match: text
placeholder: Three digits, e.g. 007

A node with feature 3 attends uniformly to itself and neighbors with features 6 and 12. Add a residual equal to its original feature. Find the output. Enter three digits.

### Answer
- 010

### Hints
- Average three messages before the addition.

### Explanation
Average three messages before the addition. Calculate `(3+6+12)/3+3` to get 10.

## Patch projection
id: drill_4_11
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Patch projection
match: text
placeholder: Three digits, e.g. 007

Project a flattened 4 by 4 RGB patch to width 12 with a bias. Count learned parameters shared by all patches. Enter three digits.

### Answer
- 588

### Hints
- Each output sees 48 inputs.

### Explanation
Each output sees 48 inputs. Calculate `(4*4*3+1)*12` to get 588.

## Cross attention
id: drill_4_12
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Cross attention
match: text
placeholder: Three digits, e.g. 007

A decoder query sees keys with exponentiated logits 1, 2, 3. Their values are 3, 9, 5. Find the result. Enter three digits.

### Answer
- 006

### Hints
- Compute the normalized weighted sum.

### Explanation
Compute the normalized weighted sum. Calculate `(3+2*9+3*5)/6` to get 6.

## Padding waste
id: drill_4_13
difficulty: medium
minutes: 4
concepts: Transformers and graphs, Padding waste
match: text
placeholder: Three digits, e.g. 007

Two sequences of lengths 4 and 8 are padded to 8. How many full attention cells across both sequences involve at least one padded position? Enter three digits.

### Answer
- 048

### Hints
- Subtract valid square counts from allocated squares.

### Explanation
Subtract valid square counts from allocated squares. Calculate `2*8**2-4**2-8**2` to get 48.

## Compare context
id: investigate_4_3
difficulty: medium
minutes: 10
concepts: Transformers and graphs, Compare context

In Colab, complete this experiment. Open the supplied attention notebook. Change only the final value and compare first outputs with both mask settings.

### Checklist
- I saved my predictions before running the experiment.
- I explained the zero change for causal attention.
- I explained the result and one limitation in a text cell.

### Hints
- Keep queries and keys fixed.

## Visualize token position
id: investigate_4_4
difficulty: medium
minutes: 10
concepts: Transformers and graphs, Visualize token position

In Colab, complete this experiment. Permute tokens in a single attention head without positions and then add fixed position vectors.

### Checklist
- I saved my predictions before running the experiment.
- I compared the permuted outputs after reversing the permutation.
- I explained the result and one limitation in a text cell.

### Hints
- Disable masks and dropout for this test.

## Tokenize a picture
id: investigate_4_5
difficulty: medium
minutes: 10
concepts: Transformers and graphs, Tokenize a picture

In Colab, complete this experiment. Use unfold on a synthetic 8 by 8 checkerboard with patch widths two and four.

### Checklist
- I saved my predictions before running the experiment.
- I reconstructed the original from both patch grids.
- I explained the result and one limitation in a text cell.

### Hints
- Keep the patch order consistent.

## Multi-query weights
id: key_weights
difficulty: medium
minutes: 10
concepts: Multi-query weights

Compute scaled dot-product attention probabilities in PyTorch. Query and key rows have the same positive width. Return one probability row per query over all keys.

### Starter
```python
def solve(q, k):
    pass
```

### Solution
```python
def solve(q, k):
    import torch
    a = torch.tensor(q,dtype=torch.float64)
    b = torch.tensor(k,dtype=torch.float64)
    return ((a@b.T)/a.shape[1]**0.5).softmax(-1).tolist()
```

### Tests
```python
solve([[1]],[[0],[0]]) == [[0.5,0.5]]
solve([[1,2],[0,0]],[[3,1],[2,-1],[1,4]])
solve([[1000]],[[1],[2]])
solve([[2],[3]],[[1]])
```

### Hints
- Divide the matrix of dot products by the square root of feature width before softmax.

### Editorial
Divide the matrix of dot products by the square root of feature width before softmax.

```python
def solve(q, k):
    import torch
    a = torch.tensor(q,dtype=torch.float64)
    b = torch.tensor(k,dtype=torch.float64)
    return ((a@b.T)/a.shape[1]**0.5).softmax(-1).tolist()
```

## One graph layer
id: graph_mean
difficulty: medium
minutes: 10
concepts: One graph layer

Given scalar node features and undirected index pairs, return each node’s mean over itself and distinct neighbors. Use original features throughout. Edges may repeat.

### Starter
```python
def solve(x, edges):
    pass
```

### Solution
```python
def solve(x, edges):
    near = [{i} for i in range(len(x))]
    for a,b in edges:
        near[a].add(b)
        near[b].add(a)
    return [sum(x[j] for j in s)/len(s) for s in near]
```

### Tests
```python
solve([1,3,5],[[0,1],[1,2]]) == [2,3,4]
solve([1,5],[])
solve([1,2],[[0,0],[0,1],[1,0]])
solve([1,0,7,4],[[1,3]])
```

### Hints
- Initialize each neighbor set with its own node, then add edges both ways.

### Editorial
Initialize each neighbor set with its own node, then add edges both ways.

```python
def solve(x, edges):
    near = [{i} for i in range(len(x))]
    for a,b in edges:
        near[a].add(b)
        near[b].add(a)
    return [sum(x[j] for j in s)/len(s) for s in near]
```

## Trailing window attention
id: local_attention
difficulty: medium
minutes: 10
concepts: Trailing window attention

At each index use uniform causal attention over at most width tokens ending at that index. Return the mean scalar feature for every position in linear time. Width is positive.

### Starter
```python
def solve(x, width):
    pass
```

### Solution
```python
def solve(x, width):
    total = 0
    out = []
    for i,v in enumerate(x):
        total += v
        if i>=width:
            total -= x[i-width]
        out.append(total/min(i+1,width))
    return out
```

### Tests
```python
solve([2,4,8],2) == [2,3,6]
solve([],1)
solve([-3,2],5)
solve([1,2,3,0],1)
```

### Hints
- Add the new feature and remove the one that just left the window.

### Editorial
Add the new feature and remove the one that just left the window.

```python
def solve(x, width):
    total = 0
    out = []
    for i,v in enumerate(x):
        total += v
        if i>=width:
            total -= x[i-width]
        out.append(total/min(i+1,width))
    return out
```

## Create patch vectors
id: patch_grid
difficulty: medium
minutes: 10
concepts: Create patch vectors

Split a single-channel image into nonoverlapping p by p patches. Flatten each in row order and return patches in row order. Drop partial patches at bottom and right. p is positive.

### Starter
```python
def solve(image, p):
    pass
```

### Solution
```python
def solve(image, p):
    return [[v for row in image[r:r+p] for v in row[c:c+p]] for r in range(0,len(image)-p+1,p) for c in range(0,len(image[0])-p+1,p)]
```

### Tests
```python
solve([[1,2,3],[4,5,6]],2) == [[1,2,4,5]]
solve([[1]],2)
solve([[1,2],[3,4]],1)
solve([[1,2,3,4],[5,6,7,8]],2)
```

### Hints
- Iterate patch origins with stride p and flatten each square separately.

### Editorial
Iterate patch origins with stride p and flatten each square separately.

```python
def solve(image, p):
    return [[v for row in image[r:r+p] for v in row[c:c+p]] for r in range(0,len(image)-p+1,p) for c in range(0,len(image[0])-p+1,p)]
```

## Packed causal mask
id: relative_mask
difficulty: medium
minutes: 10
concepts: Packed causal mask

Every example occupies one contiguous span of equal segment IDs. Return a square integer matrix with 1 where a query may read a key in its own example at the same or an earlier position and 0 elsewhere.

### Starter
```python
def solve(segments):
    pass
```

### Solution
```python
def solve(segments):
    return [[int(i>=j and s==t) for j,t in enumerate(segments)] for i,s in enumerate(segments)]
```

### Tests
```python
solve([1,1,2]) == [[1,0,0],[1,1,0],[0,0,1]]
solve([])
solve([3])
solve([7,9,9,9])
```

### Hints
- Check both the sequence boundary and the time order.

### Editorial
Check both the sequence boundary and the time order.

```python
def solve(segments):
    return [[int(i>=j and s==t) for j,t in enumerate(segments)] for i,s in enumerate(segments)]
```

## Reassemble attention
id: concat_heads
difficulty: medium
minutes: 10
concepts: Reassemble attention

A nonempty nested list has dimensions heads by tokens by width. Return a matrix with one row per token and all head vectors concatenated in head order.

### Starter
```python
def solve(heads):
    pass
```

### Solution
```python
def solve(heads):
    return [[v for h in token for v in h] for token in zip(*heads)]
```

### Tests
```python
solve([[[1],[2]],[[3],[4]]]) == [[1,3],[2,4]]
solve([[[1,2]]])
solve([[[1,0]],[[2,3]],[[4,-1]]])
solve([[[1],[2],[3]]])
```

### Hints
- Group matching token positions before flattening the feature dimension.

### Editorial
Group matching token positions before flattening the feature dimension.

```python
def solve(heads):
    return [[v for h in token for v in h] for token in zip(*heads)]
```

## Remove positional signals
id: attend_order
difficulty: medium
minutes: 3
concepts: Remove positional signals

A self-attention layer has no mask, position signals or dropout. Permute the input token rows together. What happens to the output rows?

### Choices
- [x] They follow the same permutation
- [ ] They become constant
- [ ] They stay in original order for all inputs
- [ ] Their width doubles
- [ ] Their norms always shrink

### Hints
- Each query moves with its corresponding key and value.

### Explanation
Scores permute along both axes. Row softmax and the product with the permuted values preserve the output permutation.

## A padded key
id: pad_attention
difficulty: medium
minutes: 3
concepts: A padded key

A padded key must receive zero probability for every real query. Each row has a valid key. What should be done before softmax?

### Choices
- [ ] Set that logit to zero
- [ ] Zero every query
- [x] Mask that column with negative infinity
- [ ] Multiply that column by two
- [ ] Remove the feature axis

### Hints
- A zero logit still has positive exponential.

### Explanation
The exponential of negative infinity is zero. Normalize over the allowed keys only.

## Cache an old prefix
id: kv_cache
difficulty: medium
minutes: 3
concepts: Cache an old prefix

For deterministic causal decoding, why can a model reuse earlier keys and values when appending one token?

### Choices
- [ ] Keys never depend on input
- [ ] Values are one-hot
- [ ] Queries are constant
- [ ] All attention is uniform
- [x] Earlier representations cannot see the new token

### Hints
- Ask whether a previous token can read the appended position.

### Explanation
The causal mask prevents earlier positions from depending on the new future token.

## Count a block
id: deep_4
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Count a block
match: text
placeholder: Three digits, e.g. 007

Width 8 with two heads uses four full-width projections Q, K, V and output, all with biases. The MLP expands to 16 and returns to 8 with biases. Include two layer norms with scale and shift. Count trainable entries. Enter three digits.

### Answer
- 600

### Hints
- The heads divide the full width. Count the projections only once.

### Explanation
Four projections give 288, the MLP gives 144+136 and norms give 32. Total 600.

## Attention on a graph
id: lab_4
difficulty: hard
minutes: 18
concepts: Transformers and graphs, Attention on a graph

In Colab, complete this experiment. Construct a four-node path with features 1, 2, 4 and 8. Use uniform attention over neighbors and self. Apply two synchronous layers.

### Checklist
- I saved my predictions before running the experiment.
- I listed which outputs change after perturbing only node four.
- I explained the result and one limitation in a text cell.

### Hints
- The first node cannot receive a signal from the fourth in two hops.

## Grouped query cache
id: drill_4_14
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Grouped query cache
match: text
placeholder: Three digits, e.g. 007

A layer has 16 query heads sharing four key-value heads. Head width is 8. Count cached scalars for 12 tokens. Enter three digits.

### Answer
- 768

### Hints
- Only key and value heads enter the cache.

### Explanation
Only key and value heads enter the cache. Calculate `4*8*2*12` to get 768.

## Relative bias table
id: drill_4_15
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Relative bias table
match: text
placeholder: Three digits, e.g. 007

A square window has side 5. Each head has one bias per possible signed row and column offset pair. Count entries for four heads. Enter three digits.

### Answer
- 324

### Hints
- Each offset ranges from −4 to 4.

### Explanation
Each offset ranges from −4 to 4. Calculate `4*9**2` to get 324.

## Softmax derivative
id: drill_4_16
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Softmax derivative
match: text
placeholder: Three digits, e.g. 007

For attention weights 0.25 and 0.75 on values 2 and 10, find 100 times the derivative of the output with respect to the second logit. Enter three digits.

### Answer
- 150

### Hints
- Multiply its weight by its value minus the weighted output.

### Explanation
Multiply its weight by its value minus the weighted output. Calculate `100*0.75*(10-8)` to get 150.

## Graph smoothing
id: drill_4_17
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Graph smoothing
match: text
placeholder: Three digits, e.g. 007

Features 0, 0, 12 sit on a three-node path. Twice replace each value by the mean of itself and its neighbors, simultaneously. Give three times the middle value after step two. Enter three digits.

### Answer
- 010

### Hints
- After step one the three values are 0, 4 and 6.

### Explanation
After step one the three values are 0, 4 and 6. Calculate `3*(0+4+6)/3` to get 10.

## Implement a graph layer
id: investigate_4_6
difficulty: hard
minutes: 18
concepts: Transformers and graphs, Implement a graph layer

In Colab, complete this experiment. Build masked attention for a disconnected graph with two components. Perturb one component and verify isolation.

### Checklist
- I saved my predictions before running the experiment.
- I tested an isolated node and prevented rows of all negative infinities.
- I explained the result and one limitation in a text cell.

### Hints
- Include self-loops.

## Verify a pre-norm block
id: investigate_4_7
difficulty: hard
minutes: 18
concepts: Transformers and graphs, Verify a pre-norm block

In Colab, complete this experiment. Build a two-head pre-norm block using tensor operations, then compare with a library block using matched weights.

### Checklist
- I saved my predictions before running the experiment.
- I compared gradients and outputs with dropout disabled.
- I explained the result and one limitation in a text cell.

### Hints
- Check the order of Q, K and V projections.

## Transfer to images
id: transfer_4_18
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Transfer to images
match: text
placeholder: Three digits, e.g. 007

An image gives a 4 by 4 patch grid plus one class token. Within four disjoint 2 by 2 windows, patches attend to their window and the class token. The class attends to every token. Count allowed pairs. Enter three digits.

### Answer
- 097

### Hints
- Treat the class query separately.

### Explanation
Treat the class query separately. Calculate `16*5+17` to get 97.

## Finale · Decoder memory
id: finale_4_19
difficulty: hard
minutes: 7
concepts: Transformers and graphs, Finale · Decoder memory
match: text
placeholder: Three digits, e.g. 007

A decoder has six layers and eight key-value heads of width 16 per layer. It caches 256 tokens in float16. Give total key and value storage in KiB. Enter three digits.

### Answer
- 768

### Hints
- Include both caches, all layers and two bytes per scalar.

### Explanation
Include both caches, all layers and two bytes per scalar. Calculate `6*8*16*256*2*2/1024` to get 768.

# Language models
Turn text into IDs, learn embeddings and adapt a pretrained model.

## What does a language model predict?
id: tokens
difficulty: easy
minutes: 6
concepts: Language models, What does a language model predict?

The word “playing” could be one token or two pieces. A tokenizer fixes the units a model reads and predicts.

<figure class="diagram">
<svg role="img" aria-label="play + ing,IDs 4 and 9,Two vectors" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">play + ing</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">IDs 4 and 9</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Two vectors</text>
</svg>
<figcaption>Each ID selects a row in the embedding table. A larger ID does not mean a stronger word.</figcaption>
</figure>

A vocabulary of 100 pieces and width 16 has 1,600 learned embedding entries. Repeated IDs select the same row. Position signals and attention turn those starting vectors into context-dependent representations.

**Predict before reading on.** If a word splits into three pieces, how many vector lookups are made?

<details><summary>Check your reasoning</summary>

Three, even if two pieces happen to share an ID.

</details>

#### Go deeper

To train next-token prediction on `[2,4,9,3]`, give the model `[2,4,9]` and targets `[4,9,3]`. Use causal attention. Apply a padding mask to keys and exclude padded targets from the loss. Otherwise short sequences can teach the model to predict padding.

## Adapt a model with limited labels
id: adapt
difficulty: easy
minutes: 6
concepts: Language models, Adapt a model with limited labels

Your club has 100 labeled book reviews. Training a large language model from scratch would use those labels poorly. What can you reuse?

<figure class="diagram">
<svg role="img" aria-label="Pretrain,Freeze backbone,Train a head" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Pretrain</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Freeze backbone</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Train a head</text>
</svg>
<figcaption>Start by training only the classifier. Then compare against updating selected layers.</figcaption>
</figure>

Pretraining learns from large collections, often by predicting hidden or future tokens. Fine-tuning updates weights for a narrower task. A frozen encoder gives one feature vector per review after pooling. Average real token vectors only. A 32-wide vector and two labels need 64 head weights and two biases.

**Predict before reading on.** Why group translated copies of a review before splitting?

<details><summary>Check your reasoning</summary>

They describe the same example. Putting one in training can make its translation an easy test case.

</details>

#### Go deeper

Low-rank adaptation represents an update as $BA$. For an output by input matrix of shape 64 by 32 and rank 4, train $64×4+4×32=384$ entries instead of 2,048. Keep the original weights fixed. Compare validation results across seeds before selecting a method.

## Embedding rows
id: check_5
difficulty: easy
minutes: 2
concepts: Language models, Embedding rows
match: text
placeholder: Three digits, e.g. 007

A 32-token vocabulary has width 12. How many learned embedding scalars does it contain? Enter three digits.

### Answer
- 384

### Hints
- Each ID has one row.

### Explanation
32×12 gives 384.

## Byte pairs
id: drill_5_1
difficulty: easy
minutes: 2
concepts: Language models, Byte pairs
match: text
placeholder: Three digits, e.g. 007

The sequence a b a b c merges each nonoverlapping a b into one token. How long is the new sequence? Enter three digits.

### Answer
- 003

### Hints
- Each merge reduces length by one.

### Explanation
Each merge reduces length by one. Calculate `5-2` to get 3.

## Unknown words
id: drill_5_2
difficulty: easy
minutes: 2
concepts: Language models, Unknown words
match: text
placeholder: Three digits, e.g. 007

The vocabulary contains cat, dog and runs. How many tokens in “cat sits dog sits” become unknown with case-sensitive whitespace splitting? Enter three digits.

### Answer
- 002

### Hints
- Count occurrences, including repetitions.

### Explanation
Count occurrences, including repetitions. Calculate `2` to get 2.

## Shift once
id: drill_5_3
difficulty: easy
minutes: 2
concepts: Language models, Shift once
match: text
placeholder: Three digits, e.g. 007

A sequence contains 16 tokens including boundary markers. How many next-token pairs can you form inside it? Enter three digits.

### Answer
- 015

### Hints
- Each token except the last has a successor.

### Explanation
Each token except the last has a successor. Calculate `16-1` to get 15.

## Masked pooling
id: drill_5_4
difficulty: easy
minutes: 2
concepts: Language models, Masked pooling
match: text
placeholder: Three digits, e.g. 007

Vectors have first coordinates 6, 12 and 90. The last token is padding. Find the pooled first coordinate. Enter three digits.

### Answer
- 009

### Hints
- Average the valid entries.

### Explanation
Average the valid entries. Calculate `(6+12)/2` to get 9.

## Context blocks
id: drill_5_5
difficulty: easy
minutes: 2
concepts: Language models, Context blocks
match: text
placeholder: Three digits, e.g. 007

Split 128 tokens into nonoverlapping blocks of 16. Count blocks. Enter three digits.

### Answer
- 008

### Hints
- Divide total length by block length.

### Explanation
Divide total length by block length. Calculate `128/16` to get 8.

## Trace subwords
id: investigate_5_1
difficulty: easy
minutes: 5
concepts: Language models, Trace subwords

In Colab, complete this experiment. Tokenize three short words by characters. Merge the most frequent neighboring pair.

### Checklist
- I saved my predictions before running the experiment.
- I showed the updated token counts.
- I explained the result and one limitation in a text cell.

### Hints
- Recount after a merge.

## Padding by hand
id: investigate_5_2
difficulty: easy
minutes: 5
concepts: Language models, Padding by hand

In Colab, complete this experiment. Pad sequences of lengths 2, 4 and 5 and create a boolean mask.

### Checklist
- I saved my predictions before running the experiment.
- My mask contains eleven real entries.
- I explained the result and one limitation in a text cell.

### Hints
- Use a dedicated padding ID.

## Uneven padding
id: speed_5_1
difficulty: medium
minutes: 3
concepts: Language models, Uneven padding
match: text
placeholder: Three digits, e.g. 007

Sequences of lengths 7, 4 and 3 include start and stop tokens. Pad to length 7. How many real next-token targets remain after shifting and masking? Enter three digits.

### Answer
- 011

### Hints
- Lose the first token from each target list.

### Explanation
6+3+2 gives 11 real predictions.

## Low-rank update
id: speed_5_2
difficulty: medium
minutes: 3
concepts: Language models, Low-rank update
match: text
placeholder: Three digits, e.g. 007

A frozen projection maps 32 features to 48. Add rank-3 factors with no biases. How many new trainable values are needed? Enter three digits.

### Answer
- 240

### Hints
- Count the two skinny matrices.

### Explanation
3×32 + 48×3 gives 240.

## Changing the vocabulary
id: speed_5_3
difficulty: medium
minutes: 3
concepts: Language models, Changing the vocabulary

Which change directly increases the number of rows in a tied token embedding and output matrix?

### Choices
- [ ] Double sequence length
- [x] Add 50 token IDs
- [ ] Use more attention heads
- [ ] Increase batch size
- [ ] Freeze the encoder

### Hints
- Rows correspond to token IDs.

### Explanation
Adding tokens expands the shared vocabulary dimension once.

## Pool a padded sentence
id: pool_tokens
difficulty: medium
minutes: 8
concepts: Language models, Pool a padded sentence

Given nonempty equal-width token vectors and a binary mask, return the mean vector across rows with mask 1. Return a zero vector of the original width if all tokens are masked.

### Starter
```python
def solve(vectors, mask):
    pass
```

### Solution
```python
def solve(vectors, mask):
    kept = [v for v, flag in zip(vectors, mask) if flag]
    if not kept:
        return [0.0] * len(vectors[0])
    return [sum(c) / len(kept) for c in zip(*kept)]
```

### Tests
```python
solve([[1,2],[9,9],[3,4]],[1,0,1]) == [2,3]
solve([[1,-1]],[0]) == [0,0]
solve([[-2],[3]],[1,1]) == [0.5]
solve([[2,1,4],[0,1,2]],[0,1]) == [0,1,2]
```

### Hints
- Track the number of real rows separately from the sequence length.

### Editorial
Track the number of real rows separately from the sequence length. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(vectors, mask):
    kept = [v for v, flag in zip(vectors, mask) if flag]
    if not kept:
        return [0.0] * len(vectors[0])
    return [sum(c) / len(kept) for c in zip(*kept)]
```

## Frequency threshold
id: drill_5_6
difficulty: medium
minutes: 4
concepts: Language models, Frequency threshold
match: text
placeholder: Three digits, e.g. 007

Type counts are 9, 7, 4, 2, 2 and 1. Keep types appearing at least three times and add four special symbols. Find vocabulary size. Enter three digits.

### Answer
- 007

### Hints
- Count qualifying types once.

### Explanation
Count qualifying types once. Calculate `3+4` to get 7.

## Tied weights
id: drill_5_7
difficulty: medium
minutes: 4
concepts: Language models, Tied weights
match: text
placeholder: Three digits, e.g. 007

Vocabulary size 50, embedding width 8. How many weights are saved by sharing input embeddings and the output projection if both have no bias? Enter three digits.

### Answer
- 400

### Hints
- One entire matrix is reused.

### Explanation
One entire matrix is reused. Calculate `50*8` to get 400.

## Token budget
id: drill_5_8
difficulty: medium
minutes: 4
concepts: Language models, Token budget
match: text
placeholder: Three digits, e.g. 007

A context holds 128 tokens. Instructions need 19 and a reply reserves 37. How many full 12-token examples fit in the remaining space? Enter three digits.

### Answer
- 006

### Hints
- Take only complete examples.

### Explanation
Take only complete examples. Calculate `(128-19-37)//12` to get 6.

## Masking rate
id: drill_5_9
difficulty: medium
minutes: 4
concepts: Language models, Masking rate
match: text
placeholder: Three digits, e.g. 007

You mask 15% of 400 real tokens and replace 80% of those with a mask symbol. How many mask symbols appear? Enter three digits.

### Answer
- 048

### Hints
- Apply both rates sequentially.

### Explanation
Apply both rates sequentially. Calculate `400*0.15*0.8` to get 48.

## Loss in bits
id: drill_5_10
difficulty: medium
minutes: 4
concepts: Language models, Loss in bits
match: text
placeholder: Three digits, e.g. 007

A model gives true tokens probabilities 1/2, 1/8 and 1/4. Find average negative log probability in bits. Enter three digits.

### Answer
- 002

### Hints
- Count negative base-two logarithms.

### Explanation
Count negative base-two logarithms. Calculate `(1+3+2)/3` to get 2.

## Training updates
id: drill_5_11
difficulty: medium
minutes: 4
concepts: Language models, Training updates
match: text
placeholder: Three digits, e.g. 007

Process 96 examples in batches of four with three-batch gradient accumulation for two epochs. Count optimizer updates. Enter three digits.

### Answer
- 016

### Hints
- Each update covers twelve examples.

### Explanation
Each update covers twelve examples. Calculate `96/12*2` to get 16.

## Cosine score
id: drill_5_12
difficulty: medium
minutes: 4
concepts: Language models, Cosine score
match: text
placeholder: Three digits, e.g. 007

Embeddings (3,4) and (1,0) have what cosine similarity multiplied by 100? Enter three digits.

### Answer
- 060

### Hints
- Divide the dot product by both lengths.

### Explanation
Divide the dot product by both lengths. Calculate `100*3/5` to get 60.

## Window overlap
id: drill_5_13
difficulty: medium
minutes: 4
concepts: Language models, Window overlap
match: text
placeholder: Three digits, e.g. 007

Slide an eight-token window by three over a 32-token stream. How many full windows fit? Enter three digits.

### Answer
- 009

### Hints
- Include the window starting at zero.

### Explanation
Include the window starting at zero. Calculate `1+(32-8)//3` to get 9.

## Build a bigram model
id: investigate_5_3
difficulty: medium
minutes: 10
concepts: Language models, Build a bigram model

In Colab, complete this experiment. Count next-token frequencies for a tiny corpus. Compare probabilities with and without add-one smoothing.

### Checklist
- I saved my predictions before running the experiment.
- My smoothed model assigns a nonzero probability to an unseen pair.
- I explained the result and one limitation in a text cell.

### Hints
- Include the full vocabulary in the denominator.

## Check frozen weights
id: investigate_5_4
difficulty: medium
minutes: 10
concepts: Language models, Check frozen weights

In Colab, complete this experiment. Train a classifier over a frozen embedding table for five steps.

### Checklist
- I saved my predictions before running the experiment.
- I checked that the classifier changed and the embeddings stayed fixed.
- I explained the result and one limitation in a text cell.

### Hints
- Clone the original tensors before training.

## Forecast hidden tokens
id: investigate_5_5
difficulty: medium
minutes: 10
concepts: Language models, Forecast hidden tokens

In Colab, complete this experiment. Compare an encoder mask that can use both sides of a missing token with a causal mask.

### Checklist
- I saved my predictions before running the experiment.
- I listed the allowed positions for each objective.
- I explained the result and one limitation in a text cell.

### Hints
- Start with a sentence of five tokens.

## One tokenizer merge
id: merge_pair
difficulty: medium
minutes: 9
concepts: One tokenizer merge

Replace every nonoverlapping adjacent pair (a,b) by token, scanning left to right exactly once. Return the resulting IDs.

### Starter
```python
def solve(ids, a, b, token):
    pass
```

### Solution
```python
def solve(ids, a, b, token):
    out = []
    i = 0
    while i < len(ids):
        hit = ids[i:i+2] == [a,b]
        out.append(token if hit else ids[i])
        i += 2 if hit else 1
    return out
```

### Tests
```python
solve([1,1,1],1,1,8) == [8,1]
solve([],1,2,3)
solve([1,2,1,2],1,2,1)
solve([1,1,2,2],1,2,0)
```

### Hints
- Advance two positions only after a match.

### Editorial
Advance two positions only after a match.

```python
def solve(ids, a, b, token):
    out = []
    i = 0
    while i < len(ids):
        hit = ids[i:i+2] == [a,b]
        out.append(token if hit else ids[i])
        i += 2 if hit else 1
    return out
```

## Ignore padding in perplexity
id: token_perplexity
difficulty: medium
minutes: 9
concepts: Ignore padding in perplexity

Inputs are aligned vectors of true-token probabilities in (0,1] and binary validity flags. Return the exponential of the mean negative natural log probability over valid tokens. At least one token is valid.

### Starter
```python
def solve(prob, mask):
    pass
```

### Solution
```python
def solve(prob, mask):
    import math
    return math.exp(-sum(math.log(p) for p,m in zip(prob,mask) if m)/sum(mask))
```

### Tests
```python
solve([0.5,0.125,1],[1,1,0]) == 4
solve([1],[1])
solve([0.1,0.5,1],[0,1,1])
solve([0.01,0.1],[1,0])
```

### Hints
- Average the losses using the number of valid tokens.

### Editorial
Average the losses using the number of valid tokens.

```python
def solve(prob, mask):
    import math
    return math.exp(-sum(math.log(p) for p,m in zip(prob,mask) if m)/sum(mask))
```

## Low-rank adapter
id: adapter_update
difficulty: medium
minutes: 9
concepts: Low-rank adapter

A row batch x has d columns. Matrix a has shape r by d and b has shape m by r. Using NumPy return just the scaled adapter contribution for each input row as a nested list. Apply a first, then b.

### Starter
```python
def solve(x, a, b, scale):
    pass
```

### Solution
```python
def solve(x, a, b, scale):
    import numpy as np
    return (scale*(np.asarray(x)@np.asarray(a).T@np.asarray(b).T)).tolist()
```

### Tests
```python
solve([[1,2]],[[3,1]],[[2],[1]],2) == [[20,10]]
solve([[0],[2]],[[1],[2]],[[1,2]],1)
solve([[3]],[[1]],[[2]],0)
solve([[1,1],[2,1]],[[2,3]],[[-1]],0.5)
```

### Hints
- With row vectors multiply by the transposes in forward order.

### Editorial
With row vectors multiply by the transposes in forward order.

```python
def solve(x, a, b, scale):
    import numpy as np
    return (scale*(np.asarray(x)@np.asarray(a).T@np.asarray(b).T)).tolist()
```

## Perplexity from probabilities
id: deep_5
difficulty: hard
minutes: 7
concepts: Language models, Perplexity from probabilities
match: text
placeholder: Three digits, e.g. 007

A model assigns probabilities 1/2, 1/4 and 1/8 to three observed tokens. Compute the reciprocal geometric mean of those probabilities. Enter three digits.

### Answer
- 004

### Hints
- Multiply probabilities before taking the cube root.

### Explanation
The product is 1/64. Its cube root is 1/4.

## Compare two tokenizers
id: lab_5
difficulty: hard
minutes: 18
concepts: Language models, Compare two tokenizers

In Colab, complete this experiment. Implement character and whitespace tokenization on three short sentences. Under an eight-token limit, compare truncation and unknown words on a fourth sentence.

### Checklist
- I saved my predictions before running the experiment.
- I fitted both vocabularies on training sentences only and showed the two encodings.
- I explained the result and one limitation in a text cell.

### Hints
- Reserve special IDs before building each vocabulary.

## Smoothed label
id: drill_5_14
difficulty: hard
minutes: 7
concepts: Language models, Smoothed label
match: text
placeholder: Three digits, e.g. 007

A five-class target mixes 90% one-hot and 10% uniform over all five classes. Find the correct class target as a percent. Enter three digits.

### Answer
- 092

### Hints
- The uniform part contributes to the true class too.

### Explanation
The uniform part contributes to the true class too. Calculate `90+10/5` to get 92.

## Corpus perplexity
id: drill_5_15
difficulty: hard
minutes: 7
concepts: Language models, Corpus perplexity
match: text
placeholder: Three digits, e.g. 007

A sentence of two tokens has mean loss one bit and a six-token sentence has mean loss five bits. Find corpus perplexity. Enter three digits.

### Answer
- 016

### Hints
- Weight losses by token count before exponentiation.

### Explanation
Weight losses by token count before exponentiation. Calculate `2**((2+6*5)/8)` to get 16.

## Adapter placement
id: drill_5_16
difficulty: hard
minutes: 7
concepts: Language models, Adapter placement
match: text
placeholder: Three digits, e.g. 007

Apply rank-two adapters to query and value projections in three layers. Each projection is 24 by 16. Count all trained entries with no biases. Enter three digits.

### Answer
- 480

### Hints
- Each adapter uses two factors and each layer gets two adapters.

### Explanation
Each adapter uses two factors and each layer gets two adapters. Calculate `3*2*2*(24+16)` to get 480.

## Decoding temperature
id: drill_5_17
difficulty: hard
minutes: 7
concepts: Language models, Decoding temperature
match: text
placeholder: Three digits, e.g. 007

Two logits differ by ln 2. Divide logits by a temperature of 0.5. Give the larger probability as a percent. Enter three digits.

### Answer
- 080

### Hints
- Halving temperature squares the original odds.

### Explanation
Halving temperature squares the original odds. Calculate `100*4/5` to get 80.

## Compare adaptation budgets
id: investigate_5_6
difficulty: hard
minutes: 18
concepts: Language models, Compare adaptation budgets

In Colab, complete this experiment. Build a low-rank update for a 16 by 16 frozen matrix. Try ranks one and four on the same synthetic target matrix.

### Checklist
- I saved my predictions before running the experiment.
- I plotted error against the number of trainable parameters.
- I explained the result and one limitation in a text cell.

### Hints
- Initialize one factor randomly so both gradients do not vanish.

## Audit language bias
id: investigate_5_7
difficulty: hard
minutes: 18
concepts: Language models, Audit language bias

In Colab, complete this experiment. Construct paired synthetic sentences that vary one irrelevant word. Test a bag-of-words classifier trained on a deliberately skewed sample.

### Checklist
- I saved my predictions before running the experiment.
- I measured paired prediction flips before and after balancing the training examples.
- I explained the result and one limitation in a text cell.

### Hints
- Use matching context to isolate the changed feature.

## Transfer to packing
id: transfer_5_18
difficulty: hard
minutes: 7
concepts: Language models, Transfer to packing
match: text
placeholder: Three digits, e.g. 007

Pack sequences of lengths 4, 5 and 6 with no separators. How many entries must be removed from the ordinary lower triangular causal mask to forbid cross-sequence attention? Enter three digits.

### Answer
- 074

### Hints
- Every later segment must ignore all earlier segments.

### Explanation
Every later segment must ignore all earlier segments. Calculate `5*4+6*(4+5)` to get 74.

## Finale · Translate under a budget
id: finale_5_19
difficulty: hard
minutes: 7
concepts: Language models, Finale · Translate under a budget
match: text
placeholder: Three digits, e.g. 007

Three beams each propose five tokens per step for six steps. The first step has only one active beam. Exactly two proposed tokens per active beam are blocked each step. Count legal candidate expansions before pruning across all steps. Enter three digits.

### Answer
- 048

### Hints
- Count active beams over time and multiply by legal choices.

### Explanation
Count active beams over time and multiply by legal choices. Calculate `(1+5*3)*(5-2)` to get 48.

# Vision and detection
Track spatial dimensions and judge predicted objects and masks.

## Did we find the same object?
id: boxes
difficulty: easy
minutes: 6
concepts: Vision and detection, Did we find the same object?

Two boxes can overlap without agreeing. Intersection over union (IoU) measures the fraction of their combined area that both cover.

<figure class="diagram">
<svg role="img" aria-label="Areas 12 and 12,Overlap 9,Union 15" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Areas 12 and 12</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Overlap 9</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Union 15</text>
</svg>
<figcaption>Subtract the intersection once because it was counted in both areas.</figcaption>
</figure>

Take two 4 by 3 boxes, one shifted right by one unit. Their overlap is 3 by 3, so IoU is $9/(12+12-9)=0.6$. With corner coordinates, overlap width is the smaller right edge minus the larger left edge, clamped at zero. Do the same for height.

**Predict before reading on.** What is the IoU when boxes only touch at one edge?

<details><summary>Check your reasoning</summary>

Zero. An edge has no area. Define how your code handles two empty boxes too.

</details>

#### Go deeper

Non-maximum suppression keeps the highest score and removes lower-scored boxes of the same class whose overlap exceeds a threshold. Repeat with the survivors. If the threshold is too low, nearby distinct objects may disappear. Test both crowded scenes and isolated examples.

## Recover a boundary after pooling
id: unet
difficulty: easy
minutes: 6
concepts: Vision and detection, Recover a boundary after pooling

An encoder shrinks an image to learn context. A decoder grows it again. How can it recover the exact edge of a small object?

<figure class="diagram">
<svg role="img" aria-label="32 × 32 detail,16 × 16 context,32 × 32 mask" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">32 × 32 detail</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">16 × 16 context</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">32 × 32 mask</text>
</svg>
<figcaption>A U-Net skip connection brings fine detail directly to a matching decoder stage.</figcaption>
</figure>

A stride-one 3 by 3 convolution with padding one keeps the width. A 2 by 2 pool with stride two halves it. Upsample the decoder to match the encoder’s grid before concatenating along the channel axis. Joining 16 and 24 channels gives 40.

**Predict before reading on.** Why can a skip connection help a thin line survive?

<details><summary>Check your reasoning</summary>

It carries high-resolution evidence that pooling may erase. The decoder can combine that evidence with context.

</details>

#### Go deeper

For a binary mask, Dice equals twice the overlap divided by the sum of foreground counts. Predicting background everywhere may give high pixel accuracy on a tiny object and zero Dice. Decide explicitly how to score two empty masks. For multiclass labels use nearest-neighbor resizing to preserve class IDs.

## Box area
id: check_6
difficulty: easy
minutes: 2
concepts: Vision and detection, Box area
match: text
placeholder: Three digits, e.g. 007

A rectangle has corners (2,1) and (8,6) in continuous coordinates. What is its area? Enter three digits.

### Answer
- 030

### Hints
- Subtract coordinates to find side lengths.

### Explanation
Width 6 times height 5 gives 30.

## Channel stacking
id: drill_6_1
difficulty: easy
minutes: 2
concepts: Vision and detection, Channel stacking
match: text
placeholder: Three digits, e.g. 007

A grid of width 8 and height 6 has four channels. Count entries. Enter three digits.

### Answer
- 192

### Hints
- Use spatial area times channels.

### Explanation
Use spatial area times channels. Calculate `8*6*4` to get 192.

## Strided width
id: drill_6_2
difficulty: easy
minutes: 2
concepts: Vision and detection, Strided width
match: text
placeholder: Three digits, e.g. 007

A width-15 input uses an unpadded width-3 filter of stride two. Find output width. Enter three digits.

### Answer
- 007

### Hints
- Count valid starts from zero through twelve.

### Explanation
Count valid starts from zero through twelve. Calculate `1+(15-3)//2` to get 7.

## Upsampling
id: drill_6_3
difficulty: easy
minutes: 2
concepts: Vision and detection, Upsampling
match: text
placeholder: Three digits, e.g. 007

A square feature grid of side six is doubled in both dimensions. How many spatial positions result? Enter three digits.

### Answer
- 144

### Hints
- Square the new side length.

### Explanation
Square the new side length. Calculate `(6*2)**2` to get 144.

## Foreground recall
id: drill_6_4
difficulty: easy
minutes: 2
concepts: Vision and detection, Foreground recall
match: text
placeholder: Three digits, e.g. 007

A mask recovers 18 of 24 actual object pixels. Give recall as a percentage. Enter three digits.

### Answer
- 075

### Hints
- Compare hits with the ground truth.

### Explanation
Compare hits with the ground truth. Calculate `100*18/24` to get 75.

## Box center
id: drill_6_5
difficulty: easy
minutes: 2
concepts: Vision and detection, Box center
match: text
placeholder: Three digits, e.g. 007

Horizontal box edges lie at 14 and 32. Find the center coordinate. Enter three digits.

### Answer
- 023

### Hints
- Average the two edges.

### Explanation
Average the two edges. Calculate `(14+32)/2` to get 23.

## Draw two boxes
id: investigate_6_1
difficulty: easy
minutes: 5
concepts: Vision and detection, Draw two boxes

In Colab, complete this experiment. Plot a pair of rectangles with a known overlap and label the shared area.

### Checklist
- I saved my predictions before running the experiment.
- My computed IoU agrees with a count of grid cells.
- I explained the result and one limitation in a text cell.

### Hints
- Use integer corners and continuous lengths.

## View an edge
id: investigate_6_2
difficulty: easy
minutes: 5
concepts: Vision and detection, View an edge

In Colab, complete this experiment. Convolve a synthetic vertical step with a horizontal difference filter.

### Checklist
- I saved my predictions before running the experiment.
- I marked where the response is nonzero.
- I explained the result and one limitation in a text cell.

### Hints
- Try a kernel with entries −1 and 1.

## Overlapping predictions
id: speed_6_1
difficulty: medium
minutes: 3
concepts: Vision and detection, Overlapping predictions
match: text
placeholder: Three digits, e.g. 007

Two squares of side 6 share a 4 by 6 strip. Give IoU as a percent. Enter three digits.

### Answer
- 050

### Hints
- Subtract overlap once in the union.

### Explanation
24 divided by (36+36−24) is one half.

## Decoder channels
id: speed_6_2
difficulty: medium
minutes: 3
concepts: Vision and detection, Decoder channels
match: text
placeholder: Three digits, e.g. 007

A U-Net joins a 24-channel skip with a 16-channel decoder by concatenation. A biased 1 by 1 convolution maps the result to 7 channels. Count weights and biases. Enter three digits.

### Answer
- 287

### Hints
- Concatenation adds channels.

### Explanation
Each output has 40 weights and a bias, giving 7×41.

## Mask quality
id: speed_6_3
difficulty: medium
minutes: 3
concepts: Vision and detection, Mask quality
match: text
placeholder: Three digits, e.g. 007

A prediction has 30 foreground pixels, truth has 50, and 24 overlap. Give Dice as a percentage. Enter three digits.

### Answer
- 060

### Hints
- Use twice the intersection.

### Explanation
48 divided by 80 gives 0.6.

## Measure overlap
id: box_overlap
difficulty: medium
minutes: 9
concepts: Vision and detection, Measure overlap

Boxes are lists of left, top, right and bottom coordinates in continuous space. Edges are ordered and zero area is allowed. Return intersection over union, or zero for an empty union.

### Starter
```python
def solve(a, b):
    pass
```

### Solution
```python
def solve(a, b):
    def area(t):
        return (t[2]-t[0]) * (t[3]-t[1])
    overlap = 1
    for i in (0, 1):
        overlap *= max(0, min(a[i+2], b[i+2]) - max(a[i], b[i]))
    union = area(a) + area(b) - overlap
    return overlap / union if union else 0
```

### Tests
```python
solve([0,0,2,2],[0,0,1,1]) == 0.25
solve([0,0,0,0],[1,1,1,1]) == 0
solve([-1,-1,1,1],[2,2,4,4]) == 0
solve([0,0,3,3],[1,0,4,3]) == 0.5
```

### Hints
- Clamp each overlap length separately, then multiply.

### Editorial
Clamp each overlap length separately, then multiply. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(a, b):
    def area(t):
        return (t[2]-t[0]) * (t[3]-t[1])
    overlap = 1
    for i in (0, 1):
        overlap *= max(0, min(a[i+2], b[i+2]) - max(a[i], b[i]))
    union = area(a) + area(b) - overlap
    return overlap / union if union else 0
```

## Dilated kernel
id: drill_6_6
difficulty: medium
minutes: 4
concepts: Vision and detection, Dilated kernel
match: text
placeholder: Three digits, e.g. 007

A filter has width five and dilation three. Find its effective width. Enter three digits.

### Answer
- 013

### Hints
- Count four intervals plus one endpoint.

### Explanation
Count four intervals plus one endpoint. Calculate `(5-1)*3+1` to get 13.

## Depthwise layer
id: drill_6_7
difficulty: medium
minutes: 4
concepts: Vision and detection, Depthwise layer
match: text
placeholder: Three digits, e.g. 007

A depthwise convolution uses one 3 by 3 kernel and one bias per channel on 12 channels. Count parameters. Enter three digits.

### Answer
- 120

### Hints
- No mixing across channels occurs here.

### Explanation
No mixing across channels occurs here. Calculate `12*(9+1)` to get 120.

## Grid anchors
id: drill_6_8
difficulty: medium
minutes: 4
concepts: Vision and detection, Grid anchors
match: text
placeholder: Three digits, e.g. 007

A 12 by 8 detection grid uses five anchors per location. How many candidate boxes exist before filtering? Enter three digits.

### Answer
- 480

### Hints
- Multiply positions by anchors.

### Explanation
Multiply positions by anchors. Calculate `12*8*5` to get 480.

## Detection precision
id: drill_6_9
difficulty: medium
minutes: 4
concepts: Vision and detection, Detection precision
match: text
placeholder: Three digits, e.g. 007

There are eight predictions. Five match different objects. Two duplicate those matches and one hits background. Give precision per thousand. Enter three digits.

### Answer
- 625

### Hints
- Only one match per ground truth counts.

### Explanation
Only one match per ground truth counts. Calculate `1000*5/8` to get 625.

## IoU from Dice
id: drill_6_10
difficulty: medium
minutes: 4
concepts: Vision and detection, IoU from Dice
match: text
placeholder: Three digits, e.g. 007

A segmentation has Dice 0.8. Give IoU multiplied by 300. Enter three digits.

### Answer
- 200

### Hints
- Use IoU = Dice divided by (2 − Dice).

### Explanation
Use IoU = Dice divided by (2 − Dice). Calculate `300*0.8/(2-0.8)` to get 200.

## Grouped filters
id: drill_6_11
difficulty: medium
minutes: 4
concepts: Vision and detection, Grouped filters
match: text
placeholder: Three digits, e.g. 007

A 3 by 3 convolution has 12 inputs, 16 outputs and four groups. Count parameters including bias. Enter three digits.

### Answer
- 448

### Hints
- Each output reads one group of input channels.

### Explanation
Each output reads one group of input channels. Calculate `16*(9*3+1)` to get 448.

## Border padding
id: drill_6_12
difficulty: medium
minutes: 4
concepts: Vision and detection, Border padding
match: text
placeholder: Three digits, e.g. 007

A width-23 signal must keep its width with stride one, kernel width five and dilation two. Find symmetric padding on each side. Enter three digits.

### Answer
- 004

### Hints
- Half the extra span goes on each side.

### Explanation
Half the extra span goes on each side. Calculate `(5-1)*2/2` to get 4.

## Pooling gradient
id: drill_6_13
difficulty: medium
minutes: 4
concepts: Vision and detection, Pooling gradient
match: text
placeholder: Three digits, e.g. 007

Max pooling windows of width two and stride one see values 1, 6, 3. Output gradients are 4 and 7. Find the gradient at the middle input. Enter three digits.

### Answer
- 011

### Hints
- Both windows select the same maximum.

### Explanation
Both windows select the same maximum. Calculate `4+7` to get 11.

## Explore aliasing
id: investigate_6_3
difficulty: medium
minutes: 10
concepts: Vision and detection, Explore aliasing

In Colab, complete this experiment. Subsample alternating stripes by a factor of two, with and without average pooling first.

### Checklist
- I saved my predictions before running the experiment.
- I compared two starting offsets.
- I explained the result and one limitation in a text cell.

### Hints
- Examine the mean intensity after downsampling.

## Inspect a skip
id: investigate_6_4
difficulty: medium
minutes: 10
concepts: Vision and detection, Inspect a skip

In Colab, complete this experiment. Use PyTorch to concatenate an upsampled decoder grid with an encoder grid, then use a 1 by 1 convolution.

### Checklist
- I saved my predictions before running the experiment.
- I showed shapes at each step.
- I explained the result and one limitation in a text cell.

### Hints
- Keep the batch dimension first.

## Score a segmentation
id: investigate_6_5
difficulty: medium
minutes: 10
concepts: Vision and detection, Score a segmentation

In Colab, complete this experiment. Construct two small binary masks with equal pixel accuracy but different Dice scores.

### Checklist
- I saved my predictions before running the experiment.
- I displayed both confusion matrices and masks.
- I explained the result and one limitation in a text cell.

### Hints
- Change the balance of false positives and misses.

## Batch mask Dice
id: mask_dice
difficulty: medium
minutes: 9
concepts: Batch mask Dice

Each row is a flattened binary mask. Compute Dice per pair. Give two empty masks a score of one. Return a list.

### Starter
```python
def solve(pred, truth):
    pass
```

### Solution
```python
def solve(pred, truth):
    out = []
    for p,t in zip(pred,truth):
        n = sum(p)+sum(t)
        out.append(2*sum(a*b for a,b in zip(p,t))/n if n else 1)
    return out
```

### Tests
```python
solve([[1,1],[0,0]],[[0,0],[0,0]]) == [0,1]
solve([[1,0]],[[1,1]])
solve([[1],[0]],[[1],[1]])
solve([[1,0,1]],[[0,1,1]])
```

### Hints
- Count shared foreground twice and divide by the combined foreground size.

### Editorial
Count shared foreground twice and divide by the combined foreground size.

```python
def solve(pred, truth):
    out = []
    for p,t in zip(pred,truth):
        n = sum(p)+sum(t)
        out.append(2*sum(a*b for a,b in zip(p,t))/n if n else 1)
    return out
```

## Greedy object matching
id: match_boxes
difficulty: medium
minutes: 9
concepts: Greedy object matching

Rows are predictions sorted by confidence. Columns are true objects. For each row choose the highest IoU among unmatched objects at or above threshold. Break ties by smaller column. Return indices or −1 for misses.

### Starter
```python
def solve(ious, threshold):
    pass
```

### Solution
```python
def solve(ious, threshold):
    used = set()
    out = []
    for row in ious:
        ok = [j for j,x in enumerate(row) if j not in used and x>=threshold]
        best = max(ok,key=row.__getitem__,default=-1)
        out.append(best)
        used.add(best)
    return out
```

### Tests
```python
solve([[0.8,0.8],[0.9,0.6],[1,1]],0.5) == [0,1,-1]
solve([[],[]],0)
solve([[0,0.5],[0.1,1]],0.5)
solve([],0.3)
```

### Hints
- Keep a set of used columns. Search only eligible columns in each row.

### Editorial
Keep a set of used columns. Search only eligible columns in each row.

```python
def solve(ious, threshold):
    used = set()
    out = []
    for row in ious:
        ok = [j for j,x in enumerate(row) if j not in used and x>=threshold]
        best = max(ok,key=row.__getitem__,default=-1)
        out.append(best)
        used.add(best)
    return out
```

## Resize a label grid
id: upsample_mask
difficulty: medium
minutes: 9
concepts: Resize a label grid

Enlarge or reduce a nonempty label grid to positive height and width. For each output coordinate map to the original by multiplying by original size divided by new size and rounding down. Return the resized grid.

### Starter
```python
def solve(mask, height, width):
    pass
```

### Solution
```python
def solve(mask, height, width):
    return [[mask[i*len(mask)//height][j*len(mask[0])//width] for j in range(width)] for i in range(height)]
```

### Tests
```python
solve([[1,2]],2,3) == [[1,1,2],[1,1,2]]
solve([[1,2],[3,4]],1,1)
solve([[9]],3,2)
solve([[1],[2],[3]],2,2)
```

### Hints
- Use integer floor division independently for row and column.

### Editorial
Use integer floor division independently for row and column.

```python
def solve(mask, height, width):
    return [[mask[i*len(mask)//height][j*len(mask[0])//width] for j in range(width)] for i in range(height)]
```

## Effective field
id: deep_6
difficulty: hard
minutes: 7
concepts: Vision and detection, Effective field
match: text
placeholder: Three digits, e.g. 007

Start at a single pixel. Apply a 3-wide convolution with stride 2, a 3-wide convolution with dilation 2 and stride 1, then pooling of width and stride 2. Find the interior receptive field width. Enter three digits.

### Answer
- 013

### Hints
- Maintain the spacing between neighboring outputs.

### Explanation
After the first layer width is 3 and spacing 2. Add 4×2 for dilation, then 1×2 for pooling.

## Investigate suppression
id: lab_6
difficulty: hard
minutes: 18
concepts: Vision and detection, Investigate suppression

In Colab, complete this experiment. Create three boxes where the middle box overlaps both others but they do not overlap each other. Compare greedy suppression with different confidence orders.

### Checklist
- I saved my predictions before running the experiment.
- I gave the threshold, surviving IDs and a drawing for each ordering.
- I explained the result and one limitation in a text cell.

### Hints
- Try width 6 and starts 0, 3 and 6. Use a threshold below one third.

## Suppression chain
id: drill_6_14
difficulty: hard
minutes: 7
concepts: Vision and detection, Suppression chain
match: text
placeholder: Three digits, e.g. 007

Three width-six boxes at x starts 0, 3, 6 have identical top and bottom coordinates. The middle scores highest. Suppress IoU strictly above 0.4. How many survive? Enter three digits.

### Answer
- 003

### Hints
- Neighbor IoU is three divided by nine. Compare it with the threshold.

### Explanation
Neighbor IoU is three divided by nine. Compare it with the threshold. Calculate `3` to get 3.

## Two-stage resizing
id: drill_6_15
difficulty: hard
minutes: 7
concepts: Vision and detection, Two-stage resizing
match: text
placeholder: Three digits, e.g. 007

Resize an image from 80 by 60 to 160 by 120, then crop 18 pixels from the left and 10 from the top. A point started at (31,23). Give the sum of final coordinates. Enter three digits.

### Answer
- 080

### Hints
- Scale first, then translate.

### Explanation
Scale first, then translate. Calculate `2*(31+23)-18-10` to get 80.

## Sparse mask trap
id: drill_6_16
difficulty: hard
minutes: 7
concepts: Vision and detection, Sparse mask trap
match: text
placeholder: Three digits, e.g. 007

In 800 pixels there are 40 foreground pixels. Model A predicts only background. Model B has 30 true positives and 20 false positives. How many more correct pixels does B have than A? Enter three digits.

### Answer
- 010

### Hints
- B gains foreground hits and loses background hits.

### Explanation
B gains foreground hits and loses background hits. Calculate `30-20` to get 10.

## Separable savings
id: drill_6_17
difficulty: hard
minutes: 7
concepts: Vision and detection, Separable savings
match: text
placeholder: Three digits, e.g. 007

Replace a regular 3 by 3 convolution from 8 to 12 channels by depthwise 3 by 3 and pointwise 1 by 1. Ignore biases. Count weights saved. Enter three digits.

### Answer
- 696

### Hints
- Subtract both new weight counts from the dense count.

### Explanation
Subtract both new weight counts from the dense count. Calculate `9*8*12-9*8-8*12` to get 696.

## Implement greedy suppression
id: investigate_6_6
difficulty: hard
minutes: 18
concepts: Vision and detection, Implement greedy suppression

In Colab, complete this experiment. Write class-aware NMS with a stable tie break. Test two identical boxes with different labels.

### Checklist
- I saved my predictions before running the experiment.
- I tested equal scores, empty input and disjoint boxes.
- I explained the result and one limitation in a text cell.

### Hints
- Sort once and suppress only boxes sharing a class.

## Audit a U-Net
id: investigate_6_7
difficulty: hard
minutes: 18
concepts: Vision and detection, Audit a U-Net

In Colab, complete this experiment. Build a tiny two-level encoder and decoder on a 31 by 33 input. Show why doubling sizes alone breaks a skip connection.

### Checklist
- I saved my predictions before running the experiment.
- My final mask matches the original grid in both dimensions.
- I explained the result and one limitation in a text cell.

### Hints
- Interpolate to the stored skip shape.

## Transfer to satellite tiles
id: transfer_6_18
difficulty: hard
minutes: 7
concepts: Vision and detection, Transfer to satellite tiles
match: text
placeholder: Three digits, e.g. 007

Extract full 32 by 32 tiles with stride 16 from a 128 by 96 image. Each tile produces three candidate boxes. Count candidates. Enter three digits.

### Answer
- 105

### Hints
- Count valid windows independently on both axes.

### Explanation
Count valid windows independently on both axes. Calculate `(1+(128-32)//16)*(1+(96-32)//16)*3` to get 105.

## Finale · Mask threshold
id: finale_6_19
difficulty: hard
minutes: 7
concepts: Vision and detection, Finale · Mask threshold
match: text
placeholder: Three digits, e.g. 007

A mask has 30 true positives, 10 false positives and 20 misses. Lowering the threshold adds 10 hits and 20 false positives. Give the new IoU multiplied by 100. Enter three digits.

### Answer
- 050

### Hints
- The true foreground size stays fixed at 50. Add final false positives for the union.

### Explanation
The true foreground size stays fixed at 50. Add final false positives for the union. Calculate `100*40/(50+30)` to get 50.

# Generative AI
Compare reconstruction, adversarial learning and denoising.

## Compress an image and sample a new one
id: latent
difficulty: easy
minutes: 6
concepts: Generative AI, Compress an image and sample a new one

An autoencoder maps a drawing to a short code and reconstructs it. Picking a random code may place you in a region the decoder has never seen.

<figure class="diagram">
<svg role="img" aria-label="Encode x,Sample z,Decode x̂" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Encode x</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Sample z</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Decode x̂</text>
</svg>
<figcaption>A variational autoencoder learns a distribution of possible codes for each input.</figcaption>
</figure>

A variational autoencoder (VAE) encoder predicts a mean and log variance. With standard normal noise $e$, use $z=\mu+\exp(0.5\log v)e$. This keeps a differentiable path to both parameters. The loss balances reconstruction error and a Kullback–Leibler (KL) penalty that encourages overlap with a simple prior.

**Predict before reading on.** What if the mean is zero and variance is one?

<details><summary>Check your reasoning</summary>

The KL penalty is zero. The sample still varies because the noise is random.

</details>

#### Go deeper

For a one-dimensional standard normal prior, KL is $(\mu^2+v-1-\log v)/2$. A generative adversarial network (GAN) takes another route. Its generator tries to fool a discriminator trained on real and generated data. A generator that always draws one convincing digit may fool a weak critic while missing most of the distribution.

## Undo one step of diffusion
id: noise
difficulty: easy
minutes: 6
concepts: Generative AI, Undo one step of diffusion

Imagine a clean pixel mixed with noise. A diffusion model sees the noisy value and a time label. It learns to estimate the noise added at that level.

<figure class="diagram">
<svg role="img" aria-label="Clean × 0.8,Noise × 0.6,Add the terms" viewBox="0 0 418 56" width="540" style="max-width:100%" text-anchor="middle" font-size="12">
<rect x="6" y="5" width="122" height="46" rx="7" fill="#d7eeff"/><text x="67" y="32" fill="#102840">Clean × 0.8</text><text x="138" y="32" fill="currentColor">→</text><rect x="148" y="5" width="122" height="46" rx="7" fill="#ffe6ad"/><text x="209" y="32" fill="#102840">Noise × 0.6</text><text x="280" y="32" fill="currentColor">→</text><rect x="290" y="5" width="122" height="46" rx="7" fill="#c8f7dc"/><text x="351" y="32" fill="#102840">Add the terms</text>
</svg>
<figcaption>The squared coefficients add to one. The clean and random parts have different roles.</figcaption>
</figure>

Write $x_t=a x_0+b e$. If $x_0=5$, $e=2$, $a=0.8$ and $b=0.6$, then $x_t=5.2$. With estimated noise 1.5, recover $(5.2-0.6×1.5)/0.8=5.375$. A small noise error matters more when $a$ is tiny.

**Predict before reading on.** Why can’t the rearranged formula recover the original at zero signal?

<details><summary>Check your reasoning</summary>

Division by zero is undefined. Pure noise alone cannot identify which original produced it.

</details>

#### Go deeper

A denoising diffusion probabilistic model (DDPM) learns across many noise levels and samples by applying reverse steps. Latent diffusion systems such as Stable Diffusion operate on encoded images. A denoiser can attend to text embeddings, then a decoder maps the resulting latent to pixels. Use synthetic data or material you have permission to use.

## Noise mixture
id: check_7
difficulty: easy
minutes: 2
concepts: Generative AI, Noise mixture
match: text
placeholder: Three digits, e.g. 007

A clean value 10 is multiplied by 0.8 and noise 5 by 0.6. What is the noisy value? Enter three digits.

### Answer
- 011

### Hints
- Add both weighted terms.

### Explanation
8+3 gives 11.

## Latent mean
id: drill_7_1
difficulty: easy
minutes: 2
concepts: Generative AI, Latent mean
match: text
placeholder: Three digits, e.g. 007

A VAE uses mean 7 and standard deviation 3 with a noise draw of −1. Find its sample. Enter three digits.

### Answer
- 004

### Hints
- Scale the draw before adding the mean.

### Explanation
Scale the draw before adding the mean. Calculate `7-3` to get 4.

## Compression ratio
id: drill_7_2
difficulty: easy
minutes: 2
concepts: Generative AI, Compression ratio
match: text
placeholder: Three digits, e.g. 007

A 32 by 32 grayscale image becomes a 16-number vector. Give the ratio of input entries to code entries. Enter three digits.

### Answer
- 064

### Hints
- Divide original size by code length.

### Explanation
Divide original size by code length. Calculate `32*32/16` to get 64.

## Reconstruction loss
id: drill_7_3
difficulty: easy
minutes: 2
concepts: Generative AI, Reconstruction loss
match: text
placeholder: Three digits, e.g. 007

Original values 1, 4 and 8 are reconstructed as 3, 2 and 6. Find mean squared error. Enter three digits.

### Answer
- 004

### Hints
- Average the squared differences.

### Explanation
Average the squared differences. Calculate `(4+4+4)/3` to get 4.

## Mode coverage
id: drill_7_4
difficulty: easy
minutes: 2
concepts: Generative AI, Mode coverage
match: text
placeholder: Three digits, e.g. 007

Generated data covers six of eight possible categories. Give coverage as a percent. Enter three digits.

### Answer
- 075

### Hints
- Count distinct categories.

### Explanation
Count distinct categories. Calculate `100*6/8` to get 75.

## Denoiser calls
id: drill_7_5
difficulty: easy
minutes: 2
concepts: Generative AI, Denoiser calls
match: text
placeholder: Three digits, e.g. 007

A sampler uses 25 steps and two network calls per step. Count calls. Enter three digits.

### Answer
- 050

### Hints
- Multiply steps by calls per step.

### Explanation
Multiply steps by calls per step. Calculate `25*2` to get 50.

## Visualize noise
id: investigate_7_1
difficulty: easy
minutes: 5
concepts: Generative AI, Visualize noise

In Colab, complete this experiment. Corrupt a synthetic ramp with three levels of Gaussian noise.

### Checklist
- I saved my predictions before running the experiment.
- I kept a shared noise draw for a fair comparison.
- I explained the result and one limitation in a text cell.

### Hints
- Plot all three with identical axes.

## Draw a code
id: investigate_7_2
difficulty: easy
minutes: 5
concepts: Generative AI, Draw a code

In Colab, complete this experiment. Sample 1,000 values with mean 2 and variance 4. Compare empirical moments.

### Checklist
- I saved my predictions before running the experiment.
- My standard deviation is close to two.
- I explained the result and one limitation in a text cell.

### Hints
- Multiply a standard normal by the standard deviation.

## Gaussian penalty
id: speed_7_1
difficulty: medium
minutes: 3
concepts: Generative AI, Gaussian penalty
match: text
placeholder: Three digits, e.g. 007

For variance one, a VAE has mean vector (2,4). Compute the KL divergence to a standard normal with independent dimensions, in nats. Enter three digits.

### Answer
- 010

### Hints
- Sum the one-dimensional penalties.

### Explanation
Variances cancel, leaving half of 4+16.

## Recover the signal
id: speed_7_2
difficulty: medium
minutes: 3
concepts: Generative AI, Recover the signal
match: text
placeholder: Three digits, e.g. 007

Given noisy value 13, noise estimate 3 and coefficients 0.8 for clean and 0.6 for noise, recover the estimated clean value. Enter three digits.

### Answer
- 014

### Hints
- Subtract the weighted noise and divide by signal strength.

### Explanation
(13−1.8)/0.8 is 14.

## Latent grid
id: speed_7_3
difficulty: medium
minutes: 3
concepts: Generative AI, Latent grid
match: text
placeholder: Three digits, e.g. 007

An encoder reduces each spatial side of a 64 by 64 RGB image by a factor of 8 and emits four channels. Count latent scalars. Enter three digits.

### Answer
- 256

### Hints
- Shrink both sides before counting channels.

### Explanation
8×8×4 gives 256.

## Sample a latent vector
id: vae_draw
difficulty: medium
minutes: 8
concepts: Generative AI, Sample a latent vector

Use PyTorch. Given equal-length lists of means, natural log variances and fixed noise, return a sample as a list using the reparameterization trick. Do not draw new noise.

### Starter
```python
def solve(mu, logvar, eps):
    pass
```

### Solution
```python
def solve(mu, logvar, eps):
    import torch
    m, v, e = [torch.tensor(t, dtype=torch.float64) for t in (mu, logvar, eps)]
    return (m + (0.5 * v).exp() * e).tolist()
```

### Tests
```python
solve([1,2],[0,0],[3,-1]) == [4,1]
solve([0],[1.3862943611198906],[2]) == [4]
solve([3],[4],[0]) == [3]
solve([2,-4],[-2,2],[-3,1])
```

### Hints
- Exponentiate half the log variance to get a standard deviation.

### Editorial
Exponentiate half the log variance to get a standard deviation. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(mu, logvar, eps):
    import torch
    m, v, e = [torch.tensor(t, dtype=torch.float64) for t in (mu, logvar, eps)]
    return (m + (0.5 * v).exp() * e).tolist()
```

## Denoise a batch
id: recover_clean
difficulty: medium
minutes: 10
concepts: Generative AI, Denoise a batch

Each row of noisy is signal[i] times a clean vector plus sqrt(1−signal[i]²) times the corresponding noise row. Coefficients lie in (0,1]. Given both matrices and the signal list, recover the clean rows as nested lists.

### Starter
```python
def solve(noisy, noise, signal):
    pass
```

### Solution
```python
def solve(noisy, noise, signal):
    from math import sqrt
    return [[(x - sqrt(1-a*a)*e)/a for x,e in zip(row, errors)]
            for row, errors, a in zip(noisy, noise, signal)]
```

### Tests
```python
solve([[7,8]],[[4,2]],[1]) == [[7,8]]
solve([[5],[8]],[[1],[2]],[0.6,0.8]) == [[7],[8.5]]
solve([[0,0]],[[0,0]],[0.5]) == [[0,0]]
solve([[3,2,1],[7,4,6]],[[1,2,3],[-1,-1,0]],[0.3,0.9])
```

### Hints
- Use one pair of coefficients per row and subtract noise before dividing.

### Editorial
Use one pair of coefficients per row and subtract noise before dividing. Trace the smallest example first, then compare your result on a boundary case.

```python
def solve(noisy, noise, signal):
    from math import sqrt
    return [[(x - sqrt(1-a*a)*e)/a for x,e in zip(row, errors)]
            for row, errors, a in zip(noisy, noise, signal)]
```

## Signal power
id: drill_7_6
difficulty: medium
minutes: 4
concepts: Generative AI, Signal power
match: text
placeholder: Three digits, e.g. 007

An independent unit-variance signal is multiplied by 0.6 and unit-variance noise by 0.8. What percent of total variance comes from the signal? Enter three digits.

### Answer
- 036

### Hints
- Variance scales with the squared coefficient.

### Explanation
Variance scales with the squared coefficient. Calculate `100*0.6**2` to get 36.

## Image bottleneck
id: drill_7_7
difficulty: medium
minutes: 4
concepts: Generative AI, Image bottleneck
match: text
placeholder: Three digits, e.g. 007

An encoder compresses a 128 by 128 RGB image to 16 by 16 by four. Find the scalar compression ratio. Enter three digits.

### Answer
- 048

### Hints
- Include channels on both sides.

### Explanation
Include channels on both sides. Calculate `128*128*3/(16*16*4)` to get 48.

## Generator updates
id: drill_7_8
difficulty: medium
minutes: 4
concepts: Generative AI, Generator updates
match: text
placeholder: Three digits, e.g. 007

Over 80 cycles, a GAN takes four discriminator steps and one generator step per cycle. Count all optimizer steps. Enter three digits.

### Answer
- 400

### Hints
- Count the two networks separately.

### Explanation
Count the two networks separately. Calculate `80*(4+1)` to get 400.

## Conditional guidance
id: drill_7_9
difficulty: medium
minutes: 4
concepts: Generative AI, Conditional guidance
match: text
placeholder: Three digits, e.g. 007

Unconditional prediction is 2, conditional prediction is 8 and guidance scale is 1.5. Compute unconditional plus scale times their difference, conditional minus unconditional. Enter three digits.

### Answer
- 011

### Hints
- Scale only the difference.

### Explanation
Scale only the difference. Calculate `2+1.5*(8-2)` to get 11.

## Schedule product
id: drill_7_10
difficulty: medium
minutes: 4
concepts: Generative AI, Schedule product
match: text
placeholder: Three digits, e.g. 007

Two diffusion transitions retain variance fractions 0.9 and 0.8. Give cumulative retained signal power in percent. Enter three digits.

### Answer
- 072

### Hints
- The second fraction acts on what remains.

### Explanation
The second fraction acts on what remains. Calculate `100*0.9*0.8` to get 72.

## Weighted objective
id: drill_7_11
difficulty: medium
minutes: 4
concepts: Generative AI, Weighted objective
match: text
placeholder: Three digits, e.g. 007

A beta-VAE has reconstruction loss 35 and KL loss 7. Compute total loss at beta 4. Enter three digits.

### Answer
- 063

### Hints
- Weight the regularizer only.

### Explanation
Weight the regularizer only. Calculate `35+4*7` to get 63.

## Linear decoder
id: drill_7_12
difficulty: medium
minutes: 4
concepts: Generative AI, Linear decoder
match: text
placeholder: Three digits, e.g. 007

A decoder maps eight latent values directly to 64 pixels with one bias per pixel. Count trainable parameters. Enter three digits.

### Answer
- 576

### Hints
- One row and one bias produce each pixel.

### Explanation
One row and one bias produce each pixel. Calculate `64*(8+1)` to get 576.

## Noise prediction
id: drill_7_13
difficulty: medium
minutes: 4
concepts: Generative AI, Noise prediction
match: text
placeholder: Three digits, e.g. 007

A model predicts (2,−3,1) for noise (4,−1,3). Give the sum of squared residuals. Enter three digits.

### Answer
- 012

### Hints
- Subtract matching coordinates.

### Explanation
Subtract matching coordinates. Calculate `2**2+2**2+2**2` to get 12.

## Study KL collapse
id: investigate_7_3
difficulty: medium
minutes: 10
concepts: Generative AI, Study KL collapse

In Colab, complete this experiment. Compare the KL penalty for means 0, 1 and 2 across three positive variances.

### Checklist
- I saved my predictions before running the experiment.
- I found the minimum and labeled both axes.
- I explained the result and one limitation in a text cell.

### Hints
- Use natural logarithms.

## Trace a schedule
id: investigate_7_4
difficulty: medium
minutes: 10
concepts: Generative AI, Trace a schedule

In Colab, complete this experiment. Compute cumulative signal power for a ten-step diffusion schedule and plot it alongside single-step retention.

### Checklist
- I saved my predictions before running the experiment.
- I verified that cumulative power cannot increase.
- I explained the result and one limitation in a text cell.

### Hints
- Use a cumulative product of fractions between zero and one.

## Gaussian code penalty
id: latent_kl
difficulty: medium
minutes: 10
concepts: Gaussian code penalty

Return the KL divergence in nats from a diagonal Gaussian to the standard normal. The two vectors give means and natural log variances. Sum across coordinates.

### Starter
```python
def solve(mu, logvar):
    pass
```

### Solution
```python
def solve(mu, logvar):
    import math
    return sum((m*m+math.exp(v)-1-v)/2 for m,v in zip(mu,logvar))
```

### Tests
```python
solve([2,1],[0,0]) == 2.5
solve([0],[0])
solve([1,2],[1,-1])
solve([0,1,2],[-2,0,2])
```

### Hints
- For each coordinate add half of mean squared plus variance minus one minus log variance.

### Editorial
For each coordinate add half of mean squared plus variance minus one minus log variance.

```python
def solve(mu, logvar):
    import math
    return sum((m*m+math.exp(v)-1-v)/2 for m,v in zip(mu,logvar))
```

## Signal schedule
id: noise_schedule
difficulty: medium
minutes: 10
concepts: Signal schedule

At each step multiply the retained signal power by 1 minus the current beta, starting from one. Return a list of pairs of square roots of retained power and lost power. All betas lie in [0,1].

### Starter
```python
def solve(beta):
    pass
```

### Solution
```python
def solve(beta):
    power = 1
    out = []
    for b in beta:
        power *= 1-b
        out.append([power**0.5,(1-power)**0.5])
    return out
```

### Tests
```python
solve([0,1]) == [[1,0],[0,1]]
solve([])
solve([0.36,0.25])
solve([1,0.2,0.1])
```

### Hints
- Keep cumulative power separate from its square root.

### Editorial
Keep cumulative power separate from its square root.

```python
def solve(beta):
    power = 1
    out = []
    for b in beta:
        power *= 1-b
        out.append([power**0.5,(1-power)**0.5])
    return out
```

## Guided reconstruction
id: guided_noise
difficulty: medium
minutes: 10
concepts: Guided reconstruction

Each aligned vector gives a noisy sample or a noise prediction. Mix predictions as uncond plus scale times (cond minus uncond). Subtract that estimate times sqrt(1−a²) from x and divide by a. Return the clean vector, where 0<a≤1.

### Starter
```python
def solve(x, uncond, cond, scale, a):
    pass
```

### Solution
```python
def solve(x, uncond, cond, scale, a):
    b = (1-a*a)**0.5
    return [(v-b*(u+scale*(c-u)))/a for v,u,c in zip(x,uncond,cond)]
```

### Tests
```python
solve([5],[1],[3],1,0.8) == [4]
solve([1,2],[3,2],[1,4],2,1)
solve([0],[3],[9],0,0.6)
solve([3,-2],[1,4],[5,2],1.5,0.5)
```

### Hints
- Combine the noise predictions first. A scale above one extrapolates.

### Editorial
Combine the noise predictions first. A scale above one extrapolates.

```python
def solve(x, uncond, cond, scale, a):
    b = (1-a*a)**0.5
    return [(v-b*(u+scale*(c-u)))/a for v,u,c in zip(x,uncond,cond)]
```

## Mode collapse
id: critic
difficulty: medium
minutes: 3
concepts: Mode collapse

A GAN produces sharp but nearly identical images. Which measurement directly probes the missing aspect?

### Choices
- [ ] Training time
- [x] Coverage of real-data clusters
- [ ] Resolution of one sample
- [ ] Generator depth
- [ ] Peak learning rate

### Hints
- Realism of one sample does not measure coverage.

### Explanation
Counting represented real-data modes tests whether the generated distribution spans distinct examples.

## Backpropagate through noise
id: vae_path
difficulty: medium
minutes: 3
concepts: Backpropagate through noise

Which sampling expression supports pathwise derivatives with respect to mean m and log variance v when e is independent standard normal noise?

### Choices
- [x] m + exp(v/2) times e
- [ ] m + v squared
- [ ] Round m to an integer
- [ ] e alone
- [ ] Detach both parameters before sampling

### Hints
- Scale the noise by a standard deviation.

### Explanation
Half the log variance exponentiates to a standard deviation, leaving a differentiable function of m and v.

## Noise target
id: diff_train
difficulty: medium
minutes: 3
concepts: Noise target

A diffusion model uses epsilon prediction with squared loss. Given a clean sample and time index, what target accompanies the noisy sample?

### Choices
- [ ] A second independent draw
- [ ] The class ID
- [x] The noise used to corrupt that sample
- [ ] A random timestep
- [ ] A discriminator label

### Hints
- The forward corruption uses a known random draw.

### Explanation
Predict the exact noise used for that example and time. An independent draw carries no matching information.

## Guidance error
id: deep_7
difficulty: hard
minutes: 7
concepts: Generative AI, Guidance error
match: text
placeholder: Three digits, e.g. 007

Combine unconditional noise 1 and conditional noise 3 as uncond + 4 × (cond − uncond). If true noise is 5 and the noisy mixture uses signal 0.6 and noise 0.8, give three times the absolute clean reconstruction error. Enter three digits.

### Answer
- 016

### Hints
- The error scales by the noise-to-signal coefficient ratio.

### Explanation
Guidance predicts 9. Multiply the error 4 by 0.8/0.6 and then by 3.

## Compare diversity and fidelity
id: lab_7
difficulty: hard
minutes: 18
concepts: Generative AI, Compare diversity and fidelity

In Colab, complete this experiment. Use synthetic binary patterns with four modes. Compare a generator that repeats one perfect pattern with one that visits all four but flips one bit each time.

### Checklist
- I saved my predictions before running the experiment.
- I reported mode coverage and nearest-pattern distance separately.
- I explained the result and one limitation in a text cell.

### Hints
- Use four well-separated bit strings so one flip keeps the nearest mode unambiguous.

## Sampling variance
id: drill_7_14
difficulty: hard
minutes: 7
concepts: Generative AI, Sampling variance
match: text
placeholder: Three digits, e.g. 007

Average four independent samples drawn from a latent coordinate with standard deviation six. Find the variance of their mean. Enter three digits.

### Answer
- 009

### Hints
- Square the standard deviation before dividing.

### Explanation
Square the standard deviation before dividing. Calculate `6**2/4` to get 9.

## Optimal discriminator
id: drill_7_15
difficulty: hard
minutes: 7
concepts: Generative AI, Optimal discriminator
match: text
placeholder: Three digits, e.g. 007

A GAN has equal real and fake class priors. At a point, real density is 0.12 and generated density is 0.03. Give the ideal posterior for real data as a percent. Enter three digits.

### Answer
- 080

### Hints
- Normalize the two likelihoods.

### Explanation
Normalize the two likelihoods. Calculate `100*0.12/(0.12+0.03)` to get 80.

## Noisy gradients
id: drill_7_16
difficulty: hard
minutes: 7
concepts: Generative AI, Noisy gradients
match: text
placeholder: Three digits, e.g. 007

A latent z equals mean plus exp(logvar/2) times noise. At variance 16 and noise 3, find dz/dlogvar. Enter three digits.

### Answer
- 006

### Hints
- Differentiating the exponential introduces a factor of one half.

### Explanation
Differentiating the exponential introduces a factor of one half. Calculate `0.5*4*3` to get 6.

## Mean collapse
id: drill_7_17
difficulty: hard
minutes: 7
concepts: Generative AI, Mean collapse
match: text
placeholder: Three digits, e.g. 007

Four equally likely targets are −6, −2, 2 and 6. A model must output one constant. Find its minimum mean squared error. Enter three digits.

### Answer
- 020

### Hints
- The best constant is the mean. Average squared deviations.

### Explanation
The best constant is the mean. Average squared deviations. Calculate `(36+4+4+36)/4` to get 20.

## Diagnose GAN collapse
id: investigate_7_5
difficulty: hard
minutes: 18
concepts: Generative AI, Diagnose GAN collapse

In Colab, complete this experiment. Train a tiny generator and discriminator on a synthetic mixture of two one-dimensional clusters. Track coverage over time.

### Checklist
- I saved my predictions before running the experiment.
- I plotted samples and losses and checked whether either mode vanished.
- I explained the result and one limitation in a text cell.

### Hints
- Count generated points on each side of zero.

## Build a latent denoiser
id: investigate_7_6
difficulty: hard
minutes: 18
concepts: Generative AI, Build a latent denoiser

In Colab, complete this experiment. Encode synthetic 8 by 8 patterns into a small code. Train a noise predictor conditioned on two noise levels. Compare with a predictor that always returns zero.

### Checklist
- I saved my predictions before running the experiment.
- I reported held-out noise MSE by level and showed one decoded reconstruction.
- I explained the result and one limitation in a text cell.

### Hints
- Keep the encoder fixed while comparing the two predictors.

## Transfer to latent attention
id: transfer_7_18
difficulty: hard
minutes: 7
concepts: Generative AI, Transfer to latent attention
match: text
placeholder: Three digits, e.g. 007

A 64 by 64 image becomes an 8 by 8 latent grid. Compare dense pair counts to a 16 by 16 grid. By what factor does the larger grid increase pair count? Enter three digits.

### Answer
- 016

### Hints
- Attention cost scales with the square of the token count.

### Explanation
Attention cost scales with the square of the token count. Calculate `(16**2/8**2)**2` to get 16.

## Finale · A biased denoiser
id: finale_7_19
difficulty: hard
minutes: 7
concepts: Generative AI, Finale · A biased denoiser
match: text
placeholder: Three digits, e.g. 007

Recover x from y=0.8x+0.6e. Noise prediction error has mean 2 and variance 12. Give expected squared clean reconstruction error. Enter three digits.

### Answer
- 009

### Hints
- Scale the noise error second moment by the squared coefficient ratio.

### Explanation
Scale the noise error second moment by the squared coefficient ratio. Calculate `(0.6/0.8)**2*(12+2**2)` to get 9.
