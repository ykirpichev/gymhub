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

This course prepares you for Round 2 of the USA-NA-AIO. It assumes [Round 1](#/gym/usaaio-round-1), meaning Python, NumPy, calculus, basic PyTorch and CNNs.

Each topic starts with short lessons. Further lessons sit right before the tasks that need them. Then come questions at contest pace, short coding tasks, and labs. A lab is a small version of a real contest problem. You recover the source of a force field, separate two mixed signals, classify shapes from 30 labels, or train a diffusion model. Every topic ends with a **boss**. Plan 25 to 60 minutes for a lab and expect to fail the first test a few times.

Not sure where to begin? [Find my starting point](#/gym/usaaio-round-2/diagnostic/start). Save the [timed mock](#/gym/usaaio-round-2/diagnostic/mock) for a fresh attempt, because its tasks also appear in the topics.

The [2027 format](https://www.usaaio.org/usa-na-aio/2027) is 20 questions in 60 minutes and 75 minutes of coding, over the [full syllabus](https://www.usaaio.org/usa-na-aio/syllabus). Some official problems need a GPU. The labs here are sized for a CPU. For larger experiments, [download the PyTorch notebook](/static/usaaio-round-2.ipynb) and open it in [Colab](https://colab.research.google.com/).

# Responsible experiments and Colab
boss: honest_cv
Find leaks, luck and unfairness in a result before someone else does.

## 95% accurate and useless
id: audit
difficulty: easy
minutes: 7
concepts: recall, precision, selection rate
summary: Ask what a score hides before you try to improve it.

A model screens 100 parts, of which 5 are broken. It calls every part fine and reaches 95% accuracy. It never finds a broken part.

<figure class="diagram">
<svg role="img" aria-label="The first model misses all five broken parts. The second finds four, misses one and flags six good parts." viewBox="0 0 340 122" width="520" text-anchor="middle">
<text class="d-text d-bold" x="112" y="16">First model</text>
<text class="d-text d-bold" x="272" y="16">Second model</text>
<text class="d-muted" x="85" y="34">flagged</text>
<text class="d-muted" x="137" y="34">passed</text>
<rect class="d-b" x="60" y="42" width="50" height="33" rx="5"/><text class="d-text d-bold" x="85" y="63">0</text>
<rect class="d-a" x="112" y="42" width="50" height="33" rx="5"/><text class="d-text d-bold" x="137" y="63">5</text>
<rect class="d-a" x="60" y="78" width="50" height="33" rx="5"/><text class="d-text d-bold" x="85" y="99">0</text>
<rect class="d-fill" x="112" y="78" width="50" height="33" rx="5"/><text class="d-text d-bold" x="137" y="99">95</text>
<text class="d-muted" x="245" y="34">flagged</text>
<text class="d-muted" x="297" y="34">passed</text>
<rect class="d-b" x="220" y="42" width="50" height="33" rx="5"/><text class="d-text d-bold" x="245" y="63">4</text>
<rect class="d-a" x="272" y="42" width="50" height="33" rx="5"/><text class="d-text d-bold" x="297" y="63">1</text>
<rect class="d-a" x="220" y="78" width="50" height="33" rx="5"/><text class="d-text d-bold" x="245" y="99">6</text>
<rect class="d-fill" x="272" y="78" width="50" height="33" rx="5"/><text class="d-text d-bold" x="297" y="99">89</text>
<text class="d-muted" x="28" y="63">broken</text>
<text class="d-muted" x="28" y="99">fine</text>
</svg>
<figcaption>Green cells are broken parts that were found. The other colored cells are mistakes, five on the left and seven on the right.</figcaption>
</figure>

A second model flags ten parts and finds four of the five broken ones. It makes 1 + 6 = 7 mistakes, so its accuracy is lower, 93%. It is still the only one of the two that is useful.

- **Recall** asks how many of the broken parts were found: 4/5 = 80%.
- **Precision** asks how many flags were right: 4/10 = 40%.
- **Selection rate** asks how much work the flags cause: 10/100 = 10%.

Pick the metric from the cost of each mistake, before you see results. If a missed part costs 100 dollars and a check costs 2, the second model costs ${1}\cdot100+10\cdot2=120$ dollars, and the first costs 500.

**Try it.** Precision depends on how common broken parts are. Suppose the same model runs in a second factory where only 5 of 1,000 parts are broken. It still finds 80% of the broken parts and flags the same share of good ones, 6 of 95. What happens to its precision?

<details><summary>Check your reasoning</summary>

It finds 4 broken parts and flags about ${9}95\cdot6/95\approx63$ good ones. Precision falls from 40% to 4/67, about 6%. The model did not change. The population did.

</details>

Then split the numbers by group. A model with 80% recall overall can have 95% in one group and 40% in another, and the average hides it. In the contest and in practice, a good answer names the metric, the group and the size of the test set.

## Would you get this number again?
id: repeat
difficulty: easy
minutes: 7
concepts: reproducibility, data leakage
summary: Find the leaks and the luck in an experiment.

A result is worth reporting if two things hold. Someone else can get it again, and it says something about new data. Most broken experiments fail the second test, because information about the test rows slips into training.

<figure class="diagram">
<svg role="img" aria-label="On the left, all rows are scaled before the split. On the right, the split comes first and scaling is fitted on the training rows only." viewBox="0 0 340 194" width="520" text-anchor="middle">
<text class="d-text d-bold" x="85" y="16">Leaks</text>
<text class="d-text d-bold" x="255" y="16">Safe</text>
<rect class="d-a" x="10" y="28" width="150" height="30" rx="5"/><text class="d-text d-bold" x="85" y="47.5">Scale all rows</text>
<rect class="d-fill" x="10" y="72" width="150" height="30" rx="5"/><text class="d-text d-bold" x="85" y="91.5">Split</text>
<path class="d-line" d="M85 58L85 71M88.0 64.7L85 71L82.0 64.7"/>
<rect class="d-fill" x="10" y="116" width="150" height="30" rx="5"/><text class="d-text d-bold" x="85" y="135.5">Train</text>
<path class="d-line" d="M85 102L85 115M88.0 108.7L85 115L82.0 108.7"/>
<rect class="d-fill" x="10" y="160" width="150" height="30" rx="5"/><text class="d-text d-bold" x="85" y="179.5">Test</text>
<path class="d-line" d="M85 146L85 159M88.0 152.7L85 159L82.0 152.7"/>
<rect class="d-b" x="180" y="28" width="150" height="30" rx="5"/><text class="d-text d-bold" x="255" y="47.5">Split</text>
<rect class="d-fill" x="180" y="72" width="150" height="30" rx="5"/><text class="d-text d-bold" x="255" y="91.5">Fit scaling on train</text>
<path class="d-line" d="M255 58L255 71M258.0 64.7L255 71L252.0 64.7"/>
<rect class="d-fill" x="180" y="116" width="150" height="30" rx="5"/><text class="d-text d-bold" x="255" y="135.5">Train</text>
<path class="d-line" d="M255 102L255 115M258.0 108.7L255 115L252.0 108.7"/>
<rect class="d-fill" x="180" y="160" width="150" height="30" rx="5"/><text class="d-text d-bold" x="255" y="179.5">Scale and test</text>
<path class="d-line" d="M255 146L255 159M258.0 152.7L255 159L252.0 152.7"/>
</svg>
<figcaption>On the left, the mean and the spread of the test rows have already shaped the training data.</figcaption>
</figure>

The safe order has three steps. Split first. Fit everything on the training part, including scaling, missing values, feature selection and vocabulary. Then apply it unchanged to the rest.

Choose the split by asking what is new when the model is used:

| New in practice | Split by |
| --- | --- |
| A patient | patient, never by visit |
| Next month | time |
| Another copy of the same photo | group of duplicates |

**Try it.** You have 100 rows of pure noise with 10,000 features and random labels. You keep the 10 features that correlate best with the labels on all rows. Then you run a perfect cross-validation on these 10 features. What accuracy do you expect?

<details><summary>Check your reasoning</summary>

Far more than 50%. Among 10,000 random features, some match the labels by luck, and you picked them while looking at the validation rows as well. If you select features inside each fold, the score drops to a coin flip. You will repair this mistake in the boss of this topic.

</details>

Luck is the second problem. Set seeds so that a run can be repeated, but remember that one seed is one sample. Train with several seeds and report the mean and the spread. If a gain is smaller than the spread, you have not found anything yet.

In Colab, restart the runtime and run all cells before you hand in. A variable from a deleted cell is the most common reason why a notebook works only for its author.

## Flagged cases
id: check_1
difficulty: easy
minutes: 2
concepts: precision

A filter flags 12 requests. Nine are real. What is precision as a percentage?

### Answer
- 075

### Hints
- Divide true flags by all flags.

### Explanation
Precision looks only at what was flagged. Of 12 flags, 9 were right, so it is 9/12 = 75%. How many real cases the filter missed is a separate question, and recall answers it.

## Which number answers the question?
id: metric_for_question
difficulty: easy
minutes: 4
concepts: metrics

Match each question with the number that answers it.
### Match
| Case | Match |
| --- | --- |
| How many of the sick patients did we find? | Recall |
| How many of our alarms were right? | Precision |
| Do groups get flagged equally often? | Selection rate |
| Does a prediction of 70% come true in 70 of 100 cases? | Calibration |
| Would a new seed give another result? | Spread over several runs |
### Hints
- For recall and precision, ask which group forms the denominator.
### Explanation
Recall divides by all real cases, precision by all alarms. The selection rate ignores whether the flags are right. A model can be perfectly calibrated and still have low recall, and it can rank cases well and be badly calibrated. No single number answers all five questions.

## Screen, then review
id: two_stage_screen
difficulty: medium
minutes: 3
concepts: precision, base rates

In a group of 1,000 people, 100 have a disease. A first test flags 90% of the sick and 20% of the healthy. A second, independent test is given only to those flagged. It confirms 80% of the sick and 10% of the healthy. What percentage of the confirmed people are sick?

### Answer
- 080

### Hints
- Follow the numbers of sick and healthy people through both tests.

### Explanation
The first test flags 90 sick and 180 healthy people. The second confirms ${9}0\cdot0.8=72$ and ${1}80\cdot0.1=18$. Of 90 confirmed people, 72 are sick, which is 80%. After the first test alone it was only a third. The price is recall, which falls from 90% to 72%.

## A feature that knows the answer
id: self_encoding
difficulty: medium
minutes: 3
concepts: data leakage, target encoding

You predict house prices. In each training fold, you replace the city of a house by the mean price of all training houses in that city. Validation houses get the mean from the training fold. Many cities have only one or two houses. The training error is tiny, and the validation error is large. What is the main reason?

### Choices
- [ ] The validation prices leaked into the city means
- [x] For a rare city, the mean contains the price of the row itself
- [ ] Validation houses should get means computed from validation prices
- [ ] The city means need to be standardized before training
- [ ] The folds are too small to estimate the validation error

### Hints
- What value does the feature take for the only house of a city in the training fold?

### Explanation
The only house of a city gets its own price as a feature. The model learns to trust this feature almost completely, and on new houses it is just the price of one other house. No validation price was used, so the validation error is honest. The usual fix computes each row's mean from the other rows only, or from other folds inside the training data, and pulls rare cities toward the overall mean.

## The site hiding in the average
id: hidden_site
difficulty: medium
minutes: 3
concepts: macro and pooled accuracy

A model is right on 80% of 300 images from two sites together. On the 240 images from site A alone it is right on 90%. What is the mean of the two site accuracies, in percent?

### Answer
- 065

### Hints
- How many of its correct answers came from site B?

### Explanation
There are 240 correct answers in total, and site A supplies 216 of them. That leaves 24 of 60 for site B, only 40%. The mean of 90% and 40% is 65%. The pooled 80% looked fine because site A has four times as many images.

## Is the lead real?
id: lead
difficulty: medium
minutes: 8
concepts: paired comparison, standard error, multiple comparisons
summary: Decide whether a better score is more than luck.

Model B gets 440 of 500 test images right, model A 424. That is a lead of 3.2 points. Would B win again on 500 new images?

#### Look only at the disagreements

Both models saw the same images. Images on which both are right, or both are wrong, say nothing about who is better.

<figure class="diagram">
<svg role="img" aria-label="500 images: both right on 400, only A on 24, only B on 40, both wrong on 36." viewBox="0 0 340 126" width="520" text-anchor="middle">
<rect class="d-fill" x="14" y="20" width="200" height="44" rx="3"/>
<rect class="d-c" x="214" y="20" width="30" height="44"/>
<rect class="d-a" x="244" y="20" width="50" height="44"/>
<rect class="d-fill" x="294" y="20" width="34" height="44" rx="3"/>
<text class="d-text" x="114" y="46">both right, 400</text>
<text class="d-text d-bold" x="229" y="46">24</text><text class="d-text d-bold" x="269" y="46">40</text><text class="d-text" x="311" y="46">36</text>
<text class="d-text" x="214" y="88">only A</text><text class="d-text" x="268" y="88">only B</text><text class="d-text" x="296" y="106">both wrong</text>
</svg>
<figcaption>Only 64 images separate the models. B wins 40 of them. (Widths are not to scale.)</figcaption>
</figure>

If the models were equally good, each of the 64 disagreements would be a fair coin flip. You would expect 32 wins for B with a standard deviation of $\sqrt{64\cdot\frac14}=4$. B has 40, which is 2 standard deviations more. That is some evidence, but not proof.

You can say the same with a **standard error**. Give each image the value +1, −1 or 0 for a win of B, a win of A or a draw. The variance of one such value is close to ${64}/500$. The mean of 500 values has the standard error $\sqrt{(64/500)/500}=1.6$ points. The lead is twice as large.

An uncertainty shrinks with ${1}/\sqrt n$. To halve it, you need four times as many images.

#### When there is no formula

For F1 or average precision, use the **bootstrap**. Draw 500 images from your test set with replacement, compute the lead on this sample, and repeat a thousand times. The spread of these leads shows how much yours depends on the chosen images. Always draw whole images, or whole patients, and keep both models' answers together.

#### Every extra try is a lottery ticket

Test one useless idea and it looks good by luck 5% of the time. Test five and at least one looks good with probability ${1}-0.95^5\approx23\%$. So choose on validation data and use the test set once, for the final claim.

**Try it.** In a second study with 500 images, B wins 58 disagreements and A wins 42. The lead is again 3.2 points. Is it as convincing?

<details><summary>Check your reasoning</summary>

No. There are 100 coin flips now, with an expected 50 and a standard deviation of 5. B is only 1.6 standard deviations ahead. The same lead is weaker evidence when the models disagree more often.

</details>

## Could the lead be luck?
id: paired_bootstrap
difficulty: medium
minutes: 8
concepts: bootstrap, paired comparison

Two models answered the same questions. `a` and `b` hold 1 for a right answer and 0 for a wrong one. Each row of `draws` lists question numbers drawn with replacement, and a number can occur several times. For each row, compute the accuracy of B minus the accuracy of A on the drawn questions. Return `[lead, share]`. Here `lead` is B's lead on all original questions, and `share` is the fraction of the rows in which B is not better than A.

For `a=[1, 0, 0]`, `b=[1, 1, 0]` and `draws=[[0, 1, 1], [0, 0, 2]]`, B leads by 1/3. In the second row both are equal. Return `[0.3333, 0.5]` up to rounding.

### Starter
```python
import numpy as np

def solve(a, b, draws):
    pass
```

### Solution
```python
import numpy as np

def solve(a, b, draws):
    gap = np.array(b) - np.array(a)
    resampled = gap[np.array(draws)].sum(axis=1)
    return [float(gap.mean()), float((resampled <= 0).mean())]
```

### Tests
```python
solve([1, 0, 0], [1, 1, 0], [[0, 1, 1], [0, 0, 2]]) == [0.3333333333333333, 0.5]
solve([1, 1, 0, 0], [0, 1, 1, 1], [[0, 1, 2, 3], [0, 0, 2, 3], [0, 0, 0, 1], [2, 2, 3, 1]]) == [0.25, 0.5]
solve([1, 0], [1, 0], [[0, 0], [1, 1], [0, 1]]) == [0.0, 1.0]
solve([1, 1, 1], [0, 0, 1], [[2, 2, 2], [0, 1, 2]]) == [-0.6666666666666666, 1.0]
solve([0, 1, 0, 1, 0], [1, 1, 0, 0, 1], [[0, 0, 0, 3, 3], [3, 3, 3, 0, 4], [1, 2, 1, 2, 1], [4, 4, 0, 0, 3]]) == [0.2, 0.5]
```

### Hints
- Both models must be scored on the same drawn questions. Which single number per question is enough?

### Editorial
The difference `b - a` per question is 1, 0 or −1, and it carries all you need. Index it with the matrix of draws to get one row of differences per draw. The lead in a draw is not positive exactly when its sum is not. Comparing sums of whole numbers also avoids rounding trouble that can appear when you subtract two accuracies.

If the share is large, the lead may well be luck. Drawing separate questions for A and B would be a mistake, because it throws away the fact that hard questions are hard for both.

```python
import numpy as np

def solve(a, b, draws):
    gap = np.array(b) - np.array(a)
    resampled = gap[np.array(draws)].sum(axis=1)
    return [float(gap.mean()), float((resampled <= 0).mean())]
```

## When to ask a person
id: review_band
difficulty: medium
minutes: 3
concepts: expected cost, decision thresholds

A model gives a calibrated probability $p$ that a payment is fraud. Letting a fraud pass costs 100. Blocking a good payment costs 20. A person can check the payment for 8 and is always right. For some values of $p$ the check is the cheapest choice. How wide is this range, in percentage points?

### Answer
- 052

### Hints
- Write the expected cost of all three choices as functions of $p$. The check has to beat both others.

### Explanation
Passing costs ${1}00p$ on average, which exceeds 8 once $p$ is above 8%. Blocking costs ${2}0(1-p)$, which exceeds 8 while $p$ is below 60%. So the check is best between 8% and 60%, a range of 52 points. Without a person, you would block from $p=1/6$ on. That single threshold lies inside the range where asking is better.

## How far down the list?
id: dig_deeper
difficulty: medium
minutes: 3
concepts: precision, recall, ranking

A model sorts cases by risk. The top 20 contain 18 real ones and the next 20 contain 10. Of the following 60, only the fifth, the tenth, the fifteenth and so on are real. The rest of the list has none. You flag cases from the top and need a precision of at least 60%. What is the highest recall you can reach, in percent?

### Answer
- 075

### Hints
- The precision after 40 cases is still above the limit. Let $k$ be the number of cases you add from the third block.

### Explanation
There are ${1}8+10+12=40$ real cases. After 40 flags you have 28 of them, a precision of 70%. With $k$ more flags you need ${2}8+k/5\ge0.6(40+k)$, so $k\le10$. That gives 30 real cases among 50 flags and a recall of ${3}0/40=75\%$. A block with only 20% precision can still be worth entering, because the good start pays for it.

## Three answers instead of a score
id: binned_auc
difficulty: medium
minutes: 3
concepts: ROC, AUC, ties

A moderation model gives one of three answers.

| Answer | Harmful comments | Harmless comments |
| --- | --- | --- |
| block | 30 | 20 |
| unsure | 15 | 20 |
| allow | 5 | 60 |

Treat the answers as scores with block above unsure above allow. What is the area under the ROC curve in percent? A tie counts one half.

### Answer
- 078

### Hints
- Go through the harmful comments row by row. How many harmless ones does each beat, and how many does it tie with?

### Explanation
There are 50 × 100 = 5,000 pairs. A blocked harmful comment beats the 80 harmless ones below and ties with 20, which counts as 90. An unsure one beats 60 and ties with 20, so 70. An allowed one only ties with 60, so 30. The total is 30 × 90 + 15 × 70 + 5 × 30 = 3,900 of 5,000, or 78%. If you ignore the ties, you get 66% and blame the model for its coarse answers.

## Luck or a better model?
id: fair_coin_models
difficulty: medium
minutes: 3
concepts: paired comparison, McNemar test

Two models classify the same 1,000 images. Model A is right on 860, model B on 884, and both are right on 836. If the models were equally good, each image where exactly one is right would be a fair coin flip. How many standard deviations is B's number of wins above its expected value? Give the square of your result.

### Answer
- 008

### Hints
- Images where both are right or both are wrong say nothing here. Count the others. For $n$ fair coin flips the variance is $n/4$.

### Explanation
Only A is right on ${8}60-836=24$ images and only B on ${8}84-836=48$. That makes 72 coin flips with mean 36 and variance 18. B is 12 above the mean, and ${1}2^2/18=8$. So the lead is about 2.8 standard deviations, although the accuracies differ by only 2.4 points.

## Twenty lucky tries
id: peeking
difficulty: medium
minutes: 3
concepts: multiple comparisons

You try 20 useless ideas. Each one has a 5% chance of looking like a real improvement on the test set, independently. What is the chance that at least one looks real, in whole percent? Use ${0}.95^{20}\approx0.358$.

### Answer
- 064

### Hints
- Find the chance that none looks real.

### Explanation
All 20 look useless with probability 0.358, so at least one looks real with probability 0.642, about 64%. This is why the final test set should be used once. Pick ideas on validation data.

## Fair, private and aligned
id: responsible
difficulty: medium
minutes: 9
concepts: calibration, fairness, privacy, alignment
summary: Turn four questions about responsible AI into numbers you can check.

Good intentions do not show up in a test set. These four questions have answers you can compute.

#### Does 70% mean 70%?

A model is **calibrated** if, among all cases to which it gives 70%, about 70% are positive. Only then can you put a price on a decision. If a miss costs 90 and a false alarm 10, flag a case when ${9}0p>10(1-p)$, which means $p>10\%$. A high AUC does not guarantee calibration, because AUC sees only the order of the scores.

#### Fair in which sense?

There are several definitions, and they can contradict each other.

- **Equal selection rates.** The same share of each group is flagged.
- **Equal recall.** The same share of the true positives in each group is found.
- **Equal precision.** A flag means the same in each group.

<figure class="diagram">
<svg role="img" aria-label="Two groups of 100 people with 20 and 40 positives. With recall 50 percent and no false alarms, 10 and 20 people are flagged." viewBox="0 0 340 132" width="520" text-anchor="middle">
<rect class="d-fill" x="70" y="16" width="200" height="34" rx="3"/><rect class="d-b" x="70" y="16" width="40" height="34" rx="3"/><rect class="d-a" x="70" y="16" width="20" height="34" rx="3"/>
<rect class="d-fill" x="70" y="66" width="200" height="34" rx="3"/><rect class="d-b" x="70" y="66" width="80" height="34" rx="3"/><rect class="d-a" x="70" y="66" width="40" height="34" rx="3"/>
<text class="d-text" x="36" y="37">group A</text><text class="d-text" x="36" y="87">group B</text>
<text class="d-text" x="304" y="37">10 flags</text><text class="d-text" x="304" y="87">20 flags</text>
<text class="d-text" x="170" y="122">blue: found, green: missed, gray: negative</text>
</svg>
<figcaption>Both groups have a recall of 50%. Because B has twice as many positives, it also gets twice as many flags.</figcaption>
</figure>

If the groups have different base rates, no model that finds anything can satisfy all three, not even a perfect one. You have to say which one you chose, and why the use case calls for it.

#### Can one person be found in the numbers?

Removing names is not enough. If a company publishes the average salary before and after one person joins, anyone can compute that salary. **Differential privacy** adds random noise to each published number. A smaller privacy budget $\varepsilon$ means more noise. For a count, Laplace noise has the scale ${1}/\varepsilon$. Budgets add up over questions, so ten answers with $\varepsilon=0.1$ cost 1 in total.

#### Does the reward ask for what you want?

A model optimizes the number you give it, not the wish behind it. Reward clicks and you get shocking headlines. This is called **reward hacking**. Language models are often tuned with a **reward model**, which learns from pairs of answers which one people prefer. It is only an estimate of what people want, and a strong optimizer will find its mistakes. So keep a check that the optimizer never sees, such as human reviews of random samples.

**Try it.** A chatbot is rewarded for high ratings right after each answer. Which bad habit could it learn, and what would you measure to notice it?

<details><summary>Check your reasoning</summary>

It could agree with users who are wrong, because agreement feels good at that moment. Ask questions that contain a false claim and measure how often the bot corrects it. The rating itself can never reveal the problem, since it is the number being exploited.

</details>

## Audit incentives
id: reward_loophole
difficulty: medium
minutes: 3
concepts: reward design

An automated grader rewards only the number of closed tickets. Its agent closes unresolved requests. What change directly addresses this behavior?

### Choices
- [ ] Shorten the deadline
- [ ] Increase the reward per closure
- [ ] Hide the dashboard
- [x] Require evidence of resolution and audit closures
- [ ] Remove all feedback

### Hints
- Bring the recorded outcome closer to the outcome users want.

### Explanation
The agent does exactly what it is paid for. Evidence of resolution makes an empty closure worthless, and random audits catch the next loophole. A larger reward per closure makes the problem worse.

## A revealing subtotal
id: private_aggregate
difficulty: medium
minutes: 3
concepts: privacy

A report hides one student's score but publishes the class total and all other scores. Which issue remains?

### Choices
- [ ] No issue remains
- [ ] Class imbalance
- [ ] Vanishing gradients
- [ ] Optimizer bias
- [x] Disclosure by subtraction

### Hints
- What can you compute from the published numbers?

### Explanation
The total minus the visible scores is the hidden score. Removing a name or a cell protects nobody while the published numbers still determine it. The lab *Unmask a redacted table* takes this further.

## Evaluate a new hospital
id: group_policy
difficulty: medium
minutes: 3
concepts: group split

You want to estimate performance at a hospital the model has never seen. How should you build the validation folds?

### Choices
- [ ] Random pixels
- [x] By hospital
- [ ] By shuffled visit rows
- [ ] By predicted score
- [ ] By file extension

### Hints
- What will be new when the model is used?

### Explanation
The unit you hold out must be the unit that is new in practice. With shuffled visits, every fold contains patients and scanners from hospitals the model already knows, and the score is too good.

## Keep a gap around the test days
id: purged_split
difficulty: medium
minutes: 3
concepts: time series, leakage

You have daily data for days 1 to 150. The row for day $t$ uses the measurements of days $t-13$ to $t$ and predicts the value of day $t+7$. The test rows are days 61 to 80. A training row must not touch any day that a test row touches. It may lie before or after the test block. How many training rows are left?

### Answer
- 070

### Hints
- First find all days that the test rows touch, inputs and targets together. Also check for which $t$ a row exists at all.

### Explanation
The test rows touch days ${6}1-13=48$ to ${8}0+7=87$. A training row before them needs $t+7\le47$, so $t\le40$. A row after them needs $t-13\ge88$, so $t\ge101$. Rows exist only from $t=14$ to $t=143$. This leaves 27 rows before and 43 after, 70 in total. A plain split would have kept 110 rows, 40 of them with days they share with the test.

## How many images prove a lead?
id: lead_size
difficulty: medium
minutes: 3
concepts: standard error, paired comparison

Two models are tested on the same independent images. Exactly one of them is right on 10% of the images, and model B's accuracy is 2 percentage points higher. How many images do you need for this lead to be two standard errors of the measured difference?

### Answer
- 996

### Hints
- Score each image 1 if only B is right, −1 if only A is right, and 0 otherwise. What are the mean and the variance of this score?

### Explanation
The score has mean 0.02. Its square is 1 on 10% of the images, so its variance is ${0}.1-0.02^2=0.0996$. Two standard errors equal the lead when ${4}\cdot0.0996/n=0.02^2$, which gives $n=996$. Two separate test sets for models with 90% accuracy would need about 1,800 images each, because the difficulty of the images would no longer cancel.

## Better everywhere, worse overall
id: simpson
difficulty: medium
minutes: 3
concepts: Simpson's paradox

Model A beats model B on easy images and also on hard images. Yet model B has the higher overall accuracy. How can this happen?

### Choices
- [ ] It cannot. One of the numbers must be wrong
- [x] Model A was tested on a larger share of hard images
- [ ] Model B has more parameters
- [ ] Model A was trained with a different seed
- [ ] Accuracy depends on the order of the images

### Hints
- Overall accuracy is a weighted average. Who chooses the weights?

### Explanation
If A is tested mostly on hard images, its overall score is close to its hard score, and B's is close to its easy score. Test both models on the same images, or compare them within each difficulty.

## Half a point better
id: seed_gap
difficulty: medium
minutes: 3
concepts: variance, seeds

With one training run each, model A reaches 84.1% and model B reaches 84.6%. Repeating a run with a new seed changes the score by about 0.8 points. What should you do next?

### Choices
- [ ] Report that B is better
- [ ] Keep retraining A until it beats 84.6%
- [ ] Average the two scores
- [x] Train both with several seeds and compare the means and their spread
- [ ] Choose the seed with the best test score

### Hints
- Is the gap larger than the noise?

### Explanation
The gap of 0.5 is smaller than the change from a new seed, so a single pair of runs cannot rank the models. Retraining only the loser, or picking the best seed, manufactures a winner.

## A feature from the future
id: leak_lag
difficulty: medium
minutes: 3
concepts: temporal leakage

A model predicts at admission whether a patient will stay longer than a week. It scores 99% in validation. Which feature is the most suspicious?

### Choices
- [ ] Age at admission
- [ ] Blood pressure in the ambulance
- [ ] Number of earlier visits
- [x] Number of meals ordered during the stay
- [ ] Day of the week of admission

### Hints
- Which value is not known yet when the prediction is made?

### Explanation
Meals are counted while the patient stays, so the feature contains the answer. A random split cannot reveal this, because the leak is in every row. Ask of each feature when its value becomes known.

## Keep groups together
id: group_folds
difficulty: medium
minutes: 10
concepts: group split, cross-validation

Assign every row to one of `k` folds. Rows of the same group must share a fold, and the folds should have similar sizes.

Use this rule. Take the groups from largest to smallest, and among equally large groups take the smaller ID first. Put each group into the fold that has the fewest rows so far, and in a tie into the fold with the lowest number. Return the fold number of each row.

For `groups=[7,7,7,3,3,5]` and `k=2`, group 7 goes to fold 0, group 3 to fold 1, and group 5 to fold 1, which has only 2 rows. Return `[0,0,0,1,1,1]`.

### Starter
```python
def solve(groups, k):
    pass
```

### Solution
```python
from collections import Counter

def solve(groups, k):
    rows = [0] * k
    fold = {}
    for g, n in sorted(Counter(groups).items(), key=lambda item: (-item[1], item[0])):
        fold[g] = rows.index(min(rows))
        rows[fold[g]] += n
    return [fold[g] for g in groups]
```

### Tests
```python
solve([7,7,7,3,3,5],2) == [0,0,0,1,1,1]
solve([1,2,3,4],2) == [0,1,0,1]
solve([4,4,4],3) == [0,0,0]
solve([],2) == []
solve([9,1,9,1,5,5,5,2,8,2],3) == [1, 1, 1, 1, 0, 0, 0, 2, 2, 2]
solve([1,2,2,3,3,3,4,4,4,4,5,5,5,5,5],3) == [1, 2, 2, 2, 2, 2, 1, 1, 1, 1, 0, 0, 0, 0, 0]
```

### Hints
- First count the rows per group. Then the order of the groups is one sort with two keys.
- Keep a list with the number of rows in each fold.

### Editorial
Placing the largest groups first is a greedy rule. Small groups at the end fill the gaps, so the folds come out nearly even. The key `(-count, id)` sorts by size downward and by ID upward. `rows.index(min(rows))` returns the first smallest fold, which is the tie rule.

A common mistake is to take a group modulo `k`. That keeps groups together, but one large group can make a fold several times larger than the others.

```python
from collections import Counter

def solve(groups, k):
    rows = [0] * k
    fold = {}
    for g, n in sorted(Counter(groups).items(), key=lambda item: (-item[1], item[0])):
        fold[g] = rows.index(min(rows))
        rows[fold[g]] += n
    return [fold[g] for g in groups]
```

## Weighted calibration error
id: calibration_gap
difficulty: medium
minutes: 8
concepts: calibration

A model outputs probabilities `prob` for cases with labels `y` (0 or 1). Split the interval from 0 to 1 into `bins` equal parts. A value on a border belongs to the upper bin, and 1 belongs to the last bin.

In each nonempty bin, take the absolute difference between the mean probability and the share of positives. Return the average of these gaps, weighted by the number of cases in the bin. There is at least one case.

For `prob=[0.1, 0.3, 0.9]`, `y=[0, 1, 1]` and `bins=2`, the first bin has mean 0.2 and half positives, a gap of 0.3. The second has a gap of 0.1. Return ${(2\cdot0.3+0.1)/3\approx0.2333}$.

### Starter
```python
def solve(prob, y, bins):
    pass
```

### Solution
```python
def solve(prob, y, bins):
    gaps = [0.0] * bins
    for p, t in zip(prob, y):
        gaps[min(int(p * bins), bins - 1)] += p - t
    return sum(abs(g) for g in gaps) / len(y)
```

### Tests
```python
solve([0.1,0.3,0.9],[0,1,1],2) == 0.23333333333333334
solve([0,0.5,1],[0,0,1],2) == 0.16666666666666666
solve([0,1],[1,0],1) == 0
solve([0.25,0.75],[1,0],4) == 0.75
solve([1],[0],8) == 1
solve([0.9,0.8,0.7,0.2,0.4,0.6],[1,1,0,0,1,0],5) == 0.39999999999999997
```

### Hints
- The weight of a bin is its count. What is count times mean?

### Editorial
Multiply a bin's gap by its count and the division disappears. What remains is the absolute value of the sum of `p - t` over the bin. So one running sum per bin is enough, and empty bins contribute 0 by themselves.

Take the absolute value after the sum over a bin, not for each case. In the third test both cases are completely wrong, but the errors cancel within the single bin and the result is 0. Calibration is not accuracy.

```python
def solve(prob, y, bins):
    gaps = [0.0] * bins
    for p, t in zip(prob, y):
        gaps[min(int(p * bins), bins - 1)] += p - t
    return sum(abs(g) for g in gaps) / len(y)
```

## Equal recall for every group
id: group_thresholds
difficulty: medium
minutes: 11
concepts: equal opportunity, thresholds

A bank wants the same recall in every group. For each group, find the **highest** threshold at which at least a share `target` of the group's positives has a score at or above the threshold.

`scores`, `labels` and `groups` describe one person per position. Every group has a positive, and `target` lies between 0 and 1, excluding 0. Return `[group, threshold]` pairs, sorted by group. A share that equals `target` exactly is enough, and a rounding error in `target` times a count must not change the result.

For scores `[0.9, 0.6, 0.3, 0.8, 0.5]`, labels `[1, 1, 1, 1, 0]`, groups `[0, 0, 0, 1, 1]` and target 0.5, group 0 must find 2 of its 3 positives. Return `[[0, 0.6], [1, 0.8]]`.

### Starter
```python
def solve(scores, labels, groups, target):
    pass
```

### Solution
```python
import math

def solve(scores, labels, groups, target):
    positives = {}
    for s, y, g in zip(scores, labels, groups):
        if y:
            positives.setdefault(g, []).append(s)
    out = []
    for g in sorted(positives):
        best = sorted(positives[g], reverse=True)
        need = math.ceil(target * len(best) - 1e-9)
        out.append([g, best[need - 1]])
    return out
```

### Tests
```python
solve([0.9,0.6,0.3,0.8,0.5],[1,1,1,1,0],[0,0,0,1,1],0.5) == [[0,0.6],[1,0.8]]
solve([0.2,0.4,0.6,0.8],[1,1,1,1],[3,3,3,3],1) == [[3,0.2]]
solve([0.2,0.4,0.6,0.8],[1,1,1,1],[3,3,3,3],0.25) == [[3,0.8]]
solve([0.7,0.7,0.1,0.95],[1,1,1,0],[2,2,2,2],0.4) == [[2,0.7]]
solve([0.04,0.08,0.12,0.16,0.2,0.24,0.28,0.32,0.36,0.4,0.44,0.48,0.52,0.56,0.6,0.64,0.68,0.72,0.76,0.8,0.84,0.88,0.92,0.96,1.0],[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],0.28) == [[0,0.76]]
solve([0.31,0.92,0.44,0.58,0.67,0.12,0.83],[1,0,1,1,1,1,1],[5,5,1,1,5,1,5],0.6) == [[1, 0.44], [5, 0.67]]
```

### Hints
- Negatives do not matter for recall.
- If a group has $n$ positives, how many of them must pass? Which score is the last that has to pass?

### Editorial
Only the scores of positives count. Sort them from high to low. If `need` of them must pass, the highest possible threshold is the score at position `need`, and `need` is the target share rounded **up**.

Rounding hides a trap. In floating point `0.28 * 25` is 7.000000000000001, and `ceil` turns that into 8. Subtracting a tiny number before rounding avoids it.

Different thresholds per group equalize recall, but they treat two people with the same score differently. Whether that is right is a decision for people, and in some countries it is a legal question.

```python
import math

def solve(scores, labels, groups, target):
    positives = {}
    for s, y, g in zip(scores, labels, groups):
        if y:
            positives.setdefault(g, []).append(s)
    out = []
    for g in sorted(positives):
        best = sorted(positives[g], reverse=True)
        need = math.ceil(target * len(best) - 1e-9)
        out.append([g, best[need - 1]])
    return out
```

## The price of equal recall
id: fair_budget
difficulty: hard
minutes: 6
concepts: fairness, constrained allocation

Group A has 40 real cases, and one is found per 2 reviews. Group B has 60, and one is found per 4 reviews. These rates hold until all cases of a group are found. You have 160 reviews. How many fewer cases do you find if both groups must end with the same recall, compared with finding as many as possible?

### Answer
- 010

### Hints
- Solve the two plans separately. In the fair plan, write the reviews in both groups in terms of the common recall $r$.

### Explanation
Without the rule you finish group A first, with 80 reviews for 40 cases. The other 80 reviews find 20 cases in group B, 60 in total. With equal recall $r$ you need ${4}0r\cdot2+60r\cdot4=320r$ reviews, so $r=1/2$. That finds ${2}0+30=50$ cases, 10 fewer. The efficient plan reaches 100% recall in group A and 33% in group B.

## A coin protects the answer
id: secret_coin
difficulty: hard
minutes: 5
concepts: randomized response, standard error

You ask 2,100 people a sensitive question. Each one tosses a coin in secret. On heads they answer truthfully. On tails they toss again and say yes for heads and no for tails. You see 30% yes answers. Estimate the true share of yes from this. How many standard errors is your estimate above zero?

### Answer
- 005

### Hints
- Half of the answers are truthful and a quarter are a forced yes. Solve for the true share first.
- The estimate is a multiple of the observed share, so its standard error grows by the same factor.

### Explanation
If $t$ is the true share, the observed share is $q=\frac12t+\frac14$. With $q=0.3$ you get $t=2(0.3-0.25)=0.1$. The standard error of $q$ is $\sqrt{0.3\cdot0.7/2100}=0.01$, and doubling it gives 0.02 for $t$. So the estimate is 0.1/0.02 = 5 standard errors above zero. No single yes proves anything about a person, yet the group's share is clearly visible. The price is a less certain estimate than direct and honest answers would give.

## Two kinds of fair
id: equal_odds
difficulty: hard
minutes: 6
concepts: fairness, base rate

A classifier finds 80% of the positives and flags 10% of the negatives in both groups. Group A has 40 positives and 160 negatives. Group B has 100 positives and 100 negatives. By how many percentage points do the shares of flagged people differ?

### Answer
- 021

### Hints
- Count all flags in each group, correct or not.

### Explanation
Group A gets 32 + 16 = 48 flags among 200 people, or 24%. Group B gets 80 + 10 = 90, or 45%. The gap is 21 points. When base rates differ, a useful classifier cannot have equal error rates and equal selection rates at once. You must choose and defend one.

## Expected calibration error
id: drill_1_16
difficulty: hard
minutes: 5
concepts: calibration

One bin holds 40 predictions of 0.9, and 32 of them are positive. Another holds 60 predictions of 0.6, and 24 of them are positive. The expected calibration error is the mean gap between prediction and positive rate, weighted by bin size. Give it in percentage points.

### Answer
- 016

### Hints
- Compare each prediction with the positive rate of its bin.

### Explanation
The positive rates are 32/40 = 0.8 and 24/60 = 0.4, so the gaps are 0.1 and 0.2. Weighted by size, ${0}.4\cdot0.1+0.6\cdot0.2=0.16$, or 16 points. The model is overconfident in both bins.

## Can the missing labels change the winner?
id: unlabeled_lead
difficulty: hard
minutes: 5
concepts: missing labels, worst-case bounds

Two models predict yes or no for 120 records. Only 90 records have labels. On these, model A is right 63 times and model B 48 times. On the other 30, the models give the same prediction 18 times. By how many correct records does A lead at least, whatever the missing labels are?

### Answer
- 003

### Hints
- On which unlabeled records can the lead change at all?

### Explanation
A leads by 15 on the labeled records. Where the two predictions agree, both models are right or both are wrong, so the lead stays the same. On the other 12 records exactly one model is right. In the worst case that is always B, and A still leads by ${1}5-12=3$. The bound that ignores the predictions, ${1}5-30$, would leave the winner open.

## The test labels are wrong too
id: noisy_labels
difficulty: hard
minutes: 5
concepts: label noise, independence

A yes-or-no task has a test set in which 10% of the labels are wrong. Model A agrees with these labels on 74% of the examples, model B on 82%. The label errors are independent of the models' errors. By how many percentage points does the true accuracy of B exceed that of A?

### Answer
- 010

### Hints
- A model can agree with a label in two ways. Both are right, or both are wrong.

### Explanation
With true accuracy $a$, a model agrees with the label when both are right or both are wrong, which has probability ${0}.9a+0.1(1-a)=0.1+0.8a$. For A, ${0}.74=0.1+0.8a$ gives 80%. For B, 0.82 gives 90%. The true lead is 10 points, not 8. Label noise squeezes all scores toward 50%, and a perfect model would reach only 90% here. The formula fails if the model learned the same mistakes as the labelers.

## Agreement beyond luck
id: label_agreement
difficulty: hard
minutes: 6
concepts: Cohen's kappa

Two people label 100 comments. Both say yes to 40 and both say no to 30. The first alone says yes to 10, the second alone to 20. Cohen's kappa is $(p_o-p_e)/(1-p_e)$. Here $p_o$ is the observed agreement, and $p_e$ is the agreement expected if both kept their yes rates but answered independently. Give kappa in percent.

### Answer
- 040

### Hints
- Find each person's yes rate first.

### Explanation
They agree on 70%. The yes rates are 50% and 60%, so luck alone gives ${0}.5\cdot0.6+0.5\cdot0.4=50\%$. Kappa is 0.2/0.5 = 40%. An agreement of 70% sounds solid until you subtract what coin flips would achieve.

## Every photo has a twin
id: twin_images
difficulty: hard
minutes: 6
concepts: near duplicates, leakage

A data set has 1,000 photos that form 500 pairs of near-duplicates. You put 200 random photos in the test set. How many test photos do you expect to have their twin in the training set? Round to a whole number.

### Answer
- 160

### Hints
- Fix one test photo. Where can its twin be?

### Explanation
The twin is equally likely to be any of the other 999 photos, and 800 of them are in training. The expected number is ${2}00\cdot800/999\approx160$. So 80% of the test can be solved by memory. Split by pair, not by photo.

## Spend a privacy budget
id: privacy_budget
difficulty: hard
minutes: 6
concepts: differential privacy

You may spend a total privacy budget of $\varepsilon=0.5$ on five counts, split equally. Adding or removing one person changes a count by at most 1, so each answer gets Laplace noise of scale ${1}/\varepsilon_i$. The mean absolute error of Laplace noise equals its scale. What is the mean absolute error of each count?

### Answer
- 010

### Hints
- Budgets add up over questions about the same people.

### Explanation
Each question may spend 0.1, so the noise has scale 1/0.1 = 10. That is fine for a count of 10,000 and useless for a count of 12. Asking one question instead of five would cut the noise to 2.

## Allocate a review budget
id: finale_1_19
difficulty: hard
minutes: 6
concepts: triage, expected value

Ten cases have a 70% chance of a wrong prediction and twenty have a 20% chance. A perfect reviewer can check twelve cases and takes the riskiest first. What is ten times the expected number of errors that remain?

### Answer
- 036

### Hints
- Which cases does nobody check?

### Explanation
The reviewer checks all ten risky cases and two of the others. The remaining 18 have an expected ${1}8\cdot0.2=3.6$ errors, so the answer is 36. Without a review the number would be 11, and checking twelve random cases would leave 6.6.

## Unmask a redacted table
id: recover_hidden
difficulty: hard
minutes: 25
concepts: privacy, graphs, linear systems

A hospital publishes a table of counts with all row totals and all column totals. To protect patients, it hides some cells. You audit the table before it goes out.

A hidden cell is **exposed** if the published numbers allow only one value for it. For this question treat the counts as real numbers that can take any value. Whether a cell is exposed then depends only on the pattern of hidden cells, not on the numbers.

`rows` and `cols` give the size of the table, and `hidden` lists the hidden cells as `[row, column]`, starting at 0. Return the exposed cells in the order of `hidden`.

| | A | B | C | Total |
| --- | --- | --- | --- | --- |
| Ward 1 | **?** | **?** | 4 | 9 |
| Ward 2 | 6 | **?** | **?** | 12 |
| Ward 3 | 2 | 5 | 1 | 8 |
| Total | 11 | 9 | 7 | |

Here `hidden` is `[[0,0],[0,1],[1,1],[1,2]]`, and every cell falls. Column A gives the first one, ${1}1-6-2=3$. Then Ward 1 gives the second, 2, and so on. The answer is the whole list.

If the four hidden cells form a square, such as rows 0 and 1 with columns 0 and 1, none of them is exposed. You can add 1 to two of them and subtract 1 from the others, and no total changes.

The starter finds only cells that are alone in their row or column.

### Starter
```python
def solve(rows, cols, hidden):
    # First idea: a hidden cell alone in its row or column is exposed.
    in_row = [sum(r == i for r, _ in hidden) for i in range(rows)]
    in_col = [sum(c == j for _, c in hidden) for j in range(cols)]
    return [[r, c] for r, c in hidden if in_row[r] == 1 or in_col[c] == 1]
```

### Solution
```python
def solve(rows, cols, hidden):
    near = [set() for _ in range(rows + cols)]
    for r, c in hidden:
        near[r].add(rows + c)
        near[rows + c].add(r)

    def connected(a, b):
        """Can we walk from a to b without the direct step a-b?"""
        seen, stack = {a}, [a]
        while stack:
            u = stack.pop()
            for v in near[u] - seen:
                if (u, v) != (a, b):
                    seen.add(v)
                    stack.append(v)
        return b in seen

    return [[r, c] for r, c in hidden if not connected(r, rows + c)]
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(rows, cols, hidden):
    near = [set() for _ in range(rows + cols)]
    for r, c in hidden:
        near[r].add(rows + c)
        near[rows + c].add(r)

    def connected(a, b):
        seen, stack = {a}, [a]
        while stack:
            u = stack.pop()
            for v in near[u] - seen:
                if (u, v) != (a, b):
                    seen.add(v)
                    stack.append(v)
        return b in seen

    return [[r, c] for r, c in hidden if not connected(r, rows + c)]


def cases():
    square = [[0, 0], [0, 1], [1, 0], [1, 1]]
    far = [[2, 2], [2, 3], [3, 2], [3, 3]]
    return [
        {"_name": "one hidden cell", "rows": 3, "cols": 3, "hidden": [[1, 2]]},
        {"_name": "a safe square", "rows": 3, "cols": 3, "hidden": square},
        {"_name": "a chain unravels", "rows": 3, "cols": 3, "hidden": [[0, 0], [0, 1], [1, 1], [1, 2]]},
        {"_name": "a tail on a square", "rows": 3, "cols": 3, "hidden": square + [[1, 2], [2, 2]]},
        {"_name": "a cell between two squares", "rows": 4, "cols": 4, "hidden": square + [[1, 2]] + far},
        {"_name": "nothing hidden", "rows": 2, "cols": 5, "hidden": []},
        {"_name": "a long loop", "rows": 40, "cols": 40, "hidden": [[i, j % 40] for i in range(40) for j in (i, i + 1)]},
    ]


def compare(got, want, case):
    assert isinstance(got, (list, tuple)), "return a list of [row, column] pairs"
    got = [list(p) for p in got]
    extra = [p for p in got if p not in want]
    missing = [p for p in want if p not in got]
    assert not extra, f"cell {extra[0]} is safe: another table with the same totals has a different value there"
    assert not missing, f"cell {missing[0]} can be recovered from the published numbers, but you did not list it"
    assert got == want, "list each recoverable cell once, in the order of `hidden`"


def build():
    return Problem(slug="recover_hidden", title="Unmask a redacted table", difficulty="hard",
                   summary="which hidden cells follow from the totals", params=["rows", "cols", "hidden"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Removing exposed cells one after the other solves the table above. Now try two squares of hidden cells that are joined by a single hidden cell. Is that cell exposed? Is it alone in its row?
- Draw rows and columns as dots and every hidden cell as a line between its row and its column. What does the square look like?
- Changing hidden cells without changing any total means walking around a closed loop, adding and subtracting in turn. A cell is safe if it lies on such a loop.

### Editorial
Suppose two tables agree on all published numbers. Their difference is zero outside the hidden cells, and every row and column of it sums to zero. A cell is safe exactly when some difference is not zero there.

Draw a graph with one dot per row, one per column, and a line for each hidden cell. In a closed loop you can add 1 and subtract 1 in turn. Loops between rows and columns always have even length, so this works out, and every cell on a loop is safe.

A line that is on no loop is a **bridge**. Removing it cuts the graph into two parts. In one part, the sum over its rows minus the sum over its columns contains every other hidden cell twice with opposite signs, so only the bridge is left. Its value is a combination of published totals, and it is exposed.

So test each hidden cell. Remove its line and check whether its row can still reach its column. This takes at most $h$ searches of $h$ steps for $h$ hidden cells.

Peeling off cells that are alone in their row or column misses a bridge between two squares. With real counts there is one more leak. They cannot be negative, so a total of 0 exposes a whole row.

## Boss · The study that found nothing
id: honest_cv
difficulty: hard
minutes: 30
concepts: data leakage, cross-validation, feature selection

A paper reports 96% accuracy at predicting a disease from 150 blood markers, with 80 samples from 20 people. You get the data and the code. The labels turn out to be coin flips, one per person. The true accuracy is 50%.

The starter is the paper's code. It standardizes the markers, selects the `m` markers that differ most between the classes, and evaluates k-nearest neighbors with cross-validation. Every single step leaks. Repair it.

You get `X`, `y` (0 or 1), the person ID `groups` of each row, and `folds`, a list of lists of person IDs. For each fold:

1. The test rows are all rows of the people in the fold. All other rows are training rows.
2. Compute the mean and the standard deviation (`np.std`) of each marker on the training rows. Standardize all rows with them.
3. On the training rows, compute for each marker the absolute difference between the means of the two classes. Keep the `m` markers with the largest difference.
4. Predict each test row by the majority label of its `k` nearest training rows, by Euclidean distance on the kept markers. `k` is odd.

Return the predictions for all rows in the original order. The grader prints your accuracy next to the honest one. The last data set has a real signal, and a correct evaluation still finds it.

### Starter
```python
import numpy as np


def solve(X, y, groups, folds, m, k):
    X, y, groups = np.asarray(X, dtype=float), np.asarray(y), np.asarray(groups)
    X = (X - X.mean(axis=0)) / X.std(axis=0)
    gap = np.abs(X[y == 1].mean(axis=0) - X[y == 0].mean(axis=0))
    X = X[:, np.argsort(-gap)[:m]]
    pred = np.zeros(len(y), dtype=int)
    for f in range(len(folds)):
        test = np.arange(len(y)) % len(folds) == f
        train = ~test
        for i in np.flatnonzero(test):
            d = ((X[train] - X[i]) ** 2).sum(axis=1)
            nearest = np.argsort(d, kind="stable")[:k]
            pred[i] = y[train][nearest].mean() > 0.5
    return pred.tolist()
```

### Solution
```python
import numpy as np


def solve(X, y, groups, folds, m, k):
    X, y, groups = np.asarray(X, dtype=float), np.asarray(y), np.asarray(groups)
    pred = np.zeros(len(y), dtype=int)
    for held_out in folds:
        test = np.isin(groups, held_out)
        train = ~test
        mean, std = X[train].mean(axis=0), X[train].std(axis=0)
        Z = (X - mean) / std
        A, b = Z[train], y[train]
        gap = np.abs(A[b == 1].mean(axis=0) - A[b == 0].mean(axis=0))
        keep = np.argsort(-gap, kind="stable")[:m]
        for i in np.flatnonzero(test):
            d = ((A[:, keep] - Z[i, keep]) ** 2).sum(axis=1)
            nearest = np.argsort(d, kind="stable")[:k]
            pred[i] = b[nearest].mean() > 0.5
    return pred.tolist()
```

### Files
```python file=problem.py
import numpy as np

from gymkit.spec import Problem


def reference(X, y, groups, folds, m, k):
    X, y, groups = np.asarray(X, dtype=float), np.asarray(y), np.asarray(groups)
    pred = np.zeros(len(y), dtype=int)
    for held_out in folds:
        test = np.isin(groups, held_out)
        train = ~test
        mean, std = X[train].mean(axis=0), X[train].std(axis=0)
        Z = (X - mean) / std
        A, b = Z[train], y[train]
        gap = np.abs(A[b == 1].mean(axis=0) - A[b == 0].mean(axis=0))
        keep = np.argsort(-gap, kind="stable")[:m]
        for i in np.flatnonzero(test):
            d = ((A[:, keep] - Z[i, keep]) ** 2).sum(axis=1)
            pred[i] = b[np.argsort(d, kind="stable")[:k]].mean() > 0.5
    return pred.tolist()


def study(seed, people, visits, columns, signal):
    """Each person has a stable fingerprint. The label is a coin flip per person unless signal is set."""
    rng = np.random.default_rng(seed)
    label = rng.permutation(np.arange(people) % 2)
    who = rng.permutation(np.repeat(np.arange(people), visits))
    X = rng.normal(size=(people, columns))[who] + 0.3 * rng.normal(size=(people * visits, columns))
    X[:, :3] += signal * label[who][:, None]
    X = X * 10.0 ** rng.uniform(-1, 2, size=columns)
    return np.round(X, 3).tolist(), label[who].tolist(), who.tolist()


def cases():
    out = []
    for name, seed, signal in (("labels are coin flips", 3, 0), ("three useful columns", 5, 3)):
        X, y, groups = study(seed, 20, 4, 150, signal)
        folds = [list(range(f, 20, 5)) for f in range(5)]
        out.append({"_name": name, "X": X, "y": y, "groups": groups, "folds": folds, "m": 5, "k": 3})
    X, y, groups = study(8, 9, 3, 12, 1)
    out.append({"_name": "folds of unequal size", "X": X, "y": y, "groups": groups,
                "folds": [[0, 1, 2, 3], [4, 5], [6, 7, 8]], "m": 2, "k": 1})
    return out


def compare(got, want, case):
    got = got.tolist() if hasattr(got, "tolist") else got
    assert isinstance(got, (list, tuple)) and len(got) == len(want), f"return one prediction per row, {len(want)} in total"
    score = lambda p: sum(int(a) == b for a, b in zip(p, case["y"])) / len(want)
    print(f"{case['_name']}: your accuracy {score(got):.0%}, without leaks {score(want):.0%}")
    wrong = sum(int(a) != b for a, b in zip(got, want))
    assert not wrong, f"{wrong} of {len(want)} predictions differ from a leak-free run (accuracy {score(got):.0%} against {score(want):.0%})"


def build():
    return Problem(slug="honest_cv", title="Boss · The study that found nothing", difficulty="hard",
                   summary="repair a leaking evaluation", params=["X", "y", "groups", "folds", "m", "k"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Which rows did the starter use to compute the mean, the spread and the best markers? Move these lines into the loop.
- A person appears in several rows. What does the nearest neighbor of a test row look like if the same person is in the training rows?
- `np.isin(groups, folds[f])` marks the test rows of a fold.

### Editorial
The starter has three leaks.

- **Selection.** With 150 random markers and 20 people, some markers separate the labels by luck. The starter picks them on all rows, including the test rows. So they work in the test as well.
- **People.** Rows of one person are nearly identical and share a label. If one of them is in the training data, the nearest neighbor finds the person, not the disease.
- **Scaling.** The means and spreads include the test rows. This leak is the smallest here, but it is the most common in practice.

The repair is one rule. Everything that is computed from data belongs inside the loop and sees only training rows. On the coin flips, accuracy falls from 96% to about 50%. On the data with a real signal it stays high, so the repair is not simply pessimistic.

Fixing only one leak is not enough. Try it. With people held out but the markers still selected on all rows, the coin flips score 84%. With clean selection but people in both parts, they score 88%. Studies with this mistake have been published and withdrawn.

# Math and machine learning
boss: tangled_curves
Use linear algebra, probability and kernels to find answers without brute force.

## What a penalty buys
id: ridge
difficulty: easy
minutes: 8
concepts: least squares, ridge, bias and variance
summary: Solve ridge regression and see why a wrong answer can be better.

Least squares picks the weights with the smallest squared error on the training data. **Ridge regression** adds $\lambda\|w\|^2$. Setting the gradient of the sum to zero gives

$$(X^TX+\lambda I)\,w=X^Ty$$

With one feature this is $w=\frac{\sum xy}{\sum x^2+\lambda}$. For the points (1,3) and (2,5), least squares gives 13/5 = 2.6. With $\lambda=5$ it becomes 13/10 = 1.3.

<figure class="diagram">
<svg role="img" aria-label="Ridge keeps 91 percent of the weight in a direction with large variation and 9 percent in one with little." viewBox="0 0 340 174" width="520" text-anchor="middle">
<text class="d-muted" x="40" y="22">share kept</text>
<rect class="d-b" x="52" y="43.6364" width="38" height="86.3636" rx="3"/>
<text class="d-text d-bold" x="71" y="37.6364">91%</text>
<text class="d-text" x="71" y="147">10</text>
<rect class="d-b" x="106" y="58.75" width="38" height="71.25" rx="3"/>
<text class="d-text d-bold" x="125" y="52.75">75%</text>
<text class="d-text" x="125" y="147">3</text>
<rect class="d-c" x="160" y="82.5" width="38" height="47.5" rx="3"/>
<text class="d-text d-bold" x="179" y="76.5">50%</text>
<text class="d-text" x="179" y="147">1</text>
<rect class="d-a" x="214" y="108.077" width="38" height="21.9231" rx="3"/>
<text class="d-text d-bold" x="233" y="102.077">23%</text>
<text class="d-text" x="233" y="147">0.3</text>
<rect class="d-a" x="268" y="121.364" width="38" height="8.63636" rx="3"/>
<text class="d-text d-bold" x="287" y="115.364">9%</text>
<text class="d-text" x="287" y="147">0.1</text>
<path class="d-line" d="M42 130H325"/>
<text class="d-muted" x="183" y="166">σ² of the direction, for λ = 1</text>
</svg>
<figcaption>Ridge multiplies the least squares weight in each direction by σ²/(σ²+λ). Strong directions keep most of their weight, weak ones almost none.</figcaption>
</figure>

The figure shows why this helps. In a direction where the data varies a lot, $\sigma^2$ is large and the factor $\sigma^2/(\sigma^2+\lambda)$ is almost 1. In a direction with almost no variation, the least squares weight is mostly noise divided by a tiny number, and ridge removes it.

You pay with **bias**, because even with endless repetitions of the experiment the average weight is too small. You gain **variance**, because the weights no longer jump when a few points change. The expected error is squared bias + variance + noise, and a small $\lambda$ nearly always lowers the sum.

**Try it.** Two features are identical copies. Least squares has infinitely many solutions, for example weights (4,0), (0,4) or (−96,100). Which one does ridge pick as $\lambda\to0$?

<details><summary>Check your reasoning</summary>

It picks (2,2). All solutions have the same sum 4, and among them ${2}^2+2^2=8$ is the smallest squared norm. The matrix $X^TX+\lambda I$ can be inverted for every $\lambda>0$, even when $X^TX$ cannot.

</details>

In code, use `np.linalg.solve(A, b)`. Computing the inverse and multiplying is slower and less accurate.

## A thousand features for the price of one product
id: kernel
difficulty: easy
minutes: 8
concepts: kernel trick, positive semidefinite
summary: Work with dot products and never build the features.

A line cannot separate points inside a circle from points outside. If you add the features $x_1^2$ and $x_2^2$, a plane can. The **kernel trick** gets the effect of such features without computing them.

Take $\varphi(x)=(x_1^2,\sqrt2x_1x_2,x_2^2)$. Multiply out and you find

$$\varphi(x)\cdot\varphi(z)=(x_1z_1+x_2z_2)^2=(x\cdot z)^2$$

One dot product and one square replace three features. For images with 784 pixels, the same formula replaces 307,720 products of two pixels.

<figure class="diagram">
<svg role="img" aria-label="Points inside a circle become separable by a straight line after both coordinates are squared." viewBox="0 0 340 166" width="520" text-anchor="middle">
<text class="d-text d-bold" x="80" y="14">x₁ and x₂</text>
<text class="d-text d-bold" x="255" y="14">x₁² and x₂²</text>
<path class="d-line" d="M10 90H150M80 22V158"/>
<path class="d-line" d="M190 158V22M190 158H330"/>
<path class="d-line d-dash" d="M190 107L241 158"/>
<path class="d-line d-dash" d="M190 90L258 158"/>
<circle class="d-b" cx="90.1" cy="89.8" r="3.6"/><circle class="d-b" cx="193.6" cy="158.0" r="3.6"/>
<circle class="d-b" cx="92.9" cy="83.8" r="3.6"/><circle class="d-b" cx="195.9" cy="156.6" r="3.6"/>
<circle class="d-b" cx="83.4" cy="85.6" r="3.6"/><circle class="d-b" cx="190.4" cy="157.3" r="3.6"/>
<circle class="d-b" cx="84.3" cy="62.1" r="3.6"/><circle class="d-b" cx="190.7" cy="130.5" r="3.6"/>
<circle class="d-b" cx="76.4" cy="66.1" r="3.6"/><circle class="d-b" cx="190.5" cy="137.9" r="3.6"/>
<circle class="d-b" cx="70.1" cy="74.9" r="3.6"/><circle class="d-b" cx="193.5" cy="149.9" r="3.6"/>
<circle class="d-b" cx="73.1" cy="85.2" r="3.6"/><circle class="d-b" cx="191.7" cy="157.2" r="3.6"/>
<circle class="d-b" cx="70.5" cy="89.8" r="3.6"/><circle class="d-b" cx="193.2" cy="158.0" r="3.6"/>
<circle class="d-b" cx="55.9" cy="99.4" r="3.6"/><circle class="d-b" cx="210.5" cy="154.9" r="3.6"/>
<circle class="d-b" cx="60.3" cy="105.5" r="3.6"/><circle class="d-b" cx="203.7" cy="149.5" r="3.6"/>
<circle class="d-b" cx="75.3" cy="101.1" r="3.6"/><circle class="d-b" cx="190.8" cy="153.6" r="3.6"/>
<circle class="d-b" cx="81.5" cy="113.2" r="3.6"/><circle class="d-b" cx="190.1" cy="139.0" r="3.6"/>
<circle class="d-b" cx="88.9" cy="115.7" r="3.6"/><circle class="d-b" cx="192.8" cy="134.6" r="3.6"/>
<circle class="d-b" cx="95.2" cy="102.9" r="3.6"/><circle class="d-b" cx="198.1" cy="152.1" r="3.6"/>
<circle class="d-b" cx="96.0" cy="96.5" r="3.6"/><circle class="d-b" cx="199.0" cy="156.5" r="3.6"/>
<circle class="d-a" cx="93.6" cy="140.0" r="3.6"/><circle class="d-a" cx="196.5" cy="69.8" r="3.6"/>
<circle class="d-a" cx="120.8" cy="133.6" r="3.6"/><circle class="d-a" cx="248.7" cy="90.9" r="3.6"/>
<circle class="d-a" cx="123.8" cy="120.0" r="3.6"/><circle class="d-a" cx="257.6" cy="126.2" r="3.6"/>
<circle class="d-a" cx="137.9" cy="102.7" r="3.6"/><circle class="d-a" cx="308.2" cy="152.3" r="3.6"/>
<circle class="d-a" cx="137.9" cy="80.1" r="3.6"/><circle class="d-a" cx="308.6" cy="154.5" r="3.6"/>
<circle class="d-a" cx="128.0" cy="68.9" r="3.6"/><circle class="d-a" cx="271.3" cy="142.3" r="3.6"/>
<circle class="d-a" cx="119.6" cy="53.3" r="3.6"/><circle class="d-a" cx="245.3" cy="110.5" r="3.6"/>
<circle class="d-a" cx="103.0" cy="49.6" r="3.6"/><circle class="d-a" cx="208.7" cy="100.4" r="3.6"/>
<circle class="d-a" cx="93.7" cy="34.0" r="3.6"/><circle class="d-a" cx="196.6" cy="47.4" r="3.6"/>
<circle class="d-a" cx="70.8" cy="46.5" r="3.6"/><circle class="d-a" cx="193.0" cy="91.1" r="3.6"/>
<circle class="d-a" cx="55.9" cy="47.9" r="3.6"/><circle class="d-a" cx="210.5" cy="95.5" r="3.6"/>
<circle class="d-a" cx="42.4" cy="54.4" r="3.6"/><circle class="d-a" cx="239.9" cy="113.3" r="3.6"/>
<circle class="d-a" cx="25.5" cy="63.2" r="3.6"/><circle class="d-a" cx="295.0" cy="132.6" r="3.6"/>
<circle class="d-a" cx="29.6" cy="83.7" r="3.6"/><circle class="d-a" cx="279.6" cy="156.6" r="3.6"/>
<circle class="d-a" cx="26.8" cy="101.9" r="3.6"/><circle class="d-a" cx="289.9" cy="153.0" r="3.6"/>
<circle class="d-a" cx="40.2" cy="119.9" r="3.6"/><circle class="d-a" cx="245.9" cy="126.3" r="3.6"/>
<circle class="d-a" cx="50.9" cy="129.7" r="3.6"/><circle class="d-a" cx="219.8" cy="102.4" r="3.6"/>
<circle class="d-a" cx="57.3" cy="144.6" r="3.6"/><circle class="d-a" cx="208.1" cy="52.5" r="3.6"/>
<circle class="d-a" cx="78.3" cy="134.7" r="3.6"/><circle class="d-a" cx="190.1" cy="87.4" r="3.6"/>
</svg>
<figcaption>A circle in the original coordinates becomes the straight line x₁² + x₂² = 1 in the new ones.</figcaption>
</figure>

An algorithm can use this whenever it needs the data only through dot products. SVMs, ridge regression and PCA can all be written this way. Kernel ridge regression solves $(K+\lambda I)\alpha=y$ and predicts $\sum_i\alpha_i\,k(x_i,x)$. Its matrix has one row per **example**, not per feature.

Not every similarity is a kernel. The matrix $K$ must be **positive semidefinite**, so $z^TKz\ge0$ for every $z$, because this number is the squared length of $\sum z_i\varphi(x_i)$.

**Try it.** Someone proposes the similarity $s(x,z)=|x-z|$ for numbers. Is it a kernel?

<details><summary>Check your reasoning</summary>

No. For the points 0 and 1 the matrix is $\begin{pmatrix}0&1\\1&0\end{pmatrix}$. With $z=(1,-1)$ you get $-2$. You can also see it from the diagonal. A vector whose squared length $s(x,x)$ is 0 must be the zero vector, and then all its products are 0.

</details>

The RBF kernel $e^{-\|x-z\|^2/(2w^2)}$ corresponds to infinitely many features. A small width $w$ makes every point an island and memorizes the data. A large one makes all points look alike. Choose it by validation, together with $\lambda$.

## Feature dot product
id: check_2
difficulty: easy
minutes: 2
concepts: kernel, feature map

For the feature map $\varphi(x)=(1,x,x^2)$, find the kernel value $\varphi(2)\cdot\varphi(3)$.

### Answer
- 043

### Hints
- Multiply matching coordinates.

### Explanation
The feature vectors are (1, 2, 4) and (1, 3, 9). Their dot product is 1 + 6 + 36 = 43. A kernel is this number, however you compute it.

## Two points, one kernel
id: dual_steps
difficulty: easy
minutes: 5
concepts: kernel ridge regression

Fit kernel ridge regression to the points $x=0$ and $x=1$ with targets 4 and 0. The kernel is $k(u,v)=1$ for $u=v$ and 0 for all other pairs, and $\lambda=1$.
### Blanks
The kernel matrix is the identity, so $K+\lambda I$ has [[2]] on its diagonal. The coefficients are $\alpha_1=$ [[2]] and $\alpha_2=$ [[0]]. The model predicts [[2]] at $x=0$ and [[0]] at $x=0.5$.
### Hints
- Solve one equation per point. At $x=0.5$, all kernel values are 0.
### Explanation
Each equation reads ${2}\alpha_i=y_i$. At $x=0$ the prediction is $\alpha_1\cdot1=2$, half of the target, because the penalty is as large as the kernel value. At $x=0.5$ both kernel values are 0. This kernel says that different points have nothing in common, so the model memorizes and never generalizes. An RBF kernel with a tiny width behaves the same way.

## Enter the same feature twice
id: copied_feature
difficulty: medium
minutes: 3
concepts: ridge regression, collinearity

You fit $\hat y=w_1x_1+w_2x_2$ to the points $x=1,\,y=3$ and $x=3,\,y=15$. By mistake, both features contain the same number $x$. You minimize the summed squared errors plus ${4}(w_1^2+w_2^2)$. What does the model predict for $x=5$?

### Answer
- 020

### Hints
- Only the sum $s=w_1+w_2$ matters for the predictions. How does the penalty split it between the two weights?

### Explanation
For a given sum $s$, the penalty is smallest with $w_1=w_2=s/2$ and equals ${2}s^2$. The best slope is $s=\frac{\sum xy}{\sum x^2+2}=\frac{48}{12}=4$, so the prediction is 20. With the feature entered once, the slope would be ${4}8/14\approx3.4$. The copy halves the penalty in effect. Without a penalty, infinitely many weight pairs would fit equally well.

## Test a kernel
id: speed_2_2
difficulty: medium
minutes: 3
concepts: positive semidefinite

Which two-by-two matrix cannot be a Gram matrix of real vectors?

### Choices
- [ ] Identity
- [ ] All ones
- [ ] All zeros
- [x] Diagonal 1 and off-diagonal 2
- [ ] Diagonal 2 and off-diagonal −1

### Hints
- For real vectors, $|u\cdot v|$ is at most $\|u\|\|v\|$.

### Explanation
Two vectors of length 1 cannot have dot product 2. In matrix terms, $z=(1,-1)$ gives $z^TKz=1-4+1=-2$, and a squared length cannot be negative. Negative entries are fine, as the last option shows.

## PCA after scaling
id: scaled_pca
difficulty: medium
minutes: 3
concepts: PCA, correlation

Two features have the covariance matrix with rows (25, 9) and (9, 9). You divide each feature by its standard deviation and run PCA on the result. What percentage of the variance does the first component explain?

### Answer
- 080

### Hints
- After scaling, the diagonal entries are 1. What is the entry next to the diagonal?

### Explanation
The standard deviations are 5 and 3, so the scaled covariance is the correlation, ${9}/15=0.6$. The matrix with rows (1, 0.6) and (0.6, 1) has eigenvalues 1.6 and 0.4, and ${1}.6/2=80\%$. After scaling, the first direction is always $(1,1)$ or $(1,-1)$ for two features. Without scaling it would lean toward the first feature, just because that one varies more.

## Center a Gram matrix
id: center_gram
difficulty: medium
minutes: 10
concepts: kernel PCA, centering

Kernel PCA needs centered features, but you only have the Gram matrix `k`, a nonempty square list of lists. If you could subtract the mean feature vector from every example, the matrix would change to

$$k_{ij}-\text{mean of row }i-\text{mean of column }j+\text{mean of all entries}$$

where all means come from the original matrix. Return the new matrix. Use NumPy.

For `[[1,0],[0,1]]`, all row and column means and the total mean are 0.5. Return `[[0.5,-0.5],[-0.5,0.5]]`.

### Starter
```python
import numpy as np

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
solve([[1,1,2],[1,4,3],[2,3,9]]) == [[1.2222222222222223, -0.11111111111111116, -1.1111111111111112], [-0.11111111111111116, 1.5555555555555558, -1.444444444444445], [-1.1111111111111112, -1.444444444444445, 2.555555555555555]]
solve([[2,2,2],[2,2,2],[2,2,2]]) == [[0,0,0],[0,0,0],[0,0,0]]
```

### Hints
- Keep the reduced axes so that column and row means broadcast in different directions.

### Editorial
Expand $(\varphi_i-m)\cdot(\varphi_j-m)$. The terms are $k_{ij}$, two products with the mean and $m\cdot m$. These are the row mean, the column mean and the mean of all entries.

`keepdims=True` gives the means the shapes (1, n) and (n, 1), so one is subtracted along rows and the other along columns. Without it both have shape (n,), and the same mean is subtracted twice in one direction. For a symmetric matrix the result is then wrong but looks plausible. Check that every row of the result sums to 0.

## Which parameters make the data likely?
id: evidence
difficulty: medium
minutes: 9
concepts: maximum likelihood, Gaussian posterior, EM
summary: Fit models, combine two measurements and share points between clusters with one idea.

Much of machine learning asks one question. How probable is what I saw, if the parameters were these?

#### Maximum likelihood

Write down the probability of each observation, multiply, take the logarithm and maximize. Suppose waiting times have the density $\lambda e^{-\lambda t}$ and you saw 4 and 8 minutes. The log likelihood is

$$2\ln\lambda-12\lambda$$

Its slope ${2}/\lambda-12$ is zero at $\lambda=1/6$, one event per 6 minutes. Each observation enters with the probability of **exactly what you know**. If you only know that something took longer than $T$, that has the probability $e^{-\lambda T}$.

Familiar losses come from the same recipe. Gaussian noise leads to squared error, and class probabilities lead to cross-entropy.

#### Combine a guess with a measurement

You believe a value is near 10, with variance 6. A sensor with noise of variance 3 shows 16. The best estimate is a weighted mean, and each source is weighted by **one over its variance**. The weights 1/6 and 1/3 give

$$\frac{10/6+16/3}{1/6+1/3}=14,\qquad\text{variance }\frac{1}{1/6+1/3}=2$$

<figure class="diagram">
<svg role="img" aria-label="A wide prior around 10, a narrower measurement around 16 and a narrow posterior around 14." viewBox="0 0 340 150" width="520" text-anchor="middle">
<path class="d-line" d="M20 126H320"/>
<path d="M30 113C70 104 86 80 130 80C174 80 190 104 230 113C250 117 280 123 310 125" fill="none" stroke="var(--d-c-ink)" stroke-width="2.5"/>
<path d="M130 124C172 120 186 61 220 61C254 61 268 120 310 124" fill="none" stroke="var(--d-a-ink)" stroke-width="2.5"/>
<path d="M112 125C158 122 166 46 190 46C214 46 222 122 268 125" fill="none" stroke="var(--d-b-ink)" stroke-width="3"/>
<text class="d-text" x="92" y="70">belief, 10</text><text class="d-text" x="272" y="58">sensor, 16</text><text class="d-text d-bold" x="186" y="34">both, 14</text>
<text class="d-text" x="130" y="144">10</text><text class="d-text" x="190" y="144">14</text><text class="d-text" x="220" y="144">16</text>
</svg>
<figcaption>The result lies closer to the more precise source, and it is more certain than either one.</figcaption>
</figure>

The denoiser of a diffusion model does the same. The data is the belief, and the noisy image is the measurement.

If two variables are jointly Gaussian, knowing $X$ removes part of the variance of $Y$. What remains is $\text{Var}(Y)-\text{Cov}(X,Y)^2/\text{Var}(X)$, whatever value $X$ has.

#### When you do not know who made a point

A **Gaussian mixture** draws each point from one of several bells. The share of the density that belongs to a bell is its **responsibility** for the point. Take two equally common bells with centers 0 and 4 and variance 1. At $x=1$ the log odds for the first are $\frac{(1-4)^2-(1-0)^2}{2}=4$, so its responsibility is $\frac{e^4}{e^4+1}\approx98\%$.

The **EM algorithm** repeats two steps. Compute all responsibilities, then refit each bell to all points, weighted by them. It is k-means with soft assignments.

**Try it.** In the sensor example, your belief gets the variance 6,000 instead of 6. What do you get?

<details><summary>Check your reasoning</summary>

The weights are now 1/6,000 and 1/3. The estimate is almost exactly 16 and the variance almost 3. A vague belief hardly matters. This is why a prior helps most when data is scarce.

</details>

## Where the rare class begins
id: shifted_boundary
difficulty: medium
minutes: 3
concepts: Bayes rule, Gaussian classes

Two classes have Gaussian features with the same variance 4. The mean is 0 for class 0 and 6 for class 1. Class 0 is $e^3$ times as common as class 1. From which $x$ on is class 1 the more likely one?

### Answer
- 005

### Hints
- Set the two products of prior and density equal and take logarithms. The $x^2$ terms cancel.

### Explanation
Class 1 wins when $-\frac{(x-6)^2}{8}>-\frac{x^2}{8}+3$. This simplifies to $\frac{12x-36}{8}>3$, so $x>5$. With equal priors the boundary would be halfway, at 3. The rare class needs stronger evidence, and the boundary moves toward its mean by $\frac{4}{6}\ln e^3=2$.

## The best point on a fence
id: constraints
difficulty: medium
minutes: 9
concepts: convexity, Lagrange multipliers, Newton's method
summary: Minimize with a constraint, read the multiplier and choose a safe step.

#### Convex means no traps

A function is **convex** if it curves upward in every direction. The matrix of second derivatives, the **Hessian**, then has no negative eigenvalue. Any point with zero gradient is a global minimum. Least squares, ridge, logistic regression and SVMs are convex. Neural networks are not.

#### Stay on a line

Minimize $x^2+2y^2$ on the line $x+y=6$. At the best point you cannot improve by moving along the line, so the gradient of the function must point straight across it, in the direction $(1,1)$.

<figure class="diagram">
<svg role="img" aria-label="Ellipses of equal value around the origin. The line x + y = 6 touches one of them at (4, 2)." viewBox="0 0 340 176" width="520" text-anchor="middle">
<path class="d-line" d="M40 150H320M60 166V8"/>
<g fill="none" stroke="var(--d-a-ink)" stroke-width="1.6"><path d="M104.1 150A44.1 31.2 0 0 0 60 118.8"/><path d="M148.2 150A88.2 62.4 0 0 0 60 87.6"/><path d="M192.3 150A132.3 93.5 0 0 0 60 56.5" stroke-width="3"/></g>
<path d="M78 6L222 150" fill="none" stroke="var(--d-c-ink)" stroke-width="2.5"/>
<path d="M168 96L196 68" fill="none" stroke="var(--d-b-ink)" stroke-width="2.5"/><path d="M200 64L189 69L195 75Z" fill="var(--d-b-ink)"/>
<circle class="d-b" cx="168" cy="96" r="5"/>
<text class="d-text d-bold" x="142" y="104">(4, 2)</text><text class="d-text" x="244" y="66">gradient</text><text class="d-text" x="264" y="136">x + y = 6</text>
</svg>
<figcaption>The line touches the ellipse of value 24. Any smaller ellipse misses it.</figcaption>
</figure>

Call the common factor $\lambda$, the **Lagrange multiplier**. Then ${2}x=\lambda$ and ${4}y=\lambda$, so $x=2y$. The line gives $(4,2)$ with the value 24 and $\lambda=8$.

The multiplier is a price. If the line moves to $x+y=6.01$, the minimum rises by about ${8}\cdot0.01=0.08$.

An **inequality** such as $x+y\ge6$ adds one more question. Is the constraint active? If the best point already satisfies it with room to spare, you can drop it, and its multiplier is 0. Otherwise the solution lies on the border and the multiplier is positive. These are the **KKT conditions**. In an SVM every training point brings one constraint. Points outside the margin have the multiplier 0, and the others are the support vectors.

#### How far may you step?

Near a minimum, gradient descent multiplies the error along each eigenvector of the Hessian by ${1}-\eta\lambda_i$, where $\lambda_i$ is now an eigenvalue. The largest eigenvalue limits the learning rate, and the smallest one decides how long you wait. For a mean squared error over $n$ rows, the Hessian is $\frac2nX^TX$.

**Newton's method** divides by the curvature instead, $w\leftarrow w-f'(w)/f''(w)$. For $f(w)=w^2-6w$ at $w=10$ the slope is 14 and the curvature 2, so one step lands on 3, the exact minimum. For other functions the parabola is only an approximation, and you repeat the step.

**Try it.** Minimize $x^2+2y^2$ subject to $x+y\le6$. What is the solution, and what is the multiplier?

<details><summary>Check your reasoning</summary>

The point $(0,0)$ is the minimum without any constraint, and it is allowed since ${0}\le6$. The constraint is not active, so its multiplier is 0. Always test the free minimum first.

</details>

## How fast may this fit learn?
id: data_step_limit
difficulty: medium
minutes: 3
concepts: gradient descent, Hessian eigenvalues

You fit $\hat y=w_1x_1+w_2x_2$ with gradient descent on the mean squared error. The data has two examples with inputs (3,1) and (1,3). Below which learning rate does the fit converge from every start? Give 1,000 times this limit.

### Answer
- 125

### Hints
- The gradient of the mean squared error is $\frac2nX^T(Xw-y)$. Which matrix multiplies $w$, and what is its largest eigenvalue?

### Explanation
With $n=2$ the Hessian is $X^TX$, with rows (10,6) and (6,10). Its eigenvalues are 16 and 4. Each step multiplies the error along an eigenvector by ${1}-\eta\lambda$, so $\eta<2/16=0.125$. At this limit the direction (1,1) flips its sign forever, while the direction (1,−1) still shrinks by half each step.

## Two positive tests
id: two_tests
difficulty: medium
minutes: 3
concepts: Bayes, odds

Before testing, the odds that a part is broken are 1 to 100. A positive test is 20 times as likely for a broken part as for a good one. Two tests are independent given the state of the part, and both are positive. What is the probability that the part is broken, in percent?

### Answer
- 080

### Hints
- Multiply odds by one likelihood ratio per test.

### Explanation
The odds become $\frac{1}{100}\cdot20\cdot20=4$ to 1, so the probability is 4/5 = 80%. After only one test it would be ${0}.2/1.2\approx17\%$. Odds turn repeated evidence into multiplication.

## Squeeze a 2 × 2 matrix
id: squeeze_matrix
difficulty: medium
minutes: 3
concepts: singular values, low-rank approximation

The matrix $A$ has the rows (4, 0) and (3, 5). You replace it with the closest matrix of rank one. What is the sum of the four squared errors?

### Answer
- 010

### Hints
- You need only the smaller singular value. The squares of both have a sum and a product that you can read off $A$.

### Explanation
The error is $\sigma_2^2$. The squared singular values add up to the sum of all squared entries, ${1}6+9+25=50$. Their product is $\det(A)^2=400$. The two numbers are 40 and 10, so the error is 10. Simply dropping the row (4, 0) also leaves rank one, but its error is 16.

## Build kernels from kernels
id: kernel_closure
difficulty: medium
minutes: 3
concepts: kernels

Let $k_1$ and $k_2$ be valid kernels. Which function is **not** always a valid kernel?

### Choices
- [ ] $k_1(x,z)+k_2(x,z)$
- [ ] $k_1(x,z)\cdot k_2(x,z)$
- [ ] ${3}k_1(x,z)$
- [x] $k_1(x,z)-k_2(x,z)$
- [ ] $k_1(g(x),g(z))$ for any function $g$

### Hints
- A kernel needs $k(x,x)\ge0$. Try to break that.

### Explanation
With $k_2=2k_1$ the difference is $-k_1$, which gives negative squared lengths. Sums, products and positive multiples keep the matrix positive semidefinite. Applying $g$ first only means computing the kernel for other inputs.

## Who made this point?
id: mixture_share
difficulty: medium
minutes: 3
concepts: Gaussian mixture, EM

Two components with equal weight have means 0 and 2 and variance 1. The responsibility of the second component for a point $x$ is its share of the density there. Give it in percent for $x=1+\frac12\ln3$.

### Answer
- 075

### Hints
- Take the ratio of the two densities. The quadratic terms cancel.

### Explanation
The ratio of second to first is $\exp\left(\frac{x^2-(x-2)^2}{2}\right)=\exp(2x-2)=e^{\ln3}=3$. The share is 3/4 = 75%. This is the E-step of EM, and it is a logistic function of $x$.

## The one it got wrong
id: adaboost_weight
difficulty: medium
minutes: 3
concepts: boosting

AdaBoost starts with ten equally weighted examples. The first weak learner misclassifies one. Each wrong example is multiplied by $\sqrt{(1-\epsilon)/\epsilon}$ and each correct one by $\sqrt{\epsilon/(1-\epsilon)}$, where $\epsilon=0.1$. Then the weights are scaled to sum to 1. What percent of the weight does the misclassified example now have?

### Answer
- 050

### Hints
- The two factors are 3 and 1/3.

### Explanation
Before scaling, the wrong example weighs ${0}.1\cdot3=0.3$ and the nine correct ones weigh ${0}.9/3=0.3$ together. So the wrong one gets 50%. This always happens. After reweighting, the last weak learner is no better than a coin flip, and the next one must learn something new.

## Some machines never failed
id: still_running
difficulty: medium
minutes: 3
concepts: maximum likelihood, censored data

The time until a machine fails follows the density $\lambda e^{-\lambda t}$. You watch five machines. Three fail, after 2, 3 and 7 days. The other two still run when you stop after 14 days. Give 1,000 times the maximum likelihood estimate of $\lambda$.

### Answer
- 075

### Hints
- A machine that still runs contributes the probability of surviving 14 days, not a density.

### Explanation
The survival probability is $e^{-14\lambda}$. The likelihood is $\lambda^3e^{-(2+3+7)\lambda}\cdot e^{-28\lambda}=\lambda^3e^{-40\lambda}$. Its logarithm has the derivative ${3}/\lambda-40$, so $\lambda=3/40=0.075$. If you drop the two survivors you get ${0}.25$, more than three times as many failures per day.

## Replace a feature by its cube
id: tree_invariance
difficulty: medium
minutes: 3
concepts: model assumptions

You replace one feature $x$ by $x^3$ in the training data and in the test data, then retrain. Which model makes the same predictions on the training rows as before?

### Choices
- [ ] Linear regression
- [ ] k-nearest neighbors with Euclidean distance
- [x] A fully grown decision tree
- [ ] An SVM with an RBF kernel
- [ ] PCA followed by logistic regression

### Hints
- Which model uses only the order of the values?

### Explanation
Cubing keeps the order of all values, and a tree only asks which side of a threshold a value is on. It can cut the training rows into the same groups. The other models use distances or weighted sums, and these change.

## Newton on a flat bottom
id: newton_quartic
difficulty: medium
minutes: 3
concepts: Newton's method

Newton's method minimizes $f(w)=w^4$ with the update $w-f'(w)/f''(w)$. Start at $w=27$. Where are you after two steps?

### Answer
- 012

### Hints
- Simplify the update before you insert numbers.

### Explanation
$f'/f''=4w^3/(12w^2)=w/3$, so every step keeps two thirds. You get 27, 18, 12. On a quadratic, Newton arrives in one step. Here the curvature vanishes at the minimum, and progress is only linear.

## Meters or centimeters?
id: ridge_units
difficulty: medium
minutes: 3
concepts: ridge, feature scaling

You fit ridge regression to a height in meters. Then you express it in centimeters and refit with the same penalty. What happens?

### Choices
- [ ] Nothing changes, because the weight adapts by a factor of 100
- [ ] The height is now penalized more
- [x] The height is now penalized less, so the predictions change
- [ ] The fit fails because the matrix is singular
- [ ] Only the intercept changes

### Hints
- How large must the weight be to make the same prediction in each unit?

### Explanation
In centimeters, a weight 100 times smaller gives the same prediction, and its squared penalty is 10,000 times smaller. Ridge now shrinks that feature less. Without a penalty the predictions would indeed stay the same. Standardize before you regularize.

## Remove a training point
id: svm_removal
difficulty: medium
minutes: 3
concepts: SVM, support vectors

A soft-margin SVM is trained on 1,000 points. You delete a point whose dual coefficient is zero and train again. What happens to the decision boundary?

### Choices
- [ ] It moves toward the deleted point
- [ ] It moves away from the deleted point
- [x] It stays the same
- [ ] It can only be found with a larger penalty
- [ ] The problem has no solution any more

### Hints
- How does the point enter the weight vector?

### Explanation
The weights are a sum over training points times their dual coefficients. A point with coefficient zero lies safely beyond the margin and contributes nothing. The old solution still satisfies every condition of the smaller problem.

## Solve ridge regression
id: ridge_vector
difficulty: medium
minutes: 9
concepts: ridge regression, normal equations

Return the weights $w$ that minimize $\|Xw-y\|^2+\lambda\|w\|^2$. There is no intercept. `x` is a list of rows, `y` a list, and the penalty is positive. Use NumPy.

There may be more features than rows, and features may be copies of each other.

For `x=[[1,0],[0,1]]`, `y=[4,6]` and `penalty=1`, every weight is half of its target. Return `[2, 3]`.

### Starter
```python
import numpy as np

def solve(x, y, penalty):
    pass
```

### Solution
```python
import numpy as np

def solve(x, y, penalty):
    X, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return np.linalg.solve(X.T @ X + penalty * np.eye(X.shape[1]), X.T @ y).tolist()
```

### Tests
```python
solve([[1,0],[0,1]],[4,6],1) == [2,3]
solve([[1,1],[2,2]],[2,4],2) == [0.8333333333333333, 0.8333333333333334]
solve([[0],[0]],[1,3],1) == [0]
solve([[1,2,3]],[8],2) == [0.5,1,1.5]
solve([[1,2],[3,4],[5,6]],[1,0,-1],0.5) == [-0.7168458781361993, 0.48745519713261537]
```

### Hints
- Set the gradient to zero and collect the terms with $w$ on one side.

### Editorial
The gradient is ${2}X^T(Xw-y)+2\lambda w$. Setting it to zero gives $(X^TX+\lambda I)w=X^Ty$. The matrix on the left is positive definite for every $\lambda>0$, so the system has exactly one solution, even with one row and three features.

If you average the squared error over $n$ rows instead of adding it up, the same $\lambda$ acts $n$ times as strongly. Read which version a problem uses.

```python
import numpy as np

def solve(x, y, penalty):
    X, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return np.linalg.solve(X.T @ X + penalty * np.eye(X.shape[1]), X.T @ y).tolist()
```

## How much does each direction explain?
id: pca_energy
difficulty: medium
minutes: 9
concepts: PCA, explained variance

Rows of `x` are examples. Center each column, and return the share of the total variance along each principal direction, largest first, with one share per column. If all rows are equal, return zeros. Use NumPy.

The rows (1,1), (2,2), (3,3) lie on a line, so the first direction explains everything. Return `[1, 0]`.

### Starter
```python
import numpy as np

def solve(x):
    pass
```

### Solution
```python
import numpy as np

def solve(x):
    X = np.asarray(x, dtype=float)
    X = X - X.mean(axis=0)
    energy = np.maximum(np.linalg.eigvalsh(X.T @ X)[::-1], 0)
    return (energy / (energy.sum() or 1)).tolist()
```

### Tests
```python
solve([[1,1],[2,2],[3,3]]) == [1,0]
solve([[2,2],[2,2]]) == [0,0]
solve([[0,0],[1,2],[3,-1]]) == [0.75, 0.25000000000000006]
solve([[3,5,2]]) == [0,0,0]
solve([[100,0],[101,0],[99,0],[100,1]]) == [0.7272727272727273, 0.2727272727272727]
solve([[2,1,0],[0,1,3],[4,4,1],[1,0,2],[3,2,2]]) == [0.7735244050693295, 0.18804793251275276, 0.03842766241791775]
```

### Hints
- The variances along the principal directions are eigenvalues of the covariance matrix.
- Does the factor ${1}/n$ matter for a share?

### Editorial
After centering, the eigenvalues of $X^TX$ are the variances along the principal directions times $n$, and the factor cancels in a share. `eigvalsh` is made for symmetric matrices. It returns real numbers in rising order, so reverse them.

Rounding can produce eigenvalues like −1e−17, and `np.maximum` removes them. If you forget to center, the fifth test fails, because the direction to the point (100, 0) then swallows almost everything.

The singular values of the centered matrix work too. Square them first.

```python
import numpy as np

def solve(x):
    X = np.asarray(x, dtype=float)
    X = X - X.mean(axis=0)
    energy = np.maximum(np.linalg.eigvalsh(X.T @ X)[::-1], 0)
    return (energy / (energy.sum() or 1)).tolist()
```

## Fit a curve with a kernel
id: kernel_ridge
difficulty: medium
minutes: 10
concepts: kernel ridge regression

Fit kernel ridge regression with the kernel $k(u,v)=(1+u\cdot v)^2$ and no separate intercept. Solve $(K+\lambda I)\alpha=y$ on the training rows `x`. Return the prediction $\sum_i\alpha_i\,k(x_i,q)$ for each row $q$ of `queries`. The penalty is positive. Use NumPy.

For the single training point `x=[[0]]` with `y=[4]` and `penalty=1`, you get $\alpha=4/2=2$. The kernel between 0 and any query is 1, so for `queries=[[3],[5]]` return `[2, 2]`.

### Starter
```python
import numpy as np

def solve(x, y, queries, penalty):
    pass
```

### Solution
```python
import numpy as np

def solve(x, y, queries, penalty):
    X, Q = np.asarray(x, dtype=float), np.asarray(queries, dtype=float)
    K = (1 + X @ X.T) ** 2
    alpha = np.linalg.solve(K + penalty * np.eye(len(X)), np.asarray(y, dtype=float))
    return ((1 + Q @ X.T) ** 2 @ alpha).tolist()
```

### Tests
```python
solve([[0]],[4],[[3],[5]],1) == [2,2]
solve([[1],[-1]],[2,2],[[0]],2) == [0.6666666666666666]
solve([[0,0],[1,0],[0,1],[1,1]],[0,1,1,0],[[1,0],[1,1],[0.5,0.5]],0.1) == [0.8946322067594439, 0.07952286282306265, 0.3677932405566602]
solve([[0],[1],[2],[3]],[0,1,4,9],[[4]],0.000001) == [15.999998750001716]
solve([[1,2],[1,2]],[1,3],[[1,2],[0,0]],1) == [1.9726027397260282, 0.0547945205479452]
```

### Hints
- You need two kernel matrices, one between training rows and one between queries and training rows.
- Which of the two is square?

### Editorial
Everything happens in two kernel matrices. The square one, training against training, gives $\alpha$. The other has one row per query and one column per training row, and multiplying it by $\alpha$ gives all predictions at once.

The kernel contains 1, $u$ and $u^2$ as features. So the model learns the parabola in the fourth test almost exactly and predicts 16 at $x=4$. It also solves XOR in the third test, which no linear model can. The last test has two equal rows with different targets, and only the penalty makes the system solvable.

```python
import numpy as np

def solve(x, y, queries, penalty):
    X, Q = np.asarray(x, dtype=float), np.asarray(queries, dtype=float)
    K = (1 + X @ X.T) ** 2
    alpha = np.linalg.solve(K + penalty * np.eye(len(X)), np.asarray(y, dtype=float))
    return ((1 + Q @ X.T) ** 2 @ alpha).tolist()
```

## Dual margin
id: deep_2
difficulty: hard
minutes: 3
concepts: SVM, margin

A linear SVM with hard margin separates points on a line. The closest points of the two classes are −3 and 5. Their scores are −1 and 1. Give 100 times the absolute weight.

### Answer
- 025

### Hints
- Subtract the two equations for the scores to remove the intercept.

### Explanation
From −3 to 5 the score rises by 2 over a distance of 8, so the weight is 0.25. The margin is ${2}/|w|=8$, the full gap between the classes.

## How many samples?
id: drill_2_14
difficulty: hard
minutes: 6
concepts: Hoeffding inequality

The measured mean of $n$ independent 0-or-1 samples is more than $\varepsilon$ away from the true mean with probability at most ${2}e^{-2n\varepsilon^2}$. What is the smallest $n$ that pushes this bound to 0.05 or less for $\varepsilon=0.1$? Use $\ln40\approx3.689$.

### Answer
- 185

### Hints
- Solve ${2}e^{-0.02n}\le0.05$ for $n$.

### Explanation
You need ${0}.02n\ge\ln40$, so $n\ge184.4$, and the smallest whole number is 185. Ten times the precision would take one hundred times the samples.

## Primal constraint
id: drill_2_15
difficulty: hard
minutes: 6
concepts: constrained optimization

Minimize $x^2+4y^2$ subject to $x+y=10$. What is the smallest value?

### Answer
- 080

### Hints
- With a Lagrange multiplier, both partial derivatives equal the same number.

### Explanation
The conditions ${2}x=\lambda$ and ${8}y=\lambda$ give $x=4y$, so $y=2$ and $x=8$. The value is ${6}4+16=80$. Most of the sum goes to the cheap variable.

## The price of a constraint
id: kkt_circle
difficulty: hard
minutes: 6
concepts: KKT conditions

Minimize $(x-3)^2+(y-4)^2$ subject to $x^2+y^2\le1$. What is the Lagrange multiplier $\lambda$ of the constraint at the optimum, with the Lagrangian $(x-3)^2+(y-4)^2+\lambda(x^2+y^2-1)$?

### Answer
- 004

### Hints
- Express $x$ and $y$ through $\lambda$. Then use that the constraint is active.

### Explanation
Setting derivatives to zero gives $x=3/(1+\lambda)$ and $y=4/(1+\lambda)$. The optimum lies on the circle, so ${5}/(1+\lambda)=1$ and $\lambda=4$. The multiplier is the rate at which the minimum, now 16, would fall if you raised the 1 in the constraint.

## Bias, variance and noise
id: drill_2_16
difficulty: hard
minutes: 6
concepts: bias-variance decomposition

The best possible prediction at a point is 10. Depending on the training set, your model predicts 6 or 10 with equal probability. The target has independent noise of variance 3. What is the expected squared error?

### Answer
- 011

### Hints
- Find the mean and the variance of the prediction.

### Explanation
The mean prediction is 8, so the squared bias is 4. The variance is also 4. With the noise, ${4}+4+3=11$. Averaging many models would remove the variance and leave 7.

## Keep it convex
id: convex_limit
difficulty: hard
minutes: 6
concepts: convexity, Hessian, positive semidefinite

For which numbers $a$ is this function convex?

$$f(x,y,z)=5x^2+9y^2+4z^2+2a\,xy+4xz$$

Give the largest one.

### Answer
- 006

### Hints
- The function is a quadratic form. Write down its symmetric matrix, and mind the halves off the diagonal.
- Complete the square in $z$ and then in $y$. What must be true of the coefficient of $x^2$ that remains?

### Explanation
Complete the squares. ${4}z^2+4xz=(2z+x)^2-x^2$ and ${9}y^2+2a\,xy=(3y+\frac a3x)^2-\frac{a^2}9x^2$. What remains is $\left(5-1-\frac{a^2}9\right)x^2$. The function is convex exactly when this coefficient is not negative, so $a^2\le36$ and the largest value is 6. If you check only the pair $x,y$, you get $a^2\le45$ and accept values that fail. All variables have to be considered together.

## Undo the downsampling
id: biased_sampling
difficulty: hard
minutes: 6
concepts: logistic regression, class imbalance

To balance the classes you train on all positives but only 1 of every 10 negatives, chosen at random. The model is calibrated on this training set and says 50% for a new case. What is the correct probability in the original population, in whole percent?

### Answer
- 009

### Hints
- What did the sampling do to the odds?

### Explanation
The odds in the training data are 10 times too high, because nine of ten negatives are missing. Odds of 1 become 0.1, and ${0}.1/1.1\approx9\%$. In a logistic model this is a shift of the intercept by $\ln10$. The ranking of the cases stays the same.

## What X says about Y
id: conditional_variance
difficulty: hard
minutes: 7
concepts: joint Gaussian

$X$ and $Y$ are jointly Gaussian with mean 0. Their variances are 4 and 9, and their covariance is 3. Give 100 times the variance of $Y$ once $X$ is known.

### Answer
- 675

### Hints
- Write $Y=aX+R$ with $R$ independent of $X$.

### Explanation
The best slope is $a=3/4$. Then $aX$ has variance $\frac{9}{16}\cdot4=2.25$, and the rest $R$ has ${9}-2.25=6.75$. So the answer is 675. The value of $X$ moves the mean but does not matter for the variance. The reverse step of diffusion uses the same formula.

## The residual you did not see
id: leverage
difficulty: hard
minutes: 6
concepts: leave-one-out, leverage

In a linear regression, point 7 has residual 3 and leverage 0.4. Its leverage is how much its own prediction rises when its target rises by 1. What residual would it have if the model were fitted without it?

### Answer
- 005

### Hints
- Imagine replacing the target by the prediction of the model without the point.

### Explanation
Let $r$ be the residual without the point. Replacing the target by the prediction of the other points would leave that model unchanged. Putting the target back raises it by $r$, so the prediction rises by ${0}.4r$ and the visible residual is ${0}.6r=3$. So $r=5$. The lab *Leave one out, 2,000 times* does this for every point at once.

## Count the hidden features
id: transfer_2_18
difficulty: hard
minutes: 5
concepts: polynomial kernel

The kernel $(x\cdot z)^2$ on 12 variables is a dot product of all products of two variables. How many different products are there, if $x_1x_2$ and $x_2x_1$ count as one?

### Answer
- 078

### Hints
- Count squares and mixed products separately.

### Explanation
There are 12 squares and $\binom{12}{2}=66$ mixed products, 78 in total. The kernel gets the same result from one dot product of length 12 and one square.

## Choose a projection
id: finale_2_19
difficulty: hard
minutes: 7
concepts: PCA, projection

Centered data has the diagonal covariance (9, 4, 1). You project every point onto the line through $(1,1,0)$. Give twice the mean squared distance between the points and their projections.

### Answer
- 015

### Hints
- The variance along a unit vector $u$ is $u^T\Sigma u$.

### Explanation
With $u=(1,1,0)/\sqrt2$, the line keeps variance $(9+4)/2=6.5$ of the total 14. The points lose 7.5 on average, and twice that is 15. The best line, along the first axis, would lose only 5.

## Leave one out, 2,000 times, for the price of one
id: loo_kernel
difficulty: hard
minutes: 25
concepts: kernel ridge regression, leave-one-out

Leave-one-out validation is the most thorough test for a small data set. Remove one point, fit the model on the rest, predict the removed point, and repeat for every point. For 2,000 points that means solving 2,000 systems of 1,999 equations. The starter does this and runs out of time. There is a way with one matrix inverse.

The model is kernel ridge regression without an intercept. With the kernel $k(u,v)=e^{-(u-v)^2/(2w^2)}$ it solves $(K+\lambda I)\alpha=y$ and predicts $\sum_i\alpha_i\,k(x_i,x)$.

`x` and `y` are lists of numbers, `width` is $w$ and `lam` is $\lambda$. Return the mean of the squared leave-one-out errors. You have 10 seconds for 2,000 points.

For `x=[0,0]`, `y=[2,6]`, `width=1` and `lam=1`, the model without the first point has $\alpha=6/2=3$ and predicts 3 for a target of 2. Without the second it predicts 1 for a target of 6. Return $(1+25)/2=13$.

### Starter
```python
import numpy as np


def solve(x, y, width, lam):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    K = np.exp(-(x[:, None] - x[None, :]) ** 2 / (2 * width**2))
    total = 0
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        alpha = np.linalg.solve(K[np.ix_(keep, keep)] + lam * np.eye(len(x) - 1), y[keep])
        total += (K[i, keep] @ alpha - y[i]) ** 2
    return total / len(x)
```

### Solution
```python
import numpy as np


def solve(x, y, width, lam):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    K = np.exp(-(x[:, None] - x[None, :]) ** 2 / (2 * width**2))
    C = np.linalg.inv(K + lam * np.eye(len(x)))
    return float((((C @ y) / np.diag(C)) ** 2).mean())
```

### Files
```python file=problem.py
import signal

import numpy as np

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Stop a run that would hold the grader."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: use one inverse for all points instead of refitting for each")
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


def reference(x, y, width, lam):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    K = np.exp(-(x[:, None] - x[None, :]) ** 2 / (2 * width**2))
    C = np.linalg.inv(K + lam * np.eye(len(x)))
    return float((((C @ y) / np.diag(C)) ** 2).mean())


def cases():
    rng = np.random.default_rng(2)
    out = [
        {"_name": "two points", "x": [0, 0], "y": [2, 6], "width": 1, "lam": 1},
        {"_name": "far apart", "x": [0, 100, 200], "y": [1, 2, 3], "width": 1, "lam": 0.5},
    ]
    for name, n, width, lam in (("wiggly fit", 30, 0.1, 0.01), ("stiff fit", 30, 2.0, 1.0), ("2,000 points", 2000, 0.3, 0.1)):
        x = rng.uniform(-3, 3, size=n)
        y = np.sin(2 * x) + 0.2 * rng.normal(size=n)
        out.append({"_name": name, "x": np.round(x, 4).tolist(), "y": np.round(y, 4).tolist(), "width": width, "lam": lam})
    return out


def call(module, args):
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="loo_kernel", title="Leave one out, 2,000 times, for the price of one", difficulty="hard",
                   summary="closed-form leave-one-out error", params=["x", "y", "width", "lam"],
                   reference=reference, functional_cases=cases, call=call)
```

### Hints
- Replace the target of point $i$ by the prediction of the model that never saw point $i$. What happens if you now fit on all points?
- The fit does not change, since the new point lies exactly on the curve. So $\hat y_i^{\text{new}}=\sum_jH_{ij}y_j$ with $y_i$ replaced, where $H=K(K+\lambda I)^{-1}$. Solve for the missing prediction.
- With $C=(K+\lambda I)^{-1}$ you have $H=I-\lambda C$.

### Editorial
Let $p_i$ be the prediction for point $i$ by the model that was trained without it. Add the point $(x_i,p_i)$ to the training data. It lies exactly on the curve, so it costs no error, and the old solution stays the best one.

So fitting all points, with $y_i$ replaced by $p_i$, predicts $p_i$ at $x_i$. The predictions are linear in the targets, $\hat y=Hy$, and replacing one target changes the prediction by $H_{ii}(p_i-y_i)$. This gives

$$p_i=\hat y_i+H_{ii}(p_i-y_i)\quad\Rightarrow\quad y_i-p_i=\frac{y_i-\hat y_i}{1-H_{ii}}$$

With $C=(K+\lambda I)^{-1}$ the residual is $y-\hat y=\lambda Cy$ and ${1}-H_{ii}=\lambda C_{ii}$. The $\lambda$ cancels, and the leave-one-out error is $(Cy)_i/C_{ii}$. One inverse gives all of them.

Check the example. $K+\lambda I$ has rows (2,1) and (1,2), so $C=\frac13\begin{pmatrix}2&-1\\-1&2\end{pmatrix}$. The errors are $\frac{-2/3}{2/3}=-1$ and $\frac{10/3}{2/3}=5$.

The residual on the training data can be tiny while the leave-one-out error is large. A point with $H_{ii}$ close to 1 has bent the curve to itself. The same formula works for linear and ridge regression, and people use it to choose $\lambda$ without a validation set.

## Boss · Untangle two curves
id: tangled_curves
difficulty: hard
minutes: 45
concepts: mixture models, RANSAC, nonlinear least squares

A sensor recorded two signals at once, and nobody noted which measurement belongs to which. About half of the 240 points lie near a line, the others near a wave:

$$y=ax+b\qquad\text{or}\qquad y=c\sin(wx+p)+d$$

All points have noise with standard deviation 0.05. The positions $x$ are random between 0 and 6, and $w$ lies between 1 and 4. Find both curves.

Return `[a, b, c, w, p, d]` as six numbers. The grader compares the curves, not the parameters, because the same wave can be written with different phases. Each curve may differ from the true one by at most 0.08 on average (root mean square) for $x$ between 0 and 6. There are four hidden data sets, and you have 30 seconds for each.

A problem of the 2026 Round 2 asks for the same kind of reasoning. It mixes several function families in one data set and asks for all parameters.

The starter fits one line to everything.

### Starter
```python
import numpy as np


def solve(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    # One line through everything. The wave pulls it away from the truth.
    a, b = np.polyfit(x, y, 1)
    return [a, b, 0, 1, 0, y.mean()]
```

### Solution
```python
import numpy as np


def fit_wave(x, y):
    """For a fixed frequency the wave is linear in sin(wx), cos(wx) and 1, so only w needs a search."""
    best = None
    for w in np.linspace(0.8, 4.2, 341):
        A = np.stack([np.sin(w * x), np.cos(w * x), np.ones_like(x)], axis=1)
        coef = np.linalg.lstsq(A, y, rcond=None)[0]
        cost = np.minimum((A @ coef - y) ** 2, 0.25).sum()
        if best is None or cost < best[0]:
            best = cost, w, coef
    _, w, (s, c, d) = best
    return [np.hypot(s, c), w, np.arctan2(c, s), d]


def solve(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    rng = np.random.default_rng(0)
    # The line is the one that passes close to the most points.
    votes = 0
    for _ in range(3000):
        i, j = rng.choice(len(x), 2, replace=False)
        if abs(x[i] - x[j]) < 0.5:
            continue
        a = (y[j] - y[i]) / (x[j] - x[i])
        near = np.abs(y - (a * x + y[i] - a * x[i])) < 0.12
        if near.sum() > votes:
            votes, on_line = near.sum(), near
    line = np.polyfit(x[on_line], y[on_line], 1)
    wave = fit_wave(x[~on_line], y[~on_line])
    # Give every point to the closer curve and fit both again.
    for _ in range(5):
        c, w, p, d = wave
        on_line = np.abs(y - np.polyval(line, x)) < np.abs(y - (c * np.sin(w * x + p) + d))
        line = np.polyfit(x[on_line], y[on_line], 1)
        wave = fit_wave(x[~on_line], y[~on_line])
    return [float(v) for v in [*line, *wave]]
```

### Files
```python file=problem.py
import math
import signal

import numpy as np

from gymkit.spec import Problem

NEED = 0.08


def _limited(fn, seconds=30):
    """Stop a run that would hold the grader."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: search fewer candidates, or fit with array operations")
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

TRUTH = {
    "gentle slope": (0.5, -1.0, 2.0, 1.5, 0.4, 0.5, 1),
    "steep line": (-1.2, 3.0, 1.5, 2.6, 2.0, -0.5, 2),
    "fast wave": (0.3, 0.2, 1.2, 3.7, 5.0, 0.8, 3),
    "slow wave": (0.8, -2.5, 2.5, 1.1, 3.3, 0.0, 4),
}


def cases():
    out = []
    for name, (a, b, c, w, p, d, seed) in TRUTH.items():
        rng = np.random.default_rng(seed)
        x = rng.uniform(0, 6, size=240)
        line = rng.permutation(np.arange(240) % 2) == 1
        y = np.where(line, a * x + b, c * np.sin(w * x + p) + d) + 0.05 * rng.normal(size=240)
        out.append({"_name": name, "x": np.round(x, 4).tolist(), "y": np.round(y, 4).tolist()})
    return out


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 6, "return [a, b, c, w, p, d]"
    got = [float(v) for v in got]
    assert all(math.isfinite(v) for v in got), "every parameter must be a finite number"
    t = np.linspace(0, 6, 400)
    curves = lambda q: (q[0] * t + q[1], q[2] * np.sin(q[3] * t + q[4]) + q[5])
    for label, mine, true in zip(("line", "wave"), curves(got), curves(TRUTH[case["_name"]])):
        error = float(np.sqrt(((mine - true) ** 2).mean()))
        print(f"{case['_name']}: {label} off by {error:.3f}")
        assert error <= NEED, f"your {label} is off by {error:.3f} on average (root mean square), need at most {NEED}"


def reference(x, y):
    return f"two curves, each within {NEED} of the true one"


def call(module, args):
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="tangled_curves", title="Boss · Untangle two curves", difficulty="hard",
                   summary="fit a mixture of two functions", params=["x", "y"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- Take two random points and draw the line through them. If both come from the true line, about half of all points are close to it. How often does that happen by chance otherwise?
- Once you know which points belong to the line, the others show the wave.
- For a fixed $w$, the wave $c\sin(wx+p)+d$ equals $s\sin(wx)+t\cos(wx)+d$. That is linear in $s$, $t$ and $d$, so least squares solves it. Only $w$ needs a search.
- Where the curves cross, points are easily assigned to the wrong one. Assign every point to the closer curve, fit both again, and repeat.

### Editorial
Least squares on all points fails because half of them belong to something else. The solution has three ideas.

**Find the line by voting.** Two random points both come from the line with probability 1/4. Their line then passes close to about 120 points. Any other line passes close to far fewer. After 3,000 tries it is practically certain that a good pair was among them. This method is called RANSAC. The final line is fitted to all its voters, because two noisy points alone are not precise.

**Make the wave linear.** Gradient descent on $w$ gets stuck, since the error has many local minima. But $c\sin(wx+p)=c\cos p\,\sin(wx)+c\sin p\,\cos(wx)$. For each of a few hundred values of $w$, solve a small least squares problem and keep the best. Then $c=\sqrt{s^2+t^2}$ and $p=\text{atan2}(t,s)$. Limiting the squared error of each point keeps a few leftover line points from spoiling the choice.

**Refine.** Near the crossings some points were assigned wrongly. Give every point to the closer curve, fit both, and repeat a few times. This is k-means with curves instead of centers.

Starting with this last step and random curves usually fails. Such alternating methods only improve a good start.

# PyTorch and optimization
boss: adam_by_hand
Know what every line of a training loop does, and rebuild the parts yourself.

## Shapes tell you the gradient
id: backward
difficulty: easy
minutes: 7
concepts: reverse mode, vector-Jacobian product
summary: Derive the backward pass of a layer without indexes.

You rarely need to fight with indexes to write a backward pass. Use two facts. The gradient of a scalar loss has the same shape as the variable, and each input receives the gradient of the output times the local derivative.

Take $Y=XW$ with $X$ of shape (n, d) and $W$ of shape (d, k). The loss sends back $G=\partial L/\partial Y$ of shape (n, k).

<figure class="diagram">
<svg role="img" aria-label="The product of X transposed with shape d by n and G with shape n by k has the shape of W." viewBox="0 0 340 182" width="520" text-anchor="middle">
<text class="d-text d-bold" x="28" y="45">forward</text>
<rect class="d-fill" x="62" y="16" width="46" height="52" rx="5"/><text class="d-text d-bold" x="85" y="46.5">X</text><text class="d-muted" x="85" y="82">(n, d)</text>
<rect class="d-fill" x="122" y="16" width="34" height="46" rx="5"/><text class="d-text d-bold" x="139" y="43.5">W</text><text class="d-muted" x="139" y="76">(d, k)</text>
<text class="d-text" x="176" y="46">=</text>
<rect class="d-b" x="196" y="16" width="34" height="52" rx="5"/><text class="d-text d-bold" x="213" y="46.5">Y</text><text class="d-muted" x="213" y="82">(n, k)</text>
<text class="d-text d-bold" x="28" y="132">back</text>
<rect class="d-fill" x="62" y="108" width="52" height="46" rx="5"/><text class="d-text d-bold" x="88" y="135.5">Xᵀ</text><text class="d-muted" x="88" y="168">(d, n)</text>
<rect class="d-a" x="128" y="108" width="34" height="52" rx="5"/><text class="d-text d-bold" x="145" y="138.5">G</text><text class="d-muted" x="145" y="174">(n, k)</text>
<text class="d-text" x="180" y="136">=</text>
<rect class="d-c" x="200" y="108" width="34" height="46" rx="5"/><text class="d-text d-bold" x="217" y="135.5"></text><text class="d-muted" x="217" y="168">(d, k)</text>
<text class="d-text" x="292" y="136">gradient of W</text>
</svg>
<figcaption>G has the shape of Y. Multiplying by Xᵀ on the left is the only product with the shape of W.</figcaption>
</figure>

There is only one way to multiply $X$ and $G$ that gives the shape of $W$. So $\partial L/\partial W=X^TG$, and in the same way $\partial L/\partial X=GW^T$. Shapes do not prove a formula, but together with a numerical check on a small case they are fast and reliable.

Three rules cover most networks:

- An elementwise function multiplies $G$ by its slope at each entry.
- A value that was **broadcast** gets the **sum** of $G$ over the broadcast axis. A bias of shape (k,) gets `G.sum(axis=0)`.
- A value that is used **twice** gets the sum of both gradients.

**Try it.** For softmax followed by cross-entropy, the gradient with respect to the logits is $p-y$ for each example. The loss is the mean over 4 examples. For one of them $p=(0.7,0.2,0.1)$ and the first class is correct. Which row of $G$ belongs to it?

<details><summary>Check your reasoning</summary>

It is $(-0.3,0.2,0.1)/4=(-0.075,0.05,0.025)$. The row sums to zero, because adding a constant to all logits does not change softmax. Forgetting the 4 is the most common error, and it looks like a learning rate that is four times too large.

</details>

## One layer, two behaviors
id: batch
difficulty: easy
minutes: 7
concepts: batch normalization, dropout, evaluation mode
summary: Know what changes when you call model.eval().

Most layers do the same thing in training and in testing. Two do not. If you forget to switch them, your scores depend on the batch, or on chance.

<figure class="diagram">
<svg role="img" aria-label="Batch normalization and dropout behave differently in training and evaluation. Layer normalization does not." viewBox="0 0 340 142" width="520" text-anchor="middle">
<text class="d-text d-bold" x="182" y="16">training</text>
<text class="d-text d-bold" x="280" y="16">evaluation</text>
<text class="d-text d-bold" x="62" y="46">Batch norm</text>
<rect class="d-a" x="132" y="26" width="100" height="30" rx="5"/>
<text class="d-text" x="182" y="45.5">this batch</text>
<rect class="d-b" x="238" y="26" width="96" height="30" rx="5"/>
<text class="d-text" x="286" y="45.5">running mean</text>
<text class="d-text d-bold" x="62" y="84">Dropout</text>
<rect class="d-a" x="132" y="64" width="100" height="30" rx="5"/>
<text class="d-text" x="182" y="83.5">random zeros</text>
<rect class="d-b" x="238" y="64" width="96" height="30" rx="5"/>
<text class="d-text" x="286" y="83.5">does nothing</text>
<text class="d-text d-bold" x="62" y="122">Layer norm</text>
<rect class="d-fill" x="132" y="102" width="100" height="30" rx="5"/>
<text class="d-text" x="182" y="121.5">this example</text>
<rect class="d-fill" x="238" y="102" width="96" height="30" rx="5"/>
<text class="d-text" x="286" y="121.5">this example</text>
</svg>
<figcaption>Colored rows change with model.train() and model.eval().</figcaption>
</figure>

**Batch normalization** subtracts the mean of a feature and divides by its standard deviation. In training these come from the current batch. The layer also keeps running averages, and evaluation uses those, so one image gets the same output alone or in a batch of 100. After the division the layer applies a learned scale and shift.

**Dropout** sets each activation to zero with probability $p$ and divides the others by ${1}-p$. The mean stays the same, so evaluation needs no correction and simply does nothing.

**Layer normalization** uses the features of one example only. It behaves the same in both modes, for any batch size and any sequence length. That is why transformers use it.

**Try it.** A model reaches 97% on validation batches of 64 images. The same images, sent one at a time, give 11%. Which call is missing, and why is the batch size important?

<details><summary>Check your reasoning</summary>

`model.eval()` is missing. In training mode the statistics come from the batch. With 64 images they are close to the true ones. With one image, every fully connected feature would have variance 0, and for a convolution the image is normalized by itself, so differences between images disappear.

</details>

`torch.no_grad()` is a separate switch. It stops recording the graph and saves memory, but it does not change the output of any layer. You usually want both.

## Shared parameter
id: check_3
difficulty: easy
minutes: 2
concepts: derivative, shared weight

At $w=3$, what is the derivative of $w^2+4w$?

### Answer
- 010

### Hints
- Differentiate each term.

### Explanation
${2}w+4=10$. The weight is used twice, and each use sends back its own part of the gradient, 6 and 4.

## One update with accumulated gradients
id: train_step
difficulty: easy
minutes: 4
concepts: training loop

You train with gradient accumulation and clipping. Put the parts of **one** update in order.
### Order
1. Set all gradients to zero
2. Run a small batch forward and compute its loss, divided by the number of small batches
3. Call `backward()` and repeat with the other small batches
4. Clip the norm of the summed gradient
5. Call `optimizer.step()`
6. Advance the learning rate schedule
### Hints
- Clipping needs the complete gradient. The optimizer needs the clipped one.
### Explanation
`backward()` adds to the stored gradients, so they are cleared once per update and not once per small batch. Clipping before the last small batch would limit a partial gradient. PyTorch warns if the schedule advances before the first optimizer step, because the first learning rate would be skipped.

## A gate that stops half
id: half_closed
difficulty: medium
minutes: 3
concepts: matrix gradients, ReLU

Let $W$ have the rows (1, 2) and (−1, 1), and let $x=(3,1)^T$. The loss is $L=\frac12\lVert\mathrm{ReLU}(Wx)\rVert^2$. What is the sum of the four entries of $\partial L/\partial W$?

### Answer
- 020

### Hints
- Compute $Wx$ first. Then the gradient is an outer product of two vectors.

### Explanation
$Wx=(5,-2)$, and ReLU turns it into $(5,0)$. The gradient at the output of $W$ is also $(5,0)$, because the closed gate passes nothing back. The gradient for $W$ is this column times the row $x^T$, with rows (15, 5) and (0, 0). The sum is 20. The second unit learns nothing from this example, and if it is closed for all examples it never recovers.

## How large must a batch be?
id: gradient_sign
difficulty: medium
minutes: 3
concepts: minibatch noise, standard error

For one weight, the gradients of single examples have mean 2 and standard deviation 12. You average the gradients of a batch of independent examples. How large must the batch be for the mean to lie three standard errors above zero?

### Answer
- 324

### Hints
- How does the standard error of an average depend on the number of examples?

### Explanation
The standard error is ${1}2/\sqrt B$. Setting ${2}=3\cdot12/\sqrt B$ gives $\sqrt B=18$ and $B=324$. A single example points the wrong way almost as often as the right way. Four times the batch only halves the noise, so many small, noisy steps often beat a few exact ones.

## Dropout upsets the next layer
id: variance_shift
difficulty: medium
minutes: 3
concepts: dropout, batch normalization

An activation has mean 3 and variance 4 over the training data. It passes through inverted dropout with drop probability 0.5 and then into batch normalization. Which variance does the batch normalization see during training?

### Answer
- 017

### Hints
- Compute the mean of the square after dropout. The mean itself does not change.

### Explanation
The mean square before dropout is ${4}+3^2=13$. Dropout keeps half of the values and doubles them, so the mean square becomes $\frac12\cdot4\cdot13=26$. The mean is still 3, and the variance is ${2}6-9=17$. In evaluation dropout is off and the variance is 4 again, but the layer still divides by the stored $\sqrt{17}$. This is why dropout usually comes after the last batch normalization.

## Curvature in one direction
id: hessian_vector
difficulty: medium
minutes: 10
concepts: second derivatives, autograd

A logistic model has the loss $L(w)=\frac1n\sum_i\ln\left(1+e^{-y_i\,x_i\cdot w}\right)$ with labels $y_i$ of 1 or −1. Let $H$ be the matrix of second derivatives of $L$ at `w`. Return the product $Hv$ for a given vector `v` as a list. Use PyTorch, and don't build the matrix $H$.

For `x=[[2]]`, `y=[1]`, `w=[0]` and `v=[3]`, the second derivative is ${2}^2\cdot\frac12\cdot\frac12=1$. Return `[3]`.

### Starter
```python
import torch
import torch.nn.functional as F

def solve(x, y, w, v):
    pass
```

### Solution
```python
import torch
import torch.nn.functional as F

def solve(x, y, w, v):
    x, y, v = [torch.tensor(t, dtype=torch.float64) for t in (x, y, v)]
    w = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    loss = F.softplus(-y * (x @ w)).mean()
    [grad] = torch.autograd.grad(loss, w, create_graph=True)
    return torch.autograd.grad(grad @ v, w)[0].tolist()
```

### Tests
```python
solve([[2]], [1], [0], [3]) == [3]
solve([[1, 0], [0, 2]], [1, -1], [0, 0], [1, 1]) == [0.125, 0.5]
solve([[1, 2], [3, -1], [0, 1]], [1, -1, 1], [0.5, -0.25], [1, 0]) == [0.46172100889329876, 0.04053744148001151]
solve([[1, 1]], [-1], [0.3, 0.2], [1, -1]) == [0, 0]
solve([[2, 1, 0], [1, -1, 3], [0, 2, 1], [1, 1, 1]], [1, 1, -1, -1], [0.1, -0.2, 0.4], [2, 0, -1]) == [0.5238279649051032, 0.2234011909402697, -0.1132452611300632]
```

### Hints
- The gradient is itself a function of `w`. Which number, built from the gradient and `v`, has the derivative $Hv$?

### Editorial
The product of the gradient with the fixed vector $v$ is a single number, and its derivative with respect to $w$ is $Hv$. For that, PyTorch must be able to differentiate the gradient, so compute it with `create_graph=True`. Without this flag, the second call fails.

You can check the result by hand: $H=\frac1n\sum_ip_i(1-p_i)\,x_ix_i^T$, where $p_i$ is the sigmoid of $x_i\cdot w$. The product costs about as much as two backward passes, however many weights there are. The matrix for a million weights would need terabytes.

```python
import torch
import torch.nn.functional as F

def solve(x, y, w, v):
    x, y, v = [torch.tensor(t, dtype=torch.float64) for t in (x, y, v)]
    w = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    loss = F.softplus(-y * (x @ w)).mean()
    [grad] = torch.autograd.grad(loss, w, create_graph=True)
    return torch.autograd.grad(grad @ v, w)[0].tolist()
```

## Find the element
id: view_stride
difficulty: medium
minutes: 3
concepts: tensor layout

Let `x = torch.arange(24).view(2, 3, 4).transpose(0, 2)`. What is `x[3, 1, 1]`?

### Answer
- 019

### Hints
- Undo the transpose first.

### Explanation
The transpose swaps the first and last index, so you need entry [1, 1, 3] of the original view. One step along its axes skips 12, 4 and 1 numbers, which gives 12 + 4 + 3 = 19. `x.view(4, 3, 2)` would keep the counting order and be a different tensor.

## One gate, two uses
id: gate_grad
difficulty: medium
minutes: 3
concepts: autograd, max

Let $p=ab$ and $y=p\cdot\max(p,c)$. Find $\partial y/\partial a$ at $a=2$, $b=3$, $c=5$.

### Answer
- 036

### Hints
- Which input of the max is active?

### Explanation
Here $p=6$ is larger than 5, so near this point $y=p^2=(ab)^2$. The derivative is ${2}ab\cdot b=36$. With $c=7$ the max would pass no gradient to $p$, and the result would be $cb=21$.

## Zero in, not zero back
id: centered_gradient
difficulty: medium
minutes: 3
concepts: backpropagation, centering

What is the absolute value of `x.grad[2]`?

```python
x = torch.tensor([1., 2., 3., 6.], requires_grad=True)
w = torch.tensor([1., 2., 5., 4.])
z = x - x.mean()
(w * z**2).sum().backward()
```

### Answer
- 004

### Hints
- Find the gradient with respect to `z` first. Then remember that every entry of `x` also moves the mean.

### Explanation
The mean is 3, so `z` is (−2, −1, 0, 3) and its gradient ${2}wz$ is (−4, −4, 0, 24). Going back through the centering subtracts the mean of this gradient, which is 4. The result is (−8, −8, −4, 20). The third entry sits exactly at the mean and has $z=0$, but moving it shifts the mean and changes all other terms.

## From a gradient to a step
id: optimizers
difficulty: medium
minutes: 9
concepts: momentum, Adam, weight decay, gradient clipping
summary: Follow two parameters through momentum and Adam and see which problem each part solves.

Backpropagation gives you a gradient. The optimizer decides what to do with it. Each addition to plain SGD fixes one problem.

#### The gradient is noisy

A batch is a sample. If single examples have gradients with standard deviation $\sigma$, the mean over $B$ examples has the standard error $\sigma/\sqrt B$. **Momentum** averages over time as well:

$$v\leftarrow\beta v+g,\qquad w\leftarrow w-\eta v$$

With $\beta=0.5$ and a constant gradient of 1, $v$ is 1, 1.5, 1.75 and approaches ${1}/(1-\beta)=2$. A gradient that flips its sign in every step mostly cancels.

<figure class="diagram">
<svg role="img" aria-label="In a narrow valley, plain gradient steps zigzag from wall to wall. Steps with momentum curve quickly along the valley floor." viewBox="0 0 340 130" width="520" text-anchor="middle">
<g class="d-line"><ellipse class="d-line" cx="170" cy="64" rx="156" ry="50"/><ellipse class="d-line" cx="186" cy="64" rx="116" ry="34"/><ellipse class="d-line" cx="202" cy="64" rx="76" ry="19"/></g>
<path d="M34 46L52 84L72 44L92 82L112 47L132 79L152 50L172 76" fill="none" stroke="var(--d-c-ink)" stroke-width="2.2"/>
<path d="M34 46C56 92 84 84 112 62C140 44 180 60 246 64" fill="none" stroke="var(--d-a-ink)" stroke-width="3"/>
<circle class="d-b" cx="250" cy="64" r="5"/>
<text class="d-text" x="112" y="34">plain</text><text class="d-text d-bold" x="214" y="52">momentum</text>
</svg>
<figcaption>Across the valley the gradients alternate and cancel. Along the valley they add up.</figcaption>
</figure>

#### Every weight has its own scale

**Adam** also tracks the mean square of each weight's gradient and divides by its root.

$$m\leftarrow\beta_1m+(1-\beta_1)g,\qquad s\leftarrow\beta_2s+(1-\beta_2)g^2,\qquad w\leftarrow w-\eta\,\frac{\hat m}{\sqrt{\hat s}+\epsilon}$$

Both averages start at 0 and are too small at first. The hats repair that with $\hat m=m/(1-\beta_1^t)$ and $\hat s=s/(1-\beta_2^t)$ in step $t$. Take $\beta_1=0.9$, $\beta_2=0.999$ and the gradients 4 and then −4:

| Step | $\hat m$ | $\hat s$ | Move, as a multiple of $\eta$ |
| --- | --- | --- | --- |
| 1 | 0.4 / 0.1 = 4 | 16 | −1 |
| 2 | −0.04 / 0.19 ≈ −0.21 | 16 | +0.05 |

The second gradient contradicts the first, and Adam nearly stops. You pay with memory, because $m$ and $s$ each take as much room as the weights.

#### One bad batch

**Gradient clipping** limits the length of the whole gradient. If it is longer than $c$, scale all parts by the same factor. The direction stays.

#### Weights that grow without need

With SGD, a penalty $\frac\lambda2\|w\|^2$ in the loss is the same as shrinking the weights a little in each step. With Adam it is not, because the penalty's gradient is divided by $\sqrt{\hat s}$ like everything else. **AdamW** shrinks the weights directly, outside of that division.

#### The start and the end

A **warmup** raises the learning rate slowly while the averages are still unreliable. Later the rate falls, so that the noise of single batches matters less. Count optimizer steps for this, not batches, if you accumulate gradients.

**Try it.** You multiply the loss by 100. What changes for SGD without momentum and for Adam, if nothing is clipped and $\epsilon$ is negligible?

<details><summary>Check your reasoning</summary>

SGD takes steps that are 100 times larger and probably diverges. For Adam, $\hat m$ and $\sqrt{\hat s}$ both grow by 100, so the steps stay the same. For the same reason, clipping every gradient to a fixed length changes little for Adam.

</details>

## Clip first, then coast
id: clip_then_coast
difficulty: medium
minutes: 3
concepts: gradient clipping, momentum

SGD clips each gradient to norm 5, then updates $v\leftarrow0.5v+g$ and $w\leftarrow w-0.6v$, with $v=0$ at the start. The first gradient is (12, 16) and the second is (1.5, 2). How far is $w$ from its starting point after two steps?

### Answer
- 006

### Hints
- Only one of the two gradients is clipped. Write down $v$ after each step.

### Explanation
The first gradient has norm 20 and becomes (3, 4). The second has norm 2.5 and stays. So $v$ is (3, 4) and then $(1.5,2)+(1.5,2)=(3,4)$ again. In total $w$ moves by ${0}.6\cdot(6,8)$, a distance of 6. Clipping limits a single gradient, not the velocity, which could grow to norm 10 here.

## The average that runs behind
id: ema_lag
difficulty: medium
minutes: 3
concepts: exponential moving average

During training a weight grows by 6 per step. After each step you update a moving average with $m\leftarrow0.9m+0.1w$. How far does $m$ lag behind $w$ in the long run, measured after the update?

### Answer
- 054

### Hints
- Let $L$ be the lag after an update. What is the lag after the weight moves, and what after the next update?

### Explanation
The weight moves on, so the lag grows to $L+6$. The update removes a tenth of it and leaves ${0}.9(L+6)$. In the long run this equals $L$, so $L=54$. The average is the weight from 9 steps ago. That is harmless near a minimum and costly while the weights still move fast.

## Training runs, nothing learns
id: silent_detach
difficulty: medium
minutes: 3
concepts: autograd graph

The code runs without errors, but the weights of `model` never change. `target` is a constant tensor and the optimizer holds `model.parameters()`. Which way of computing `loss` explains this?

### Choices
- [ ] `loss = ((model(x) - target) ** 2).mean()`
- [ ] `loss = (model(x) - target).abs().mean()`
- [x] `loss = torch.tensor(model(x).mean().item(), requires_grad=True)`
- [ ] `loss = torch.nn.functional.mse_loss(model(x), target)`
- [ ] `loss = model(x).square().mean()`

### Hints
- Which line leaves the computation graph?

### Explanation
`.item()` returns a plain Python number, and `torch.tensor` wraps it in a new leaf. `backward()` succeeds, but it stops at that leaf and the weights get no gradient. `requires_grad=True` hides the mistake, because without it PyTorch would raise an error.

## Four layers later
id: relu_shrink
difficulty: medium
minutes: 3
concepts: initialization

Weights are independent with mean 0 and variance ${1}/n$, where $n$ is the number of inputs of a layer. Each layer is followed by ReLU. By what factor does the mean squared activation shrink over four layers?

### Answer
- 016

### Hints
- What does ReLU do to the mean square of a symmetric variable?

### Explanation
The linear part keeps the mean square, because $n\cdot\frac1n=1$. ReLU then sets half of a symmetric distribution to zero and cuts it in half. Four layers give a factor of ${2}^4=16$. He initialization uses variance ${2}/n$ to cancel this loss.

## Four small batches or a big one?
id: accumulate_match
difficulty: medium
minutes: 3
concepts: gradient accumulation

You replace one batch of 64 by four batches of 16, divide each mean loss by 4 and step once. For which model do the gradients differ from the big batch?

### Choices
- [ ] A linear model with mean squared error
- [ ] An MLP with ReLU and layer normalization
- [ ] A transformer without dropout
- [x] A CNN with batch normalization
- [ ] A logistic regression with weight decay in the optimizer

### Hints
- In which model does one example change the output of another?

### Explanation
Batch normalization uses the mean and variance of the current 16 examples instead of all 64, so the outputs themselves change. In the other models every example is processed alone, and the gradient of a mean is the mean of the gradients.

## Tiny gradient, huge gradient
id: adam_scale
difficulty: medium
minutes: 3
concepts: Adam

Two weights have gradients 0.002 and 50. You take the very first step with Adam, with bias correction and a negligible epsilon. What is the ratio of the larger step length to the smaller?

### Answer
- 001

### Hints
- Insert one gradient into both corrected averages.

### Explanation
After bias correction the averages are $g$ and $g^2$, so the step is $\eta g/\sqrt{g^2}=\pm\eta$ for both. The ratio is 1. Adam's first step ignores how large a gradient is and uses only its sign.

## Fold two layers into one
id: fold_batchnorm
difficulty: medium
minutes: 3
concepts: batch normalization, inference

A trained unit computes $z=2x+1$. Batch normalization in evaluation mode follows, with running mean 4, running variance 9, scale 6 and shift 1. Ignore epsilon. What is the output for $x=30$?

### Answer
- 115

### Hints
- Write the output as a single line in $x$.

### Explanation
$y=6\cdot\frac{z-4}{3}+1=2z-7=4x-5$, which is 115 at $x=30$. In evaluation mode batch normalization is just another linear map. Deployment tools use this to merge it into the layer before.

## How large a batch fits?
id: biggest_batch
difficulty: medium
minutes: 3
concepts: memory, Adam state

A model has 50 million float32 parameters and trains with Adam. Its activations need 25 MB per image. The GPU has 2,000 MB free, where 1 MB is one million bytes. What is the largest batch that fits, if nothing else needs memory?

### Answer
- 048

### Hints
- Besides the weights themselves, training stores three more numbers per parameter.

### Explanation
The weights take 200 MB. The gradients need the same, and so do each of Adam's two running averages, 800 MB together. The remaining 1,200 MB hold ${1}200/25=48$ images. For inference you would need only the weights, and no activations would have to wait for a backward pass.

## The learning rate halfway
id: schedule_step
difficulty: medium
minutes: 3
concepts: gradient accumulation, schedules

You train on 1,000 examples for 10 epochs with batches of 32 and keep the smaller last batch. The optimizer steps after every fourth batch. The learning rate rises linearly from 0 to its peak during the first tenth of all optimizer steps and then falls linearly to 0 at the last one. What percentage of the peak is it after 5.5 epochs?

### Answer
- 050

### Hints
- Count batches per epoch, then optimizer steps per epoch. The schedule counts only the second kind.

### Explanation
An epoch has 32 batches, the last with 8 examples, so 8 optimizer steps. Training takes 80 steps, of which 8 are the warmup. After 5.5 epochs you are at step 44, and $\frac{80-44}{80-8}=50\%$. If you built the schedule for 320 batches but advanced it once per optimizer step, training would end at step 80 with the rate still at 83% of its peak.

## Write layer normalization
id: norm_rows
difficulty: medium
minutes: 9
concepts: layer normalization

Normalize each row of `x`. Subtract its mean and divide by $\sqrt{\text{variance}+\text{eps}}$, where the variance divides by the number of entries. There is no learned scale or shift. Use PyTorch, but not its built-in layer.

For the row (1, 3) and `eps=0`, the mean is 2 and the variance 1. Return `[[-1, 1]]`.

### Starter
```python
import torch

def solve(x, eps):
    pass
```

### Solution
```python
import torch

def solve(x, eps):
    x = torch.tensor(x, dtype=torch.float64)
    mean = x.mean(dim=-1, keepdim=True)
    var = x.var(dim=-1, keepdim=True, unbiased=False)
    return ((x - mean) / (var + eps).sqrt()).tolist()
```

### Tests
```python
solve([[1,3]],0) == [[-1,1]]
solve([[3,3]],1) == [[0,0]]
solve([[1,3],[4,8]],0.01) == [[-0.9950371902099893, 0.9950371902099893], [-0.9987523388778446, 0.9987523388778446]]
solve([[-3],[1]],0.2) == [[0],[0]]
solve([[1,9,3]],1) == [[-0.9407208683835973, 1.3170092157370363, -0.37628834735343886]]
solve([[1000,1001,1002],[0,0,6]],0.00001) == [[-1.2247356859083902, 0.0, 1.2247356859083902], [-0.7071063392452236, -0.7071063392452236, 1.4142126784904472]]
```

### Hints
- Which axis holds the features of one example? Keep it when you reduce.
- PyTorch's `var` divides by $n-1$ unless you tell it otherwise.

### Editorial
Everything is computed along the last axis, so each row is treated alone. `keepdim=True` keeps the shape (n, 1), and the division works row by row. Without it a square input is normalized with the numbers of the wrong rows, and no error appears.

`x.var()` uses the unbiased estimate by default. With two features that is a factor of 2, and with one feature it is a division by zero. `eps` sits inside the square root and protects rows whose entries are all equal.

```python
import torch

def solve(x, eps):
    x = torch.tensor(x, dtype=torch.float64)
    mean = x.mean(dim=-1, keepdim=True)
    var = x.var(dim=-1, keepdim=True, unbiased=False)
    return ((x - mean) / (var + eps).sqrt()).tolist()
```

## Clip several gradients together
id: global_clip
difficulty: medium
minutes: 8
concepts: gradient clipping

`grads` is a list of gradient matrices from different layers, which may have different shapes. Treat all their numbers as one long vector. If its length is above `limit`, scale all matrices by the same factor so that the length equals `limit`. Otherwise return them unchanged.

For `grads=[[[3]], [[0, 4]]]` and `limit=2.5`, the total length is 5, so everything is halved. Return `[[[1.5]], [[0, 2]]]`.

### Starter
```python
def solve(grads, limit):
    pass
```

### Solution
```python
import math

def solve(grads, limit):
    size = math.sqrt(sum(v * v for g in grads for row in g for v in row))
    scale = limit / size if size > limit else 1
    return [[[v * scale for v in row] for row in g] for g in grads]
```

### Tests
```python
solve([[[3]],[[0,4]]],2.5) == [[[1.5]],[[0,2]]]
solve([[[3]],[[0,4]]],5) == [[[3]],[[0,4]]]
solve([[[0,0]]],0) == [[[0,0]]]
solve([[[1,-2],[2,1]],[[5]]],3) == [[[0.50709255283711, -1.01418510567422], [1.01418510567422, 0.50709255283711]], [[2.53546276418555]]]
solve([[[1,2]],[[2]]],0) == [[[0,0]],[[0]]]
```

### Hints
- First compute one length from all matrices, then scale.

### Editorial
One factor for all layers keeps the direction of the update, and only its length changes. Clipping every matrix to `limit` separately changes the direction, and in the first test it would leave the total length at $\sqrt{2.5^2+2.5^2}\approx3.5$.

Divide only when the length is above the limit. That also avoids 0/0 for zero gradients. PyTorch's `clip_grad_norm_` adds a tiny constant to the length for the same reason.

```python
import math

def solve(grads, limit):
    size = math.sqrt(sum(v * v for g in grads for row in g for v in row))
    scale = limit / size if size > limit else 1
    return [[[v * scale for v in row] for row in g] for g in grads]
```

## Differentiate softmax
id: softmax_vjp
difficulty: medium
minutes: 9
concepts: softmax, backpropagation

Let $p$ be the softmax of `logits`, and let `upstream` be the gradient of a loss with respect to $p$. Return the gradient of the loss with respect to the logits as a list. Logits can be as large as 1,000.

For equal logits `[0,0]` and `upstream=[2,4]`, the mean of `upstream` under $p$ is 3. Return `[-0.5, 0.5]`.

You may use PyTorch or derive the formula yourself.

### Starter
```python
import numpy as np

def solve(logits, upstream):
    pass
```

### Solution
```python
import numpy as np

def solve(logits, upstream):
    x, g = np.asarray(logits, dtype=float), np.asarray(upstream, dtype=float)
    p = np.exp(x - x.max())
    p /= p.sum()
    return (p * (g - p @ g)).tolist()
```

### Tests
```python
solve([0,0],[2,4]) == [-0.5,0.5]
solve([3],[7]) == [0]
solve([1000,998,-1000],[3,-1,5]) == [0.4199743416140261, -0.419974341614026, 0.0]
solve([0,2,1],[1,1,1]) == [0,0,0]
solve([0.5,-1,2,0],[1,0,0,-3]) == [0.1790203415611401, 0.004591044073614932, 0.09221358525657464, -0.2758249708913297]
```

### Hints
- $\partial p_i/\partial x_j$ is $p_i(1-p_i)$ for $i=j$ and $-p_ip_j$ otherwise.
- Multiply by `upstream` and sum over $i$. Which term appears for every $j$?

### Editorial
Summing $g_i\,\partial p_i/\partial x_j$ over $i$ leaves $p_j(g_j-\sum_ip_ig_i)$. Each logit gets its upstream gradient minus the weighted mean, times its probability. You never need the full matrix of derivatives.

This shows two facts. The gradients sum to 0, and a constant `upstream` gives zeros. Subtract the maximum before exponentiating, or $e^{1000}$ overflows. With PyTorch, compute `(x.softmax(0) * g).sum().backward()` and read `x.grad`.

```python
import numpy as np

def solve(logits, upstream):
    x, g = np.asarray(logits, dtype=float), np.asarray(upstream, dtype=float)
    p = np.exp(x - x.max())
    p /= p.sum()
    return (p * (g - p @ g)).tolist()
```

## How wrong is a finite difference?
id: deep_3
difficulty: hard
minutes: 3
concepts: finite differences

You check the derivative of $f(w)=w^3$ at $w=4$ with $\frac{f(w+h)-f(w-h)}{2h}$ and $h=2$. By how much does the result differ from the exact derivative?

### Answer
- 004

### Hints
- Expand $(w+h)^3-(w-h)^3$.

### Explanation
The estimate is $(216-8)/4=52$ and the exact value is ${3}\cdot16=48$. The difference is exactly $h^2=4$. Halving $h$ divides the error by four, until rounding errors take over.

## Which variance is stored?
id: drill_3_15
difficulty: hard
minutes: 5
concepts: batch normalization

A `BatchNorm1d` layer with one feature sees the training batch 1, 3, 5. Its momentum is 1, so the running statistics are replaced by those of the batch. Which running variance does PyTorch store?

### Answer
- 004

### Hints
- PyTorch uses two different denominators in this layer.

### Explanation
The squared deviations sum to 8. The layer normalizes the batch with 8/3 but stores the unbiased estimate 8/2 = 4. So the same batch gets a slightly different output in evaluation mode. The lab *Rebuild batch normalization* makes you handle both.

## Cross-entropy signal
id: drill_3_16
difficulty: hard
minutes: 5
concepts: cross-entropy gradient

A softmax gives probabilities 0.1, 0.2 and 0.7, and the second class is correct. Give 100 times the sum of the absolute gradients of the cross-entropy loss with respect to the three logits.

### Answer
- 160

### Hints
- The gradient is the probabilities minus the one-hot target.

### Explanation
The gradients are 0.1, −0.8 and 0.7. They sum to zero, and their absolute values sum to 1.6, so the answer is 160. The total push up on the right class always equals the push down on the others.

## Trade time for memory
id: checkpoint_memory
difficulty: hard
minutes: 6
concepts: activation checkpointing

A network has 64 layers, and storing one layer's output costs 1 unit. You cut it into 8 segments of 8 layers. The forward pass keeps only the input of each segment. The backward pass recomputes one segment at a time and holds its 8 outputs. What is the peak number of units?

### Answer
- 016

### Hints
- What is stored when the backward pass enters the last segment?

### Explanation
At that moment you hold 8 segment inputs and 8 recomputed outputs, 16 units instead of 64. The price is about one extra forward pass. With $s$ segments the cost is $s+64/s$, and that is smallest at $s=8$.

## Where does the decay go?
id: adamw_or_l2
difficulty: hard
minutes: 5
concepts: weight decay, AdamW

You add $\frac{\lambda}{2}\|w\|^2$ to the loss and train with Adam. How does this differ from AdamW, for a weight whose gradients are usually very large?

### Choices
- [ ] There is no difference
- [ ] The weight decays faster than with AdamW
- [x] The weight decays more slowly than with AdamW
- [ ] The weight does not decay in either case
- [ ] The weight grows with Adam and shrinks with AdamW

### Hints
- What does Adam divide the whole gradient by?

### Explanation
The penalty's gradient $\lambda w$ is added to the loss gradient, and Adam divides the sum by the root of the average squared gradient. For this weight the divisor is large, so the decay almost vanishes. AdamW subtracts $\eta\lambda w$ separately, at the same rate for every weight.

## Differentiate a gradient
id: gradient_penalty
difficulty: hard
minutes: 6
concepts: higher-order gradients

Let $f(x)=wx^2$. You add the penalty $P=f'(x)^2$ to a loss, where the derivative is taken with respect to the input $x$. What is $\partial P/\partial w$ at $w=2$ and $x=2$?

### Answer
- 064

### Hints
- Write $P$ as a function of $w$ and $x$ first.

### Explanation
$f'(x)=2wx$, so $P=4w^2x^2$ and $\partial P/\partial w=8wx^2=64$. In PyTorch you need `create_graph=True` for the inner gradient. Otherwise it is a constant and the penalty trains nothing.

## One weight, three layers
id: transfer_3_18
difficulty: hard
minutes: 5
concepts: shared weights

The same positive weight $w$ is used in three consecutive layers without bias. The input is 2 and the target is 10. Find the gradient of half the squared error with respect to $w$ at $w=2$.

### Answer
- 144

### Hints
- Write the output as a power of $w$.

### Explanation
The output is ${2}w^3=16$, so the residual is 6. The derivative of the output is ${6}w^2=24$, and the product is 144. Differentiating only one of the three uses gives a third of that, 48.

## Unequal masks
id: finale_3_19
difficulty: hard
minutes: 6
concepts: masked loss, weight decay

Two sequences contain 2 and 6 real tokens. The mean gradients per token are −4 and 8. The loss is the mean over all real tokens plus the penalty ${0}.5w^2$, and $w=3$. What is the total gradient?

### Answer
- 008

### Hints
- Turn means back into sums before you pool.

### Explanation
The token gradients sum to ${2}\cdot(-4)+6\cdot8=40$ over 8 tokens, a mean of 5. The penalty adds $w=3$, so the total is 8. Averaging the two sequence means would give 2 instead of 5. This is the usual bug when padded batches are split.

## Rebuild batch normalization, both modes
id: my_batchnorm
difficulty: hard
minutes: 25
concepts: batch normalization, running statistics

Write batch normalization for a table with one column per feature, without a learned scale or shift. Then compare it with what you believe about `model.eval()`.

`batches` is a list of training batches. Each batch is a list of rows, and it has at least two rows. Process them in order:

1. Compute the mean and the variance of each feature **in the batch**. This variance divides by the number of rows $n$.
2. Output `(x - mean) / sqrt(variance + eps)`.
3. Update the running mean and the running variance as `(1 - momentum) * old + momentum * new`. For this update PyTorch uses the variance that divides by $n-1$.

The running mean starts at 0 and the running variance at 1. After the last batch, normalize the rows of `test` in evaluation mode with the running statistics and the same formula as in step 2.

Return `[outputs, test_output]`, where `outputs` has one matrix per training batch. The names `BatchNorm1d` and `batch_norm` are not allowed.

For the single batch `[[1],[3]]`, `test=[[2]]`, `momentum=0.5` and `eps=0`, the batch has mean 2 and variance 1, so the output is `[[-1],[1]]`. The running mean becomes 1. The running variance becomes ${0}.5\cdot1+0.5\cdot2=1.5$. The test output is $(2-1)/\sqrt{1.5}\approx0.816$.

### Starter
```python
import torch


def solve(batches, test, momentum, eps):
    batches = [torch.tensor(b, dtype=torch.float64) for b in batches]
    test = torch.tensor(test, dtype=torch.float64)
    mean = torch.zeros(test.shape[1], dtype=torch.float64)
    var = torch.ones(test.shape[1], dtype=torch.float64)
    pass
```

### Solution
```python
import torch


def solve(batches, test, momentum, eps):
    batches = [torch.tensor(b, dtype=torch.float64) for b in batches]
    test = torch.tensor(test, dtype=torch.float64)
    mean = torch.zeros(test.shape[1], dtype=torch.float64)
    var = torch.ones(test.shape[1], dtype=torch.float64)
    outputs = []
    for x in batches:
        m = x.mean(dim=0)
        outputs.append(((x - m) / (x.var(dim=0, unbiased=False) + eps).sqrt()).tolist())
        mean = (1 - momentum) * mean + momentum * m
        var = (1 - momentum) * var + momentum * x.var(dim=0, unbiased=True)
    return [outputs, ((test - mean) / (var + eps).sqrt()).tolist()]
```

### Files
```python file=problem.py
import ast
from pathlib import Path

import torch

from gymkit.spec import Problem


def reference(batches, test, momentum, eps):
    test = torch.tensor(test, dtype=torch.float64)
    mean, var, outputs = torch.zeros(test.shape[1]), torch.ones(test.shape[1]), []
    for batch in batches:
        x = torch.tensor(batch, dtype=torch.float64)
        m, v = x.mean(dim=0), x.var(dim=0)
        outputs.append(((x - m) / (v * (len(x) - 1) / len(x) + eps).sqrt()).tolist())
        mean, var = torch.lerp(mean.double(), m, momentum), torch.lerp(var.double(), v, momentum)
    return [outputs, ((test - mean) / (var + eps).sqrt()).tolist()]


def cases():
    return [
        {"_name": "example", "batches": [[[1], [3]]], "test": [[2]], "momentum": 0.5, "eps": 0},
        {"_name": "no training yet", "batches": [], "test": [[3, -2]], "momentum": 0.1, "eps": 0},
        {"_name": "small batches", "batches": [[[1, 5], [3, 1]], [[2, 2], [8, 0]]], "test": [[2, 2]], "momentum": 0.1, "eps": 0.00001},
        {"_name": "constant feature", "batches": [[[4, 1], [4, 2], [4, 6]]], "test": [[4, 3], [5, 3]], "momentum": 0.3, "eps": 0.01},
        {"_name": "last batch only", "batches": [[[0], [9]], [[2], [4]]], "test": [[3], [5]], "momentum": 1, "eps": 0.001},
    ]


def call(module, args):
    for node in ast.walk(ast.parse(Path(module.__file__).read_text())):
        name = node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""
        assert "batchnorm" not in name.lower().replace("_", "") and name != "batch_norm", "write the layer yourself: no built-in batch normalization"
    return module.solve(*args)


def build():
    return Problem(slug="my_batchnorm", title="Rebuild batch normalization, both modes", difficulty="hard",
                   summary="training and evaluation statistics", params=["batches", "test", "momentum", "eps"],
                   reference=reference, functional_cases=cases, call=call)
```

### Hints
- You need two different variances of the same batch. `x.var(dim=0, unbiased=False)` gives one of them.
- Evaluation never looks at the mean of the test rows.

### Editorial
The training output uses the batch, and the evaluation output uses only the running statistics. The test row 2 in the example equals the batch mean, but its output is not 0, because the running mean has moved only halfway from 0 to 2.

The two variances are a detail of PyTorch that is easy to miss. The batch is normalized with the version that divides by $n$, and the running estimate gets the one that divides by $n-1$, since it should be an unbiased estimate for new data. With large batches the difference disappears. With batches of 2 it is a factor of 2.

The case "no training yet" is worth a look. With mean 0 and variance 1, evaluation returns the input unchanged. If you call `model.eval()` on a network that has never been in training mode, batch normalization does nothing. If you train with tiny batches or a small momentum, the running values are still far from the truth, and evaluation is worse than training. That is the usual explanation for a model that is good in training mode and bad after `model.eval()`.

## Boss · One honest training step
id: adam_by_hand
difficulty: hard
minutes: 40
concepts: AdamW, gradient accumulation, clipping

Large models are trained with a batch that does not fit into memory, with clipped gradients, and with AdamW. Write this training step yourself for a small linear model. `torch.optim` and the clipping helpers are not allowed. Autograd is.

The loss is the mean squared error over all rows of `X`, with predictions `X @ w`. Do `steps` updates. In each one:

1. Go through the rows in chunks whose sizes are given in `chunks`, for example 4, 2 and 1. Call `backward()` once per chunk. After the last chunk, the gradient must be that of the mean over **all** rows.
2. If the norm of the gradient is above `clip`, scale the gradient to norm `clip`.
3. Update the averages: $m\leftarrow\beta_1m+(1-\beta_1)g$ and $v\leftarrow\beta_2v+(1-\beta_2)g^2$.
4. Correct their bias at step $t=1,2,\dots$: $\hat m=m/(1-\beta_1^t)$ and $\hat v=v/(1-\beta_2^t)$.
5. Decay the weights first, $w\leftarrow w-\eta\lambda w$. Then step: $w\leftarrow w-\eta\,\hat m/(\sqrt{\hat v}+\epsilon)$.

The arguments are the start `w`, the learning rate `lr`, `betas`, `eps`, the weight decay `decay` and the numbers above. Return the list of weight vectors after each step.

For `X=[[1]]`, `y=[3]`, `w=[1]`, `lr=0.1` and no decay, the gradient is −4. The first step of Adam always has size `lr`, so the result is `[[1.1]]`.

The starter accumulates the gradients wrongly. Find out why before you go on.

### Starter
```python
import torch


def solve(X, y, w, chunks, lr, betas, eps, decay, clip, steps):
    X = torch.tensor(X, dtype=torch.float64)
    y = torch.tensor(y, dtype=torch.float64)
    w = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    history = []
    for step in range(1, steps + 1):
        for part, target in zip(X.split(chunks), y.split(chunks)):
            loss = ((part @ w - target) ** 2).mean()
            loss.backward()
        # Clip, update w and record it here.
    return history
```

### Solution
```python
import torch


def solve(X, y, w, chunks, lr, betas, eps, decay, clip, steps):
    X = torch.tensor(X, dtype=torch.float64)
    y = torch.tensor(y, dtype=torch.float64)
    w = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    m, v = torch.zeros_like(w), torch.zeros_like(w)
    history = []
    for step in range(1, steps + 1):
        w.grad = None
        for part, target in zip(X.split(chunks), y.split(chunks)):
            loss = ((part @ w - target) ** 2).mean() * len(part) / len(X)
            loss.backward()
        with torch.no_grad():
            g = w.grad * min(1, clip / max(w.grad.norm().item(), 1e-300))
            m = betas[0] * m + (1 - betas[0]) * g
            v = betas[1] * v + (1 - betas[1]) * g**2
            m_hat = m / (1 - betas[0] ** step)
            v_hat = v / (1 - betas[1] ** step)
            w *= 1 - lr * decay
            w -= lr * m_hat / (v_hat.sqrt() + eps)
        history.append(w.tolist())
    return history
```

### Files
```python file=problem.py
import ast
from pathlib import Path

import torch

from gymkit.spec import Problem


def reference(X, y, w, chunks, lr, betas, eps, decay, clip, steps):
    X, y = torch.tensor(X, dtype=torch.float64), torch.tensor(y, dtype=torch.float64)
    w = torch.tensor(w, dtype=torch.float64)
    m, v, history = torch.zeros_like(w), torch.zeros_like(w), []
    for t in range(1, steps + 1):
        g = 2 * X.T @ (X @ w - y) / len(X)
        size = g.norm().item()
        g = g * (clip / size) if size > clip else g
        m, v = betas[0] * m + (1 - betas[0]) * g, betas[1] * v + (1 - betas[1]) * g * g
        w = w * (1 - lr * decay)
        w = w - lr * (m / (1 - betas[0] ** t)) / ((v / (1 - betas[1] ** t)).sqrt() + eps)
        history.append(w.tolist())
    return history


def cases():
    X = [[1, 0.5], [-1, 2], [0.3, -0.7], [2, 1], [0, 1.5], [1.2, -2], [0.4, 0.1]]
    y = [2, -1, 0.5, 3, 1, 0, -2]
    base = {"X": X, "y": y, "w": [0.5, -1], "lr": 0.1, "betas": [0.9, 0.999], "eps": 1e-8, "decay": 0, "clip": 1000}
    return [
        {"_name": "first step has size lr", "X": [[1]], "y": [3], "w": [1], "chunks": [1], "lr": 0.1, "betas": [0.9, 0.999],
         "eps": 0, "decay": 0, "clip": 1000, "steps": 1},
        {**base, "_name": "one chunk", "chunks": [7], "steps": 3},
        {**base, "_name": "unequal chunks", "chunks": [4, 2, 1], "steps": 5},
        {**base, "_name": "clipping", "chunks": [3, 4], "clip": 0.5, "eps": 0.1, "steps": 5},
        {**base, "_name": "weight decay", "chunks": [5, 2], "decay": 0.3, "steps": 5},
        {**base, "_name": "everything at once", "chunks": [1, 6], "decay": 0.1, "clip": 1.5, "betas": [0.5, 0.8], "steps": 20},
    ]


def call(module, args):
    for node in ast.walk(ast.parse(Path(module.__file__).read_text())):
        names = [node.attr] if isinstance(node, ast.Attribute) else []
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [getattr(node, "module", None) or ""] + [a.name for a in node.names]
        assert not any("optim" in n or n.startswith("clip_grad") for n in names), "write the update yourself: no torch.optim and no clip_grad helper"
    return module.solve(*args)


def build():
    return Problem(slug="adam_by_hand", title="Boss · One honest training step", difficulty="hard",
                   summary="accumulate, clip and update like AdamW",
                   params=["X", "y", "w", "chunks", "lr", "betas", "eps", "decay", "clip", "steps"],
                   reference=reference, functional_cases=cases, call=call)
```

### Hints
- `backward()` adds to `w.grad`. When must it be reset?
- A chunk with one row and a chunk with four rows should not have the same influence. By what do you multiply the mean loss of a chunk?
- Update `w` inside `torch.no_grad()` and in place. After `w = w - ...`, `w` is no longer a leaf and gets no `.grad`.

### Editorial
**Accumulate.** The mean over all rows is the sum of the chunk means, each weighted by its share of the rows. So multiply each chunk loss by `len(part) / len(X)`. The starter adds the unweighted means. Dividing by the number of chunks repairs only the case of equal chunks. Reset the gradient at the start of every update, not in every chunk.

**Clip.** Clip once, after the last chunk and before Adam. Clipping every chunk gives a different direction.

**Correct the bias.** At the first step $m=(1-\beta_1)g$ is ten times too small and $v$ is a thousand times too small. After the correction $\hat m=g$ and $\hat v=g^2$, so the step is $\pm\eta$. Without the correction it would be about three times as large. Note that $\beta^t$ uses the step number, starting at 1.

**Decay.** AdamW shrinks the weights directly, by a factor of ${1}-\eta\lambda$. If you add $\lambda w$ to the gradient, it is clipped and divided by $\sqrt{\hat v}$, and weights with large gradients hardly shrink. The tests with decay tell the two apart.

In plain PyTorch the same step is five lines: scale the loss, `backward()`, `clip_grad_norm_`, `optimizer.step()` and `optimizer.zero_grad()`. Most bugs in training loops are a missing or misplaced one of these.

# Transformers and graphs
boss: order_matters
Follow attention from one row of numbers to linear time, order and graphs.

## Attention with numbers you can check
id: attention
difficulty: easy
minutes: 8
concepts: self-attention, masks
summary: Compute one attention row by hand, then mask it.

Every token asks a question, its **query**. Every token also offers a **key**, which describes it, and a **value**, which it passes on. The output for a query is an average of values, weighted by how well the keys match:

$$\text{softmax}\left(\frac{QK^T}{\sqrt d}\right)V$$

Take one query with scaled scores $(\ln2,0,\ln5)$ and values $(4,8,12)$. The exponentials are 2, 1 and 5, so the weights are $\frac28,\frac18,\frac58$ and the output is ${1}+1+7.5=9.5$.

<figure class="diagram">
<svg role="img" aria-label="The second row of weights is one quarter, one eighth, five eighths without a mask and two thirds, one third, zero with a causal mask." viewBox="0 0 340 144" width="520" text-anchor="middle">
<text class="d-text d-bold" x="70" y="16">all visible</text>
<text class="d-text d-bold" x="250" y="16">causal</text>
<rect class="d-fill" x="16" y="26" width="34" height="30" rx="3"/>
<text class="d-muted" x="33" y="45"></text>
<rect class="d-fill" x="52" y="26" width="34" height="30" rx="3"/>
<text class="d-muted" x="69" y="45"></text>
<rect class="d-fill" x="88" y="26" width="34" height="30" rx="3"/>
<text class="d-muted" x="105" y="45"></text>
<rect class="d-b" x="16" y="58" width="34" height="30" rx="3"/>
<text class="d-text d-bold" x="33" y="77.5">1/4</text>
<rect class="d-b" x="52" y="58" width="34" height="30" rx="3"/>
<text class="d-text d-bold" x="69" y="77.5">1/8</text>
<rect class="d-b" x="88" y="58" width="34" height="30" rx="3"/>
<text class="d-text d-bold" x="105" y="77.5">5/8</text>
<rect class="d-fill" x="16" y="90" width="34" height="30" rx="3"/>
<text class="d-muted" x="33" y="109"></text>
<rect class="d-fill" x="52" y="90" width="34" height="30" rx="3"/>
<text class="d-muted" x="69" y="109"></text>
<rect class="d-fill" x="88" y="90" width="34" height="30" rx="3"/>
<text class="d-muted" x="105" y="109"></text>
<rect class="d-fill" x="196" y="26" width="34" height="30" rx="3"/>
<text class="d-muted" x="213" y="45"></text>
<rect class="d-a" x="232" y="26" width="34" height="30" rx="3"/>
<text class="d-muted" x="249" y="45">0</text>
<rect class="d-a" x="268" y="26" width="34" height="30" rx="3"/>
<text class="d-muted" x="285" y="45">0</text>
<rect class="d-b" x="196" y="58" width="34" height="30" rx="3"/>
<text class="d-text d-bold" x="213" y="77.5">2/3</text>
<rect class="d-b" x="232" y="58" width="34" height="30" rx="3"/>
<text class="d-text d-bold" x="249" y="77.5">1/3</text>
<rect class="d-a" x="268" y="58" width="34" height="30" rx="3"/>
<text class="d-text d-bold" x="285" y="77.5">0</text>
<rect class="d-fill" x="196" y="90" width="34" height="30" rx="3"/>
<text class="d-muted" x="213" y="109"></text>
<rect class="d-fill" x="232" y="90" width="34" height="30" rx="3"/>
<text class="d-muted" x="249" y="109"></text>
<rect class="d-fill" x="268" y="90" width="34" height="30" rx="3"/>
<text class="d-muted" x="285" y="109"></text>
<path class="d-line" d="M132 73L186 73M179.7 70.0L186 73L179.7 76.0"/>
<text class="d-muted" x="159" y="66">mask</text>
<text class="d-muted" x="70" y="136">output 9.5</text>
<text class="d-muted" x="250" y="136">output 5.33</text>
</svg>
<figcaption>The middle row belongs to our query. The mask removes the last key, and the other two weights keep their ratio 2 : 1.</figcaption>
</figure>

A decoder must not look ahead. Set the scores of later positions to $-\infty$ **before** the softmax, so the remaining weights still sum to 1. If our query sits at position 2, the third score is masked. The weights become $\frac23,\frac13$ and the output is ${1}6/3\approx5.33$.

Shapes help you find mistakes. With $n$ queries and $m$ keys the score matrix is (n, m), softmax runs over the **last** axis, and the output has one row per query. In cross-attention the queries come from the decoder, and the keys and values come from the encoder.

**Try it.** You double all raw scores of a row. What happens to the largest weight, and what happens if you add 100 to all of them instead?

<details><summary>Check your reasoning</summary>

Doubling squares the ratios between the exponentials. In the example 2 : 1 : 5 becomes 4 : 1 : 25, and the largest weight grows from 62.5% to 83%. Adding a constant multiplies every exponential by the same number, so nothing changes. That is why code subtracts the maximum first, which avoids overflow.

</details>

The table has $n^2$ entries. For 10,000 tokens that is 100 million per head, and this cost is the reason for windows, linear attention and caches.

## One block for text, images and graphs
id: blocks
difficulty: easy
minutes: 8
concepts: multi-head attention, graphs, vision transformer
summary: See what stays the same and what the mask changes.

A transformer block has two halves. Attention moves information **between** tokens. An MLP works on **each** token alone. Each half reads a normalized copy of its input and adds the result back:

```python
x = x + attention(norm1(x))
x = x + mlp(norm2(x))
```

The two additions let gradients reach early layers unchanged.

**Several heads** split the width instead of multiplying it. With width 64 and 8 heads, each head works with vectors of width 8, and the results are joined to 64 again. The cost stays almost the same, but each head can look for something different.

<figure class="diagram">
<svg role="img" aria-label="Three attention masks. The decoder allows a triangle, image patches allow all pairs, and a graph allows only its edges." viewBox="0 0 340 154" width="520" text-anchor="middle">
<text class="d-text d-bold" x="57" y="16">text decoder</text>
<rect class="d-b" x="8" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="28" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="48" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="68" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="88" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="8" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="28" y="46" width="18" height="18" rx="2"/>
<rect class="d-fill" x="48" y="46" width="18" height="18" rx="2"/>
<rect class="d-fill" x="68" y="46" width="18" height="18" rx="2"/>
<rect class="d-fill" x="88" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="8" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="28" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="48" y="66" width="18" height="18" rx="2"/>
<rect class="d-fill" x="68" y="66" width="18" height="18" rx="2"/>
<rect class="d-fill" x="88" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="8" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="28" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="48" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="68" y="86" width="18" height="18" rx="2"/>
<rect class="d-fill" x="88" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="8" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="28" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="48" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="68" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="88" y="106" width="18" height="18" rx="2"/>
<text class="d-text d-bold" x="170" y="16">image patches</text>
<rect class="d-b" x="121" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="141" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="161" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="181" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="201" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="121" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="141" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="161" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="181" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="201" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="121" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="141" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="161" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="181" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="201" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="121" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="141" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="161" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="181" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="201" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="121" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="141" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="161" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="181" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="201" y="106" width="18" height="18" rx="2"/>
<text class="d-text d-bold" x="283" y="16">graph</text>
<rect class="d-b" x="234" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="254" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="274" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="294" y="26" width="18" height="18" rx="2"/>
<rect class="d-fill" x="314" y="26" width="18" height="18" rx="2"/>
<rect class="d-b" x="234" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="254" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="274" y="46" width="18" height="18" rx="2"/>
<rect class="d-b" x="294" y="46" width="18" height="18" rx="2"/>
<rect class="d-fill" x="314" y="46" width="18" height="18" rx="2"/>
<rect class="d-fill" x="234" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="254" y="66" width="18" height="18" rx="2"/>
<rect class="d-b" x="274" y="66" width="18" height="18" rx="2"/>
<rect class="d-fill" x="294" y="66" width="18" height="18" rx="2"/>
<rect class="d-fill" x="314" y="66" width="18" height="18" rx="2"/>
<rect class="d-fill" x="234" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="254" y="86" width="18" height="18" rx="2"/>
<rect class="d-fill" x="274" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="294" y="86" width="18" height="18" rx="2"/>
<rect class="d-b" x="314" y="86" width="18" height="18" rx="2"/>
<rect class="d-fill" x="234" y="106" width="18" height="18" rx="2"/>
<rect class="d-fill" x="254" y="106" width="18" height="18" rx="2"/>
<rect class="d-fill" x="274" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="294" y="106" width="18" height="18" rx="2"/>
<rect class="d-b" x="314" y="106" width="18" height="18" rx="2"/>
<text class="d-muted" x="170" y="146">rows ask, columns answer</text>
</svg>
<figcaption>Green cells are allowed. The layer is the same in all three cases, only the mask differs.</figcaption>
</figure>

The input decides what a token is and who may talk to whom.

- **Text**: tokens are pieces of words. A decoder uses the causal mask.
- **Images**: a vision transformer cuts the image into patches, for example 16 by 16 pixels, and flattens each one. Every patch sees every other.
- **Graphs**: tokens are nodes, and a node sees only its neighbors. A graph attention network is attention with the edges as a mask. A graph convolution replaces the learned weights by fixed ones that depend on the number of neighbors.

Attention does not know the order of its tokens. If you shuffle the words, the outputs are shuffled in the same way. For graphs this is what you want, since nodes have no order. For text and images you must add position information.

**Try it.** An image of 224 by 224 pixels is cut into patches of 16 by 16. How many tokens are there? What happens to the attention matrix with patches of 8 by 8?

<details><summary>Check your reasoning</summary>

There are ${1}4\cdot14=196$ tokens. Halving the side of a patch gives 784 tokens, four times as many, and an attention matrix with 16 times as many entries.

</details>

## One attention row
id: check_4
difficulty: easy
minutes: 2
concepts: weighted sum

A query gives weights 0.25 and 0.75 to the values 4 and 12. Find the output.

### Answer
- 010

### Hints
- Take a weighted sum.

### Explanation
One quarter of 4 plus three quarters of 12 is 1 + 9 = 10. Attention outputs always lie between the smallest and the largest value.

## Fill in an attention row
id: attention_by_hand
difficulty: easy
minutes: 5
concepts: attention

A query has the raw scores 0, $\ln3$ and 5 for three tokens. The third token is padding. The values are 8, 4 and 100.
### Blanks
After masking, the third token has weight [[0]]. The exponentials of the other two scores are [[1]] and [[3]], so the second token has weight [[0.75|3/4|75%]]. The output is [[5]].
### Hints
- Remove the padded token before you normalize.
### Explanation
The weights are 1/4, 3/4 and 0, and the output is ${0}.25\cdot8+0.75\cdot4=5$. Without the mask the padded token would have a weight of $e^5/(1+3+e^5)\approx97\%$, and the output would be about 98.

## Read a prompt, then write
id: prefix_mask
difficulty: medium
minutes: 3
concepts: attention masks

A model reads a prompt of 5 tokens and writes 7 more. Prompt tokens may attend to the whole prompt, but not to the written tokens. Each written token may attend to the prompt, to all earlier written tokens and to itself. How many entries of the 12 by 12 attention matrix are allowed?

### Answer
- 088

### Hints
- Count the rows of the prompt and of the written part separately.

### Explanation
The five prompt rows allow 5 entries each, 25 in total. The written rows allow 6, 7 and so on up to 12, which adds up to 63. Together that is 88. A purely causal mask would allow 78. The 10 extra entries let early prompt tokens see later ones, which is safe because the prompt is given and never predicted.

## Drop half the patches
id: prune_tokens
difficulty: medium
minutes: 3
concepts: vision transformer, attention cost

A vision transformer has ten layers. To save time, it drops the less important half of its tokens after layer 3, and half of the rest after layer 6. What percentage of the attention scores does it still compute, compared with the model that keeps all tokens?

### Answer
- 040

### Hints
- How does the number of scores in one layer change when the number of tokens is halved?

### Explanation
A layer with half the tokens has a quarter of the scores. The first three layers cost 3 units, the next three $\frac34$ and the last four $\frac4{16}$. That is 4 of 10 units, or 40%. The MLP blocks grow only linearly with the tokens and save less. They still need ${3}+\frac32+1=5.5$ of 10 units.

## Forget the square root
id: forgotten_scale
difficulty: medium
minutes: 3
concepts: scaled attention, softmax

An attention head has width 4. One token gives half of its attention to one position and splits the rest equally among three others. Now someone removes the division by $\sqrt d$ from the code. What percentage does the first position get?

### Answer
- 075

### Hints
- How do all scores change? Express what this does to the ratio of two attention weights.

### Explanation
At first the ratio is $\frac12:\frac16=3$, so the scaled scores differ by $\ln3$. Without the division, all scores are twice as large and differ by ${2}\ln3$, a ratio of 9. The weights are 9 to 1 to 1 to 1, and the first position gets $\frac9{12}=75\%$. With a head of width 64 the ratio would be ${3}^8=6561$, and almost no gradient would reach the other positions.

## Causal attention from logits
id: masked_mean
difficulty: medium
minutes: 12
concepts: causal attention

You get an n by n matrix `scores` of raw attention scores and one number per token in `values`. Token $i$ may attend to tokens 0 to $i$. Apply softmax over the allowed scores of each row and return the weighted averages of the values as a list. Use PyTorch.

For `scores=[[0,99],[0,0]]` and `values=[4,8]`, the first token sees only itself, so the 99 must not matter. The second averages both values. Return `[4, 6]`.

### Starter
```python
import torch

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
solve([[0,900],[999,1000]],[-4,8]) == [-4.0, 4.772702943560058]
solve([[5,1,1],[0,0,1],[2,0,0]],[10,20,60]) == [10.0, 15.0, 16.390418735152046]
```

### Hints
- Set the forbidden scores to negative infinity before the softmax.

### Editorial
`torch.ones_like(a).triu(1)` marks everything above the diagonal, the future. Filling these cells with $-\infty$ gives them weight exactly 0 and lets the rest of the row sum to 1.

Multiplying the weights by a mask **after** the softmax is the classic mistake. In the first test the 99 would take nearly all the weight, and removing it leaves almost nothing. PyTorch's softmax subtracts the maximum itself, so scores near 1,000 are safe.

## Position and neighbors
id: positions
difficulty: medium
minutes: 8
concepts: positional encoding, rotary embeddings, graph convolution
summary: Tell attention where a token is, or who its neighbors are.

Attention sees a set of tokens. For text and images the order matters, so you must add it. For graphs you add the edges instead.

#### Three ways to add a position

- **Absolute.** Add a vector for position 0, 1, 2 and so on to each token. This is simple, but a learned table ends at the longest training text.
- **Relative.** Add a learned number to the score of query $i$ and key $j$ that depends only on the offset $j-i$. In a window of 4 tokens the offsets go from −3 to 3, so there are 7 numbers per head.
- **Rotary.** Turn each query and key by an angle proportional to its position. Large language models often use this.

Rotary embeddings work because a dot product depends on the lengths and the angle **between** two vectors. Suppose each position turns a vector by 30°.

<figure class="diagram">
<svg role="img" aria-label="Two arrows start in the same direction. Turned by 150 and 90 degrees, they are 60 degrees apart. Two positions later both have turned by 60 degrees more and the angle between them is the same." viewBox="0 0 340 150" width="520" text-anchor="middle">
<circle class="d-line" cx="90" cy="76" r="50"/><circle class="d-line" cx="250" cy="76" r="50"/>
<path d="M90 76L46.7 51" stroke="var(--d-a-ink)" stroke-width="3" fill="none"/><path d="M90 76L90 26" stroke="var(--d-c-ink)" stroke-width="3" fill="none"/>
<path d="M250 76L206.7 101" stroke="var(--d-a-ink)" stroke-width="3" fill="none"/><path d="M250 76L206.7 51" stroke="var(--d-c-ink)" stroke-width="3" fill="none"/>
<text class="d-text" x="90" y="16">key at 3</text><text class="d-text" x="26" y="42">query</text><text class="d-text" x="24" y="56">at 5</text>
<text class="d-text" x="174" y="42">key at 5</text><text class="d-text" x="172" y="118">query at 7</text>
<text class="d-text d-bold" x="74" y="50">60°</text><text class="d-text d-bold" x="222" y="80">60°</text>
</svg>
<figcaption>Both arrows turn when the text moves by two positions. The angle between them stays, so the score stays.</figcaption>
</figure>

If the two vectors had the same direction before turning and their lengths multiply to 6, their score at distance 2 is ${6}\cos60°=3$.

#### Use the edges

In a graph network, each layer lets a node hear its direct neighbors. After $L$ layers it knows about nodes up to $L$ edges away and nothing about the rest.

A **graph convolution** adds up the neighbors' features with fixed weights, ${1}/\sqrt{d_id_j}$. Here $d$ counts a node's neighbors and itself. Without the division, nodes with many neighbors would get huge values. A node with $d=2$ and its neighbor with $d=8$ exchange messages with the weight ${1}/\sqrt{16}=1/4$.

To classify a whole graph, add or average all node vectors at the end. The result must not depend on how you numbered the nodes. That is also a good test for your code.

**Try it.** Turn the numbering of a graph's nodes around and run one graph convolution. What happens to the output rows? Would the same happen after adding absolute position vectors?

<details><summary>Check your reasoning</summary>

The rows appear in the new order and are otherwise unchanged. With position vectors, a node's features would depend on its number, so the same graph would give different results. Node numbers mean nothing, and the model must not see them.

</details>

## Remove positional signals
id: attend_order
difficulty: medium
minutes: 3
concepts: permutation equivariance

A self-attention layer has no mask, no position signals and no dropout. You permute the input tokens. What happens to the output rows?

### Choices
- [x] They follow the same permutation
- [ ] They become constant
- [ ] They stay in the original order for all inputs
- [ ] Their width doubles
- [ ] Their norms always shrink

### Hints
- Follow one query. Which keys and values does it see now?

### Explanation
Each query still sees the same set of keys and values, only in another order, and a weighted sum does not care about order. So each token gets the same output as before, in its new place. Without position signals, attention reads a bag of tokens.

## Attention for long texts
id: cheap_attention
difficulty: medium
minutes: 8
concepts: linear attention, sliding window, KV cache
summary: Avoid the n by n table, or at least avoid computing it twice.

Ten times as much text makes the attention table 100 times larger. There are three common ways out.

#### Look at fewer tokens

With a **sliding window**, each token sees only the $k$ most recent ones, itself included. The table shrinks from $n^2$ to about $nk$ entries. Information still travels, because each layer passes it on by up to $k-1$ positions. With gaps in the window, the same number of keys reaches farther.

#### Move the brackets

Without the softmax, attention is a product of three matrices, and you may choose the order. Let $Q$, $K$ and $V$ have $n=1000$ rows and $d=10$ columns.

<figure class="diagram">
<svg role="img" aria-label="Multiplying Q with K transposed first builds a 1000 by 1000 table. Multiplying K transposed with V first builds a 10 by 10 table." viewBox="0 0 340 160" width="520" text-anchor="middle">
<rect class="d-a" x="20" y="14" width="10" height="76"/><rect class="d-c" x="38" y="14" width="76" height="76"/><rect class="d-b" x="122" y="14" width="10" height="76"/>
<rect class="d-a" x="210" y="14" width="10" height="76"/><rect class="d-c" x="228" y="14" width="10" height="10"/><rect class="d-fill" x="270" y="14" width="10" height="76"/>
<text class="d-text" x="254" y="24">=</text>
<text class="d-text d-bold" x="76" y="50">n × n</text><text class="d-text d-bold" x="248" y="50">d × d</text>
<text class="d-text" x="25" y="108">Q</text><text class="d-text" x="76" y="108">QKᵀ</text><text class="d-text" x="127" y="108">V</text>
<text class="d-text" x="215" y="108">Q</text><text class="d-text" x="242" y="108">KᵀV</text>
<text class="d-text" x="76" y="140">20,000,000</text><text class="d-text" x="246" y="140">200,000</text>
</svg>
<figcaption>Both orders give the same result. The numbers count the multiplications.</figcaption>
</figure>

The first order needs $n^2d$ multiplications twice, the second $nd^2$ twice. **Linear attention** makes this possible. It replaces $e^{q\cdot k}$ by a product of features, $\varphi(q)\cdot\varphi(k)$, which must be positive so that the weights are positive.

A causal version may use only earlier keys. Then keep two running totals while you walk through the text, $\sum_j\varphi(k_j)v_j^T$ and $\sum_j\varphi(k_j)$. Each new token adds its own part, and no table is ever built.

#### Do not compute it twice

A decoder writes one token at a time. The mask keeps earlier tokens from seeing later ones, so their keys and values never change. The **KV cache** stores them, and a new token only computes its own query, key and value.

The price is memory. Multiply the number of layers, the key-value heads, the width of a head, the number of tokens, 2 for keys and values, and the bytes per number. Two layers with four heads of width 8, 100 tokens and 2 bytes per number need ${2}\cdot4\cdot8\cdot100\cdot2\cdot2=25{,}600$ bytes. **Grouped-query attention** saves memory by letting several query heads share one key-value head.

**Try it.** The text becomes twice as long. By what factor do the table of full attention, the work of linear attention and the KV cache grow?

<details><summary>Check your reasoning</summary>

The table grows by 4, the other two by 2. For short texts linear attention can still be slower. In the example above it wins by the factor $n/d$, and with $n<d$ it would lose.

</details>

## Move the brackets
id: reorder_product
difficulty: medium
minutes: 3
concepts: linear attention, complexity

Linear attention drops the softmax, so $(QK^T)V$ can be computed as $Q(K^TV)$. All three matrices have $n=2048$ rows and $d=64$ columns. By what factor does the number of multiplications fall?

### Answer
- 032

### Hints
- Count both products in each version.

### Explanation
$(QK^T)V$ takes $n^2d+n^2d$ multiplications, and $Q(K^TV)$ takes $nd^2+nd^2$. The ratio is $n/d=32$. The $n$ by $n$ table never exists, so memory falls too. With softmax the brackets cannot move.

## What the cache saves
id: cache_ratio
difficulty: medium
minutes: 3
concepts: KV cache

A decoder generates 10 tokens. Without a cache, step $t$ recomputes all $t^2$ query-key products. With a cache, step $t$ computes only the $t$ products of the new query. By what factor does the cache reduce the total?

### Answer
- 007

### Hints
- ${1}^2+2^2+\dots+n^2=n(n+1)(2n+1)/6$.

### Explanation
Without a cache there are 385 products, with it 55. The factor is 7, which is $(2n+1)/3$, so it grows with the length. For 1,000 tokens it is 667.

## A padded key
id: pad_attention
difficulty: medium
minutes: 3
concepts: padding mask

A padded key must receive probability zero for every real query. Each row has at least one valid key. What should you do before the softmax?

### Choices
- [ ] Set that logit to zero
- [ ] Zero every query
- [x] Set that column to negative infinity
- [ ] Multiply that column by two
- [ ] Remove the feature axis

### Hints
- A logit of zero still has a positive exponential.

### Explanation
$e^{-\infty}=0$, so the padded key gets no weight and the rest sums to 1. A logit of zero gives weight $e^0=1$ before normalization, sometimes more than real keys. Multiplying the weights by zero after the softmax leaves rows that no longer sum to 1.

## How far back can it look?
id: dilated_window
difficulty: medium
minutes: 3
concepts: sliding window, receptive field

A decoder has five attention layers. In layers 1, 3 and 5, each token sees itself and the three tokens before it. In layers 2 and 4, it sees itself and the tokens 4, 8 and 12 places back. How many input tokens, its own included, can influence the output at the last position of a long text?

### Answer
- 034

### Hints
- How far back can information jump in each layer? Then check that no position in between is skipped.

### Explanation
The odd layers reach back 3 places each and the even ones 12, so ${3}\cdot3+2\cdot12=33$ in total. Every distance from 0 to 33 can be built, because steps of 0 to 9 fill the gaps between multiples of 4. With the token itself that makes 34. Five plain windows with the same number of keys would reach only 16 tokens.

## An echo from the leaves
id: star_echo
difficulty: medium
minutes: 3
concepts: graph convolution, symmetric normalization

A graph has a center joined to three leaves. A graph convolution without weights computes $h_i\leftarrow\sum_j\frac{h_j}{\sqrt{d_id_j}}$. The sum covers node $i$ and its neighbors, and the degrees $d$ count the self-loop. At first the center has value 16 and the leaves have 0. What is the center's value after two layers?

### Answer
- 007

### Hints
- The degrees are 4 and 2. Find the values of the center and of one leaf after the first layer.

### Explanation
After one layer the center has ${1}6/4=4$, and each leaf has ${1}6/\sqrt8$. In the second layer the center keeps ${4}/4=1$ and hears $\frac{16}{\sqrt8\sqrt8}=2$ from each leaf. The total is ${1}+3\cdot2=7$. Most of the center's value is now its own signal coming back from the leaves.

## Why old keys stay valid
id: kv_cache
difficulty: medium
minutes: 3
concepts: KV cache

Why can a causal decoder reuse the keys and values of earlier tokens when it appends a new one?

### Choices
- [ ] Keys never depend on the input
- [ ] Values are one-hot
- [ ] Queries are constant
- [ ] All attention is uniform
- [x] Earlier representations cannot see the new token

### Hints
- Can an earlier token read the new position in any layer?

### Explanation
The causal mask stops earlier positions from reading later ones in every layer. So their hidden states, keys and values stay exactly the same. In an encoder without a mask, one new token changes everything, and nothing can be reused.

## Add four score matrices
id: summed_heads
difficulty: medium
minutes: 3
concepts: matrix rank, multi-head attention

A layer has model width 24 and four heads. Each head projects the 50 tokens to queries and keys of width 8. You add the four score matrices $Q_hK_h^T$ before any softmax. What is the highest rank this sum can have?

### Answer
- 024

### Hints
- Ranks can add up, but all four heads read the same input. Factor the input out of the sum.

### Explanation
Each score matrix has rank at most 8, so the sum has at most 32. But with input $X$ of shape 50 by 24, the sum is $X\big(\sum_hW_hU_h^T\big)X^T$, where $W_h$ and $U_h$ are the query and key projections. The matrix in the middle is 24 by 24, so the rank is at most 24. Four random heads reach this bound.

## What a leaf can hear
id: tree_leaf
difficulty: medium
minutes: 3
concepts: message passing, graph distance

A complete binary tree has 31 nodes, with the root on top and 16 leaves at the bottom. In each layer of a graph network, a node hears its direct neighbors and itself. After four layers, how many nodes, itself included, can influence the state of one leaf?

### Answer
- 010

### Hints
- Count the nodes at distance 0, 1, 2, 3 and 4. A path between two leaves goes up and down again.

### Explanation
The leaf hears itself, its parent, then its grandparent and sibling. At distance 3 come the great-grandparent and the parent's sibling. At distance 4 come the root, the grandparent's sibling and two cousins. That is ${1}+1+2+2+4=10$ of 31 nodes. The root hears all 31 after the same four layers, so depth alone does not treat nodes equally.

## How far apart are two scores?
id: score_gap
difficulty: medium
minutes: 3
concepts: variance, scaled attention

A query has 64 entries whose squares add up to 800. Two keys have 64 independent entries each, with mean 0 and variance 1. Both scores are dot products divided by $\sqrt{64}$. What is the standard deviation of the difference between the two scores?

### Answer
- 005

### Hints
- The query is fixed. Find the variance of one unscaled score, then of the difference of two independent ones.

### Explanation
A dot product with a fixed query has variance $\sum q_i^2=800$. Dividing by 8 divides the variance by 64 and gives 12.5. The difference of two independent scores has twice that, 25, so the standard deviation is 5. The scaling assumes query entries of variance 1. Here their mean square is 12.5, and gaps of 5 already make the softmax nearly one-hot.

## Softmax on the wrong axis
id: wrong_axis
difficulty: medium
minutes: 3
concepts: softmax axis

The scores have shape (queries, keys). Someone writes `scores.softmax(dim=0)`. What is true of the resulting weights?

### Choices
- [ ] Every query's weights sum to 1
- [x] Every key's weights sum to 1 over all queries
- [ ] All weights are equal
- [ ] The code raises an error for square matrices
- [ ] Nothing changes, because softmax normalizes the whole matrix

### Hints
- Which index runs inside the sum?

### Explanation
`dim=0` runs over the queries, so each column sums to 1. An output is then no longer a weighted average of values. For self-attention the shapes still fit, so nothing fails. Print `weights.sum(dim=-1)` whenever you write attention.

## Padding waste
id: drill_4_13
difficulty: medium
minutes: 3
concepts: padding

Two sequences of lengths 4 and 8 are padded to length 8. How many cells of the two 8 by 8 attention matrices involve at least one padded position?

### Answer
- 048

### Hints
- Subtract the useful cells from all cells.

### Explanation
Of ${2}\cdot64=128$ cells, ${1}6+64=80$ connect real tokens, so 48 are wasted. Grouping sequences of similar length in a batch avoids most of this.

## Attention weights with padding
id: key_weights
difficulty: medium
minutes: 9
concepts: scaled dot-product attention, padding mask

Compute scaled dot-product attention weights for query rows `q` and key rows `k` of the same width. `valid` has one flag per key, 1 for a real token and 0 for padding. A padded key gets weight 0, and the rest of each row sums to 1. If no key is valid, return zeros. Use PyTorch.

For `q=[[1]]`, `k=[[0],[0],[9]]` and `valid=[1,1,0]`, return `[[0.5, 0.5, 0]]`.

### Starter
```python
import torch

def solve(q, k, valid):
    pass
```

### Solution
```python
import torch

def solve(q, k, valid):
    q = torch.tensor(q, dtype=torch.float64)
    k = torch.tensor(k, dtype=torch.float64)
    padded = torch.tensor(valid) == 0
    scores = q @ k.T / q.shape[1] ** 0.5
    weights = scores.masked_fill(padded, -torch.inf).softmax(dim=-1)
    return weights.nan_to_num(0).tolist()
```

### Tests
```python
solve([[1]],[[0],[0],[9]],[1,1,0]) == [[0.5,0.5,0]]
solve([[1,2],[0,0]],[[3,1],[2,-1],[1,4]],[1,1,1]) == [[0.05571660169461816, 0.0016237596826884362, 0.9426596386226934], [0.3333333333333333, 0.3333333333333333, 0.3333333333333333]]
solve([[1000]],[[1],[2]],[1,1]) == [[0,1]]
solve([[2],[3]],[[1]],[0]) == [[0],[0]]
solve([[1,0,2,1]],[[1,1,0,0],[0,2,1,1],[3,0,0,1]],[1,0,1]) == [[0.18242552380635632, 0.0, 0.8175744761936437]]
```

### Hints
- `valid` has one entry per column of the score matrix. How does it broadcast?
- What does softmax return for a row that contains only negative infinity?

### Editorial
The scores have shape (queries, keys). A mask of shape (keys,) broadcasts over the rows, so each padded key loses its whole column.

A row with only $-\infty$ gives 0/0, which is `nan`. One such row poisons every later layer, and in real batches it happens with empty sequences. `nan_to_num(0)` turns it into zeros. The scale is the root of the width of the vectors, here `q.shape[1]`, not the number of keys.

```python
import torch

def solve(q, k, valid):
    q = torch.tensor(q, dtype=torch.float64)
    k = torch.tensor(k, dtype=torch.float64)
    padded = torch.tensor(valid) == 0
    scores = q @ k.T / q.shape[1] ** 0.5
    weights = scores.masked_fill(padded, -torch.inf).softmax(dim=-1)
    return weights.nan_to_num(0).tolist()
```

## One graph convolution
id: gcn_layer
difficulty: medium
minutes: 10
concepts: GCN, normalization

Compute one layer of a graph convolution without weights. `x` holds one row of features per node, and `edges` is a list of undirected pairs. Edges can be repeated, and they count once. Add a self-loop to every node. With $d_i$ the number of neighbors of node $i$ including itself, return

$$h_i=\sum_{j}\frac{x_j}{\sqrt{d_i\,d_j}}$$

where $j$ runs over node $i$ and its neighbors. Always use the original features. Use NumPy.

For two connected nodes with features `[[2],[4]]` and `edges=[[0,1]]`, both degrees are 2. Return `[[3],[3]]`.

### Starter
```python
import numpy as np

def solve(x, edges):
    pass
```

### Solution
```python
import numpy as np

def solve(x, edges):
    x = np.asarray(x, dtype=float)
    A = np.eye(len(x))
    for i, j in edges:
        A[i, j] = A[j, i] = 1
    root = np.sqrt(A.sum(axis=1))
    return (A / root[:, None] / root[None, :] @ x).tolist()
```

### Tests
```python
solve([[2],[4]],[[0,1]]) == [[3],[3]]
solve([[1],[5]],[]) == [[1],[5]]
solve([[1],[2]],[[0,0],[0,1],[1,0]]) == [[1.5],[1.5]]
solve([[1,0],[0,1],[2,2],[4,0]],[[0,1],[1,2],[1,3]]) == [[0.49999999999999994, 0.35355339059327373], [2.474873734152916, 0.9571067811865475], [0.9999999999999999, 1.3535533905932735], [1.9999999999999998, 0.35355339059327373]]
solve([[3],[1],[4],[1],[5]],[[0,1],[0,2],[0,3],[0,4],[2,3]]) == [[3.788361044836833], [1.4486832980505135], [2.4412633359081504], [2.4412633359081504], [3.448683298050513]]
```

### Hints
- Build the adjacency matrix with ones on the diagonal. Assign 1 instead of adding it.
- Divide rows and columns by the root of the degree.

### Editorial
An adjacency matrix removes repeated edges for free if you assign 1 instead of adding 1. Its row sums are the degrees with the self-loop.

`root[:, None]` divides the rows and `root[None, :]` the columns. This symmetric version keeps the matrix symmetric with eigenvalues between −1 and 1, so features do not blow up after many layers. Dividing by $d_i$ alone gives the plain mean over the neighborhood. It agrees with this formula only when all degrees are equal, as in the first test.

```python
import numpy as np

def solve(x, edges):
    x = np.asarray(x, dtype=float)
    A = np.eye(len(x))
    for i, j in edges:
        A[i, j] = A[j, i] = 1
    root = np.sqrt(A.sum(axis=1))
    return (A / root[:, None] / root[None, :] @ x).tolist()
```

## Attention without the table
id: linear_attention
difficulty: medium
minutes: 9
concepts: linear attention, associativity

Replace the softmax in attention by a positive feature map $\varphi(x)=\max(x,0)+1$, applied to every entry. The output for query $i$ is

$$\frac{\sum_j\varphi(q_i)\cdot\varphi(k_j)\;v_j}{\sum_j\varphi(q_i)\cdot\varphi(k_j)}$$

where $j$ runs over all tokens. The number of tokens is $n$. Your code must not build an n by n table. Use NumPy.

For `Q=[[0]]`, `K=[[0],[2]]` and `V=[[4],[8]]`, the features are 1 for the query and 1 and 3 for the keys. The weights are 1/4 and 3/4. Return `[[7]]`.

### Starter
```python
import numpy as np

def solve(Q, K, V):
    pass
```

### Solution
```python
import numpy as np

def solve(Q, K, V):
    q = np.maximum(np.asarray(Q, dtype=float), 0) + 1
    k = np.maximum(np.asarray(K, dtype=float), 0) + 1
    top = q @ (k.T @ np.asarray(V, dtype=float))
    bottom = q @ k.sum(axis=0)
    return (top / bottom[:, None]).tolist()
```

### Tests
```python
solve([[0]],[[0],[2]],[[4],[8]]) == [[7]]
solve([[1,2],[3,-1]],[[0,1],[1,0]],[[1,0],[0,1]]) == [[0.5333333333333333, 0.4666666666666667], [0.4, 0.6]]
solve([[-5,-5]],[[-1,-2]],[[3,4]]) == [[3,4]]
solve([[1,0],[0,1],[2,2]],[[1,1],[0,3],[-1,2]],[[1],[2],[5]]) == [[2.5294117647058822], [2.6818181818181817], [2.6153846153846154]]
```

### Hints
- $\varphi(q_i)$ does not depend on $j$. Pull it out of both sums.

### Editorial
Pull $\varphi(q_i)$ out of the sums. What remains is $\sum_j\varphi(k_j)v_j^T$, a small matrix of size d by m, and $\sum_j\varphi(k_j)$, a vector. Both are computed once and shared by all queries. The cost is proportional to $n$ instead of $n^2$.

In matrix form this is $\varphi(Q)(\varphi(K)^TV)$ with the brackets on the right. The first problem of the 2026 Round 2 asks for exactly this comparison. The causal version needs running sums, and you will write it in the lab *Causal attention in linear time*.

```python
import numpy as np

def solve(Q, K, V):
    q = np.maximum(np.asarray(Q, dtype=float), 0) + 1
    k = np.maximum(np.asarray(K, dtype=float), 0) + 1
    top = q @ (k.T @ np.asarray(V, dtype=float))
    bottom = q @ k.sum(axis=0)
    return (top / bottom[:, None]).tolist()
```

## Cut an image into patches
id: patch_grid
difficulty: medium
minutes: 9
concepts: vision transformer, patches

A vision transformer reads an image as a list of patches. `image` has shape (channels, height, width). Cut it into `p` by `p` patches without overlap, and drop incomplete ones at the bottom and on the right. List the patches row by row. Flatten each patch channel by channel, and each channel row by row.

For one channel `[[[1,2,3],[4,5,6]]]` and `p=2`, only one patch fits. Return `[[1,2,4,5]]`.

### Starter
```python
import numpy as np

def solve(image, p):
    pass
```

### Solution
```python
import numpy as np

def solve(image, p):
    x = np.asarray(image)
    c, h, w = x.shape
    rows, cols = h // p, w // p
    x = x[:, :rows * p, :cols * p].reshape(c, rows, p, cols, p)
    return x.transpose(1, 3, 0, 2, 4).reshape(rows * cols, c * p * p).tolist()
```

### Tests
```python
solve([[[1,2,3],[4,5,6]]],2) == [[1,2,4,5]]
solve([[[1]]],2) == []
solve([[[1,2],[3,4]]],1) == [[1],[2],[3],[4]]
solve([[[1,2,3,4],[5,6,7,8]]],2) == [[1,2,5,6],[3,4,7,8]]
solve([[[1,2,3,4],[5,6,7,8]],[[10,20,30,40],[50,60,70,80]]],2) == [[1,2,5,6,10,20,50,60],[3,4,7,8,30,40,70,80]]
solve([[[1,2],[3,4],[5,6],[7,8],[9,9]],[[0,1],[0,1],[2,3],[2,3],[9,9]]],2) == [[1, 2, 3, 4, 0, 1, 0, 1], [5, 6, 7, 8, 2, 3, 2, 3]]
```

### Hints
- With loops, visit the top left corner of each patch.
- Without loops, reshape to (channels, patch row, row in patch, patch column, column in patch). Then reorder the axes.

### Editorial
Loops over corners are fine here. The version without loops is worth learning, since the same reshape appears in every vision transformer. Split height into (patch row, row in patch) and width into (patch column, column in patch). Then move the two patch indexes to the front and flatten the rest.

Reshaping directly to `(-1, c * p * p)` without the transpose has the right shape and the wrong content. It takes the first ${p}^2$ numbers of the first rows, not a square.

```python
import numpy as np

def solve(image, p):
    x = np.asarray(image)
    c, h, w = x.shape
    rows, cols = h // p, w // p
    x = x[:, :rows * p, :cols * p].reshape(c, rows, p, cols, p)
    return x.transpose(1, 3, 0, 2, 4).reshape(rows * cols, c * p * p).tolist()
```

## Masks and positions for packed text
id: relative_mask
difficulty: medium
minutes: 8
concepts: packing, attention mask

Several documents are packed into one sequence. `segments` holds the document ID of each token, and equal IDs are neighbors. A token may attend to itself and to earlier tokens of its own document. Return `[mask, positions]`. `mask` is a square matrix of 0 and 1, with queries as rows. `positions` counts from 0 within each document.

For `segments=[1,1,2]`, return `[[[1,0,0],[1,1,0],[0,0,1]], [0,1,0]]`.

### Starter
```python
def solve(segments):
    pass
```

### Solution
```python
def solve(segments):
    n = len(segments)
    mask = [[int(j <= i and segments[i] == segments[j]) for j in range(n)] for i in range(n)]
    return [mask, [sum(row) - 1 for row in mask]]
```

### Tests
```python
solve([1,1,2]) == [[[1,0,0],[1,1,0],[0,0,1]],[0,1,0]]
solve([]) == [[],[]]
solve([3]) == [[[1]],[0]]
solve([7,9,9,9]) == [[[1, 0, 0, 0], [0, 1, 0, 0], [0, 1, 1, 0], [0, 1, 1, 1]], [0, 0, 1, 2]]
solve([2,2,1,1,1,5]) == [[[1, 0, 0, 0, 0, 0], [1, 1, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0], [0, 0, 1, 1, 0, 0], [0, 0, 1, 1, 1, 0], [0, 0, 0, 0, 0, 1]], [0, 1, 0, 1, 2, 0]]
```

### Hints
- Two conditions must hold for a cell, one about order and one about the document.
- How many tokens can token $i$ see? What does that say about its position?

### Editorial
A cell is allowed if the key is not later than the query and both belong to the same document. The result is a row of small triangles along the diagonal.

A token sees all tokens of its document up to itself, so its position is the row sum minus 1. If you number positions through the whole sequence instead, the second document starts at a position the model has rarely seen, and the same text gets another output depending on what was packed before it.

```python
def solve(segments):
    n = len(segments)
    mask = [[int(j <= i and segments[i] == segments[j]) for j in range(n)] for i in range(n)]
    return [mask, [sum(row) - 1 for row in mask]]
```

## Split and join the heads
id: multihead
difficulty: medium
minutes: 10
concepts: multi-head attention, reshape

Compute multi-head self-attention for given projections. `Q`, `K` and `V` have shape (n, d), and `heads` divides d. Split the columns of each matrix into `heads` equal blocks. Run scaled dot-product attention in every block on its own, and join the outputs in the original order of the blocks. Return an (n, d) matrix. Use PyTorch, but not its built-in attention.

For `Q=K=[[0,0],[0,0]]`, `V=[[1,2],[3,6]]` and `heads=2`, all weights are 1/2. Return `[[2,4],[2,4]]`.

### Starter
```python
import torch

def solve(Q, K, V, heads):
    pass
```

### Solution
```python
import torch

def solve(Q, K, V, heads):
    def split(a):
        a = torch.tensor(a, dtype=torch.float64)
        return a.view(len(a), heads, -1).transpose(0, 1)
    q, k, v = split(Q), split(K), split(V)
    weights = (q @ k.transpose(1, 2) / q.shape[-1] ** 0.5).softmax(dim=-1)
    return (weights @ v).transpose(0, 1).reshape(len(Q), -1).tolist()
```

### Tests
```python
solve([[0,0],[0,0]],[[0,0],[0,0]],[[1,2],[3,6]],2) == [[2,4],[2,4]]
solve([[1,2,0,1]],[[3,1,1,1]],[[5,6,7,8]],2) == [[5,6,7,8]]
solve([[1,0,2,0],[0,1,0,2],[1,1,1,1]],[[1,2,0,1],[0,1,1,0],[2,0,1,1]],[[1,0,0,1],[0,1,1,0],[2,2,3,3]],2) == [[1.435946100171984, 1.291979935474102, 1.7832330964304126, 1.445808274107603], [0.856033835302118, 0.564053899828016, 1.445808274107603, 1.7832330964304126], [1.143966164697882, 0.708020064525898, 1.7587246087113846, 1.7587246087113846]]
solve([[1,0,2,0],[0,1,0,2],[1,1,1,1]],[[1,2,0,1],[0,1,1,0],[2,0,1,1]],[[1,0,0,1],[0,1,1,0],[2,2,3,3]],1) == [[1.3973078215896133, 1.4882873360456739, 2.1168190552574364, 2.0258395408013756], [1.0909795144560606, 0.6026921784103866, 0.8339160760325357, 1.3222034120782096], [1.2669563947545546, 1.0, 1.4223187982515182, 1.6892751930060728]]
solve([[1,0,2,0],[0,1,0,2],[1,1,1,1]],[[1,2,0,1],[0,1,1,0],[2,0,1,1]],[[1,0,0,1],[0,1,1,0],[2,2,3,3]],4) == [[1.5752103826044412, 1.0, 1.8732421233339247, 1.3333333333333333], [1.0, 0.42478961739555854, 1.3333333333333333, 1.8732421233339247], [1.5752103826044412, 0.42478961739555854, 1.6892751930060728, 1.6892751930060728]]
```

### Hints
- Reshape to (n, heads, width per head), then move the heads to the front.
- Before you join, move the heads back next to their columns.

### Editorial
`view(n, heads, -1)` cuts each row into blocks. After `transpose(0, 1)` the heads are a batch axis, and one matrix product handles all of them. The scale uses the width of one head, $\sqrt{d/\text{heads}}$.

To join, undo the transpose first and then reshape. Reshaping directly mixes numbers from different tokens and still gives the right shape. The view `a.view(heads, n, -1)` makes the same mistake at the start. The third test catches both.

```python
import torch

def solve(Q, K, V, heads):
    def split(a):
        a = torch.tensor(a, dtype=torch.float64)
        return a.view(len(a), heads, -1).transpose(0, 1)
    q, k, v = split(Q), split(K), split(V)
    weights = (q @ k.transpose(1, 2) / q.shape[-1] ** 0.5).softmax(dim=-1)
    return (weights @ v).transpose(0, 1).reshape(len(Q), -1).tolist()
```

## Count a block
id: deep_4
difficulty: hard
minutes: 6
concepts: parameter count, transformer

A transformer block has width 8 and two heads. The projections for Q, K, V and the output all map the full width to the full width with biases. The MLP goes from 8 to 16 and back, with biases. Two layer norms each have a scale and a shift. Count the trainable numbers.

### Answer
- 600

### Hints
- The heads divide the width. They do not multiply the projections.

### Explanation
Four projections have ${4}\cdot(64+8)=288$, the MLP has ${1}44+136=280$ and the norms have ${2}\cdot16=32$. The total is 600. The number of heads does not appear.

## Grouped query cache
id: drill_4_14
difficulty: hard
minutes: 5
concepts: grouped-query attention

A layer has 16 query heads that share 4 key-value heads. Each head has width 8. How many numbers does the cache hold after 12 tokens?

### Answer
- 768

### Hints
- What does the cache store, and per which heads?

### Explanation
Only keys and values are cached, once per key-value head: ${4}\cdot8\cdot2\cdot12=768$. With 16 key-value heads the cache would be four times as large.

## Relative bias table
id: drill_4_15
difficulty: hard
minutes: 5
concepts: relative position

In a 5 by 5 window, attention adds a learned bias that depends on the row offset and the column offset between query and key. Each of four heads has its own table. How many biases are learned?

### Answer
- 324

### Hints
- How many values can one offset take?

### Explanation
Each offset runs from −4 to 4, so it has 9 values. That gives 81 pairs per head and 324 in total. A separate bias for each of the ${2}5^2=625$ query-key pairs would need 2,500 and would not know that two pairs have the same offset.

## How a logit moves the output
id: drill_4_16
difficulty: hard
minutes: 5
concepts: softmax derivative

Attention gives weights 0.25 and 0.75 to the values 2 and 10. Give 100 times the derivative of the output with respect to the second logit.

### Answer
- 150

### Hints
- The derivative is the weight times (value minus output).

### Explanation
The output is 8, so the derivative is ${0}.75\cdot(10-8)=1.5$, and the answer is 150. If the weight were almost 1, the output would be almost 10 and the derivative almost 0. Saturated attention stops learning.

## Replace the exponential
id: taylor_features
difficulty: hard
minutes: 6
concepts: linear attention, kernel

To make attention linear, you replace $e^{q\cdot k}$ by ${1}+q\cdot k+\frac12(q\cdot k)^2$. You write this as $\varphi(q)\cdot\varphi(k)$. The vectors have 4 entries. How many features does $\varphi$ need at least, if equal products such as $q_1q_2$ and $q_2q_1$ are merged?

### Answer
- 015

### Hints
- Handle the three terms one at a time.

### Explanation
The constant needs 1 feature, $q\cdot k$ needs 4, and the square needs 4 squares and 6 mixed products. That makes 15. The number grows with the square of the width, so this trick only pays off for long sequences and narrow heads.

## Rotate by position
id: rotary_gap
difficulty: hard
minutes: 6
concepts: rotary position embedding

Rotary embeddings turn each two-dimensional query and key by 20° times its position. Before turning, a query at position 7 and a key at position 4 point in the same direction, and their lengths multiply to 40. What is their dot product after turning?

### Answer
- 020

### Hints
- Only the angle between the two vectors matters.

### Explanation
They are turned by 140° and 80°, so the angle between them is 60° and the product is ${4}0\cos60°=20$. Positions 107 and 104 give the same result. That is how absolute rotations produce relative attention.

## A hexagon and two triangles
id: twin_graphs
difficulty: hard
minutes: 6
concepts: expressive power, GNN

Graph A is a ring of six nodes. Graph B is two separate triangles. All nodes have the same feature. A graph network sums messages from neighbors, and at the end it sums over all nodes. Can it tell the graphs apart?

### Choices
- [ ] Yes, after one layer
- [ ] Yes, after three layers, when messages have gone around
- [ ] Yes, but only with a nonlinear activation
- [x] No, every node in both graphs has the same view at every layer
- [ ] No, because sums cannot be differentiated

### Hints
- Compare the inputs that one node receives in A and in B.

### Explanation
Every node has two neighbors that look exactly like itself. By induction all twelve nodes have the same state after every layer, and both sums run over six nodes. Extra features such as the number of triangles, or random node labels, break the tie.

## Graph smoothing
id: drill_4_17
difficulty: hard
minutes: 5
concepts: message passing

Three nodes form a path and have features 0, 0 and 12. Twice, every node is replaced by the mean of itself and its neighbors, all at the same time. Give three times the final value of the middle node.

### Answer
- 010

### Hints
- Do the first step for all three nodes.

### Explanation
The first step gives 0, 4 and 6. The middle node then becomes 10/3, and three times that is 10. With more steps all nodes approach the same value. This is oversmoothing, the reason why deep graph networks need residual connections.

## Windows with a class token
id: transfer_4_18
difficulty: hard
minutes: 6
concepts: window attention

A vision transformer has 4 by 4 patches and a class token. Each patch attends to its own 2 by 2 window and to the class token. The class token attends to everything, itself included. How many query-key pairs are allowed?

### Answer
- 097

### Hints
- Treat the class token's query separately.

### Explanation
Each of 16 patches sees 4 patches and the class token, ${1}6\cdot5=80$. The class token sees all 17, so there are 97 instead of 289. Patches in different windows can still exchange information in two layers, through the class token.

## Decoder memory
id: finale_4_19
difficulty: hard
minutes: 6
concepts: KV cache, memory

A decoder has six layers with eight key-value heads of width 16. It caches 256 tokens in float16. How many KiB does the cache need?

### Answer
- 768

### Hints
- Remember keys, values and two bytes per number.

### Explanation
Per token and layer, keys and values take ${2}\cdot8\cdot16=256$ numbers or 512 bytes. Six layers and 256 tokens give 786,432 bytes, which is 768 KiB. The cache grows with every token, while the weights stay the same size.

## Absolute or relative positions?
id: position_essay
difficulty: hard
minutes: 15
concepts: positional encoding, linear attention
words: 100-400

You classify long sensor signals with a small transformer. The class depends on a short pattern that can occur anywhere in the signal. New signals can be longer than those in the training data.

You can choose between a learned vector for each absolute position and a bias that depends only on the distance between query and key. Write 8 to 12 sentences. Say which one you choose and why. Explain what happens to each when the pattern moves and when the signal gets longer. Name one task for which the other choice would be better. Finally, say how you would test your claim with an experiment.
### Rubric
1. Chooses relative positions and explains that a bias on distances gives the same scores wherever the pattern occurs
1. Explains that learned absolute vectors have no trained value for positions beyond the training length
1. Says how the relative table handles distances it has never seen, for example by clipping them
1. Names a task in which the absolute position matters, such as a field at a fixed place in a record
1. Describes a fair experiment that moves the pattern or lengthens the signal in the test set only, compares both models, and uses several seeds
### Hints
- Write the attention score for a query at position 5 and a key at position 3, for both designs. Then move both by 100.
### Explanation
I choose the relative bias. With it, the score between two points of the pattern depends only on their content and their distance. If the pattern moves by 100 steps, all scores inside it stay the same, so one training example teaches every position. With absolute vectors, the model must learn the pattern again for each place, or rely on seeing enough shifted examples. In a longer signal, positions beyond the training length have absolute vectors that were never trained, and the output there is arbitrary. The relative table meets new distances too, so I clip all distances above 64 to the same entry. Absolute positions would be better for records with fixed fields, for example when the first ten values always hold a header.

To test this, I train both models with five seeds on signals whose pattern lies in the first half. I test on fresh signals with the pattern in the first half, and on others with the pattern in the second half. If I am right, both models do equally well on the first set, and only the absolute one drops on the second. If the training data already contained all positions, the comparison would show nothing.

## Backpropagate through attention
id: attention_backward
difficulty: hard
minutes: 35
concepts: attention, softmax gradient, chain rule

Autograd is not available today. Write the backward pass of one attention head with NumPy alone. The grader rejects other libraries.

The forward pass is $S=QK^T/\sqrt d$, then $A$ is the softmax of $S$ over the keys, and $O=AV$. Here $d$ is the width of the queries. `mask[i][j]` is 1 if query $i$ may see key $j$, and otherwise the weight is exactly 0. Every query sees at least one key.

A loss sends back `G`, its gradient with respect to $O$. Return `[dQ, dK, dV]`, the gradients with respect to the three inputs. The number of keys can differ from the number of queries, and scores can be as large as 1,000.

For `Q=[[0]]`, `K=[[1],[2]]`, `V=[[2],[6]]`, `mask=[[1,1]]` and `G=[[1]]`, both weights are 1/2 and the output is 4. Return `[[[1]], [[0],[0]], [[0.5],[0.5]]]`.

### Starter
```python
import numpy as np


def solve(Q, K, V, mask, G):
    Q, K, V, G = (np.asarray(a, dtype=float) for a in (Q, K, V, G))
    mask = np.asarray(mask, dtype=bool)
    pass
```

### Solution
```python
import numpy as np


def solve(Q, K, V, mask, G):
    Q, K, V, G = (np.asarray(a, dtype=float) for a in (Q, K, V, G))
    mask = np.asarray(mask, dtype=bool)
    scale = np.sqrt(Q.shape[1])
    S = np.where(mask, Q @ K.T / scale, -np.inf)
    A = np.exp(S - S.max(axis=1, keepdims=True))
    A /= A.sum(axis=1, keepdims=True)
    dA = G @ V.T
    dS = A * (dA - (A * dA).sum(axis=1, keepdims=True))
    return [(dS @ K / scale).tolist(), (dS.T @ Q / scale).tolist(), (A.T @ G).tolist()]
```

### Files
```python file=problem.py
import ast
from pathlib import Path

import numpy as np

from gymkit.spec import Problem


def reference(Q, K, V, mask, G):
    Q, K, V, G = (np.asarray(a, dtype=float) for a in (Q, K, V, G))
    scale = np.sqrt(Q.shape[1])
    S = np.where(np.asarray(mask, dtype=bool), Q @ K.T / scale, -np.inf)
    A = np.exp(S - S.max(axis=1, keepdims=True))
    A /= A.sum(axis=1, keepdims=True)
    dA = G @ V.T
    dS = A * (dA - (A * dA).sum(axis=1, keepdims=True))
    return [(dS @ K / scale).tolist(), (dS.T @ Q / scale).tolist(), (A.T @ G).tolist()]


def cases():
    rng = np.random.default_rng(1)
    r = lambda *shape: np.round(rng.normal(size=shape), 2).tolist()
    tri = np.tril(np.ones((4, 4), dtype=int)).tolist()
    return [
        {"_name": "example", "Q": [[0]], "K": [[1], [2]], "V": [[2], [6]], "mask": [[1, 1]], "G": [[1]]},
        {"_name": "one visible key", "Q": [[1, 2]], "K": [[3, 1], [0, 1]], "V": [[5], [7]], "mask": [[0, 1]], "G": [[2]]},
        {"_name": "more keys than queries", "Q": r(2, 4), "K": r(5, 4), "V": r(5, 3), "mask": [[1] * 5] * 2, "G": r(2, 3)},
        {"_name": "causal mask", "Q": r(4, 3), "K": r(4, 3), "V": r(4, 2), "mask": tri, "G": r(4, 2)},
        {"_name": "huge scores", "Q": [[900.0], [-900.0]], "K": [[1], [2]], "V": [[1], [3]], "mask": [[1, 1], [1, 1]], "G": [[1], [1]]},
    ]


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 3, "return [dQ, dK, dV]"
    for name, a, b in zip(("dQ", "dK", "dV"), got, want):
        a, b = np.asarray(a, dtype=float), np.asarray(b)
        assert a.shape == b.shape, f"{name} has shape {a.shape}, expected {b.shape}"
        assert np.isfinite(a).all(), f"{name} contains nan or inf"
        assert np.allclose(a, b, atol=1e-6), f"{name} is wrong: got {np.round(a, 4).tolist()}, expected {np.round(b, 4).tolist()}"


def call(module, args):
    for node in ast.walk(ast.parse(Path(module.__file__).read_text())):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        assert all(n.split(".")[0] in ("numpy", "math") for n in names), "import only NumPy and math"
    return module.solve(*args)


def build():
    return Problem(slug="attention_backward", title="Backpropagate through attention", difficulty="hard",
                   summary="gradients of masked attention by hand", params=["Q", "K", "V", "mask", "G"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- Go backward one step at a time and write down the shape of every gradient. $\partial L/\partial V$ comes from $O=AV$.
- For one row of softmax, the gradient with respect to the scores is $a\odot(g-\sum_ja_jg_j)$, where $g$ is the gradient with respect to the weights $a$.
- $S$ is linear in $Q$ and in $K$. Do not forget $\sqrt d$. How do you keep $e^{1000}$ from overflowing?

### Editorial
Take the three operations in reverse order.

1. $O=AV$ gives $dV=A^TG$ and $dA=GV^T$.
2. Softmax works on each row alone. From $\partial a_j/\partial s_k=a_j(\delta_{jk}-a_k)$ you get $dS=A\odot(dA-r)$, where $r$ is the row sum of $A\odot dA$. A masked key has $A=0$, so its gradient is 0 without extra work.
3. $S=QK^T/\sqrt d$ gives $dQ=dS\,K/\sqrt d$ and $dK=dS^TQ/\sqrt d$.

Check the example. The gradient with respect to the weights is (2, 6) with weighted mean 4, so $dS=\frac12(-2,2)=(-1,1)$. Then $dQ=-1\cdot1+1\cdot2=1$. The query is 0, so $dK$ is 0.

In the forward pass, set masked scores to $-\infty$ and subtract the row maximum before exponentiating. A value like −1e9 also works here, but it can fail in half precision.

The formula also explains why the scores are divided by $\sqrt d$. If one weight is almost 1, then $A\odot(dA-r)$ is almost 0 in every entry, and neither $Q$ nor $K$ learns anything.

## Causal attention in linear time
id: fast_linear_attention
difficulty: hard
minutes: 30
concepts: linear attention, prefix sums

Standard attention compares all pairs of tokens. For long signals this is too expensive, and the first problem of the 2026 Round 2 is about attention that avoids it. Here you write the causal version.

Replace the exponential by a positive feature map, applied to every entry:

$$\varphi(x)=\text{elu}(x)+1=\begin{cases}x+1&x>0\\e^x&x\le0\end{cases}$$

The output at position $t$ uses only positions up to $t$:

$$o_t=\frac{\sum_{j\le t}\left(\varphi(q_t)\cdot\varphi(k_j)\right)v_j}{\sum_{j\le t}\varphi(q_t)\cdot\varphi(k_j)}$$

`Q` and `K` have one row per token and the same width, and `V` has one row per token. Return the outputs as a list of rows. The last test has 4,000 tokens, and your code may use at most 40 MB of extra memory and 15 seconds. The starter is correct but builds a table with 16 million entries.

For `Q=[[0],[1]]`, `K=[[0],[2]]` and `V=[[4],[8]]`, the features are 1 and 2 for the queries and 1 and 3 for the keys. The first output is 4. The second is $(1\cdot4+3\cdot8)/(1+3)=7$. Return `[[4],[7]]`.

### Starter
```python
import numpy as np


def solve(Q, K, V):
    Q, K, V = (np.asarray(a, dtype=float) for a in (Q, K, V))
    phi = lambda x: 1 + np.where(x > 0, x, np.exp(np.minimum(x, 0)) - 1)
    scores = np.tril(phi(Q) @ phi(K).T)          # a T by T table
    return (scores @ V / scores.sum(axis=1, keepdims=True)).tolist()
```

### Solution
```python
import numpy as np


def solve(Q, K, V):
    Q, K, V = (np.asarray(a, dtype=float) for a in (Q, K, V))
    phi = lambda x: 1 + np.where(x > 0, x, np.exp(np.minimum(x, 0)) - 1)
    q, k = phi(Q), phi(K)
    top = np.cumsum(k[:, :, None] * V[:, None, :], axis=0)   # (T, d, dv)
    bottom = np.cumsum(k, axis=0)                            # (T, d)
    return (np.einsum("td,tdv->tv", q, top) / (q * bottom).sum(axis=1, keepdims=True)).tolist()
```

### Files
```python file=problem.py
import signal
import tracemalloc

import numpy as np

from gymkit.spec import Problem

LIMIT_MB = 40


def _limited(fn, seconds=15):
    """Stop a run that would hold the grader."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: keep running sums instead of revisiting every earlier token")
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


def reference(Q, K, V):
    Q, K, V = (np.asarray(a, dtype=float) for a in (Q, K, V))
    phi = lambda x: 1 + np.where(x > 0, x, np.exp(np.minimum(x, 0)) - 1)
    q, k = phi(Q), phi(K)
    top, bottom, out = np.zeros((K.shape[1], V.shape[1])), np.zeros(K.shape[1]), []
    for t in range(len(q)):
        top += np.outer(k[t], V[t])
        bottom += k[t]
        out.append((q[t] @ top / (q[t] @ bottom)).tolist())
    return out


def cases():
    rng = np.random.default_rng(0)
    make = lambda t, d, v: {n: np.round(rng.normal(size=(t, c)), 3).tolist() for n, c in (("Q", d), ("K", d), ("V", v))}
    return [
        {"_name": "example", "Q": [[0], [1]], "K": [[0], [2]], "V": [[4], [8]]},
        {"_name": "one token", "Q": [[1, -1]], "K": [[0, 3]], "V": [[5, 6, 7]]},
        {"_name": "six tokens", **make(6, 3, 2)},
        {"_name": "4,000 tokens", **make(4000, 6, 4)},
    ]


def call(module, args):
    big = len(args[0]) > 1000
    if big:
        tracemalloc.start()
    try:
        out = _limited(lambda: module.solve(*args))
        if big:
            peak = tracemalloc.get_traced_memory()[1] / 1e6
            assert peak < LIMIT_MB, f"your code needed {peak:.0f} MB for 4,000 tokens, the limit is {LIMIT_MB}: do not build a table with one entry per pair of tokens"
        return out
    finally:
        if big:
            tracemalloc.stop()


def build():
    return Problem(slug="fast_linear_attention", title="Causal attention in linear time", difficulty="hard",
                   summary="linear attention with running sums", params=["Q", "K", "V"],
                   reference=reference, functional_cases=cases, call=call)
```

### Hints
- In both sums $\varphi(q_t)$ does not depend on $j$. What is left if you pull it out?
- The sums for position $t$ and for position $t+1$ differ by one term.
- `np.cumsum(..., axis=0)` computes all running sums at once.

### Editorial
Pull the query out of the sums. The denominator is $\varphi(q_t)\cdot s_t$ with $s_t=\sum_{j\le t}\varphi(k_j)$. The numerator is $\varphi(q_t)^TM_t$ with $M_t=\sum_{j\le t}\varphi(k_j)v_j^T$, a matrix of size d by m. Both sums grow by one term per token.

A loop that updates $M$ and $s$ needs constant memory and time proportional to $n\,d\,m$. The version with `cumsum` stores all $n$ matrices, which is still small if $d$ and $m$ are.

Read it as a recurrent network. $M$ and $s$ are a state of fixed size that sums up the whole past, and each new token updates it. So generating text needs no cache that grows with the length. The price is that all of the past must fit into d by m numbers. Standard attention can still look up any single token exactly, and that is why linear attention is weaker when details from far back matter.

With softmax this does not work, because $e^{q\cdot k}$ is not a product of a finite vector for $q$ and one for $k$. It can only be approximated, as in the question *Replace the exponential*.

## Boss · The transformer that cannot read order
id: order_matters
difficulty: hard
minutes: 45
concepts: transformer, positional embedding, training

Each sequence has 12 tokens. Tokens 0 to 9 are filler. Token 10 and token 11 appear exactly once each. The label is 1 if token 10 comes **before** token 11, and 0 otherwise.

A colleague trained the transformer in the starter on 1,200 sequences. It has attention, a residual connection, normalization and enough parameters. Its accuracy stays at 50%, no matter how long it trains.

Find out why it can never work, and repair it. Your function gets `X_train`, `y_train` and `X_test`, trains a model, and returns one label for each of the 400 test sequences. You need 95% on each of two hidden data sets. Training and prediction together have 60 seconds on one CPU thread.

You may change everything, including the architecture. Using plain Python to look for the two tokens would solve the task too, but then you learn nothing about transformers.

### Starter
```python
import torch
import torch.nn as nn
import torch.nn.functional as F


class Encoder(nn.Module):
    def __init__(self, vocab, width=32, heads=4):
        super().__init__()
        self.embed = nn.Embedding(vocab, width)
        self.qkv = nn.Linear(width, 3 * width)
        self.out = nn.Linear(width, width)
        self.norm = nn.LayerNorm(width)
        self.head = nn.Linear(width, 2)
        self.heads = heads

    def forward(self, tokens):
        x = self.embed(tokens)
        B, T, D = x.shape
        q, k, v = self.qkv(x).view(B, T, 3, self.heads, D // self.heads).permute(2, 0, 3, 1, 4)
        scores = q @ k.transpose(-1, -2) / (D // self.heads) ** 0.5
        mixed = (scores.softmax(dim=-1) @ v).transpose(1, 2).reshape(B, T, D)
        x = self.norm(x + self.out(mixed))
        return self.head(x.mean(dim=1))


def solve(X_train, y_train, X_test):
    X, y, T = torch.tensor(X_train), torch.tensor(y_train), torch.tensor(X_test)
    torch.manual_seed(0)
    model = Encoder(vocab=12)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    for step in range(300):
        loss = F.cross_entropy(model(X), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return model(T).argmax(dim=1).tolist()
```

### Solution
```python
import torch
import torch.nn as nn
import torch.nn.functional as F


class Encoder(nn.Module):
    def __init__(self, vocab, length, width=32, heads=4):
        super().__init__()
        self.embed = nn.Embedding(vocab, width)
        self.place = nn.Parameter(torch.randn(length, width) * 0.5)
        self.qkv = nn.Linear(width, 3 * width)
        self.out = nn.Linear(width, width)
        self.norm = nn.LayerNorm(width)
        self.mlp = nn.Sequential(nn.Linear(width, 64), nn.ReLU(), nn.Linear(64, width))
        self.head = nn.Linear(width, 2)
        self.heads = heads

    def forward(self, tokens):
        x = self.embed(tokens) + self.place
        B, T, D = x.shape
        q, k, v = self.qkv(x).view(B, T, 3, self.heads, D // self.heads).permute(2, 0, 3, 1, 4)
        scores = q @ k.transpose(-1, -2) / (D // self.heads) ** 0.5
        mixed = (scores.softmax(dim=-1) @ v).transpose(1, 2).reshape(B, T, D)
        x = self.norm(x + self.out(mixed))
        x = x + self.mlp(x)
        return self.head(x.mean(dim=1))


def solve(X_train, y_train, X_test):
    X, y, T = torch.tensor(X_train), torch.tensor(y_train), torch.tensor(X_test)
    torch.manual_seed(0)
    model = Encoder(vocab=12, length=X.shape[1])
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.05)
    for step in range(500):
        rows = torch.randint(len(X), (128,))
        loss = F.cross_entropy(model(X[rows]), y[rows])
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


def _limited(fn, seconds=60):
    """Stop a run that would hold the grader."""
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


def sequences(n, seed):
    """Tokens 0 to 9 are filler. Tokens 10 and 11 appear once each, and the label says which comes first."""
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 10, size=(n, 12))
    y = rng.integers(0, 2, size=n)
    for row, label in zip(X, y):
        i, j = np.sort(rng.choice(12, 2, replace=False))
        row[[i, j]] = (10, 11) if label else (11, 10)
    return X.tolist(), y.tolist()


SEEDS = {"data set 1": 1, "data set 2": 6}


def cases():
    out = []
    for name, seed in SEEDS.items():
        X, y = sequences(1200, seed)
        out.append({"_name": name, "X_train": X, "y_train": y, "X_test": sequences(400, seed + 100)[0]})
    return out


def compare(got, want, case):
    truth = sequences(400, SEEDS[case["_name"]] + 100)[1]
    got = got.tolist() if hasattr(got, "tolist") else got
    assert isinstance(got, (list, tuple)) and len(got) == len(truth), f"return one label per test sequence, {len(truth)} in total"
    accuracy = sum(int(a) == b for a, b in zip(got, truth)) / len(truth)
    print(f"{case['_name']}: accuracy {accuracy:.1%}")
    assert accuracy >= NEED, f"accuracy on hidden sequences is {accuracy:.1%}, need at least {NEED:.0%}"


def reference(X_train, y_train, X_test):
    return f"any labels with accuracy of at least {NEED:.0%}"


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
    return Problem(slug="order_matters", title="Boss · The transformer that cannot read order", difficulty="hard",
                   summary="repair and train a transformer encoder", params=["X_train", "y_train", "X_test"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- Swap the tokens 10 and 11 in a sequence. What changes in the starter's output, before any training?
- The mean over all positions and attention without positions both ignore order. Which information must you add to each token?
- `nn.Parameter(torch.randn(length, width) * 0.5)` is a learned vector for each position. Where do you add it?
- If the accuracy stops below 95%, add an MLP after attention, use mini-batches and train for more steps.

### Editorial
Attention treats its input as a set. If you permute the tokens, the outputs are permuted in the same way, and the mean over all tokens does not change at all. A sequence and its copy with 10 and 11 swapped contain the same tokens, so they get exactly the same output. They have opposite labels. No weights can solve this.

One line repairs it: `x = self.embed(tokens) + self.place`, with a learned vector for each position. Now the token 10 at position 3 differs from the token 10 at position 8.

How can one layer then find the answer? The query of token 10 can look for token 11 and copy its position. The MLP after attention compares both positions. Without the MLP the model has to do this comparison in the last linear layer, and it learns more slowly.

With about 500 steps on batches of 128, the model solves the task in a few seconds. A sum of sines, a relative bias or rotary embeddings work too. A relative bias fits this task best, since the label depends only on which of the two comes first.

Remember the test from the first hint. Permute the input and compare the outputs. It takes one minute and would have saved your colleague a day.

# Language models
boss: lora_fit
Turn text into tokens, tokens into a loss, and a frozen model into a better one.

## From text to a loss
id: tokens
difficulty: easy
minutes: 8
concepts: tokenization, cross-entropy, perplexity
summary: Follow one sentence from characters to a perplexity.

A language model never sees letters. A **tokenizer** cuts text into pieces and maps each to a number. Byte pair encoding starts from single characters and repeatedly merges the most frequent neighboring pair. Common words end up as one token, and rare ones fall apart into several, so no word is unknown.

The model then predicts each token from the ones before it. The targets are the same sequence, shifted by one.

<figure class="diagram">
<svg role="img" aria-label="The inputs start, the, cat, sat predict the targets the, cat, sat, stop." viewBox="0 0 340 134" width="520" text-anchor="middle">
<text class="d-text d-bold" x="40" y="37">input</text>
<text class="d-text d-bold" x="40" y="97">target</text>
<rect class="d-fill" x="78" y="17" width="58" height="31" rx="5"/><text class="d-text d-bold" x="107" y="37">start</text>
<rect class="d-b" x="78" y="77" width="58" height="31" rx="5"/><text class="d-text d-bold" x="107" y="97">the</text>
<path class="d-line" d="M107 49L107 75M110.0 68.7L107 75L104.0 68.7"/>
<text class="d-muted" x="107" y="126">p = 1/2</text>
<rect class="d-fill" x="142" y="17" width="58" height="31" rx="5"/><text class="d-text d-bold" x="171" y="37">the</text>
<rect class="d-b" x="142" y="77" width="58" height="31" rx="5"/><text class="d-text d-bold" x="171" y="97">cat</text>
<path class="d-line" d="M171 49L171 75M174.0 68.7L171 75L168.0 68.7"/>
<text class="d-muted" x="171" y="126">p = 1/4</text>
<rect class="d-fill" x="206" y="17" width="58" height="31" rx="5"/><text class="d-text d-bold" x="235" y="37">cat</text>
<rect class="d-b" x="206" y="77" width="58" height="31" rx="5"/><text class="d-text d-bold" x="235" y="97">sat</text>
<path class="d-line" d="M235 49L235 75M238.0 68.7L235 75L232.0 68.7"/>
<text class="d-muted" x="235" y="126">p = 1/2</text>
<rect class="d-fill" x="270" y="17" width="58" height="31" rx="5"/><text class="d-text d-bold" x="299" y="37">sat</text>
<rect class="d-b" x="270" y="77" width="58" height="31" rx="5"/><text class="d-text d-bold" x="299" y="97">stop</text>
<path class="d-line" d="M299 49L299 75M302.0 68.7L299 75L296.0 68.7"/>
<text class="d-muted" x="299" y="126">p = 1/4</text>
</svg>
<figcaption>Every position predicts the next token. The first token is never a target and the last one is never an input.</figcaption>
</figure>

For each position the loss is $-\ln p$, where $p$ is the probability of the true next token. Suppose the model gives the four targets above probabilities 1/2, 1/4, 1/2 and 1/4. In bits the losses are 1, 2, 1 and 2, on average 1.5.

**Perplexity** is ${2}^{1.5}\approx2.83$. The model is as unsure as if it picked among 2.83 equally likely tokens each time. If your loss uses the natural logarithm, compute $e^{\text{loss}}$ instead.

Two details matter in practice. Padding tokens must not count in the loss, or long and short sentences get different weights. And you average over tokens before you exponentiate, not after.

**Try it.** A new tokenizer cuts the same text into half as many tokens. The model's perplexity rises from 20 to 200. Did the model get worse?

<details><summary>Check your reasoning</summary>

You cannot conclude that. Each token now covers twice as much text, so it is harder to guess. Compare per character. The loss for the text was $n\ln20\approx3.0n$ and is now $\frac n2\ln200\approx2.65n$. For the same text, the new model is better.

</details>

## What pretraining learns
id: pretraining
difficulty: easy
minutes: 8
concepts: word embeddings, BERT, GPT
summary: Go from word vectors to models that read a whole sentence.

Labels are expensive, but text is free. Pretraining turns plain text into an exercise with known answers by hiding a part of it.

#### One vector per word

**Word2vec** slides over a text and trains a small model to predict the neighbors of each word. Words that occur in similar places get similar vectors, so "coffee" lands near "tea". Compare two vectors with the **cosine similarity**, the dot product divided by both lengths. It ignores the length, which often reflects how frequent a word is.

In a sentence of five words with a window of one word on each side, there are eight training pairs. The two outer words have one neighbor and the other three have two.

These vectors are **static**. "Bank" gets one vector for the river and the money together.

#### One vector per word and sentence

A transformer computes a new vector for every token from its whole context. There are two popular exercises to train it.

<figure class="diagram">
<svg role="img" aria-label="A causal model predicts each word from the words before it. A masked model predicts a hidden word from both sides." viewBox="0 0 340 158" width="520" text-anchor="middle">
<rect class="d-a" x="20" y="28" width="66" height="28" rx="4"/><rect class="d-a" x="92" y="28" width="66" height="28" rx="4"/><rect class="d-c" x="164" y="28" width="66" height="28" rx="4"/><rect class="d-fill" x="236" y="28" width="84" height="28" rx="4"/>
<rect class="d-a" x="20" y="104" width="66" height="28" rx="4"/><rect class="d-a" x="92" y="104" width="66" height="28" rx="4"/><rect class="d-c" x="164" y="104" width="66" height="28" rx="4"/><rect class="d-a" x="236" y="104" width="84" height="28" rx="4"/>
<text class="d-text" x="53" y="46">the</text><text class="d-text" x="125" y="46">bank</text><text class="d-text d-bold" x="197" y="46">?</text><text class="d-text" x="278" y="46">not visible</text>
<text class="d-text" x="53" y="122">the</text><text class="d-text" x="125" y="122">bank</text><text class="d-text d-bold" x="197" y="122">?</text><text class="d-text" x="278" y="122">the river</text>
<text class="d-text" x="90" y="18">causal, like GPT</text><text class="d-text" x="92" y="94">masked, like BERT</text>
</svg>
<figcaption>The causal model learns to continue a text. The masked model may use both sides, but it cannot write a text word by word.</figcaption>
</figure>

- **Causal language models** predict the next token at every position. Use them to generate text.
- **Masked language models** hide about 15% of the tokens and predict them from both sides. Use them to classify or compare texts. A few chosen tokens are left unchanged or replaced by a random word, so the model cannot rely on the mask symbol alone.
- **Encoder-decoder models** read one text and write another, for example a translation.

Afterwards you **fine-tune** the model on your task. It already knows grammar and many facts, so a few hundred labeled examples can be enough. The next lesson compares the ways to do that.

**Try it.** You want to sort support emails into five categories and have 500 examples. Which kind of model would you try first, and which vector would you feed to the classifier?

<details><summary>Check your reasoning</summary>

A masked language model is a good start, since the whole email is known and nothing has to be written. Use the mean of its token vectors, or the vector of a special class token, and train one linear layer on it. This costs little and gives you a baseline for anything larger.

</details>

## Change a large model with a few numbers
id: adapt
difficulty: easy
minutes: 8
concepts: fine-tuning, LoRA, transfer
summary: Choose what to train when labels are scarce.

You have a pretrained model and 500 labeled examples. Training all its weights may forget what the model knew and fit your 500 examples by heart. There are cheaper choices.

| Method | What is trained | When it fits |
| --- | --- | --- |
| Prompting | nothing | the task is easy to describe |
| Linear probe | one new layer | the features already separate your classes |
| LoRA | small matrices in many layers | the features need some change |
| Full fine-tuning | everything | you have a lot of data |

**LoRA** keeps a weight matrix $W$ of shape (d, m) frozen and learns an update $AB$. $A$ has shape (d, r), $B$ has shape (r, m), and $r$ is small.

<figure class="diagram">
<svg role="img" aria-label="A large frozen matrix W plus the product of a narrow matrix A and a flat matrix B." viewBox="0 0 340 142" width="520" text-anchor="middle">
<rect class="d-fill" x="20" y="20" width="96" height="96" rx="5"/>
<text class="d-text d-bold" x="68" y="72">W</text>
<text class="d-muted" x="68" y="134">frozen, d by m</text>
<text class="d-text" x="140" y="73">+</text>
<rect class="d-b" x="168" y="20" width="16" height="96" rx="3"/>
<text class="d-text d-bold" x="176" y="72">A</text>
<text class="d-muted" x="176" y="134">d by r</text>
<rect class="d-b" x="200" y="20" width="96" height="16" rx="3"/>
<text class="d-text d-bold" x="248" y="32.5">B</text>
<text class="d-muted" x="248" y="52">r by m</text>
<text class="d-muted" x="262" y="100">trained</text>
</svg>
<figcaption>Every column of the update is a mix of the r columns of A, so its rank is at most r.</figcaption>
</figure>

For $d=m=768$ and $r=8$, the full matrix has 589,824 numbers and the update has ${8}\cdot(768+768)=12{,}288$, about 2%. One factor starts at zero, so at the first step the model behaves exactly like the original.

**Try it.** Both factors start at zero. Why does this model never learn anything through the adapter?

<details><summary>Check your reasoning</summary>

The gradient of $A$ is a product that contains $B$, and the gradient of $B$ contains $A$. If both are zero, both gradients are zero forever. With one random factor, the zero factor gets a gradient at the first step, and then both can move.

</details>

What is the best update of rank $r$? It is not always the one closest to the best full update. What counts is the error of the **predictions**, so directions in which the inputs vary a lot matter more. The boss of this topic makes this precise.

## Embedding rows
id: check_5
difficulty: easy
minutes: 2
concepts: embedding

A vocabulary has 32 tokens and embeddings have width 12. How many numbers does the embedding table hold?

### Answer
- 384

### Hints
- Each token has one row.

### Explanation
${3}2\cdot12=384$. Looking up a token means reading one of the 32 rows, so the text length does not matter.

## From raw text to a loss
id: build_tokens
difficulty: easy
minutes: 4
concepts: language model, training data

Put the steps for one training batch of a causal language model in order.
### Order
1. Split the text into tokens and map them to numbers
2. Pad the sequences of the batch to the same length
3. Use all tokens but the last as input, and all but the first as targets
4. Run the model with a causal mask
5. Compute the cross-entropy at every position
6. Average over the positions whose target is a real token
### Hints
- You can pad only after you know the number of tokens. What must happen before the average?
### Explanation
Padding works on token counts, so tokenization comes first. The shift gives each position the next token as its target. The mean runs over real targets only. If padding counts, the model is rewarded for predicting padding, which is easy, and the loss looks better than it is.

## Score a text longer than the context
id: long_text
difficulty: medium
minutes: 3
concepts: perplexity, sliding window

A language model reads at most 128 tokens. You want its loss on a text of 1,000 tokens. The first window covers tokens 1 to 128 and scores all of them except the first. Each further window moves on by 64 tokens and scores only its last 64, so that every token has enough context. The last window may be shorter. How many windows do you need?

### Answer
- 015

### Hints
- How many tokens are covered after the first window, and how many does each further one add?

### Explanation
The first window covers 128 tokens and each further one adds 64. The remaining 872 need ${8}72/64\approx13.6$, so 14 more windows, 15 in total. Windows without overlap would need only 8, but the first tokens of each would be predicted with almost no context. The reported perplexity would then be too high.

## Train on top of 4-bit weights
id: qlora_memory
difficulty: medium
minutes: 3
concepts: LoRA, quantization, memory

A frozen 2048 by 2048 layer is stored with 4 bits per weight. You train a LoRA adapter of rank 8 on it, in 32-bit numbers and with Adam. How much memory do the adapter's weights, its gradients and Adam's two running averages need together, as a percentage of the frozen layer?

### Answer
- 025

### Hints
- Compute the bytes of the frozen layer. Then count the numbers in the adapter and how many copies of each you store.

### Explanation
The frozen layer takes ${2}048^2/2$ bytes, which is 2 MiB. The adapter has ${8}\cdot(2048+2048)=32{,}768$ numbers. With four copies of 4 bytes each, that makes 512 KiB, or 25%. The adapter has under 1% as many numbers as the layer, so storage per number matters. Training the full layer in 32 bits would need 64 MiB.

## What the student gets wrong
id: teacher_student
difficulty: medium
minutes: 3
concepts: KL divergence, distillation

For the next token, a teacher model gives four words the probabilities 1/2, 1/4, 1/8 and 1/8. A student gives them 1/8, 1/8, 1/4 and 1/2. Give 1,000 times the KL divergence $\sum_ip_i\log_2\frac{p_i}{q_i}$ from the teacher $p$ to the student $q$, in bits.

### Answer
- 875

### Hints
- All ratios are powers of 2. Some of the logarithms are negative.

### Explanation
The logarithms are 2, 1, −1 and −2. Weighted with the teacher's probabilities they give ${1}+0.25-0.125-0.25=0.875$ bits, so the answer is 875. The teacher's entropy is 1.75 bits. A student trained on its samples therefore has a loss of 2.625 bits, and only the 0.875 can be trained away.

## Choose the next token
id: decoding
difficulty: medium
minutes: 8
concepts: sampling, beam search, KL divergence
summary: Turn next-token probabilities into text, and compare two models token by token.

A language model gives you probabilities. Writing a text means choosing, again and again.

#### Search for a likely text

**Greedy** decoding takes the most likely token each time. It can regret that later. Suppose A has probability 0.6 and its best continuation 0.3, while B has 0.4 and is followed by a token with 0.9. Greedy ends with ${0}.6\cdot0.3=0.18$ and misses ${0}.4\cdot0.9=0.36$.

**Beam search** keeps the best few beginnings instead of one. It adds log probabilities, because the product of many small numbers becomes 0 on a computer. Every extra token lowers the sum, so longer texts lose. Dividing by the number of tokens corrects this.

#### Draw a varied text

For a story you want variety, so you sample. Two settings control how risky that is. A **temperature** $T$ divides the logits before the softmax, which raises each probability to the power ${1}/T$ and rescales. **Nucleus sampling** keeps the smallest set of top tokens that reaches a total of $p$ and rescales it.

<figure class="diagram">
<svg role="img" aria-label="Probabilities 0.6, 0.3, 0.1. Temperature one half gives 0.78, 0.20, 0.02. A nucleus of 0.8 gives 0.67, 0.33 and 0." viewBox="0 0 340 158" width="520" text-anchor="middle">
<path class="d-line" d="M14 124H326"/>
<rect class="d-a" x="22" y="64" width="24" height="60"/><rect class="d-a" x="50" y="94" width="24" height="30"/><rect class="d-a" x="78" y="114" width="24" height="10"/>
<rect class="d-c" x="130" y="46" width="24" height="78"/><rect class="d-c" x="158" y="104" width="24" height="20"/><rect class="d-c" x="186" y="122" width="24" height="2"/>
<rect class="d-b" x="238" y="57" width="24" height="67"/><rect class="d-b" x="266" y="91" width="24" height="33"/>
<text class="d-text" x="34" y="58">.60</text><text class="d-text" x="62" y="88">.30</text><text class="d-text" x="90" y="108">.10</text>
<text class="d-text" x="142" y="40">.78</text><text class="d-text" x="170" y="98">.20</text><text class="d-text" x="198" y="116">.02</text>
<text class="d-text" x="250" y="51">.67</text><text class="d-text" x="278" y="85">.33</text><text class="d-text" x="306" y="118">0</text>
<text class="d-text" x="62" y="144">model</text><text class="d-text" x="170" y="144">T = 0.5</text><text class="d-text" x="278" y="144">p = 0.8</text>
</svg>
<figcaption>A low temperature favors the leader but keeps every token. The nucleus removes the tail completely.</figcaption>
</figure>

#### Compare two models

A small **student** learns from a large **teacher** by matching its probabilities. The **KL divergence** measures the gap:

$$\text{KL}(p\,\|\,q)=\sum_ip_i\log\frac{p_i}{q_i}$$

For the teacher $p=(\frac12,\frac12)$ and the student $q=(\frac14,\frac34)$ it is 0.208 bits. With the roles swapped it is 0.189, so the order matters. The first form punishes a student that gives almost no probability to something the teacher does say.

A student can also save time. In **speculative decoding** it proposes a few tokens, and the large model checks them all in one pass. It keeps them up to the first one it rejects.

#### Learn from preferences

People find it easier to compare two answers than to grade one. A **reward model** gives each answer a score $r$ and says that A is preferred to B with probability $\sigma(r_A-r_B)$, where $\sigma$ is the sigmoid. The odds are $e^{r_A-r_B}$, so score differences add and odds multiply. **DPO** skips the reward model. It raises the log probability of preferred answers and lowers that of rejected ones, both compared with the original model.

**Try it.** A draft model proposes two tokens. Each is accepted with probability 0.8, given that the one before it was. How many accepted tokens do you expect?

<details><summary>Check your reasoning</summary>

The first is accepted with probability 0.8, and the second only if both are, with ${0}.8^2=0.64$. The expected number is the sum, 1.44. A longer draft helps less and less.

</details>

## Filter the next token
id: nucleus_filter
difficulty: medium
minutes: 8
concepts: sampling, softmax

`logits` holds one score per token. Nucleus sampling keeps the smallest number of most likely tokens whose total probability is at least `p`. The others get probability 0, and the kept ones are rescaled to sum to 1. Return the new probabilities in the original token order. If two tokens are equally likely, the one with the lower index comes first. `p` is above 0 and at most 1. Use NumPy or PyTorch.

For probabilities 0.5, 0.3 and 0.2 and `p=0.6`, the first token is not enough, so two are kept. Return `[0.625, 0.375, 0]`.

### Starter
```python
import numpy as np

def solve(logits, p):
    pass
```

### Solution
```python
import numpy as np

def solve(logits, p):
    z = np.array(logits, dtype=float)
    q = np.exp(z - z.max())
    q /= q.sum()
    order = np.argsort(-q, kind="stable")
    before = np.cumsum(q[order]) - q[order]
    kept = order[before < p]
    out = np.zeros_like(q)
    out[kept] = q[kept] / q[kept].sum()
    return out.tolist()
```

### Tests
```python
solve([-0.6931471805599453, -1.2039728043259361, -1.6094379124341003], 0.6) == [0.625, 0.375, 0]
solve([0, 3, 1, 2], 0.7) == [0.0, 0.7310585786300049, 0.0, 0.2689414213699951]
solve([1, 1, 1, 1], 0.4) == [0.5, 0.5, 0, 0]
solve([2, 900, 1], 0.3) == [0, 1, 0]
solve([-1, 0.5, 0.2, 0.4, -3], 0.95) == [0.07777860593029372, 0.3485795281039287, 0.25823406577602537, 0.3154078001897521, 0.0]
solve([5], 0.5) == [1]
```

### Hints
- Sort the probabilities from high to low. A token is kept if the tokens before it have not yet reached `p`.

### Editorial
After sorting, compute for each token the total probability of all tokens **before** it. The token is needed exactly when this total is still below `p`. That keeps the token which crosses the limit, and always at least one. Testing whether the total including the token is at most `p` drops the crossing token, and in the example it would keep only the first.

Finally write the kept values back to their original places. Subtracting the largest score before the exponential avoids an overflow for large scores and leaves the softmax unchanged.

```python
import numpy as np

def solve(logits, p):
    z = np.array(logits, dtype=float)
    q = np.exp(z - z.max())
    q /= q.sum()
    order = np.argsort(-q, kind="stable")
    before = np.cumsum(q[order]) - q[order]
    kept = order[before < p]
    out = np.zeros_like(q)
    out[kept] = q[kept] / q[kept].sum()
    return out.tolist()
```

## One merge
id: bpe_symbols
difficulty: medium
minutes: 3
concepts: byte pair encoding

A corpus holds the words `banana` and `bandana`, split into letters. You merge the most frequent adjacent pair everywhere. How many symbols long are the two words together afterwards? Count repeated symbols every time.

### Answer
- 009

### Hints
- Count pairs inside words only.

### Explanation
The pair `an` appears twice in each word, more often than `na` (3 times) and `ba` (2). After merging you have `b an an a` and `b an d an a`, 4 + 5 = 9 symbols instead of 13. Every merge shortens the text and adds one token to the vocabulary.

## Sample from the nucleus
id: top_p
difficulty: medium
minutes: 3
concepts: nucleus sampling

The next token has probabilities 0.40, 0.25, 0.15, 0.12 and 0.08. Nucleus sampling keeps the smallest set of most likely tokens whose total reaches 0.75 and rescales it to sum to 1. What is the new probability of the first token, in percent?

### Answer
- 050

### Hints
- Add from the top until you reach 0.75.

### Explanation
Two tokens reach 0.65 and three reach 0.80, so three are kept. The first now has ${0}.40/0.80=50\%$. For a confident model the same setting may keep a single token, which is the advantage over a fixed top-k.

## Which tokens should teach?
id: prompt_loss
difficulty: medium
minutes: 3
concepts: instruction tuning

You fine-tune a causal language model on pairs of question and answer. Only the quality of the answers matters. What do you do with the question tokens?

### Choices
- [ ] Remove them from the input
- [x] Keep them in the input and leave them out of the loss
- [ ] Leave them out of the input and keep them in the loss
- [ ] Give them a causal mask of their own
- [ ] Replace them with padding

### Hints
- The model must read the question, but does it need to write it?

### Explanation
The answer depends on the question, so the question stays in the input. Its tokens are given at test time, and training on them spends capacity on writing questions. Set their labels to −100, the value that PyTorch's cross-entropy ignores by default.

## Two models, each infinitely wrong
id: averaged_models
difficulty: medium
minutes: 3
concepts: perplexity, model averaging

Four true tokens get the probabilities 3/4, 1/8, 1/8 and 0 from model A. Model B gives them 1/4, 3/8, 0 and 1/16. You average the two probabilities of each token. What is the perplexity on these four tokens?

### Answer
- 008

### Hints
- Average first. All four results are powers of 2.

### Explanation
The averages are 1/2, 1/4, 1/16 and 1/32. That is 1, 2, 4 and 5 bits, with mean 3, so the perplexity is ${2}^3=8$. Each model alone gives one true token probability 0 and has infinite perplexity. The average only fails where both models do.

## Score a stutter
id: stutter_bleu
difficulty: medium
minutes: 3
concepts: BLEU, clipped n-grams

The reference is `the cat sat on the mat`. A system writes `the cat the cat sat the mat the on`. BLEU counts each word and each pair of neighboring words at most as often as it occurs in the reference. What is the geometric mean of the clipped precisions for single words and for pairs, in percent?

### Answer
- 050

### Hints
- The output has 9 words and 8 pairs. One pair occurs twice in it.

### Explanation
Of the words, `the` counts twice instead of four times and `cat` once instead of twice. With `sat`, `mat` and `on` that makes 6 of 9. Of the pairs, `the cat` counts once, and `cat sat` and `the mat` match too, 3 of 8. The geometric mean is $\sqrt{\frac69\cdot\frac38}=\frac12$, or 50%. Every word of the reference is there, and the pairs reveal that the order is wrong.

## Two comparisons imply a third
id: preference_chain
difficulty: medium
minutes: 3
concepts: reward models, odds

A reward model says that people prefer answer X to answer Y with probability $\sigma(r_X-r_Y)$, where $\sigma$ is the sigmoid. It prefers A to B in 75% of cases and B to C in 75%. How often does it prefer A to C, in percent?

### Answer
- 090

### Hints
- Which quantity adds up along the chain, and which one multiplies?

### Explanation
A probability of 75% means odds of 3 to 1 and a reward difference of $\ln3$. Differences add, so A and C differ by ${2}\ln3=\ln9$. The odds are 9 to 1, which is 90%. The model therefore cannot represent preferences that run in a circle, although groups of people can have them.

## Almost no loss after one epoch
id: too_good
difficulty: medium
minutes: 3
concepts: causal mask, debugging

A small transformer reaches a next-token loss near zero after one epoch, on validation data too. Its generated text is nonsense. What is the most likely cause?

### Choices
- [ ] The learning rate is too low
- [ ] The model has too few layers
- [ ] The vocabulary is too small
- [x] The causal mask is missing, so each position can see its target
- [ ] Dropout is too strong

### Hints
- During training, where could the model find the answer?

### Explanation
Without the mask, position $t$ can read token $t+1$ from the input and copy it. When generating, that token does not exist yet. Validation loss does not help, because it has the same leak. Test a mask by changing the last token and checking that earlier outputs stay the same.

## The first step of an adapter
id: lora_first_step
difficulty: medium
minutes: 3
concepts: LoRA, backpropagation

A LoRA adapter adds $BAx$ to a frozen layer. At the start $A=(1,2)$ is one row and $B=(0,0)^T$ is one column. For the input $x=(3,1)^T$, the gradient of the loss with respect to the layer's output is $(2,-1)^T$. You take one step of gradient descent with learning rate 0.1 on both matrices. By how much does this change the first output for the new input $(4,3)^T$? Give the absolute value.

### Answer
- 010

### Hints
- Which of the two matrices has a zero gradient at the start?

### Explanation
The gradient of $A$ contains the factor $B=0$, so $A$ stays. The gradient of $B$ is the output gradient times $Ax=5$, which is $(10,-5)^T$. After the step $B=(-1,0.5)^T$. For the new input $Ax=10$, so the outputs change by −10 and 5, and the answer is 10. If both matrices started at zero, neither would ever move.

## Accuracy you get for free
id: copy_model
difficulty: medium
minutes: 3
concepts: masked language modeling

BERT is scored on selected tokens. Of these, 80% are replaced by a mask symbol, 10% by a different random word, and 10% stay as they are. A model copies every word it can see and guesses only at mask symbols. It is right on 58% of all selected tokens. On what percentage of the mask symbols is it right?

### Answer
- 060

### Hints
- What does copying earn on the unchanged tokens, and what on the random ones?

### Explanation
Copying is always right on the 10% unchanged tokens and always wrong on the 10% random ones. The other 48 points come from the mask symbols, which are 80% of the total, so the model is right on ${4}8/80=60\%$ of them. The random words exist to punish such copying.

## Save some probability
id: discount_bigram
difficulty: medium
minutes: 3
concepts: bigram model, absolute discounting

In a corpus, `the` occurs 10 times, followed by four different words. One of them is `cat`, with 3 occurrences. Absolute discounting subtracts 0.5 from the count of each word seen after `the`. It shares the freed probability among all words in proportion to their overall frequency, which is 5% for `cat`. What is the probability of `cat` after `the`, in percent?

### Answer
- 026

### Hints
- `cat` receives two parts. One comes from its own discounted count, the other from the freed probability.

### Explanation
The discounted count gives ${2}.5/10=25\%$. Four words gave up 0.5 each, so ${2}/10=20\%$ is free, and `cat` receives 5% of that, one more point. The total is 26%. A word that never followed `the` still gets a fifth of its overall frequency, so rare but sensible pairs are not ruled out.

## Short or long?
id: beam_length
difficulty: medium
minutes: 3
concepts: beam search, length normalization

A beam search finds a sentence of 4 tokens with log probability −6 and one of 8 tokens with −10. By how much is the mean log probability per token of the better one higher? Give 100 times the difference.

### Answer
- 025

### Hints
- Divide each total by its length.

### Explanation
The means are −1.5 and −1.25, so the longer sentence wins by 0.25 and the answer is 25. The totals prefer the shorter one, because every extra token lowers the sum. Search without normalization tends to stop too early.

## How many examples fit?
id: few_shot_budget
difficulty: medium
minutes: 3
concepts: context length, tokenization

A prompt has room for 4,000 tokens. The instructions take 340. The question and space for its answer take 660 tokens in English, and each solved example takes 120. In Burmese, the tokenizer needs 2.5 times as many tokens for the question, the answer and the examples. The instructions stay in English. How many fewer solved examples fit?

### Answer
- 019

### Hints
- Subtract the fixed parts first, separately for each language. Only whole examples count.

### Explanation
In English ${3}{,}000$ tokens remain, enough for 25 examples. In Burmese the question and answer take 1,650, which leaves 2,010. At 300 tokens each, 6 examples fit. The difference is 19. The number falls by a factor of 4, more than the 2.5 of the tokenizer, because the question eats into the same space.

## Train a tokenizer
id: bpe_train
difficulty: medium
minutes: 12
concepts: byte pair encoding

Train byte pair encoding on a list of words. Start with every word split into characters. In each round, count all neighboring pairs of symbols over all words and merge the most frequent pair everywhere. In a tie, take the pair that comes first alphabetically, comparing the first symbol and then the second. In a word, merge from left to right, and a symbol can take part in one merge per round.

Do `merges` rounds, or stop when no word has two symbols. Return `[pairs, words]`, the merged pairs in order and the final words as lists of symbols.

For `words=["aba","ab"]` and `merges=1`, the pair (a, b) occurs twice. Return `[[["a","b"]], [["ab","a"],["ab"]]]`.

### Starter
```python
def solve(words, merges):
    pass
```

### Solution
```python
from collections import Counter

def solve(words, merges):
    words = [list(w) for w in words]
    pairs = []
    for _ in range(merges):
        counts = Counter(p for w in words for p in zip(w, w[1:]))
        if not counts:
            break
        best = min(counts, key=lambda p: (-counts[p], p))
        pairs.append(list(best))
        for n, w in enumerate(words):
            out, i = [], 0
            while i < len(w):
                if tuple(w[i:i + 2]) == best:
                    out.append(w[i] + w[i + 1])
                    i += 2
                else:
                    out.append(w[i])
                    i += 1
            words[n] = out
    return [pairs, words]
```

### Tests
```python
solve(["aba","ab"],1) == [[["a","b"]],[["ab","a"],["ab"]]]
solve(["aaaa","aaa"],1) == [[["a","a"]],[["aa","aa"],["aa","a"]]]
solve(["low","lower","lowest"],3) == [[['l', 'o'], ['lo', 'w'], ['low', 'e']], [['low'], ['lowe', 'r'], ['lowe', 's', 't']]]
solve(["ab"],5) == [[["a","b"]],[["ab"]]]
solve(["ba","ab"],1) == [[["a","b"]],[["b","a"],["ab"]]]
solve([],2) == [[],[]]
solve(["banana","bandana","ban"],4) == [[['a', 'n'], ['b', 'an'], ['an', 'a'], ['ban', 'ana']], [['banana'], ['ban', 'd', 'ana'], ['ban']]]
```

### Hints
- `zip(w, w[1:])` lists the neighboring pairs of a word.
- Sort key for the best pair: high count first, then the pair itself.
- Walk through a word with an index that moves by 2 after a merge.

### Editorial
Every round has two parts. Count pairs across all words, then rewrite each word. The key `(-count, pair)` handles the tie rule.

The merge needs care with repeated letters. In `aaa` the pair (a, a) occurs twice, but only one merge fits, and the result is `aa a`. An index that jumps by 2 after a merge gets this right. Replacing text in a joined string does not, because `["ab","c"]` and `["a","bc"]` look the same once they are joined.

Real tokenizers store each distinct word once with its count, and update only the pairs that changed.

```python
from collections import Counter

def solve(words, merges):
    words = [list(w) for w in words]
    pairs = []
    for _ in range(merges):
        counts = Counter(p for w in words for p in zip(w, w[1:]))
        if not counts:
            break
        best = min(counts, key=lambda p: (-counts[p], p))
        pairs.append(list(best))
        for n, w in enumerate(words):
            out, i = [], 0
            while i < len(w):
                if tuple(w[i:i + 2]) == best:
                    out.append(w[i] + w[i + 1])
                    i += 2
                else:
                    out.append(w[i])
                    i += 1
            words[n] = out
    return [pairs, words]
```

## Perplexity of a padded batch
id: token_perplexity
difficulty: medium
minutes: 8
concepts: perplexity, padding

`prob` holds one row per sentence, with the probability the model gave to each true token. `mask` has the same shape, with 1 for real tokens and 0 for padding. Return the perplexity over all real tokens of the batch, which is $e$ to the power of the mean of $-\ln p$. At least one token is real, and the probabilities of real tokens are positive.

For `prob=[[0.5,0.125],[0.25,0]]` and `mask=[[1,1],[1,0]]`, the product of the three probabilities is 1/64. Return `4`.

### Starter
```python
def solve(prob, mask):
    pass
```

### Solution
```python
import math

def solve(prob, mask):
    losses = [-math.log(p) for row, flags in zip(prob, mask) for p, m in zip(row, flags) if m]
    return math.exp(sum(losses) / len(losses))
```

### Tests
```python
solve([[0.5,0.125],[0.25,0]],[[1,1],[1,0]]) == 4
solve([[1]],[[1]]) == 1
solve([[0.5,0,0],[0.125,0.125,0.125]],[[1,0,0],[1,1,1]]) == 5.656854249492379
solve([[0.01,0.1],[0.9,0.8]],[[1,0],[1,1]]) == 5.17872084325643
```

### Hints
- Average over tokens, not over sentences.
- Which probabilities may you not take the logarithm of?

### Editorial
Collect the losses of all real tokens in one list, average them, and exponentiate once. Averaging per sentence first gives the single token of a short sentence as much weight as a whole long sentence. The third test shows the difference, 5.66 against 4.

Padding can carry a probability of 0, and $\ln0$ raises an error. So filter by the mask before you take the logarithm, instead of multiplying by the mask afterward.

```python
import math

def solve(prob, mask):
    losses = [-math.log(p) for row, flags in zip(prob, mask) for p, m in zip(row, flags) if m]
    return math.exp(sum(losses) / len(losses))
```

## Run a layer with an adapter
id: adapter_update
difficulty: medium
minutes: 8
concepts: LoRA

A frozen layer computes `x @ W` for a batch of rows `x`. An adapter adds the update `scale * A @ B` to the weights, where `A` has shape (d, r) and `B` has shape (r, m). Return the output of the adapted layer without building the full update matrix. Use NumPy.

For `x=[[1,2]]`, `W=[[1],[1]]`, `A=[[1],[0]]`, `B=[[4]]` and `scale=0.5`, the frozen layer gives 3 and the adapter adds ${0}.5\cdot1\cdot4=2$. Return `[[5]]`.

### Starter
```python
import numpy as np

def solve(x, W, A, B, scale):
    pass
```

### Solution
```python
import numpy as np

def solve(x, W, A, B, scale):
    x, W, A, B = (np.asarray(a, dtype=float) for a in (x, W, A, B))
    return (x @ W + scale * (x @ A) @ B).tolist()
```

### Tests
```python
solve([[1,2]],[[1],[1]],[[1],[0]],[[4]],0.5) == [[5]]
solve([[1,2],[3,4]],[[1,0],[0,1]],[[0],[0]],[[5,5]],1) == [[1,2],[3,4]]
solve([[1,0,2]],[[1,2],[0,1],[1,1]],[[1,0],[0,1],[1,1]],[[1,-1],[2,0]],2) == [[17.0, -2.0]]
solve([[2],[0]],[[3,4]],[[1]],[[1,-1]],0) == [[6,8],[0,0]]
```

### Hints
- Matrix products can be bracketed in any way. Which order keeps the matrices small?

### Editorial
`(x @ A) @ B` first shrinks each row to $r$ numbers and then expands it again. For d = m = 4,096 and r = 8, that takes about 65,000 multiplications per row. Building `A @ B` first costs 134 million once and stores a second matrix as large as `W`.

If one factor is zero, the layer behaves like the frozen one, as in the second test. For deployment you can still add `scale * A @ B` to `W` once, and then the adapter costs nothing at run time.

```python
import numpy as np

def solve(x, W, A, B, scale):
    x, W, A, B = (np.asarray(a, dtype=float) for a in (x, W, A, B))
    return (x @ W + scale * (x @ A) @ B).tolist()
```

## Compare two tokenizers
id: fair_perplexity
difficulty: hard
minutes: 3
concepts: perplexity, bits per character

Model A cuts text into tokens of 5 characters on average and has a perplexity of 64 per token. Model B uses tokens of 3 characters and has a perplexity of 16. Which model needs fewer bits for a text of 120 characters, and how many fewer? Enter the difference.

### Answer
- 016

### Hints
- Convert each perplexity to bits per token. Then count tokens.

### Explanation
Model A needs $\log_264=6$ bits for each of 24 tokens, 144 bits. Model B needs 4 bits for each of 40 tokens, 160 bits. Model A is better by 16 bits, although its perplexity is four times as high. Perplexities per token can only be compared between models that share a tokenizer.

## How sure may the model get?
id: smoothed_gap
difficulty: hard
minutes: 5
concepts: label smoothing, cross-entropy

With label smoothing, the target is 90% of the one-hot vector plus 10% of a uniform distribution over all five classes. A model minimizes the cross-entropy to this target exactly. How many times as likely as any single wrong class does it make the correct one?

### Answer
- 046

### Hints
- Which distribution minimizes the cross-entropy to a given target?

### Explanation
The minimum is reached when the model's distribution equals the target. The correct class has ${0}.9+0.02=0.92$ and each wrong class 0.02, a ratio of 46. The best logit gap is therefore $\ln46\approx3.8$. Without smoothing the ideal gap is infinite, and the logits keep growing as long as you train.

## Corpus perplexity
id: drill_5_15
difficulty: hard
minutes: 5
concepts: perplexity, token weights

A sentence of 2 tokens has a mean loss of 1 bit, and a sentence of 6 tokens has a mean loss of 5 bits. What is the perplexity of the whole corpus?

### Answer
- 016

### Hints
- Average over tokens, not over sentences.

### Explanation
The total is ${2}\cdot1+6\cdot5=32$ bits over 8 tokens, a mean of 4 bits and a perplexity of 16. Averaging the sentence losses gives 3 bits and 8. Averaging the perplexities, 2 and 32, gives 17.

## Did tuning help the right answer?
id: preference_margin
difficulty: hard
minutes: 5
concepts: DPO, sigmoid gradients

DPO trains on a preferred answer $w$ and a rejected answer $l$. The loss is $-\ln\sigma(m)$ with $m=\beta(\Delta_w-\Delta_l)$, where $\Delta$ is the log probability of an answer minus its log probability under the original model. Now $w$ has log probability −12, originally −10. For $l$ it is −15, originally −14. Let $\beta=\ln3$. Give 100 times $|dL/dm|$.

### Answer
- 075

### Hints
- Compute both changes with their signs. The derivative of $-\ln\sigma(m)$ is $\sigma(m)-1$.

### Explanation
The changes are $\Delta_w=-2$ and $\Delta_l=-1$, so $m=-\ln3$ and $\sigma(m)=\frac{1}{1+3}=\frac14$. The derivative has absolute value $\frac34$, and the answer is 75. The preferred answer is still the more likely one, −12 against −15. The loss is large anyway, because tuning has lowered it more than the rejected one.

## Decoding temperature
id: drill_5_17
difficulty: hard
minutes: 5
concepts: temperature

Two tokens have logits that differ by $\ln2$. You divide the logits by a temperature of 0.5. What is the probability of the more likely token, in percent?

### Answer
- 080

### Hints
- What happens to the odds?

### Explanation
Dividing by 0.5 doubles the gap to ${2}\ln2=\ln4$. The odds go from 2 to 4, and the probability from 67% to 80%. In general the odds are raised to the power ${1}/T$.

## Guess three tokens ahead
id: speculative
difficulty: hard
minutes: 6
concepts: speculative decoding

A small model proposes three tokens. A large model checks them in order and stops at the first rejection. Each token is accepted with probability 0.5, given that all earlier ones were. Give 1,000 times the expected number of accepted tokens.

### Answer
- 875

### Hints
- The second token counts only if the first was accepted too.

### Explanation
The first token is accepted with probability 0.5, the first two with 0.25 and all three with 0.125. The sum is 0.875, so the answer is 875. Proposing more tokens would never get it above 1. A better small model helps more than a longer guess.

## Pack three documents
id: transfer_5_18
difficulty: hard
minutes: 6
concepts: packing, causal mask

You pack documents of 4, 5 and 6 tokens into one sequence to avoid padding. How many cells of the usual causal mask must you also block so that no document sees another?

### Answer
- 074

### Hints
- For each document, count the pairs with all earlier ones.

### Explanation
The second document must not see the first, ${5}\cdot4=20$ cells. The third must not see the first two, ${6}\cdot9=54$ cells. Together that is 74 of the 120 cells that the causal mask allows.

## Translate under a budget
id: finale_5_19
difficulty: hard
minutes: 6
concepts: beam search

A beam search keeps three beams and runs six steps. At the first step there is only one beam. Each beam proposes five tokens per step, and a rule blocks two of them. How many candidates are scored in total?

### Answer
- 048

### Hints
- Add up the active beams over all steps.

### Explanation
One beam at the first step and three at each of the other five make 16 beam steps. Each has 3 allowed tokens, so 48 candidates are scored. An exhaustive search over the same tokens would end with ${3}^6=729$ sentences.

## Beam search that knows when to stop
id: beam_search
difficulty: hard
minutes: 30
concepts: beam search, length normalization

A language model is reduced to a table here. `logp[a][b]` is the log probability that token `b` follows token `a`. Find a good sentence from token `start` to token `end` with beam search.

Keep a list of live hypotheses. At the beginning it holds only `[start]`, with score 0. Repeat at most `max_len` times:

1. Extend every live hypothesis by every token. The score grows by the log probability of the new token.
2. Keep the `beam` best extensions by total score. In a tie, keep the one that was created first, going through the hypotheses in order and through the tokens from 0 up.
3. Extensions that end with `end` are finished and leave the live list. The others are live in the next round. Stop when none are left.

At the end, compare all finished hypotheses and those still live after `max_len` rounds. Pick the one with the highest score **divided by its number of added tokens**. Return `[tokens, normalized score]`, with `start` in the list of tokens.

The starter is greedy search. In the first test it takes a token with probability 0.50 and then finds no good way to go on. The path that starts with 0.48 reaches the end at once with 0.94.

### Starter
```python
def solve(logp, start, end, beam, max_len):
    # Greedy search: always take the most likely next token.
    tokens, score = [start], 0.0
    while tokens[-1] != end and len(tokens) <= max_len:
        row = logp[tokens[-1]]
        best = max(range(len(row)), key=row.__getitem__)
        tokens.append(best)
        score += row[best]
    return [tokens, score / (len(tokens) - 1)]
```

### Solution
```python
def solve(logp, start, end, beam, max_len):
    live, done = [([start], 0.0)], []
    for step in range(max_len):
        grown = [(tokens + [t], score + p)
                 for tokens, score in live for t, p in enumerate(logp[tokens[-1]])]
        grown.sort(key=lambda h: -h[1])
        grown = grown[:beam]
        done += [h for h in grown if h[0][-1] == end]
        live = [h for h in grown if h[0][-1] != end]
        if not live:
            break
    done += live
    tokens, score = max(done, key=lambda h: h[1] / (len(h[0]) - 1))
    return [tokens, score / (len(tokens) - 1)]
```

### Files
```python file=problem.py
import math
import random

from gymkit.spec import Problem


def reference(logp, start, end, beam, max_len):
    live, done = [([start], 0.0)], []
    for _ in range(max_len):
        grown = sorted(((t + [n], s + p) for t, s in live for n, p in enumerate(logp[t[-1]])), key=lambda h: -h[1])[:beam]
        done += [h for h in grown if h[0][-1] == end]
        live = [h for h in grown if h[0][-1] != end]
    tokens, score = max(done + live, key=lambda h: h[1] / (len(h[0]) - 1))
    return [tokens, score / (len(tokens) - 1)]


def table(rows):
    return [[round(math.log(p), 6) for p in row] for row in rows]


def cases():
    # Token 0 starts, token 1 ends. Greedy takes 2 first and regrets it.
    trap = table([[0.01, 0.01, 0.5, 0.48], [0.25, 0.25, 0.25, 0.25], [0.3, 0.25, 0.2, 0.25], [0.02, 0.94, 0.02, 0.02]])
    long = table([[0.01, 0.39, 0.6 - 0.01, 0.01], [0.25, 0.25, 0.25, 0.25], [0.02, 0.05, 0.03, 0.9], [0.02, 0.9, 0.04, 0.04]])
    rng = random.Random(3)
    def rand(n):
        rows = [[rng.random() ** 3 + 0.01 for _ in range(n)] for _ in range(n)]
        return table([[v / sum(r) for v in r] for r in rows])
    return [
        {"_name": "greedy falls into the trap", "logp": trap, "start": 0, "end": 1, "beam": 2, "max_len": 4},
        {"_name": "beam of one is greedy", "logp": trap, "start": 0, "end": 1, "beam": 1, "max_len": 4},
        {"_name": "longer can be better", "logp": long, "start": 0, "end": 1, "beam": 3, "max_len": 5},
        {"_name": "cut off by max_len", "logp": long, "start": 0, "end": 1, "beam": 1, "max_len": 2},
        {"_name": "eight tokens", "logp": rand(8), "start": 0, "end": 1, "beam": 3, "max_len": 7},
        {"_name": "twenty tokens", "logp": rand(20), "start": 0, "end": 1, "beam": 5, "max_len": 12},
    ]


def build():
    return Problem(slug="beam_search", title="Beam search that knows when to stop", difficulty="hard",
                   summary="decode with a beam and length normalization", params=["logp", "start", "end", "beam", "max_len"],
                   reference=reference, functional_cases=cases)
```

### Hints
- Store a hypothesis as a pair of a token list and a score. Do not change a list that several hypotheses share.
- Python's `sort` keeps the order of equal elements. That handles the tie rule if you create the extensions in the right order.
- Finished hypotheses take up places in the beam in the round in which they finish. Are they extended after that?

### Editorial
Each round creates `beam × vocabulary` extensions and keeps the best few. Building new lists with `tokens + [t]` is important. If you append to a shared list, all children of a hypothesis change together.

A finished sentence must leave the live list. Otherwise the next round adds tokens after the end. It must also not be forgotten, because every longer hypothesis has a lower total score and could never win against it. But a sentence that was the best in round 2 can fall behind a longer one after dividing by the length, so you decide only at the end.

Division by the length is needed because each token makes the total smaller. Without it the search prefers short sentences. With a beam of 1 you get greedy search again, which is a good test.

Beam search does not find the best sentence for sure. A good path can start with a token that falls out of the beam in the first round. A larger beam helps, but in translation very large beams produce worse text, because the most likely sentences are often short and generic.

## Boss · The best low-rank adapter
id: lora_fit
difficulty: hard
minutes: 45
concepts: low-rank adaptation, SVD, least squares

A frozen linear layer predicts `X @ W`. You have new targets `Y` and may add an update of rank `rank`, written as `A @ B`. Find the best one. Minimize the mean squared error of `X @ (W + A @ B)` against `Y`.

`X` has shape (n, d), and its columns are independent. `W` has shape (d, m) and `Y` has shape (n, m). Return `[A, B]` with shapes (d, rank) and (rank, m). Your loss may be at most 0.1% above the best possible one.

The starter does what most people try first. It computes the best full update $D$ with least squares and cuts it to the allowed rank with an SVD. In the first test it loses badly:

- `X` is `[[10,0],[0,1]]`, `Y` is `[[10,0],[0,3]]`, `W` is zero and the rank is 1.
- The full update is $D=\begin{pmatrix}1&0\\0&3\end{pmatrix}$. The SVD keeps the 3 and drops the 1.
- But the first input is ten times larger. Dropping the 1 costs an error of 10 in the prediction, and dropping the 3 costs only 3.

Gradient descent works too, if you are patient. There is also an exact solution in three lines.

### Starter
```python
import numpy as np


def solve(X, Y, W, rank):
    X, Y, W = (np.asarray(a, dtype=float) for a in (X, Y, W))
    # Best full update, cut down to the allowed rank.
    D = np.linalg.lstsq(X, Y - X @ W, rcond=None)[0]
    U, s, Vt = np.linalg.svd(D, full_matrices=False)
    return [(U[:, :rank] * s[:rank]).tolist(), Vt[:rank].tolist()]
```

### Solution
```python
import numpy as np


def solve(X, Y, W, rank):
    X, Y, W = (np.asarray(a, dtype=float) for a in (X, Y, W))
    D = np.linalg.lstsq(X, Y - X @ W, rcond=None)[0]
    # Cut the predictions X @ D down to the allowed rank, not the weights D.
    _, _, Vt = np.linalg.svd(X @ D, full_matrices=False)
    B = Vt[:rank]
    return [(D @ B.T).tolist(), B.tolist()]
```

### Files
```python file=problem.py
import numpy as np

from gymkit.spec import Problem

SLACK = 1.001


def best_loss(X, Y, W, rank):
    R = Y - X @ W
    D = np.linalg.lstsq(X, R, rcond=None)[0]
    s = np.linalg.svd(X @ D, compute_uv=False)
    return (((R - X @ D) ** 2).sum() + (s[rank:] ** 2).sum()) / R.size


def cases():
    out = [{"_name": "example", "X": [[10, 0], [0, 1]], "Y": [[10, 0], [0, 3]], "W": [[0, 0], [0, 0]], "rank": 1}]
    for name, seed, rank, spread in (("inputs of equal size", 1, 2, 0), ("inputs of very different size", 2, 2, 2), ("rank one", 3, 1, 1.5)):
        rng = np.random.default_rng(seed)
        X = rng.normal(size=(60, 8)) * 10.0 ** rng.uniform(-spread / 2, spread / 2, size=8)
        W, D = rng.normal(size=(8, 6)), rng.normal(size=(8, 6)) / X.std(axis=0)[:, None]
        Y = X @ (W + D * 10.0 ** rng.uniform(-0.5, 0.5, size=(8, 1))) + 0.1 * rng.normal(size=(60, 6))
        out.append({"_name": name, **{n: np.round(a, 4).tolist() for n, a in (("X", X), ("Y", Y), ("W", W))}, "rank": rank})
    return out


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 2, "return [A, B]"
    X, Y, W = (np.asarray(case[n], dtype=float) for n in "XYW")
    r, (d, m) = case["rank"], W.shape
    A, B = (np.asarray(a, dtype=float) for a in got)
    assert A.shape == (d, r) and B.shape == (r, m), f"A has shape {A.shape} and B {B.shape}, expected {(d, r)} and {(r, m)}"
    loss = ((X @ (W + A @ B) - Y) ** 2).mean()
    best = best_loss(X, Y, W, r)
    print(f"{case['_name']}: loss {loss:.5g}, best possible {best:.5g}")
    assert loss <= SLACK * best + 1e-9, f"your loss is {loss:.5g}, but rank {r} can reach {best:.5g}"


def reference(X, Y, W, rank):
    return "the pair A, B with the smallest loss"


def build():
    return Problem(slug="lora_fit", title="Boss · The best low-rank adapter", difficulty="hard",
                   summary="reduced-rank regression around frozen weights", params=["X", "Y", "W", "rank"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- What do you want to approximate well, the matrix $D$ or the predictions $XD$?
- The residual $Y-XW$ splits into $XD$ and a part that no update can reach. Why can you treat them separately?
- Let $V$ hold the top right singular vectors of $XD$ as columns. The best approximation of $XD$ with rank $r$ is $XDVV^T$. Compare this with $XAB$.

### Editorial
Let $R=Y-XW$ and let $D$ be the least squares solution of $XD\approx R$. The error $R-XD$ is perpendicular to every column of $X$. By Pythagoras,

$$\|R-XAB\|^2=\|R-XD\|^2+\|XD-XAB\|^2$$

The first part is fixed. So you look for the matrix $XAB$ of rank at most $r$ that is closest to $XD$. Among all matrices of rank $r$, the closest one comes from the SVD of $XD$. Keep the top $r$ right singular vectors, the columns of $V$, and project: $XDVV^T$.

This has the form $XAB$ with $A=DV$ and $B=V^T$, so it is a legal update, and nothing can be better.

The starter approximates $D$ instead of $XD$. This is the same only if all directions of the input have equal size and are uncorrelated, that is if $X^TX$ is a multiple of the identity. In the test with very different input sizes, the starter's loss is more than three times the best one.

This problem is known as **reduced-rank regression**. For a network with many layers there is no closed form, and LoRA uses gradient descent. The lesson remains. An update is good if it changes the outputs correctly, not if it is close to some other matrix. The same is true when you compress a trained layer.

# Vision and detection
boss: few_labels
Find objects, draw their borders, and use what you know about shapes.

## From many boxes to one score
id: boxes
difficulty: easy
minutes: 7
concepts: IoU, NMS, average precision
summary: Follow a detector's output to its average precision.

A detector returns boxes with scores. To judge them you need to decide when a box is correct. **Intersection over union** (IoU) divides the shared area of two boxes by the area they cover together.

<figure class="diagram">
<svg role="img" aria-label="Two equal boxes share half of their area. The overlap is two units and the union six, so the IoU is one third." viewBox="0 0 340 128" width="520" text-anchor="middle">
<rect class="d-a" x="20" y="20" width="96" height="96" rx="2"/>
<rect class="d-c" x="68" y="20" width="96" height="96" rx="2"/>
<rect class="d-b" x="68" y="20" width="48" height="96" rx="2"/>
<text class="d-text d-bold" x="44" y="72">2</text>
<text class="d-text d-bold" x="92" y="72">2</text>
<text class="d-text d-bold" x="140" y="72">2</text>
<text class="d-text" x="258" y="44">shared: 2</text>
<text class="d-text" x="258" y="68">together: 6</text>
<text class="d-text d-bold" x="258" y="96">IoU = 1/3</text>
</svg>
<figcaption>Each box is half covered by the other, and still the IoU is only one third.</figcaption>
</figure>

Compute the overlap along each axis as `max(0, min(right) - max(left))`. Without the `max(0, ...)`, two boxes that are apart in both directions get a positive overlap, because two negative numbers multiply to a positive one.

A detector often reports the same object several times. **Non-maximum suppression** keeps the box with the highest score, removes all boxes that overlap it too much, and repeats with what is left. This is done for each class separately.

Then you score the list. Go through the boxes from the highest score down. A box is a hit if it overlaps an object that has not been matched yet with IoU of at least 0.5. Otherwise it is a false alarm. **Average precision** is the mean, over all objects, of the precision at each hit. An object that is never found contributes 0.

**Try it.** There are 3 objects. The sorted detections are hit, hit, miss, miss, and the third object is never found. What is the average precision?

<details><summary>Check your reasoning</summary>

The precision at the two hits is 1 and 1, and the missing object adds 0. The result is 2/3. The two misses at the end cost nothing, because no hit comes after them. This is why low-scoring extra boxes hardly hurt a detector's average precision, though they would annoy a user.

</details>

## See far and stay sharp
id: unet
difficulty: easy
minutes: 7
concepts: U-Net, segmentation, receptive field
summary: Understand why a U-Net has two paths.

In segmentation every pixel gets a label. A pixel's color is not enough. To know that a gray pixel belongs to a road, the network must see a large part of the image.

Pooling makes that cheap. After each pooling step a 3 by 3 filter covers twice as much of the original image. But a map of 8 by 8 cannot say where a border runs in an image of 64 by 64.

<figure class="diagram">
<svg role="img" aria-label="Maps shrink from 64 to 16 on the left and grow back on the right. Horizontal skip connections join maps of equal size." viewBox="0 0 340 166" width="520" text-anchor="middle">
<rect class="d-fill" x="10" y="14" width="90" height="30" rx="5"/><text class="d-text d-bold" x="55" y="33.5">64 × 64</text>
<rect class="d-fill" x="48" y="64" width="90" height="30" rx="5"/><text class="d-text d-bold" x="93" y="83.5">32 × 32</text>
<rect class="d-c" x="125" y="114" width="90" height="30" rx="5"/><text class="d-text d-bold" x="170" y="133.5">16 × 16</text>
<rect class="d-b" x="202" y="64" width="90" height="30" rx="5"/><text class="d-text d-bold" x="247" y="83.5">32 × 32</text>
<rect class="d-b" x="240" y="14" width="90" height="30" rx="5"/><text class="d-text d-bold" x="285" y="33.5">64 × 64</text>
<path class="d-line" d="M101 29L238 29M231.7 26.0L238 29L231.7 32.0"/>
<path class="d-line" d="M139 79L200 79M193.7 76.0L200 79L193.7 82.0"/>
<text class="d-muted" x="170" y="23">where</text>
<text class="d-muted" x="170" y="73">where</text>
<path class="d-line" d="M40 45L66 62M62.4 56.0L66 62L59.1 61.1"/>
<path class="d-line" d="M105 95L135 112M131.0 106.2L135 112L128.0 111.5"/>
<path class="d-line" d="M206 112L236 95M229.0 95.5L236 95L232.0 100.8"/>
<path class="d-line" d="M276 62L300 45M293.1 46.2L300 45L296.6 51.1"/>
<text class="d-muted" x="170" y="159">what</text>
</svg>
<figcaption>The long way through the bottom sees the whole image. The skips carry the exact positions.</figcaption>
</figure>

A **U-Net** keeps both. The left path shrinks the map and learns *what* is there. The right path enlarges it again. At each size, a **skip connection** hands over the map from the left, which still knows *where* the edges are. The two maps are stacked along the channel axis, and the next convolution learns how to combine them.

**Try it.** At one level the decoder has 32 channels and the skip brings 16. A 3 by 3 convolution with bias turns them into 16. How many weights does it have?

<details><summary>Check your reasoning</summary>

It has ${3}\cdot3\cdot48\cdot16=6{,}912$ weights and 16 biases, 6,928 in total. If the skip were added instead of stacked, both maps would need the same number of channels, and the layer would be smaller.

</details>

Judge a mask with IoU or **Dice**, which is twice the overlap divided by the summed sizes. If an object covers 1% of the image, predicting nothing gets 99% of the pixels right and a Dice score of 0. For the same reason, many people add a Dice term to the loss.

The same architecture also predicts the noise in diffusion models, where the output must have the size of the input.

## Box area
id: check_6
difficulty: easy
minutes: 2
concepts: box area

A rectangle has corners (2,1) and (8,6) in continuous coordinates. What is its area?

### Answer
- 030

### Hints
- Subtract coordinates to find side lengths.

### Explanation
The width is 8 − 2 = 6 and the height is 6 − 1 = 5, so the area is 30. If the corners were pixel indexes that both belong to the box, the sides would be 7 and 6. Check the convention of your data.

## What went wrong?
id: vision_failures
difficulty: easy
minutes: 4
concepts: detection, segmentation

Match each symptom with its most likely cause.
### Match
| Case | Match |
| --- | --- |
| Every object has five boxes | No non-maximum suppression |
| Two people close together become one box | The suppression limit is too low |
| Pixel accuracy is 99% and the object is missing | The background dominates the metric |
| Masks have the right place but blurry borders | No skip connections from the early layers |
| Boxes are shifted after mirroring the image | The labels were not transformed |
### Hints
- Suppression can remove too little or too much.
### Explanation
Suppression removes a box if its IoU with a better one is above the limit. A low limit removes real neighbors as well. Skip connections bring back the fine positions that pooling lost. And each geometric change of an image must be applied to its labels too.

## Lower the score instead of deleting
id: soft_suppression
difficulty: medium
minutes: 3
concepts: soft NMS, IoU

Soft suppression repeatedly picks the remaining box with the highest score. It then multiplies every other remaining score by 1 minus that box's IoU with the picked one. Boxes A, B and C have scores 0.9, 0.8 and 0.7. The IoU is 0.5 for A and B, 0.25 for A and C, and 0.6 for B and C. What is the score of B when it is picked? Give 1,000 times the value.

### Answer
- 160

### Hints
- Update both scores after picking A. Which box comes next?

### Explanation
After A is picked, B drops to ${0}.8\cdot0.5=0.4$ and C to ${0}.7\cdot0.75=0.525$. So C comes next and lowers B again, to ${0}.4\cdot0.4=0.16$. The answer is 160. Ordinary suppression with a limit of 0.4 would delete B at once. Here a heavily covered object can still be found, with little confidence.

## The border it cannot see
id: valid_unet
difficulty: medium
minutes: 3
concepts: U-Net, output size

A U-Net uses 3 by 3 convolutions without padding. Each stage has two of them. There are two stages with 2 by 2 pooling after each, then a bottom stage, then two stages on the way up, each after doubling the width. Skip connections are cropped to fit. The input is 140 pixels wide. How wide is the output?

### Answer
- 100

### Hints
- Every stage removes 4 pixels at its own resolution. Go through the five stages in order.

### Explanation
On the way down the width goes from 140 to 136, 68, 64 and 32. The bottom stage makes it 28. On the way up it goes to 56, 52, 104 and 100. So 20 pixels are lost on each side. A pixel lost at the bottom costs four at the top. To segment a large image, you cut it into overlapping tiles so that these borders are covered by a neighbor.

## Mark pixels that are probably background?
id: dice_choice
difficulty: medium
minutes: 3
concepts: Dice, thresholds

A model is calibrated on an image of 30 pixels. Ten pixels are foreground with probability 0.9 each, ten with 0.45 and ten with 0.25. You mark some groups as foreground and judge the result by $\frac{2E}{M+T}$. Here $E$ is the expected number of correctly marked pixels, $M$ the number of marked pixels and $T$ the expected number of foreground pixels. What is the best value you can reach, in percent?

### Answer
- 075

### Hints
- $T$ does not depend on your choice. Add the groups in order of probability and compare.

### Explanation
$T=9+4.5+2.5=16$. Marking the first group gives ${1}8/26\approx69\%$. Adding the second gives ${2}7/36=75\%$, and adding the third ${3}2/46\approx70\%$. So the best is 75%, and it marks pixels that are more likely background than not. For Dice the best limit is half the best score, here 37.5%, not 50%.

## Measure overlap
id: box_overlap
difficulty: medium
minutes: 9
concepts: IoU

Boxes are lists `[left, top, right, bottom]` in continuous coordinates, with left ≤ right and top ≤ bottom. Return the area the two boxes share divided by the area they cover together. If they cover no area at all, return 0.

The boxes `[0,0,2,2]` and `[0,0,1,1]` share 1 of 4. Return `0.25`.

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
solve([0,0,2,2],[2,0,4,2]) == 0
solve([1,1,4,5],[2,0,6,3]) == 0.2
```

### Hints
- Compute the overlap along each axis first. It can never be negative.

### Editorial
Along one axis the overlap runs from the larger left edge to the smaller right edge. If that length is negative, there is no overlap, so replace it with 0 **before** multiplying. The boxes in the third test are apart along both axes. Two negative lengths would multiply to a positive area.

The union is the sum of both areas minus the overlap, which was counted twice. Two boxes without area have union 0, which needs its own case.

## Pixels that land between pixels
id: pixels
difficulty: medium
minutes: 8
concepts: transposed convolution, bilinear interpolation, focal loss
summary: Enlarge a map, move a box through a pipeline and train on rare objects.

Detection and segmentation move between images of different sizes all the time. Many bugs are small coordinate errors that nobody sees in the loss.

#### Read between the cells

If a feature map has stride 8, neighboring cells lie 8 image pixels apart. A point usually falls between them. **Bilinear interpolation** mixes the four nearest cells, first along one axis and then along the other. A cell that is twice as close gets twice the weight. A point a quarter of the way from a cell with value 8 to one with value 16 gets ${8}+\frac14\cdot8=10$. **RoI align** reads a feature map this way. The older RoI pooling rounded to whole cells, which shifted masks by several pixels.

#### Make a map larger

A **transposed convolution** lets every input cell stamp a copy of the kernel onto the output, scaled by its value. With stride 2 the stamps start two cells apart. Where they overlap, they add up. An input of length $n$ gives an output of length $(n-1)s+k$.

<figure class="diagram">
<svg role="img" aria-label="Input 1, 2 with kernel 1, 1, 1 and stride 2. The stamps overlap in the third cell, and the output is 1, 1, 3, 2, 2." viewBox="0 0 340 168" width="520" text-anchor="middle">
<rect class="d-a" x="120" y="14" width="36" height="28"/><rect class="d-b" x="192" y="14" width="36" height="28"/>
<text class="d-text d-bold" x="138" y="32">1</text><text class="d-text d-bold" x="210" y="32">2</text>
<rect class="d-a" x="84" y="58" width="108" height="24"/><rect class="d-b" x="156" y="86" width="108" height="24"/>
<text class="d-text" x="102" y="74">1</text><text class="d-text" x="138" y="74">1</text><text class="d-text" x="174" y="74">1</text>
<text class="d-text" x="174" y="102">2</text><text class="d-text" x="210" y="102">2</text><text class="d-text" x="246" y="102">2</text>
<rect class="d-fill" x="84" y="126" width="36" height="28"/><rect class="d-fill" x="120" y="126" width="36" height="28"/><rect class="d-c" x="156" y="126" width="36" height="28"/><rect class="d-fill" x="192" y="126" width="36" height="28"/><rect class="d-fill" x="228" y="126" width="36" height="28"/>
<text class="d-text d-bold" x="102" y="144">1</text><text class="d-text d-bold" x="138" y="144">1</text><text class="d-text d-bold" x="174" y="144">3</text><text class="d-text d-bold" x="210" y="144">2</text><text class="d-text d-bold" x="246" y="144">2</text>
<text class="d-text" x="46" y="32">input</text><text class="d-text" x="42" y="88">stamps</text><text class="d-text" x="44" y="144">output</text>
</svg>
<figcaption>Only the middle cell gets two stamps. In an image this uneven overlap shows up as a checkerboard.</figcaption>
</figure>

Overlaps are even if the kernel size is a multiple of the stride. A safe alternative is to enlarge the map by interpolation and then apply a normal convolution.

#### Move the boxes with the image

Transform the box with every step you apply to the image, in the same order. Resizing multiplies the coordinates, and cropping subtracts the offset. Mirroring an image of width $W$ sends $x$ to $W-x$, so the left and the right edge **swap their roles**.

#### Rare objects

Most positions in an image show background, and most of them are easy. Together their small losses can drown the few objects. **Focal loss** multiplies the cross-entropy by $(1-p)^\gamma$, where $p$ is the probability of the true class. With $\gamma=2$ an easy example with $p=0.9$ keeps 1% of its loss, and an uncertain one with $p=0.5$ keeps 25%.

**Try it.** An image is 200 wide, and a box spans $x$ from 30 to 50. You mirror the image, cut 20 columns off the left and double the size. Where is the box now?

<details><summary>Check your reasoning</summary>

Mirroring gives 150 to 170, the crop 130 to 150, and doubling 260 to 300. The box started with width 20 and now has width 40, as it should after doubling. Checking the width catches many mistakes.

</details>

## Where checkerboards come from
id: uneven_overlap
difficulty: medium
minutes: 3
concepts: transposed convolution

A one-dimensional transposed convolution has kernel (1, 1, 1), stride 2 and no padding. The input is (1, 1, 1, 1). What is the sum of the squared outputs?

### Answer
- 018

### Hints
- Each input writes a copy of the kernel. Consecutive copies start two places apart. Add them up.

### Explanation
Four copies of width 3 start at positions 0, 2, 4 and 6 and cover 9 places. Neighboring copies overlap in one place, so the output is (1, 1, 2, 1, 2, 1, 2, 1, 1). The sum of squares is ${6}\cdot1+3\cdot4=18$. The constant input became a striped output. In two dimensions this gives the checkerboard pattern of many generated images. The kernel (1, 2, 1) would give a flat inside.

## Can a removed box remove another?
id: nms_order
difficulty: medium
minutes: 3
concepts: non-maximum suppression

Three boxes of width 6 and equal height start at $x=0$, 2 and 4, in the same rows. Their scores are 0.9, 0.8 and 0.7. Non-maximum suppression takes the best remaining box and removes all boxes that overlap it with IoU above 0.4. How many boxes survive?

### Answer
- 002

### Hints
- Is the third box ever compared with the second?

### Explanation
The first and second overlap with IoU 4/8 = 0.5, so the second is removed. The first and third have 2/10 = 0.2, so the third stays. Two survive. A removed box no longer removes others, although the third overlaps the second with IoU 0.5.

## One box through four steps
id: chain_box
difficulty: medium
minutes: 3
concepts: data augmentation, coordinates

An image is 100 wide and 80 high. A box spans $x$ from 20 to 35 and $y$ from 10 to 50, measured from the top left corner. You rotate the image by 90° clockwise, mirror it left to right, cut 5 columns off the left side and double its size. What is the new right edge of the box?

### Answer
- 090

### Hints
- After a clockwise turn, the old bottom edge is on the left. Track only the two $x$ values.

### Explanation
The turned image is 80 wide, and a point at height $y$ lands at $x'=80-y$. The box now spans 30 to 70. Mirroring sends $x'$ to ${8}0-x'$, which gives 10 to 50. After the cut it is 5 to 45, and after doubling 10 to 90. The right edge is at 90. The first two steps together just swap $x$ and $y$.

## Focus on the hard example
id: focal_ratio
difficulty: medium
minutes: 3
concepts: focal loss, class imbalance

Focal loss multiplies the cross-entropy $-\log_2p$ of an example by $(1-p)^2$, where $p$ is the probability of its true class. One example has $p=\frac14$ and another has $p=\frac12$. Give 100 times the ratio of the larger focal loss to the smaller.

### Answer
- 450

### Hints
- Compute the cross-entropy and the extra factor for both examples.

### Explanation
The hard example has 2 bits and the factor $\frac9{16}$, which gives $\frac98$. The easier one has 1 bit and the factor $\frac14$. The ratio is 4.5, so the answer is 450. Plain cross-entropy would give a ratio of only 2. In detection this keeps thousands of easy background boxes from outweighing a few hard objects.

## The price of a duplicate
id: duplicate_cost
difficulty: medium
minutes: 3
concepts: average precision, non-maximum suppression

A test image has five objects. Sorted by score, the detections are a hit, two duplicates of that same object, a hit, another hit and a false alarm. The other two objects are never found. Better suppression removes both duplicates and nothing else. Average precision here is the sum of the precisions at the hits, divided by the number of objects, without interpolation. By how many percentage points does it rise?

### Answer
- 018

### Hints
- A duplicate counts as a false alarm. At each hit, divide the hits so far by the detections so far.

### Explanation
With the duplicates, the hits stand at ranks 1, 4 and 5, with precisions 1, 2/4 and 3/5. The sum is 2.1, and dividing by five objects gives 42%. Without them, the hits have ranks 1, 2 and 3 with precision 1 each, so the result is 3/5 = 60%. The rise is 18 points. The false alarm at the end costs nothing in either case, because no hit follows it. Duplicates hurt most when their scores are high.

## Resize a label map
id: resize_labels
difficulty: medium
minutes: 3
concepts: segmentation, interpolation

You resize an image and its segmentation labels, where 0 is road, 1 is car and 2 is person. What goes wrong with bilinear interpolation of the labels?

### Choices
- [ ] Nothing, if you use it for the image too
- [ ] The labels become negative
- [x] A border between road and person gets label 1, a car
- [ ] The image and the labels get different sizes
- [ ] Only the class with the most pixels survives

### Hints
- What is the average of class 0 and class 2?

### Explanation
Class numbers are names, not amounts. The average of 0 and 2 is 1, so cars appear where nobody drew one. Use nearest-neighbor interpolation for labels and bilinear for the image.

## How far can a mask drift?
id: drifting_mask
difficulty: medium
minutes: 3
concepts: IoU, geometry

The true mask is a square of 30 by 30 pixels. A prediction has the right shape but is shifted by $s$ pixels to the right and $s$ pixels down. What is the smallest whole $s$ for which the IoU falls below 50%?

### Answer
- 006

### Hints
- Call the overlap $I$. Which share of one square must $I$ have for an IoU of exactly one half?

### Explanation
The IoU is $\frac{I}{1800-I}$, which is below $\frac12$ when $I<600$. The overlap is $(30-s)^2$. For $s=5$ it is 625 and for $s=6$ it is 576, so the answer is 6. Two thirds of the square must still overlap. A shift of a fifth of the side already costs half the score.

## Move the input by one pixel
id: shift_equivariance
difficulty: medium
minutes: 3
concepts: equivariance

A stack of convolutions with circular padding and stride 1 maps an image to a feature map. When the image moves by one pixel, the feature map moves by one pixel. Which added layer breaks this?

### Choices
- [ ] ReLU
- [ ] Another convolution with stride 1
- [ ] A 1 by 1 convolution
- [x] Max pooling with stride 2
- [ ] Adding a learned bias per channel

### Hints
- Which layer does not treat all positions the same way?

### Explanation
With stride 2 the windows start at even positions only. After a shift by one pixel they cut the image differently, and the output is not a shifted copy. It is one for shifts by two pixels. Pointwise layers and biases treat every position equally.

## Which half comes first?
id: stride_first
difficulty: medium
minutes: 3
concepts: separable convolution, cost

A separable convolution maps 18 channels to 18 and halves both sides of the image. It consists of a 3 by 3 filter per channel, which does the halving, and a 1 by 1 convolution. You may run the 3 by 3 filter first or last. How many percent more multiplications does the more expensive order need? Ignore the image borders.

### Answer
- 200

### Hints
- Count multiplications per pixel of the small output. How many pixels does the 1 by 1 convolution visit in each order?

### Explanation
The 3 by 3 filters always produce the small image and cost ${9}\cdot18=162$ per output pixel. The 1 by 1 convolution costs ${1}8^2=324$ per pixel it visits. If it runs last, the sum is 486. If it runs first, it visits four times as many pixels, and the sum is ${4}\cdot324+162=1458$. That is three times as much, or 200% more, with the same number of weights.

## Pixels nobody looks at
id: blind_pixels
difficulty: medium
minutes: 3
concepts: dilated convolution, receptive field

Three one-dimensional convolutions follow each other, all with width 3 and stride 1. Their dilations are 3, 3 and 6. The receptive field of one output spans 25 input pixels. How many of these 25 have no influence on the output at all?

### Answer
- 016

### Hints
- Each layer contributes an offset. List the offsets the three layers can add up to.

### Explanation
The layers add offsets from $\{-3,0,3\}$, $\{-3,0,3\}$ and $\{-6,0,6\}$. Every sum is a multiple of 3 between −12 and 12, and all nine of these occur. The other ${2}5-9=16$ pixels are never read. Dilations such as 1, 3 and 8, whose offsets fill the gaps, avoid this.

## Read between the cells
id: between_cells
difficulty: medium
minutes: 3
concepts: bilinear interpolation, RoI align

A feature map has stride 16, so the cell in row $r$ and column $c$ sits at the image point $x=16c$, $y=16r$. Row 1 has the values 10 and 14 in columns 2 and 3. Row 2 has 30 and 50 there. What value does bilinear interpolation give at the image point $x=40$, $y=20$?

### Answer
- 019

### Hints
- Convert the point to fractional row and column. Then interpolate along the columns and after that along the rows.

### Explanation
The point lies at column ${4}0/16=2.5$ and row ${2}0/16=1.25$. Halfway between the columns, the rows have the values 12 and 40. A quarter of the way down, the result is ${0}.75\cdot12+0.25\cdot40=19$. Rounding to the nearest cell would read 14 or 10, depending on how you break the tie. For small objects that error of half a cell is large.

## Score a batch of masks
id: mask_dice
difficulty: medium
minutes: 8
concepts: Dice, IoU

Each row of `pred` and `truth` is a flattened mask of 0 and 1. For each pair of rows, compute the Dice score and the IoU. If both masks are empty, both scores are 1. Return a list of `[dice, iou]` pairs.

For `pred=[[1,1,0,0]]` and `truth=[[1,0,1,0]]`, one pixel is shared and three are covered. Return `[[0.5, 0.3333333333333333]]`.

### Starter
```python
def solve(pred, truth):
    pass
```

### Solution
```python
def solve(pred, truth):
    out = []
    for p, t in zip(pred, truth):
        both = sum(a * b for a, b in zip(p, t))
        size = sum(p) + sum(t)
        out.append([2 * both / size, both / (size - both)] if size else [1, 1])
    return out
```

### Tests
```python
solve([[1,1,0,0]],[[1,0,1,0]]) == [[0.5,0.3333333333333333]]
solve([[1,1],[0,0]],[[0,0],[0,0]]) == [[0,0],[1,1]]
solve([[1,1,1],[1,0,0]],[[1,1,1],[1,1,1]]) == [[1,1],[0.5,0.3333333333333333]]
solve([[1,0,1,1,0,1]],[[0,1,1,1,1,1]]) == [[0.6666666666666666, 0.5]]
```

### Hints
- You need two counts per pair, the shared pixels and the summed sizes.

### Editorial
Both scores come from the same two numbers. With $I$ shared pixels and $S$ pixels in both masks together, Dice is ${2}I/S$ and IoU is $I/(S-I)$.

An image without the object and with an empty prediction is a perfect result, so it scores 1. Many people add a small constant to both sides of the fraction instead. That turns the empty case into 1 as well, but it also shifts all other scores a little.

```python
def solve(pred, truth):
    out = []
    for p, t in zip(pred, truth):
        both = sum(a * b for a, b in zip(p, t))
        size = sum(p) + sum(t)
        out.append([2 * both / size, both / (size - both)] if size else [1, 1])
    return out
```

## Score a detector
id: average_precision
difficulty: medium
minutes: 13
concepts: average precision, detection

A detector returns boxes `[left, top, right, bottom]` with `scores`. `truth` holds the true boxes of the same image and class. There is at least one.

Go through the detections from the highest score to the lowest. Each one looks at the true boxes that are not matched yet and takes the one with the highest IoU, in a tie the first. If that IoU is at least `limit`, the detection is a hit and the true box is matched. Otherwise it is a miss. After each hit, note the precision so far. Return the sum of these precisions divided by the number of true boxes. All scores are different, and every box has a positive area.

With true boxes `[0,0,2,2]` and `[5,5,7,7]`, detections `[0,0,2,2]`, `[0,0,2,1.9]` and `[5,5,7,7]` with scores 0.9, 0.8, 0.7, and `limit=0.5`, the second detection is a duplicate. The precisions at the hits are 1 and 2/3. Return `0.8333333333333333`.

### Starter
```python
def solve(boxes, scores, truth, limit):
    pass
```

### Solution
```python
def solve(boxes, scores, truth, limit):
    def iou(a, b):
        w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        area = lambda t: (t[2] - t[0]) * (t[3] - t[1])
        return w * h / (area(a) + area(b) - w * h)

    free = list(range(len(truth)))
    hits = total = 0
    order = sorted(range(len(boxes)), key=lambda i: -scores[i])
    for rank, i in enumerate(order, start=1):
        best = max(free, key=lambda j: iou(boxes[i], truth[j]), default=None)
        if best is not None and iou(boxes[i], truth[best]) >= limit:
            free.remove(best)
            hits += 1
            total += hits / rank
    return total / len(truth)
```

### Tests
```python
solve([[0,0,2,2],[0,0,2,1.9],[5,5,7,7]],[0.9,0.8,0.7],[[0,0,2,2],[5,5,7,7]],0.5) == 0.8333333333333333
solve([],[],[[0,0,1,1]],0.5) == 0
solve([[0,0,1,1],[4,4,6,6]],[0.2,0.9],[[4,4,6,6]],0.5) == 1
solve([[0,0,4,4]],[0.5],[[0,0,4,2],[0,0,4,3]],0.7) == 0.5
solve([[0,0,4,4],[1,0,5,4],[9,9,10,10]],[0.6,0.9,0.7],[[0,0,4,4],[2,0,6,4]],0.5) == 0.5
solve([[0,0,3,3],[1,1,4,4],[2,2,5,5],[0,0,5,5]],[0.4,0.3,0.2,0.1],[[0,0,3,3],[2,2,5,5],[8,8,9,9]],0.4) == 0.5555555555555555
```

### Hints
- Write the IoU of two boxes as a helper first.
- Keep a list of true boxes that are still free.
- The precision after a detection is hits so far divided by detections so far.

### Editorial
Sort by score, then make one pass. For every detection pick the best **free** true box. If it overlaps enough, it is used up. That single rule turns duplicates into misses.

Note the precision only at hits. True boxes that are never found add nothing to the sum but still count in the divisor. This is how recall enters the score.

Benchmarks such as COCO first smooth the precision so that it never rises with more recall, and they average over several IoU limits. The matching is the part where most bugs hide, and it is the same.

```python
def solve(boxes, scores, truth, limit):
    def iou(a, b):
        w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        area = lambda t: (t[2] - t[0]) * (t[3] - t[1])
        return w * h / (area(a) + area(b) - w * h)

    free = list(range(len(truth)))
    hits = total = 0
    order = sorted(range(len(boxes)), key=lambda i: -scores[i])
    for rank, i in enumerate(order, start=1):
        best = max(free, key=lambda j: iou(boxes[i], truth[j]), default=None)
        if best is not None and iou(boxes[i], truth[best]) >= limit:
            free.remove(best)
            hits += 1
            total += hits / rank
    return total / len(truth)
```

## Remove duplicate boxes
id: nms
difficulty: medium
minutes: 11
concepts: non-maximum suppression

Implement non-maximum suppression for several classes. Each box is `[left, top, right, bottom]` with a positive area, a score and a class. Take the box with the highest score, keep it, and remove all other boxes of the **same class** whose IoU with it is **above** `limit`. Repeat with the boxes that are left. Return the indexes of the kept boxes, highest score first. In a tie, the lower index comes first.

For `boxes=[[0,0,6,1],[2,0,8,1],[4,0,10,1]]`, `scores=[0.9,0.8,0.7]`, `classes=[0,0,0]` and `limit=0.4`, box 1 overlaps box 0 with IoU 0.5 and is removed. Box 2 overlaps box 0 with only 0.2. Return `[0, 2]`.

### Starter
```python
def solve(boxes, scores, classes, limit):
    pass
```

### Solution
```python
def solve(boxes, scores, classes, limit):
    def iou(a, b):
        w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        area = lambda t: (t[2] - t[0]) * (t[3] - t[1])
        return w * h / (area(a) + area(b) - w * h)

    kept = []
    for i in sorted(range(len(boxes)), key=lambda i: (-scores[i], i)):
        if all(classes[i] != classes[j] or iou(boxes[i], boxes[j]) <= limit for j in kept):
            kept.append(i)
    return kept
```

### Tests
```python
solve([[0,0,6,1],[2,0,8,1],[4,0,10,1]],[0.9,0.8,0.7],[0,0,0],0.4) == [0,2]
solve([[0,0,6,1],[2,0,8,1],[4,0,10,1]],[0.9,0.8,0.7],[0,1,0],0.4) == [0,1,2]
solve([[0,0,6,1],[3,0,9,1],[6,0,12,1]],[0.1,0.9,0.2],[0,0,0],0.3) == [1]
solve([],[],[],0.5) == []
solve([[0,0,2,2],[0,0,2,2]],[0.5,0.5],[1,1],0.5) == [0]
solve([[0,0,2,1],[1,0,3,1]],[0.3,0.6],[0,0],0.3333333333333333) == [1,0]
solve([[0,0,4,4],[1,1,5,5],[0,1,4,5],[10,10,12,12],[10,10,12,13]],[0.6,0.7,0.65,0.2,0.3],[0,0,0,1,1],0.45) == [1, 0, 4]
```

### Hints
- Visit the boxes in order of score. When does a box survive?
- Compare a box only with boxes that were kept, not with boxes that were removed.

### Editorial
Visit the boxes by falling score. A box survives if no **kept** box of its class overlaps it too much. This gives the same result as removing boxes from a list, with less bookkeeping.

The first test catches the most common mistake, comparing with every better box, kept or not. Box 2 overlaps box 1 a lot, but box 1 is gone. The sixth test has an IoU of exactly one third, and "above" means that this box stays.

```python
def solve(boxes, scores, classes, limit):
    def iou(a, b):
        w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        area = lambda t: (t[2] - t[0]) * (t[3] - t[1])
        return w * h / (area(a) + area(b) - w * h)

    kept = []
    for i in sorted(range(len(boxes)), key=lambda i: (-scores[i], i)):
        if all(classes[i] != classes[j] or iou(boxes[i], boxes[j]) <= limit for j in kept):
            kept.append(i)
    return kept
```

## Effective field
id: deep_6
difficulty: hard
minutes: 6
concepts: receptive field

One output pixel comes from three layers. First a convolution of width 3 with stride 2, then one of width 3 with dilation 2 and stride 1, then pooling with width 2 and stride 2. How many input pixels wide is its receptive field?

### Answer
- 013

### Hints
- Keep track of two numbers, the width and the distance between neighbors.

### Explanation
After the first layer the width is 3 and neighbors are 2 apart. The dilated layer adds 4 steps of size 2, so the width is 11. Pooling adds 1 step of size 2, which gives 13. Its own stride only matters for later layers.

## Suppression chain
id: drill_6_14
difficulty: hard
minutes: 5
concepts: non-maximum suppression

Three boxes of width 6 start at $x=0$, 3 and 6 and cover the same rows. The middle one has the highest score. Suppression removes boxes whose IoU with a kept box is above 0.4. How many survive?

### Answer
- 003

### Hints
- Compute the IoU of neighbors.

### Explanation
Neighbors share 3 of 9 columns, an IoU of 1/3. That is below 0.4, so nothing is removed and all three survive. Half of each box is covered, yet the IoU is only a third.

## Resize, then crop
id: drill_6_15
difficulty: hard
minutes: 5
concepts: coordinate transform

You resize an image from 80 by 60 to 160 by 120 and then crop 18 pixels from the left and 10 from the top. A point was at (31, 23). What is the sum of its new coordinates?

### Answer
- 080

### Hints
- Apply the two operations in order.

### Explanation
Resizing gives (62, 46) and cropping gives (44, 36), which sum to 80. In the other order, cropping first and scaling after, you would get 52. Labels must go through exactly the same steps as the image.

## Almost the same accuracy
id: mean_iou_gap
difficulty: hard
minutes: 5
concepts: mean IoU, class imbalance

An image has 440 pixels, and 44 of them are foreground. Model A calls everything background. Model B finds 40 foreground pixels and also marks 36 background pixels as foreground. Mean IoU averages the IoU of the two classes. By how many percentage points is it higher for B?

### Answer
- 025

### Hints
- For each class, divide the correct pixels by all pixels that are in this class, predicted as it, or both.

### Explanation
Model A has IoU ${3}96/440=90\%$ for the background and 0 for the foreground, a mean of 45%. Model B makes ${4}+36=40$ errors. Its foreground IoU is ${4}0/(40+40)=50\%$ and its background IoU ${3}60/(360+40)=90\%$, a mean of 70%. The gap is 25 points. In pixel accuracy the two differ by less than one point, 90% against 90.9%.

## Boxes that do not touch
id: giou
difficulty: hard
minutes: 6
concepts: generalized IoU

Two boxes that do not overlap always have IoU 0, however far apart they are. Generalized IoU subtracts $(C-U)/C$ from the IoU, where $U$ is the area of the union and $C$ the area of the smallest box around both. For the boxes (0,0,2,2) and (4,0,6,2), given as left, top, right, bottom, compute $-300$ times the generalized IoU.

### Answer
- 100

### Hints
- Find the smallest box around both.

### Explanation
The enclosing box is 6 by 2, so $C=12$, and $U=8$. The generalized IoU is ${0}-4/12=-1/3$, and the answer is 100. Moving the boxes closer raises it, so it gives a useful gradient where plain IoU is flat.

## Two ways to average
id: pooled_dice
difficulty: hard
minutes: 6
concepts: Dice, averaging

In image 1, all 8 predicted pixels match the 8 true ones. In image 2, 2 pixels are predicted and 2 are true, with no overlap. By how many percentage points does the Dice score of all pixels pooled together exceed the mean of the two Dice scores?

### Answer
- 030

### Hints
- Pooling adds up intersections and sizes first.

### Explanation
The images score 100% and 0%, 50% on average. Pooled, Dice is ${2}\cdot8/(10+10)=80\%$, so the gap is 30 points. Pooling hides failures on small objects.

## A number that knows a square
id: square_spread
difficulty: hard
minutes: 7
concepts: shape moments

To recognize shapes under any rotation, you compute the mean squared distance of a filled shape's points to its center, divided by its area. For a disk this is ${1}/(2\pi)\approx0.159$. Give 600 times the value for a square.

### Answer
- 100

### Hints
- For a square of side 1, treat $x$ and $y$ separately. $\int_{-1/2}^{1/2}x^2\,dx=1/12$.

### Explanation
Both directions contribute 1/12, so the value is 1/6 and the answer is 100. That is only 5% above the disk, which has the smallest value of all shapes. With noisy images you need a second feature to tell them apart, such as the largest distance to the center.

## Cut a satellite image
id: transfer_6_18
difficulty: hard
minutes: 5
concepts: sliding window

You cut a 128 by 96 image into 32 by 32 tiles with stride 16, without padding. A detector proposes three boxes per tile. How many boxes do you get?

### Answer
- 105

### Hints
- Count tile positions along each side.

### Explanation
There are $(128-32)/16+1=7$ positions along one side and 5 along the other, so 35 tiles and 105 boxes. Neighboring tiles overlap by half. Many boxes are duplicates, and you need suppression across tiles.

## Lower the threshold
id: finale_6_19
difficulty: hard
minutes: 6
concepts: IoU, threshold

A mask has 30 true positives, 10 false positives and 20 missed pixels. A lower threshold adds 10 true positives and 20 false positives. What is the new IoU in percent?

### Answer
- 050

### Hints
- The true object has the same size as before.

### Explanation
The object has 50 pixels. The new mask has 40 hits and 30 false positives, so the IoU is ${4}0/(50+30)=50\%$. Before it was ${3}0/60=50\%$ too. Recall rose from 60% to 80% and precision fell from 75% to 57%, and the IoU cannot tell the two masks apart.

## Find the hidden source of a force field
id: central_field
difficulty: hard
minutes: 30
concepts: inverse problem, least squares, local regression

An unknown object pushes or pulls everything around it. The force always points straight away from the source or straight toward it, and its strength depends only on the distance. You measured the force on a 24 by 24 grid. This is the setting of the second problem of the 2026 Round 2.

`points` lists the measured positions `[x, y]`, and `field` the force `[Fx, Fy]` at each. Every component has noise with standard deviation 0.03. Return `[source, strengths]`:

- `source` is the position `[x, y]` of the object, with an error of at most 0.02.
- `strengths` holds the strength of the force at each distance in `radii`. Positive means that it pushes away, negative that it pulls. The root mean square error may be at most 0.05.

Nothing is known about the law. In the hidden tests one field fades with distance, one grows, one pulls, and one changes its direction halfway out. The source lies between the grid points.

The starter returns the position with the strongest force. This works for one of the four fields at best.

### Starter
```python
import numpy as np


def solve(points, field, radii):
    P, F = np.asarray(points, dtype=float), np.asarray(field, dtype=float)
    # Guess that the source sits where the field is strongest.
    source = P[(F**2).sum(axis=1).argmax()]
    return [source.tolist(), [0.0] * len(radii)]
```

### Solution
```python
import numpy as np


def solve(points, field, radii):
    P, F = np.asarray(points, dtype=float), np.asarray(field, dtype=float)
    # Every arrow lies on a line through the source, so (P - s) has no part along the normal of F.
    N = np.stack([-F[:, 1], F[:, 0]], axis=1)
    source = np.linalg.solve(N.T @ N, N.T @ (N * P).sum(axis=1))
    away = P - source
    r = np.sqrt((away**2).sum(axis=1))
    strength = (F * away).sum(axis=1) / r
    # Fit a short line around each requested radius.
    out = []
    for q in radii:
        w = np.exp(-0.5 * ((r - q) / 0.04) ** 2)
        A = np.stack([np.ones_like(r), r - q], axis=1)
        out.append(np.linalg.solve(A.T @ (w[:, None] * A), A.T @ (w * strength))[0])
    return [source.tolist(), [float(v) for v in out]]
```

### Files
```python file=problem.py
import numpy as np

from gymkit.spec import Problem

NEAR, CLOSE = 0.02, 0.05
LAWS = {
    "fades with distance": (0.31, -0.22, lambda r: 1 / (0.3 + r) ** 2 / 3, 1),
    "grows with distance": (-0.45, 0.13, lambda r: 0.4 + 0.9 * r, 2),
    "pulls instead of pushes": (0.1, 0.4, lambda r: -1.5 * np.exp(-r), 3),
    "changes direction halfway": (-0.2, -0.35, lambda r: 1.5 * np.cos(3 * r), 4),
}
RADII = [0.2, 0.35, 0.5, 0.65, 0.8, 0.95]


def cases():
    out = []
    axis = np.linspace(-1, 1, 24)
    P = np.stack(np.meshgrid(axis, axis), axis=-1).reshape(-1, 2)
    for name, (x, y, law, seed) in LAWS.items():
        away = P - np.array([x, y])
        r = np.sqrt((away**2).sum(axis=1, keepdims=True))
        F = law(r) * away / r + 0.03 * np.random.default_rng(seed).normal(size=P.shape)
        out.append({"_name": name, "points": np.round(P, 5).tolist(), "field": np.round(F, 5).tolist(), "radii": RADII})
    return out


def compare(got, want, case):
    assert isinstance(got, (list, tuple)) and len(got) == 2, "return [source, strengths]"
    x, y, law, _ = LAWS[case["_name"]]
    source, strengths = (np.asarray(a, dtype=float) for a in got)
    assert source.shape == (2,), "the source is [x, y]"
    assert strengths.shape == (len(RADII),), f"return one strength per radius, {len(RADII)} in total"
    miss = float(np.hypot(source[0] - x, source[1] - y))
    error = float(np.sqrt(((strengths - law(np.array(RADII))) ** 2).mean()))
    print(f"{case['_name']}: source off by {miss:.4f}, strengths off by {error:.4f}")
    assert miss <= NEAR, f"your source is {miss:.3f} away from the true one, need at most {NEAR}"
    assert error <= CLOSE, f"your strengths are off by {error:.3f} (root mean square), need at most {CLOSE}"


def reference(points, field, radii):
    return f"a source within {NEAR} and strengths within {CLOSE}"


def build():
    return Problem(slug="central_field", title="Find the hidden source of a force field", difficulty="hard",
                   summary="inverse problem on a vector field", params=["points", "field", "radii"],
                   reference=reference, functional_cases=cases, compare=compare)
```

### Hints
- Draw a line through each point along its force. Where do the lines meet?
- A point $p$ lies on the line through $s$ with direction $F$ exactly if $(p-s)\cdot n=0$, where $n=(-F_y,F_x)$. This is linear in $s$.
- Weak forces have a random direction. Which weight does an equation have if you do **not** scale $n$ to length 1?
- Once you know the source, every measurement is a point (distance, strength). Smooth these points near the radius you need.

### Editorial
**The source.** Every force lies on a line through the source. With $n_i=(-F_y,F_x)$, the equation $n_i\cdot s=n_i\cdot p_i$ holds at every point. That is a linear system with 576 equations and 2 unknowns, and least squares solves it in one line.

Do not normalize the forces. The length of $n_i$ is the strength of the force, so strong and reliable measurements count more, and points where the force is almost zero hardly count. The method does not care about the sign, so it also works when the force changes direction.

**The strengths.** With $r_i=\|p_i-s\|$, project each force onto the direction away from the source. This gives 576 noisy points on an unknown curve. The simplest estimate is the mean over a narrow ring around the radius. It has a bias where the curve is steep, since a ring contains more points outside than inside. A straight line fitted to nearby points with Gaussian weights removes most of it. The width is a compromise. A narrow one follows the noise, and a wide one flattens the curve.

A neural network that maps a field to its source needs thousands of simulated examples and is less precise here. If a problem has a structure that you can write down, use it first. If the field had several sources, the lines would no longer meet, and learning would become attractive.

## Boss · Three shapes, thirty labels
id: few_labels
difficulty: hard
minutes: 60
concepts: few-shot learning, invariance, semi-supervised learning

Each image is a 24 by 24 gray image with one filled shape, a circle (0), a triangle (1) or a rectangle (2). Position, size, rotation and brightness are random, and there is noise. You have **30** labeled images, 300 without labels, and 300 test images.

Return a label for each test image. The macro F1 score, which is the mean of the F1 scores of the three classes, must reach 0.90 on two hidden data sets. You have 60 seconds per data set on one CPU thread. Only PyTorch and NumPy are available, and there are no pretrained models. The images have shape (n, 24, 24).

The fourth problem of the 2026 Round 2 has the same three shapes with few labels.

The starter trains a small CNN on the 30 images. It learns them by heart and reaches about 0.43.

### Starter
```python
import torch
import torch.nn.functional as F


def solve(X_labeled, y_labeled, X_unlabeled, X_test):
    X = torch.tensor(X_labeled, dtype=torch.float32)     # (30, 24, 24)
    y = torch.tensor(y_labeled)
    U = torch.tensor(X_unlabeled, dtype=torch.float32)   # (300, 24, 24)
    T = torch.tensor(X_test, dtype=torch.float32)        # (300, 24, 24)
    torch.manual_seed(0)
    model = torch.nn.Sequential(
        torch.nn.Conv2d(1, 8, 3), torch.nn.ReLU(), torch.nn.MaxPool2d(2),
        torch.nn.Conv2d(8, 16, 3), torch.nn.ReLU(), torch.nn.Flatten(), torch.nn.Linear(16 * 81, 3))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    for step in range(100):
        loss = F.cross_entropy(model(X[:, None]), y)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return model(T[:, None]).argmax(dim=1).tolist()
```

### Solution
```python
import numpy as np


def describe(images):
    """Four numbers per shape that ignore position, size, brightness and rotation."""
    rows, cols = np.mgrid[:24, :24]
    out = []
    for image in images:
        level = np.partition(image.ravel(), -30)[-30:].mean()
        w = np.clip(image / level, 0, 1) * (image > 0.25 * level)
        area = w.sum()
        z = cols - (w * cols).sum() / area + 1j * (rows - (w * rows).sum() / area)
        # Turning a shape multiplies z by a unit number, so the size of each sum stays the same.
        out.append([(w * abs(z) ** 2).sum() / area**2] +
                   [abs((w * z**p).sum()) / area ** (1 + p / 2) for p in (2, 3, 4)])
    return np.array(out)


def solve(X_labeled, y_labeled, X_unlabeled, X_test):
    y = np.asarray(y_labeled)
    A, U, T = (describe(np.asarray(X)) for X in (X_labeled, X_unlabeled, X_test))
    every = np.concatenate([A, U])
    mean, std = every.mean(axis=0), every.std(axis=0)
    A, U, T = (A - mean) / std, (U - mean) / std, (T - mean) / std

    def vote(X, y, Q, k):
        d = ((Q[:, None] - X[None]) ** 2).sum(axis=2)
        near = y[np.argsort(d, axis=1)[:, :k]]
        return np.array([np.bincount(row, minlength=3).argmax() for row in near])

    # Label the unlabeled images with the few labels, then let all 330 vote.
    guess = vote(A, y, U, 1)
    return vote(np.concatenate([A, U]), np.concatenate([y, guess]), T, 9).tolist()
```

### Files
```python file=problem.py
import signal

import numpy as np

from gymkit.spec import Problem

NEED = 0.90


def _limited(fn, seconds=60):
    """Stop a run that would hold the grader."""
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


def draw(kind, rng):
    """A filled circle (0), triangle (1) or rectangle (2) on a 24 by 24 grid, with soft edges."""
    size, turn = rng.uniform(4.5, 7.5), rng.uniform(0, 2 * np.pi)
    cx, cy = rng.uniform(size + 1, 23 - size - 1, size=2)
    s = (np.arange(24 * 3) + 0.5) / 3 - 0.5
    x, y = np.meshgrid(s - cx, s - cy)
    x, y = x * np.cos(turn) + y * np.sin(turn), y * np.cos(turn) - x * np.sin(turn)
    if kind == 0:
        inside = x**2 + y**2 <= (0.8 * size) ** 2
    elif kind == 1:
        angles = np.array([0, 2.1, 4.2]) + rng.uniform(-0.2, 0.2, size=3)
        px, py = size * np.cos(angles), size * np.sin(angles)
        inside = np.ones_like(x, dtype=bool)
        for i in range(3):
            j = (i + 1) % 3
            inside &= (px[j] - px[i]) * (y - py[i]) - (py[j] - py[i]) * (x - px[i]) >= 0
    else:
        tilt = rng.uniform(0.55, 0.95)
        inside = (np.abs(x) <= size * np.cos(tilt)) & (np.abs(y) <= size * np.sin(tilt))
    return inside.reshape(24, 3, 24, 3).mean(axis=(1, 3)) * rng.uniform(0.5, 1)


def images(n, seed):
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.arange(n) % 3)
    X = np.stack([draw(k, rng) for k in y]) + 0.05 * rng.normal(size=(n, 24, 24))
    return np.round(X, 2).tolist(), y.tolist()


def macro_f1(truth, pred):
    total = 0
    for c in range(3):
        hit = sum(t == c and p == c for t, p in zip(truth, pred))
        wrong = sum((t == c) != (p == c) for t, p in zip(truth, pred))
        total += 2 * hit / (2 * hit + wrong) if hit else 0
    return total / 3


SEEDS = {"data set 1": 1, "data set 2": 40}


def cases():
    out = []
    for name, seed in SEEDS.items():
        X, y = images(30, seed)
        out.append({"_name": name, "X_labeled": X, "y_labeled": y,
                    "X_unlabeled": images(300, seed + 1)[0], "X_test": images(300, seed + 2)[0]})
    return out


def compare(got, want, case):
    truth = images(300, SEEDS[case["_name"]] + 2)[1]
    got = got.tolist() if hasattr(got, "tolist") else got
    assert isinstance(got, (list, tuple)) and len(got) == len(truth), f"return one label per test image, {len(truth)} in total"
    score = macro_f1(truth, [int(p) for p in got])
    print(f"{case['_name']}: macro F1 {score:.3f}")
    assert score >= NEED, f"macro F1 is {score:.3f}, need at least {NEED:.2f}"


def reference(X_labeled, y_labeled, X_unlabeled, X_test):
    return f"any labels with macro F1 of at least {NEED:.2f}"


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
    return Problem(slug="few_labels", title="Boss · Three shapes, thirty labels", difficulty="hard",
                   summary="classify shapes with few labels", params=["X_labeled", "y_labeled", "X_unlabeled", "X_test"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- What is different between two images of the same class? What is the same? The 30 labels do not show all rotations and positions, but you know that they do not matter.
- One way is to create new training images from the 30 by rotating, moving and scaling them. `F.affine_grid` and `F.grid_sample` do this in batches.
- Another way is to compute numbers that do not change under rotation and scaling. Start with the center of the shape. How far away are its points on average, compared with the area?
- For points $z=x+iy$ around the center, a rotation multiplies $z^3$ by a number of size 1. What does $\left|\sum z^3\right|$ tell you about a triangle? And $\left|\sum z^4\right|$ about a square?

### Editorial
With 30 labels, the way to win is to use what you know. The class does not depend on position, size, rotation or brightness. There are two ways to tell the model.

**Build it into the features.** Find the shape's pixels, its area $A$ and its center. Write every pixel as $z=x+iy$ around the center. A rotation by $\theta$ multiplies $\sum z^k$ by $e^{ik\theta}$, so its absolute value stays the same. Dividing by $A^{1+k/2}$ removes the size. Four numbers are enough:

- $\sum|z|^2/A^2$ is smallest for a circle.
- $|\sum z^2|$ is large for long rectangles.
- $|\sum z^3|$ is large for triangles.
- $|\sum z^4|$ is large for squares and rectangles.

Then a nearest neighbor with 30 labels is already good. The 300 unlabeled images help in two ways. They give better estimates of the spread of every feature. And after labeling them with the nearest neighbor, 330 images vote on each test image, which smooths out single errors. The solution reaches about 0.94 in a tenth of a second.

**Build it into the data.** Rotate, move and scale the 30 images at random in each training step, and average the predictions for several versions of a test image. A small CNN reached 0.997 on the first data set this way, but only 0.83 on the second, where the 30 labeled shapes happen to be less typical. Confident predictions on the unlabeled images are a natural way to get more training data there.

Without either idea the CNN needs hundreds of labels to discover that a rotated triangle is a triangle. If you have few labels, ask first what cannot matter.

# Generative AI
boss: tiny_diffusion
Derive a diffusion model, then train one that covers all the data.

## Teach a decoder to invent
id: latent
difficulty: easy
minutes: 8
concepts: VAE, reparameterization, GAN
summary: Compare two ways to generate new data.

An autoencoder squeezes an image into a few numbers and rebuilds it. That is compression, not invention. If you feed the decoder random numbers, you get garbage, because it has only seen the codes of real images.

A **variational autoencoder** (VAE) fixes this in two ways. The encoder outputs a small cloud, with a mean $\mu$ and a standard deviation $\sigma$, instead of a point. And a penalty pulls all clouds toward the standard normal distribution:

$$\text{KL}=\tfrac12\left(\mu^2+\sigma^2-1-\ln\sigma^2\right)\quad\text{per dimension}$$

<figure class="diagram">
<svg role="img" aria-label="An autoencoder places codes as separate points. A VAE places overlapping clouds inside the region of the standard normal." viewBox="0 0 340 152" width="520" text-anchor="middle">
<text class="d-text d-bold" x="85" y="16">autoencoder</text>
<text class="d-text d-bold" x="255" y="16">VAE</text>
<circle class="d-a" cx="30" cy="50" r="6"/>
<circle class="d-b" cx="130" cy="40" r="6"/>
<circle class="d-c" cx="60" cy="120" r="6"/>
<circle class="d-a" cx="140" cy="118" r="6"/>
<circle class="d-b" cx="95" cy="78" r="6"/>
<circle class="d-a" cx="225" cy="65" r="24" fill-opacity="0.6"/>
<circle class="d-b" cx="284" cy="62" r="24" fill-opacity="0.6"/>
<circle class="d-c" cx="235" cy="108" r="24" fill-opacity="0.6"/>
<circle class="d-a" cx="286" cy="108" r="24" fill-opacity="0.6"/>
<circle class="d-b" cx="256" cy="86" r="24" fill-opacity="0.6"/>
<circle class="d-line d-dash" cx="256" cy="86" r="58"/>
<text class="d-text d-bold" x="74" y="58">?</text>
<text class="d-text d-bold" x="262" y="60">?</text>
</svg>
<figcaption>The question mark is a random code. On the left the decoder has never seen anything near it.</figcaption>
</figure>

Now the clouds fill the space without big gaps, and a random point decodes to something sensible.

To train through a random draw, write it as $z=\mu+\sigma\epsilon$ with $\epsilon$ from a standard normal. The randomness is now an input like any other, and gradients flow to $\mu$ and $\sigma$. This is the **reparameterization trick**.

**Try it.** For one dimension, compute the KL penalty at $\mu=0,\sigma=1$ and at $\mu=2,\sigma=1$. Which term grows if $\sigma$ goes toward 0?

<details><summary>Check your reasoning</summary>

It is 0 and 2. As $\sigma\to0$, the term $-\ln\sigma^2$ grows without limit. So the encoder cannot shrink its clouds to points and become an ordinary autoencoder again.

</details>

A **GAN** has no encoder. A generator turns noise into images, and a discriminator tries to tell them from real ones. Its samples are sharp, since blurry ones are easy to spot. Training can fail, though. In **mode collapse** the generator produces only a few images that work, and nothing in its loss asks for the missing ones.

## Remove noise until an image appears
id: noise
difficulty: easy
minutes: 9
concepts: diffusion, posterior mean
summary: Derive the two formulas that a diffusion model needs.

A diffusion model learns to undo noise. Each step of the **forward process** keeps a share $\alpha_t=1-\beta_t$ of the variance and adds fresh noise:

$$x_t=\sqrt{\alpha_t}\,x_{t-1}+\sqrt{\beta_t}\,\epsilon$$

**First formula: jump to any step.** Do two steps. The signal is multiplied by $\sqrt{\alpha_1\alpha_2}$. The noise has variance $\alpha_2\beta_1+\beta_2=1-\alpha_1\alpha_2$, because variances of independent parts add. So with $\bar\alpha_t=\alpha_1\cdots\alpha_t$,

$$x_t=\sqrt{\bar\alpha_t}\,x_0+\sqrt{1-\bar\alpha_t}\,\epsilon$$

<figure class="diagram">
<svg role="img" aria-label="The share of signal variance falls from one hundred percent at step zero to two percent at step seven, and noise fills the rest." viewBox="0 0 340 148" width="520" text-anchor="middle">
<path class="d-line" d="M36 18V126H326"/>
<rect class="d-b" x="44" y="26" width="26" height="100" rx="2"/>
<text class="d-muted" x="57" y="140">t=0</text>
<rect class="d-b" x="79" y="31" width="26" height="95" rx="2"/>
<rect class="d-a" x="79" y="26" width="26" height="5" rx="2"/>
<text class="d-muted" x="92" y="140">1</text>
<rect class="d-b" x="114" y="44" width="26" height="82" rx="2"/>
<rect class="d-a" x="114" y="26" width="26" height="18" rx="2"/>
<text class="d-muted" x="127" y="140">2</text>
<rect class="d-b" x="149" y="62" width="26" height="64" rx="2"/>
<rect class="d-a" x="149" y="26" width="26" height="36" rx="2"/>
<text class="d-muted" x="162" y="140">3</text>
<rect class="d-b" x="184" y="84" width="26" height="42" rx="2"/>
<rect class="d-a" x="184" y="26" width="26" height="58" rx="2"/>
<text class="d-muted" x="197" y="140">4</text>
<rect class="d-b" x="219" y="104" width="26" height="22" rx="2"/>
<rect class="d-a" x="219" y="26" width="26" height="78" rx="2"/>
<text class="d-muted" x="232" y="140">5</text>
<rect class="d-b" x="254" y="118" width="26" height="8" rx="2"/>
<rect class="d-a" x="254" y="26" width="26" height="92" rx="2"/>
<text class="d-muted" x="267" y="140">6</text>
<rect class="d-b" x="289" y="124" width="26" height="2" rx="2"/>
<rect class="d-a" x="289" y="26" width="26" height="98" rx="2"/>
<text class="d-muted" x="302" y="140">t=7</text>
<text class="d-muted" x="18" y="30">100%</text>
<text class="d-muted" x="20" y="126">0%</text>
</svg>
<figcaption>The green part is the signal’s share of the variance. The rest is noise, and both always sum to 1.</figcaption>
</figure>

Training is simple now. Take an image, pick a random $t$, draw $\epsilon$, make $x_t$, and train the network to predict $\epsilon$ from $x_t$ and $t$ with squared error.

**Second formula: go one step back.** If you knew $x_0$, the previous state would be Gaussian with mean

$$\frac{1}{\sqrt{\alpha_t}}\left(x_t-\frac{\beta_t}{\sqrt{1-\bar\alpha_t}}\,\epsilon\right)$$

You do not know $\epsilon$, so you insert the network's prediction. Then you add a little fresh noise, except at the last step, and repeat from pure noise down to $t=1$.

**Try it.** Let $\alpha_1=0.8$ and $\alpha_2=0.8$, and start from $x_0=5$. Which mean and which variance does $x_2$ have?

<details><summary>Check your reasoning</summary>

$\bar\alpha_2=0.64$, so the mean is ${0}.8\cdot5=4$ and the variance is 0.36. Doing the two steps one after the other gives the same: variance ${0}.8\cdot0.2+0.2=0.36$.

</details>

Why not remove all noise in one step? At high noise many images fit $x_t$, and the best squared-error prediction is their average, which is blurry. After a small step, fewer images fit. That is how the averages turn into one sharp sample.

## Noise mixture
id: check_7
difficulty: easy
minutes: 2
concepts: forward process

A clean value 10 is multiplied by 0.8, and noise 5 by 0.6. What is their sum, the noisy value?

### Answer
- 011

### Hints
- Add both weighted terms.

### Explanation
${8}+3=11$. The weights satisfy ${0}.8^2+0.6^2=1$, so data and noise of variance 1 give a mixture of variance 1.

## A penalty with an allowance
id: free_bits
difficulty: medium
minutes: 3
concepts: VAE, KL divergence

An encoder outputs four latent dimensions with variance 1 and the means 0, 1, 2 and 4. The KL divergence of each dimension to a standard normal is replaced by 1 whenever it is smaller than 1. What is the total penalty?

### Answer
- 012

### Hints
- For variance 1 only the mean matters. Apply the minimum to each dimension before adding.

### Explanation
With variance 1 the divergence is $\mu^2/2$, which gives 0, 0.5, 2 and 8. The first two are raised to 1, so the total is 12 instead of 10.5. Below the limit the penalty is constant and has no gradient. The encoder can use up to 1 nat per dimension for free, which keeps it from switching dimensions off early in training.

## Steer the sampler
id: steer
difficulty: medium
minutes: 9
concepts: DDIM, guidance, latent diffusion, flow matching
summary: Follow one sampling step by hand, add a prompt and see how Stable Diffusion fits together.

A trained noise predictor is only half of an image generator. The other half is the walk from noise to image.

#### One step without new noise

Suppose a pixel is $x_t=0.6x_0+0.8\epsilon$. It has the value 2.2, and the network predicts $\epsilon=2$. Solve for the clean value, then mix again at the next, less noisy level:

$$\hat x_0=\frac{2.2-0.8\cdot2}{0.6}=1$$

$$x_{\text{next}}=0.8\cdot1+0.6\cdot2=2$$

This is a **DDIM** step. It adds no randomness, so the same starting noise always gives the same image, and you can skip many noise levels. **DDPM** adds a little fresh noise in each step and usually needs more of them.

Not every model predicts $\epsilon$. Some predict $x_0$, or the mix $v=\sqrt{\bar\alpha}\,\epsilon-\sqrt{1-\bar\alpha}\,x_0$. If you know $x_t$ and any one of them, you can compute the others.

#### Follow a prompt

Train the network with captions, but drop the caption now and then. It learns to predict with a prompt, $\epsilon_c$, and without, $\epsilon_u$. **Classifier-free guidance** goes beyond the prediction with the prompt:

$$\epsilon=\epsilon_u+w\,(\epsilon_c-\epsilon_u)$$

For $\epsilon_u=1$, $\epsilon_c=1.5$ and $w=3$ you get 2.5. With $w=1$ the formula returns $\epsilon_c$. Larger weights follow the prompt more closely, but the images become less varied, and extreme weights produce unnatural colors.

#### Work on a small image

**Stable Diffusion** runs the diffusion on a compressed image, which makes every step much cheaper.

<figure class="diagram">
<svg role="img" aria-label="Noise in latent space goes through a U-Net many times and then once through the VAE decoder. The prompt enters the U-Net through cross-attention." viewBox="0 0 340 150" width="520" text-anchor="middle">
<path class="d-line" d="M70 52H98M194 52H222M286 52H294M146 98V82M116 24C116 4 176 4 176 24"/>
<path d="M98 52L91 48V56ZM222 52L215 48V56ZM146 80L142 88H150ZM176 25L172 17H180Z" fill="var(--muted)"/>
<rect class="d-fill" x="10" y="34" width="60" height="36" rx="5"/><rect class="d-a" x="98" y="24" width="96" height="56" rx="5"/><rect class="d-b" x="222" y="28" width="64" height="48" rx="5"/><rect class="d-c" x="82" y="98" width="128" height="36" rx="5"/>
<text class="d-text" x="40" y="50">latent</text><text class="d-text" x="40" y="63">noise</text>
<text class="d-text d-bold" x="146" y="48">U-Net</text><text class="d-text" x="146" y="64">many steps</text>
<text class="d-text d-bold" x="254" y="49">VAE</text><text class="d-text" x="254" y="64">decoder</text>
<text class="d-text" x="146" y="113">prompt through</text><text class="d-text" x="146" y="126">cross-attention</text>
<text class="d-text" x="318" y="56">image</text>
</svg>
<figcaption>The encoder of the VAE is needed only for training, or when you start from an existing image.</figcaption>
</figure>

The queries of the cross-attention come from image positions. The keys and values come from the text, so every position can look up the words it needs. The decoder limits the quality. A detail that the VAE cannot store is lost, however good the diffusion model is.

#### Walk in a straight line

**Flow matching** connects a noise point $x_0$ and a data point $x_1$ by $x_t=(1-t)x_0+tx_1$. (Here $x_0$ is the noise.) The network learns the velocity $x_1-x_0$. From noise 2 to data 6 the velocity is 4. At $t=0.25$ the point is at 3, and a step of length 0.25 moves it to 4.

**Try it.** The noise prediction is off by 0.3. How large is the error of $\hat x_0$ for the factors 0.6 and 0.8? What if the signal factor is only 0.1?

<details><summary>Check your reasoning</summary>

The error is ${0}.8\cdot0.3/0.6=0.4$. With the signal factor 0.1, the noise factor is $\sqrt{0.99}\approx0.995$ and the error is about 3. Early clean estimates are unreliable, so the sampler takes many small steps instead of one large one.

</details>

## Step with a velocity
id: velocity_step
difficulty: medium
minutes: 3
concepts: diffusion, v-prediction, DDIM

A noisy value is $x_t=0.8\,x_0+0.6\,\epsilon$. Instead of the noise, a model predicts $v=0.8\,\epsilon-0.6\,x_0$. For $x_t=10$ it returns $v=5$. A deterministic step now moves to the noise level where the factors are 0.6 for $x_0$ and 0.8 for $\epsilon$. What is the new value?

### Answer
- 011

### Hints
- Combine $x_t$ and $v$ so that one unknown drops out. Note that ${0}.8^2+0.6^2=1$.

### Explanation
Since ${0}.8x_t-0.6v=x_0$, the clean value is ${8}-3=5$. In the same way $\epsilon=0.6x_t+0.8v=6+4=10$. The new value is ${0}.6\cdot5+0.8\cdot10=11$. This step goes toward more noise, and the same formula runs it backward. Predicting $v$ works at every noise level. At pure noise, dividing by a signal factor of 0 to get $x_0$ from $\epsilon$ would fail.

## How much does the autoencoder squeeze?
id: latent_compression
difficulty: medium
minutes: 3
concepts: latent diffusion, compression

An autoencoder turns an RGB image of 256 by 256 pixels with 8 bits per channel into a latent. Each side shrinks by a factor of 8, and the latent has 4 channels in 16-bit numbers. How many times fewer bits does the latent have?

### Answer
- 024

### Hints
- Compare how many numbers there are, then how many bits each one takes.

### Explanation
The image has ${2}56^2\cdot3=196{,}608$ numbers and the latent ${3}2^2\cdot4=4{,}096$, a factor of 48. Each latent number takes twice as many bits, so the factor is 24. For self-attention over all positions the gain is larger still. There are 64 times fewer positions, and therefore 4,096 times fewer pairs.

## How likely is this point?
id: mixture_density
difficulty: medium
minutes: 8
concepts: Gaussian mixture, log-sum-exp

A simple generative model places a Gaussian with variance `var` in every dimension on each row of `centers`, all with equal weight. For each row of `points`, return the natural logarithm of the mixture's density as a list. In $d$ dimensions, one Gaussian with center $c$ has the density

$$(2\pi\,\text{var})^{-d/2}\exp\left(-\frac{\lVert x-c\rVert^2}{2\,\text{var}}\right).$$

Points can lie so far from every center that the density rounds to 0. The logarithm must still be right. Use PyTorch.

For `points=[[0]]`, `centers=[[0]]` and `var=1`, return `[-0.9189]` up to rounding.

### Starter
```python
import math
import torch

def solve(points, centers, var):
    pass
```

### Solution
```python
import math
import torch

def solve(points, centers, var):
    x, c = [torch.tensor(t, dtype=torch.float64) for t in (points, centers)]
    squared = ((x[:, None] - c[None]) ** 2).sum(-1)
    peak = -x.shape[1] / 2 * math.log(2 * math.pi * var)
    return (peak + torch.logsumexp(-squared / (2 * var), 1) - math.log(len(c))).tolist()
```

### Tests
```python
solve([[0]], [[0]], 1) == [-0.9189385332046727]
solve([[1, 0], [0, 2]], [[1, 1], [-1, 0], [0, 0]], 0.5) == [-2.525606255850808, -4.073496154961225]
solve([[100, 100]], [[0, 0], [1, 1]], 0.1) == [-98010.22843915397]
solve([[0.5]], [[0], [1], [0], [1]], 2) == [-1.3280121234846454]
solve([[1, 2, 3], [0, 0, 0], [-1, 4, 2]], [[1, 2, 3], [0, 1, 0]], 0.25) == [-1.3705212382151806, -3.370521238489019, -19.370475839594906]
```

### Hints
- Stay with logarithms until the end. PyTorch has a function for the logarithm of a sum of exponentials.

### Editorial
Pair every point with every center to get a matrix of squared distances. The logarithm of the density is the constant $-\frac d2\ln(2\pi\,\text{var})$ plus the log-sum-exp of $-\frac{\lVert x-c\rVert^2}{2\,\text{var}}$ over the centers, minus the logarithm of the number of centers. `torch.logsumexp` pulls out the largest exponent before it takes any exponential. The direct way computes $\ln0$ for a distant point and returns minus infinity.

This is the density of a data set blurred with Gaussian noise. Its gradient with respect to $x$ is what a diffusion model learns.

```python
import math
import torch

def solve(points, centers, var):
    x, c = [torch.tensor(t, dtype=torch.float64) for t in (points, centers)]
    squared = ((x[:, None] - c[None]) ** 2).sum(-1)
    peak = -x.shape[1] / 2 * math.log(2 * math.pi * var)
    return (peak + torch.logsumexp(-squared / (2 * var), 1) - math.log(len(c))).tolist()
```

## Denoise a batch
id: recover_clean
difficulty: medium
minutes: 10
concepts: diffusion, noise prediction

Every noisy row was made as `signal[i]` times a clean row plus $\sqrt{1-\text{signal}[i]^2}$ times a noise row. The rows have different noise levels, and every signal lies above 0 and at most at 1. Given `noisy`, `noise` and `signal`, return the clean rows.

For one row with noisy value 5, noise 1 and signal 0.6, the noise was multiplied by 0.8. Return `[[7]]`, because ${(5-0.8)/0.6=7}$.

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
solve([[3,2,1],[7,4,6]],[[1,2,3],[-1,-1,0]],[0.3,0.9]) == [[6.820202661943515, 0.3070719905536956, -6.206058680836124], [8.262099882615631, 4.928766549282297, 6.666666666666666]]
solve([[5]],[[1]],[0.6]) == [[7]]
```

### Hints
- Solve the mixing formula for the clean row. Each row has its own two factors.

### Editorial
Solve $x_t=a\,x_0+\sqrt{1-a^2}\,\epsilon$ for $x_0$. Subtract the scaled noise, then divide by the signal. Both factors belong to a row, so they must not be taken from the first row for all.

With tensors, `signal` has shape (n,) and needs shape (n, 1) before you multiply. Otherwise it broadcasts along the columns. For a square batch this gives wrong numbers without an error, one of the most common bugs in diffusion code.

## Mode collapse
id: critic
difficulty: medium
minutes: 3
concepts: GAN, mode collapse

A GAN produces sharp but nearly identical images. Which measurement directly shows what is missing?

### Choices
- [ ] Training time
- [x] Coverage of real-data clusters
- [ ] Resolution of one sample
- [ ] Generator depth
- [ ] Peak learning rate

### Hints
- Can one image show the problem?

### Explanation
Every single sample looks fine, so you must look at the whole set. Assign samples to clusters of real data and count which clusters are reached. The generator collapsed because one convincing image is enough to fool the discriminator.

## Large images hide noise
id: small_image_noise
difficulty: medium
minutes: 3
concepts: diffusion schedules, signal-to-noise ratio

In diffusion, $x_t=\sqrt{\bar\alpha}\,x_0+\sqrt{1-\bar\alpha}\,\epsilon$, with independent noise of variance 1 in each pixel and data of variance 1. An image consists of blocks of 4 by 4 equal pixels. You noise it with $\bar\alpha=0.2$ and then replace each block by its mean. Which $\bar\alpha$, in percent, gives the small image directly the same ratio of signal variance to noise variance?

### Answer
- 080

### Hints
- What does the averaging do to the signal, and what to the variance of the noise?

### Explanation
At first the ratio is ${0}.2/0.8=\frac14$. The mean of a block keeps the signal and divides the noise variance by 16, so the ratio becomes 4. For the small image $\frac{\bar\alpha}{1-\bar\alpha}=4$, which gives $\bar\alpha=80\%$. The same noise level that nearly destroys a small image leaves a large one recognizable, so large images need schedules with more noise.

## Backpropagate through noise
id: vae_path
difficulty: medium
minutes: 3
concepts: reparameterization

Which way of sampling lets gradients reach the mean $m$ and the log variance $v$? Here $e$ is independent standard normal noise.

### Choices
- [x] $m+e^{v/2}\cdot e$
- [ ] $m+v^2$
- [ ] Round $m$ to an integer
- [ ] $e$ alone
- [ ] Detach both parameters before sampling

### Hints
- The noise must be scaled by a standard deviation.

### Explanation
Half the log variance, exponentiated, is the standard deviation, so the result has the right distribution. The randomness sits in $e$, and the formula is differentiable in $m$ and $v$. The second option has no noise at all.

## Trust the prior or the measurement?
id: combine_beliefs
difficulty: medium
minutes: 3
concepts: Gaussian posterior

A clean pixel has prior mean 0 and variance 12. You measure 20, with noise of variance 4. What is the posterior mean of the pixel?

### Answer
- 015

### Hints
- Weight prior and measurement by one over their variance.

### Explanation
The weights are 1/12 and 1/4, so the measurement gets three quarters of the total, and the mean is ${0}.75\cdot20=15$. The best denoiser pulls every measurement toward the prior. The noisier the measurement, the stronger the pull.

## Noise target
id: diff_train
difficulty: medium
minutes: 3
concepts: noise prediction

A diffusion model is trained to predict noise with squared error. You create a noisy sample from a clean one. What is the target?

### Choices
- [ ] A second independent draw of noise
- [ ] The class label
- [x] The noise that was added to this sample
- [ ] A random time step
- [ ] The output of a discriminator

### Hints
- What did you know when you created the noisy sample?

### Explanation
You drew the noise yourself, so the label is free. An independent second draw has nothing to do with the input, and the best prediction for it would be zero.

## How much noise should the encoder keep?
id: useful_noise
difficulty: medium
minutes: 3
concepts: VAE, posterior variance

In one latent dimension, an encoder outputs a Gaussian with variance $s$. The KL penalty contributes $\frac12(s-\ln s-1)$ to the loss, up to a term without $s$. The noise also hurts the reconstruction and adds ${1}2s$. Which standard deviation minimizes the total? Give 100 times its value.

### Answer
- 020

### Hints
- Set the derivative with respect to $s$ to zero. The question asks for $\sqrt s$.

### Explanation
The derivative is ${1}2+\frac12-\frac1{2s}$, which is zero at $s=\frac1{25}$. The standard deviation is ${0}.2$, so the answer is 20. If the decoder ignored this dimension, the term ${1}2s$ would be missing and the best variance would be 1. So a dimension with variance near 1 carries no information.

## Guidance overshoots
id: guided_too_far
difficulty: medium
minutes: 3
concepts: classifier-free guidance, Gaussians

Guidance with weight 2 aims at a density proportional to $\frac{p(x\mid c)^2}{p(x)}$. Suppose $p(x\mid c)$ is Gaussian with mean 6 and variance 1, and $p(x)$ is Gaussian with mean 0 and variance 2. What is the mean of the guided density?

### Answer
- 008

### Hints
- Collect the terms with $x^2$ and with $x$ in the exponent. Then complete the square.

### Explanation
The exponent is $-(x-6)^2+\frac{x^2}4=-\frac34x^2+12x-36$. Its maximum is where $\frac32x=12$, at $x=8$. The images of class $c$ have mean 6, so guidance moves beyond them, away from the average image. Strong guidance therefore gives clear but exaggerated images.

## How many steps until it is noise?
id: steps_to_noise
difficulty: medium
minutes: 3
concepts: noise schedule, geometric decay

Each noising step keeps 90% of the signal's variance and adds noise so that the total variance stays 1. At first there is only signal. After how many steps does the noise have at least 9 times the variance of the signal for the first time? Use $\ln10\approx2.303$ and $\ln0.9\approx-0.1054$.

### Answer
- 022

### Hints
- Which share of the total variance does the signal have at that moment?

### Explanation
After $n$ steps the signal has variance ${0}.9^n$ and the noise ${1}-0.9^n$. The noise is 9 times as large when the signal is down to one tenth. That needs $n\ge2.303/0.1054\approx21.9$, so 22 steps. You never have to simulate them, because the product of the factors gives every noise level in one jump.

## Two possible destinations
id: average_velocity
difficulty: medium
minutes: 3
concepts: flow matching, Euler step

Flow matching moves a point along $x_t=(1-t)x_0+tx_1$ from noise $x_0$ to data $x_1$. The data has only the values 0 and 10. At $t=0.5$ a point is at $x=4$, and given this position, $x_1=10$ is three times as likely as $x_1=0$. The ideal model returns the mean velocity $x_1-x_0$. You take one step of length 0.25 with it. Give 100 times the new position.

### Answer
- 575

### Hints
- For a known $x_1$, how fast must the point move to arrive at $t=1$? Then average over the two destinations.

### Explanation
To arrive in the remaining time ${0}.5$, the point needs velocity $(10-4)/0.5=12$ or $(0-4)/0.5=-8$. The mean is ${0}.75\cdot12-0.25\cdot8=7$. The step leads to ${4}+0.25\cdot7=5.75$, so the answer is 575. One long step to $t=1$ would end at 7.5, between the two data values. Several short steps let the point settle on one.

## Two runs from the same noise
id: same_start
difficulty: medium
minutes: 3
concepts: DDIM, sampling

You sample twice from a trained diffusion model with the same starting noise and get two different images. A colleague always gets the same image. What does the colleague do differently?

### Choices
- [ ] Trains for longer
- [ ] Uses a larger batch
- [x] Uses a sampler that adds no noise between steps
- [ ] Predicts the clean image instead of the noise
- [ ] Starts from a different time step

### Hints
- Where does randomness enter after the start?

### Explanation
The DDPM sampler adds fresh noise at every step but the last. A deterministic sampler such as DDIM turns each start into exactly one image. Then you can also blend two starting points and watch one image change into the other.

## A perfect penalty
id: kl_zero
difficulty: medium
minutes: 3
concepts: VAE, posterior collapse

While training a VAE, the KL term drops to zero for every input. What does this tell you?

### Choices
- [ ] The model is perfect
- [ ] The decoder has no parameters
- [x] The code carries no information about the input
- [ ] The variance of the codes is zero
- [ ] The learning rate is too low

### Hints
- Which distribution does the encoder output when the KL term is zero?

### Explanation
KL is zero only if the encoder outputs the standard normal for every image. Then the code is pure noise, and a strong decoder learns to ignore it. This is posterior collapse. Raising the weight of the KL term slowly from zero often helps.

## Derive the step back
id: posterior_derivation
difficulty: medium
minutes: 6
concepts: DDPM posterior, Bayes

You want the distribution of $x_{t-1}$ given $x_t$ and $x_0$ in a diffusion model. Put the derivation in order.
### Order
1. Write it with Bayes' rule as $q(x_t|x_{t-1})\,q(x_{t-1}|x_0)$ up to a constant
2. Insert the two Gaussian densities
3. Collect the terms with $x_{t-1}^2$ and $x_{t-1}$ in the exponent
4. Read off the variance from the coefficient of $x_{t-1}^2$
5. Use the variance and the coefficient of $x_{t-1}$ to get the mean
6. Replace $x_0$ by its formula in $x_t$ and $\epsilon$
### Hints
- The mean of a Gaussian with exponent $-\frac12(Ax^2-2Bx)$ is $B/A$. Which of the two do you need first?
### Explanation
In the exponent, $x_{t-1}^2$ has the coefficient $A=\frac{\alpha_t}{\beta_t}+\frac{1}{1-\bar\alpha_{t-1}}$, so the variance is ${1}/A=\frac{1-\bar\alpha_{t-1}}{1-\bar\alpha_t}\beta_t$. The mean is $B/A$. The last step turns the result into the formula that a sampler uses, with the predicted noise in place of $\epsilon$. The 2026 Round 2 asks for this derivation.

## KL between two diagonal Gaussians
id: latent_kl
difficulty: medium
minutes: 8
concepts: KL divergence, VAE

Return the KL divergence, in nats, from a Gaussian with means `mu` and natural log variances `logvar` to a second one with `mu2` and `logvar2`. All coordinates are independent, so sum over them. For one coordinate,

$$\text{KL}=\frac12\left(v_2-v_1+\frac{e^{v_1}+(\mu_1-\mu_2)^2}{e^{v_2}}-1\right)$$

For means 2 and 0 and log variances 0, one coordinate costs ${2}^2/2$. So `solve([2],[0],[0],[0])` returns `2`.

### Starter
```python
def solve(mu, logvar, mu2, logvar2):
    pass
```

### Solution
```python
import math

def solve(mu, logvar, mu2, logvar2):
    return sum((b - a + (math.exp(a) + (m - n) ** 2) / math.exp(b) - 1) / 2
               for m, a, n, b in zip(mu, logvar, mu2, logvar2))
```

### Tests
```python
solve([2],[0],[0],[0]) == 2
solve([1,-3],[0.5,2],[1,-3],[0.5,2]) == 0
solve([0],[0],[0],[1]) == 0.18393972058572117
solve([0],[1],[0],[0]) == 0.35914091422952255
solve([1,2,0],[-1,0,1],[0,2,3],[0,1,0.5]) == 3.6716280452283567
```

### Hints
- Which argument is a mean, which a log variance? Take one coordinate at a time.

### Editorial
Go coordinate by coordinate and add up. For a VAE the second Gaussian is the standard normal, and the formula shrinks to $\frac12(\mu^2+e^v-1-v)$. For diffusion both have the same variance, and only $(\mu_1-\mu_2)^2/(2\sigma^2)$ is left.

The third and fourth tests swap the two Gaussians and give 0.184 and 0.359. KL divergence is not symmetric. If you mix up the order, nothing looks wrong, so test it once with unequal variances.

```python
import math

def solve(mu, logvar, mu2, logvar2):
    return sum((b - a + (math.exp(a) + (m - n) ** 2) / math.exp(b) - 1) / 2
               for m, a, n, b in zip(mu, logvar, mu2, logvar2))
```

## One reverse step by formula
id: ddpm_posterior
difficulty: medium
minutes: 11
concepts: DDPM posterior

Let `betas` hold the noise variances of diffusion steps 1, 2 and so on, with $\alpha_t=1-\beta_t$ and $\bar\alpha_t=\alpha_1\cdots\alpha_t$ and $\bar\alpha_0=1$. Given $x_0$ and $x_t$, the state one step earlier is Gaussian with

$$\text{mean}=\frac{\sqrt{\bar\alpha_{t-1}}\,\beta_t}{1-\bar\alpha_t}\,x_0+\frac{\sqrt{\alpha_t}\,(1-\bar\alpha_{t-1})}{1-\bar\alpha_t}\,x_t,\qquad\text{variance}=\frac{1-\bar\alpha_{t-1}}{1-\bar\alpha_t}\,\beta_t$$

`x0` and `xt` are lists of the same length, and `t` counts from 1. Return `[mean, variance]`, with the mean as a list.

At `t=1` the earlier state is $x_0$ itself. For `betas=[0.2, 0.5]`, `x0=[3]`, `xt=[9]` and `t=1`, return `[[3], 0]`.

### Starter
```python
def solve(betas, x0, xt, t):
    pass
```

### Solution
```python
import math

def solve(betas, x0, xt, t):
    before = math.prod(1 - b for b in betas[:t - 1])
    beta = betas[t - 1]
    now = before * (1 - beta)
    a = math.sqrt(before) * beta / (1 - now)
    b = math.sqrt(1 - beta) * (1 - before) / (1 - now)
    return [[a * p + b * q for p, q in zip(x0, xt)], (1 - before) / (1 - now) * beta]
```

### Tests
```python
solve([0.2,0.5],[3],[9],1) == [[3],0]
solve([0.2,0.5],[3],[9],2) == [[4.357388321059432], 0.16666666666666663]
solve([0.36,0.75,0.1],[1,0],[0,1],2) == [[0.7142857142857144, 0.21428571428571427], 0.3214285714285714]
solve([0.1,0.1,0.1,0.1],[2,-1,0],[1,1,1],4) == [[1.244129594128473, 0.4993069989739546, 0.747581197358794], 0.07880197731898808]
solve([0.1,0.2,0.3],[0,0],[4,-4],3) == [[1.88923231798017, -1.88923231798017], 0.16935483870967735]
```

### Hints
- Compute $\bar\alpha_{t-1}$ first, then $\bar\alpha_t=\bar\alpha_{t-1}(1-\beta_t)$.
- Step `t` uses `betas[t - 1]`.

### Editorial
The trap is the index. The list starts at 0 and the steps start at 1, so step $t$ uses `betas[t - 1]`, and $\bar\alpha_{t-1}$ is the product of the first $t-1$ entries. For $t=1$ that product is empty and equals 1, and the formula returns $x_0$ with variance 0 without a special case.

The mean is a weighted combination of the clean value and the noisy one. Early in the forward process the clean value dominates, and late the noisy one does. In a trained model you replace $x_0$ by its prediction and add noise with this variance. The derivation is part of the third problem of the 2026 Round 2.

```python
import math

def solve(betas, x0, xt, t):
    before = math.prod(1 - b for b in betas[:t - 1])
    beta = betas[t - 1]
    now = before * (1 - beta)
    a = math.sqrt(before) * beta / (1 - now)
    b = math.sqrt(1 - beta) * (1 - before) / (1 - now)
    return [[a * p + b * q for p, q in zip(x0, xt)], (1 - before) / (1 - now) * beta]
```

## One guided DDIM step
id: guided_noise
difficulty: medium
minutes: 8
concepts: classifier-free guidance

You have a noisy vector `x` at signal level `a` and want the vector at the cleaner level `b`, with ${0}<a\le b\le1$. Do these steps:

1. Mix the two noise predictions as `uncond + scale * (cond - uncond)`.
2. Recover the clean estimate from $x=a\,x_0+\sqrt{1-a^2}\,\epsilon$ with this noise.
3. Mix again at the new level, $b\,x_0+\sqrt{1-b^2}\,\epsilon$, with the same noise.

Return the new vector. For `x=[5]`, `uncond=[1]`, `cond=[1]`, `scale=3`, `a=0.6` and `b=1`, the clean estimate is ${(5-0.8)/0.6=7}$. Return `[7]`.

### Starter
```python
def solve(x, uncond, cond, scale, a, b):
    pass
```

### Solution
```python
import math

def solve(x, uncond, cond, scale, a, b):
    out = []
    for v, u, c in zip(x, uncond, cond):
        noise = u + scale * (c - u)
        clean = (v - math.sqrt(1 - a * a) * noise) / a
        out.append(b * clean + math.sqrt(1 - b * b) * noise)
    return out
```

### Tests
```python
solve([5],[1],[1],3,0.6,1) == [7]
solve([1,2],[3,2],[1,4],2,0.5,0.5) == [1,2]
solve([0],[3],[9],0,0.6,0.8) == [-1.4000000000000015]
solve([3,-2],[1,4],[5,2],1.5,0.5,0.9) == [-2.4606908272054557, -4.722955832457922]
```

### Hints
- Mix the noise first. Everything after that uses the mixed noise.

### Editorial
A scale of 0 ignores the prompt, 1 is the plain conditional model, and larger values go beyond it. The step itself adds no new noise, so the same start always leads to the same image. That is the idea of DDIM, and it is also why large jumps from `a` to `b` work with few network calls.

If `b` equals `a`, nothing changes, whatever the noise is. The second test uses this, and it is a good check for your own sampler.

```python
import math

def solve(x, uncond, cond, scale, a, b):
    out = []
    for v, u, c in zip(x, uncond, cond):
        noise = u + scale * (c - u)
        clean = (v - math.sqrt(1 - a * a) * noise) / a
        out.append(b * clean + math.sqrt(1 - b * b) * noise)
    return out
```

## Guidance error
id: deep_7
difficulty: hard
minutes: 6
concepts: guidance, error propagation

A model predicts noise 1 without a prompt and 3 with it. Guidance uses the unconditional prediction plus 4 times the difference. The true noise is 5. The signal was scaled by 0.6 and the noise by 0.8. Give three times the absolute error of the recovered clean value.

### Answer
- 016

### Hints
- How does an error in the noise change the clean value?

### Explanation
Guidance predicts ${1}+4\cdot2=9$, an error of 4. The clean value is $(x-0.8\,\hat\epsilon)/0.6$, so its error is ${4}\cdot0.8/0.6=16/3$, and three times that is 16. At high noise levels the factor grows, and strong guidance produces extreme pixels.

## One step back
id: posterior_variance
difficulty: hard
minutes: 7
concepts: DDPM posterior

A diffusion step has $\beta_t=0.2$. The cumulative products are $\bar\alpha_{t-1}=0.5$ and $\bar\alpha_t=0.4$. The variance of $x_{t-1}$ given $x_t$ and $x_0$ is $\beta_t\frac{1-\bar\alpha_{t-1}}{1-\bar\alpha_t}$. Give 600 times its value.

### Answer
- 100

### Hints
- Check that $\bar\alpha_t=\bar\alpha_{t-1}(1-\beta_t)$ before you insert the numbers.

### Explanation
${0}.2\cdot0.5/0.6=1/6$, so the answer is 100. It is smaller than $\beta_t=1/5$, because knowing $x_0$ removes part of the uncertainty. At the first step $\bar\alpha_0=1$ and the variance is 0.

## Blend two latents without shrinking
id: latent_blend
difficulty: hard
minutes: 5
concepts: latent interpolation, variance

Two independent latent vectors $a$ and $b$ have 100 independent standard normal entries each. You blend them to $z=0.6a+cb$ with a positive $c$ chosen so that the entries of $z$ are again standard normal. What is the expected squared distance between $z$ and $a$?

### Answer
- 080

### Hints
- Find $c$ from the variance of one entry. Then write $z-a$ in terms of $a$ and $b$.

### Explanation
The variance is ${0}.36+c^2=1$, so $c=0.8$. The difference is $z-a=-0.4a+0.8b$, with variance ${0}.16+0.64=0.8$ per entry. Over 100 entries that is 80. The weights 0.6 and 0.4 would give entries of variance 0.52. The decoder has rarely seen such short vectors, and its images tend to look washed out.

## Optimal discriminator
id: drill_7_15
difficulty: hard
minutes: 5
concepts: GAN, optimal discriminator

Real and generated images are shown equally often. At one point the real density is 0.12 and the generated density is 0.03. What probability of being real does the best possible discriminator give there, in percent?

### Answer
- 080

### Hints
- This is Bayes' rule with equal priors.

### Explanation
${0}.12/(0.12+0.03)=80\%$. When the generator matches the data, the answer is 50% everywhere, and the discriminator has nothing left to teach.

## Noisy gradients
id: drill_7_16
difficulty: hard
minutes: 5
concepts: reparameterization gradient

A latent is $z=\mu+e^{v/2}\epsilon$, where $v$ is the log variance. The variance is 16 and $\epsilon=3$. What is $\partial z/\partial v$?

### Answer
- 006

### Hints
- Mind the inner derivative of $v/2$.

### Explanation
The derivative is $\frac12e^{v/2}\epsilon=\frac12\cdot4\cdot3=6$. For $\epsilon=-3$ it is −6. The average over the noise is 0, so $v$ only learns through the shape of the loss.

## Why averages look blurry
id: drill_7_17
difficulty: hard
minutes: 5
concepts: squared error, blur

Given the same input, the target is −6, −2, 2 or 6 with equal probability. A model must answer with one number. What is its smallest possible mean squared error?

### Answer
- 020

### Hints
- Which constant minimizes squared error?

### Explanation
The best answer is the mean, 0, and the error is $(36+4+4+36)/4=20$. Yet 0 is never a real target. With images the mean of many sharp answers is a blurry one, and this is why generators sample instead of averaging.

## The best guess between two points
id: two_point_denoiser
difficulty: hard
minutes: 7
concepts: posterior mean, score

The data set has only two values, 1 and −1, equally likely. For a noisy $x_t$, the density under $x_0=1$ is three times the density under $x_0=-1$. Give 100 times the prediction of $x_0$ with the smallest expected squared error.

### Answer
- 050

### Hints
- What is the posterior probability of each value?

### Explanation
The posterior probabilities are 3/4 and 1/4, and their mean is ${0}.75-0.25=0.5$. So the answer is 50. The best denoiser predicts a value that is not in the data set. Sharp samples appear only because later steps have less noise and move this mean toward one of the points.

## A biased denoiser
id: finale_7_19
difficulty: hard
minutes: 6
concepts: bias, variance, diffusion

You recover $x$ from $y=0.8x+0.6\epsilon$ with a model for the noise. Its error has mean 2 and variance 12. What is the expected squared error of the recovered $x$?

### Answer
- 009

### Hints
- The mean of a square is the variance plus the squared mean.

### Explanation
The squared noise error is ${1}2+2^2=16$ on average. It is multiplied by $(0.6/0.8)^2=9/16$, which gives 9. Averaging many predictions would remove the variance, but the bias alone would still leave 2.25.

## Design a noise predictor
id: design_denoiser
difficulty: hard
minutes: 15
concepts: diffusion, architecture, time conditioning
words: 100-400

You train a diffusion model on 32 by 32 color images. Design the network that predicts the noise. Write 8 to 12 sentences. Describe the input and the output with their shapes. Explain which architecture you use and why its output has the right size. Say how the network learns the time step $t$ and why it needs it. Give the loss, and name one check that shows whether the trained model covers the whole data set.
### Rubric
1. States that input and output both have shape 3 by 32 by 32, plus the time step as input
1. Chooses a U-Net or a transformer on patches and explains how it combines wide context with exact positions
1. Turns $t$ into a vector, for example with sines, and feeds it into every block, by adding it or by scaling the normalized features
1. Explains that the best noise prediction depends on the noise level, so one function without $t$ would have to average
1. Gives the mean squared error between true and predicted noise, with random $t$ for each image
1. Names a check of coverage, for example the share of samples per class or cluster, and not only the look of single images
### Hints
- Think of the two extremes. What should the network do when the input is almost pure noise, and what when it is almost clean?
### Explanation
The input is a noisy image of shape 3 by 32 by 32 and the step $t$. The output has the same shape, because the network predicts one noise value for each input value. I use a U-Net. It shrinks the maps from 32 to 16 to 8, so the lowest level sees the whole image, and it grows them back to 32. Skip connections join maps of equal size, which brings back the exact positions that noise removal needs. At the 8 by 8 level I add one attention layer, which is cheap with 64 tokens.

I encode $t$ as a vector of sines with different frequencies and send it through a small MLP. Every block adds this vector to its channels. The network needs it because the task changes with the noise level. At high noise it has to guess what the image shows, and at low noise it only removes fine grain. Without $t$ it would have to infer the level from the image, or average over both tasks.

For training I pick a random $t$ for each image, mix the image with fresh noise, and minimize the mean squared error between this noise and the prediction. To check coverage, I classify 5,000 samples with a separate classifier and compare the class shares with those of the training data. Good single images would not reveal a missing class.

## The best denoiser there is
id: optimal_denoiser
difficulty: hard
minutes: 30
concepts: diffusion, posterior mean, numerical stability

Suppose a data set has only finitely many images, all equally likely. Then the best possible denoiser needs no training. You can write it down.

A noisy point is made as $x_t=\sqrt{\bar\alpha}\,x_0+\sqrt{1-\bar\alpha}\,\epsilon$, where $x_0$ is a random row of `data` and $\epsilon$ is standard normal noise. You see `x_t`, and `keep` is $\bar\alpha$, strictly between 0 and 1. Return `[clean, noise]`:

- `clean` is the prediction of $x_0$ with the smallest expected squared error.
- `noise` is the prediction of $\epsilon$ with the smallest expected squared error.

For `data=[[-1],[1]]`, `x_t=[0]` and `keep=0.64`, both points are equally likely. Return `[[0],[0]]`.

Your code must also work if `x_t` is far from every data point or if there is almost no noise.

### Starter
```python
import numpy as np


def solve(data, x_t, keep):
    data, x_t = np.asarray(data, dtype=float), np.asarray(x_t, dtype=float)
    pass
```

### Solution
```python
import numpy as np


def solve(data, x_t, keep):
    data, x_t = np.asarray(data, dtype=float), np.asarray(x_t, dtype=float)
    d = ((x_t - np.sqrt(keep) * data) ** 2).sum(axis=1)
    logits = -d / (2 * (1 - keep))
    w = np.exp(logits - logits.max())
    clean = w @ data / w.sum()
    noise = (x_t - np.sqrt(keep) * clean) / np.sqrt(1 - keep)
    return [clean.tolist(), noise.tolist()]
```

### Files
```python file=problem.py
import numpy as np

from gymkit.spec import Problem


def reference(data, x_t, keep):
    data, x_t = np.asarray(data, dtype=float), np.asarray(x_t, dtype=float)
    logits = -((x_t - np.sqrt(keep) * data) ** 2).sum(axis=1) / (2 * (1 - keep))
    w = np.exp(logits - logits.max())
    clean = w @ data / w.sum()
    return [clean.tolist(), ((x_t - np.sqrt(keep) * clean) / np.sqrt(1 - keep)).tolist()]


def cases():
    rng = np.random.default_rng(4)
    cloud = np.round(rng.normal(size=(50, 3)), 2).tolist()
    return [
        {"_name": "halfway between two points", "data": [[-1], [1]], "x_t": [0], "keep": 0.64},
        {"_name": "one training point", "data": [[2, 3]], "x_t": [5, -1], "keep": 0.36},
        {"_name": "almost pure noise", "data": [[0, 0], [4, 0], [2, 6]], "x_t": [1, 1], "keep": 0.000001},
        {"_name": "almost clean", "data": [[-1, 0], [1, 0]], "x_t": [0.9, 0.05], "keep": 0.9999},
        {"_name": "far from every point", "data": [[0], [1]], "x_t": [80], "keep": 0.99},
        {"_name": "fifty points", "data": cloud, "x_t": [0.3, -0.5, 1], "keep": 0.5},
    ]


def build():
    return Problem(slug="optimal_denoiser", title="The best denoiser there is", difficulty="hard",
                   summary="posterior mean over a finite data set", params=["data", "x_t", "keep"],
                   reference=reference, functional_cases=cases)
```

### Hints
- The best prediction under squared error is the mean of $x_0$ given $x_t$. How likely is each row of `data` after you have seen $x_t$?
- Given row $i$, $x_t$ is Gaussian with mean $\sqrt{\bar\alpha}\,x_i$ and variance ${1}-\bar\alpha$ per coordinate. Use Bayes' rule.
- Far from the data, all densities round to 0. Work with logarithms and subtract the largest before you exponentiate.
- For a fixed $x_t$, the noise is a linear function of $x_0$. What does that say about the two means?

### Editorial
By Bayes' rule, row $i$ has probability

$$w_i\propto\exp\left(-\frac{\|x_t-\sqrt{\bar\alpha}\,x_i\|^2}{2(1-\bar\alpha)}\right)$$

given $x_t$, and the best prediction is the weighted mean $\sum_iw_ix_i$. This is a softmax over the data set, or attention with $x_t$ as the query and the training images as keys and values. Subtract the largest exponent first. Otherwise the test far from the data computes 0/0.

For the noise, solve the mixing formula for $\epsilon$. For a given $x_t$ it is linear in $x_0$, so its mean follows from the mean of $x_0$: $\hat\epsilon=(x_t-\sqrt{\bar\alpha}\,\hat x_0)/\sqrt{1-\bar\alpha}$. That is why it does not matter in principle whether a network predicts the image or the noise.

Look at the extremes. With almost pure noise the prediction is the mean of the data set, a blurry average image. With almost no noise it is the nearest training image.

This perfect denoiser has a problem. Sampling with it returns exact copies of training images. Real diffusion models create new images because their network **cannot** represent this function and smooths it. In that sense they work because they are not optimal.

## Boss · Train a diffusion model in a minute
id: tiny_diffusion
difficulty: hard
minutes: 60
concepts: diffusion model, training, sampling

Train a generative model from scratch. `data` holds 600 points in the plane. They form several separate islands on a circle, and the number of islands differs between the data sets. Return `n` **new** points from the same distribution.

The grader checks four things for each of two data sets:

- At least 85% of your points lie on an island.
- Every island gets a fair share, at least 40% of what an equal split would give it.
- The points on an island are spread out, not collapsed to its center.
- They are new. Copies of training points do not count.

You have 60 seconds per data set on one CPU thread. The starter draws from one big Gaussian. Most of its points land where there is no data.

We recommend a diffusion model that predicts the noise. A small MLP is enough. Decide on a noise schedule, on how the network gets to know the time step, and on the sampler. If another method passes, that is fine too.

### Starter
```python
import torch


def solve(data, n):
    X = torch.tensor(data, dtype=torch.float32)
    torch.manual_seed(0)
    # One Gaussian around everything. Most samples land where there is no data.
    return (X.mean(dim=0) + X.std(dim=0) * torch.randn(n, 2)).tolist()
```

### Solution
```python
import torch
import torch.nn as nn


def solve(data, n):
    X = torch.tensor(data, dtype=torch.float32)
    torch.manual_seed(0)
    steps = 60
    beta = torch.linspace(0.001, 0.15, steps)
    alpha = 1 - beta
    keep = alpha.cumprod(dim=0)
    model = nn.Sequential(nn.Linear(6, 96), nn.SiLU(), nn.Linear(96, 96), nn.SiLU(), nn.Linear(96, 2))

    def predict(x, t):
        a = keep[t][:, None]
        level = torch.cat([a.sqrt(), (1 - a).sqrt(), (1 - a).log() / 5, a.log() / 5], dim=1)
        return model(torch.cat([x, level], dim=1))

    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    rate = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, 4000)
    for _ in range(4000):
        x0 = X[torch.randint(len(X), (256,))]
        t = torch.randint(steps, (256,))
        noise = torch.randn_like(x0)
        a = keep[t][:, None]
        loss = ((predict(a.sqrt() * x0 + (1 - a).sqrt() * noise, t) - noise) ** 2).mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        rate.step()
    with torch.no_grad():
        x = torch.randn(n, 2)
        for t in reversed(range(steps)):
            noise = predict(x, torch.full((n,), t))
            x = (x - beta[t] / (1 - keep[t]).sqrt() * noise) / alpha[t].sqrt()
            if t:
                var = beta[t] * (1 - keep[t - 1]) / (1 - keep[t])
                x = x + var.sqrt() * torch.randn_like(x)
    return x.tolist()
```

### Files
```python file=problem.py
import signal

import numpy as np

from gymkit.spec import Problem


def _limited(fn, seconds=60):
    """Stop a run that would hold the grader."""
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

SETS = {"six islands": (6, 0.12, 1), "five islands, turned": (5, 0.10, 2)}
RADIUS = 1.5


def islands(name):
    k, spread, seed = SETS[name]
    angles = 2 * np.pi * np.arange(k) / k + seed
    return RADIUS * np.stack([np.cos(angles), np.sin(angles)], axis=1), spread, seed


def cases():
    out = []
    for name in SETS:
        centers, spread, seed = islands(name)
        rng = np.random.default_rng(seed)
        X = centers[rng.integers(0, len(centers), size=600)] + spread * rng.normal(size=(600, 2))
        out.append({"_name": name, "data": np.round(X, 4).tolist(), "n": 500})
    return out


def compare(got, want, case):
    S = np.asarray(got, dtype=float)
    assert S.shape == (case["n"], 2), f"return {case['n']} points [x, y]"
    assert np.isfinite(S).all(), "your samples contain nan or inf"
    X = np.asarray(case["data"])
    copies = (np.sqrt(((S[:, None] - X[None]) ** 2).sum(axis=2)).min(axis=1) < 1e-4).mean()
    assert copies < 0.02, f"{copies:.0%} of your samples are copies of training points: generate new ones"
    centers, spread, _ = islands(case["_name"])
    d = np.sqrt(((S[:, None] - centers[None]) ** 2).sum(axis=2))
    on = d.min(axis=1) < 4 * spread
    share = np.bincount(d.argmin(axis=1)[on], minlength=len(centers)) / len(S)
    width = float(np.sqrt((d.min(axis=1)[on] ** 2).mean() / 2)) if on.any() else 0
    print(f"{case['_name']}: {on.mean():.0%} on an island, smallest island {share.min():.0%}, spread {width:.3f} (data {spread})")
    assert on.mean() >= 0.85, f"only {on.mean():.0%} of your samples land on an island, need 85%"
    assert share.min() >= 0.4 / len(centers), f"one island gets only {share.min():.1%} of your samples: the generator misses part of the data"
    assert width >= 0.5 * spread, f"your islands have spread {width:.3f}, but the data has {spread}: the samples have collapsed"


def reference(data, n):
    return "new samples that cover every island"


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
    return Problem(slug="tiny_diffusion", title="Boss · Train a diffusion model in a minute", difficulty="hard",
                   summary="train and sample a small diffusion model", params=["data", "n"],
                   reference=reference, functional_cases=cases, compare=compare, call=call)
```

### Hints
- Write training first. Draw random rows, random steps $t$ and noise. Mix them with $\bar\alpha_t$ and predict the noise. Watch the loss. A model that always answers 0 has a loss of 1.
- About 50 steps are enough in two dimensions. At the last step $\bar\alpha$ should be close to 0, because sampling starts from pure noise.
- Give the network the noise level as extra inputs, for example $\sqrt{\bar\alpha_t}$ and $\sqrt{1-\bar\alpha_t}$. A single number $t$ from 0 to 50 is much too large next to the other inputs.
- Sample from $t=T$ down to 1 with the formula from the lesson. Add no noise in the last step.
- If points lie between the islands, train longer and let the learning rate fall toward zero at the end.

### Editorial
The solution follows the lesson *Remove noise until an image appears*.

**Schedule.** 60 steps with $\beta$ from 0.001 to 0.15. The product $\bar\alpha_T$ is about 0.01, so the last state is close to pure noise. If it were 0.3, sampling would start from the wrong distribution, and the islands would get uneven shares.

**Network.** An MLP with two hidden layers of 96. Its inputs are the point and four numbers that describe the noise level. The best noise prediction changes a lot with $t$. At high noise it points away from the center of the data, and at low noise away from the nearest island. A network without $t$ has to average the two.

**Training.** 4,000 steps with batches of 256, each with new noise and new time steps, so the 600 points never look the same. The learning rate falls to zero along a cosine. This removes the last few percent of points between the islands.

**Sampling.** At each step remove a part of the predicted noise and add fresh noise with the posterior variance. Leave the fresh noise out of this formula and the islands shrink, while some of them get far too few points. If you want a sampler without randomness, use the DDIM formula instead.

Test your model with statistics, not with a single picture. Count points per island, measure their spread, and look for copies. A GAN often fails the second check, because its loss does not notice a missing island. A Gaussian mixture with the right number of components would pass as well, and for data in two dimensions it is the better tool. Diffusion wins when nobody can write down the shape of the data.
