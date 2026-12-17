---
id: quantum-computing
title: Quantum computing · Algorithms and error correction
publish: upload
langs: python
gpu: false
order: 5
---

Start with eight guided lessons on why quantum computing might help a chemist. Compare two molecular shapes in a simulator, then follow the evidence to a proposed speedup. In each of five advanced units, work through examples, solve problems and test your reasoning in Python. Five research seminars connect these tools to experiments and proposals in quantum simulation, hardware, algorithms and chemistry. Bring complex linear algebra, tensor products, probability and basic Python. Six review tracks cover the circuit foundations. The final assignment is a referee report on a published chemistry calculation.

- [Validating and certifying stabilizer states](https://arxiv.org/abs/1808.10786) derives fidelity bounds from incomplete data.
- [IBM Quantum Learning · Quantum channels](https://quantum.cloud.ibm.com/learning/en/courses/general-formulation-of-quantum-information/quantum-channels/representations-of-channels) develops operator representations of noise.
- [IBM Quantum Learning · Stabilizer codes](https://quantum.cloud.ibm.com/learning/en/courses/foundations-of-quantum-error-correction/stabilizer-formalism/stabilizer-codes) connects commutation rules to quantum error correction.
- [Hamiltonian simulation by qubitization](https://arxiv.org/abs/1610.06546) develops the walk underlying the final algorithm.
- [Quantum chemistry through tensor hypercontraction](https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.2.030305) supplies the resource estimates for the referee report.
- [IBM Quantum Learning · Single systems](https://quantum.cloud.ibm.com/learning/en/courses/basics-of-quantum-information/single-systems/quantum-information): Explore complex amplitudes, measurement and gates.
- [IBM Quantum Learning · Multiple systems](https://quantum.cloud.ibm.com/learning/en/courses/basics-of-quantum-information/multiple-systems/quantum-information): Work through tensor products, partial measurements and entanglement.
- [Grover's algorithm](https://quantum.cloud.ibm.com/learning/en/modules/computer-science/grovers): See the geometry of amplitude amplification and a Qiskit implementation.
- [Repetition codes](https://quantum.cloud.ibm.com/learning/en/courses/foundations-of-quantum-error-correction/correcting-quantum-errors/repetition-codes): Derive the failure probability and explore the quantum bit-flip code.
- [Reinforcement learning control of quantum error correction](https://pubmed.ncbi.nlm.nih.gov/42420457/): See how researchers adjust a processor as its behavior drifts.
- [Quantifying quantum computational advantage on a processor of ultracold atoms](https://journals.aps.org/prx/abstract/10.1103/5mqb-3by1): Examine a sampling benchmark for a system of interacting atoms.
- [Classical quantum chemical solution of the FeMo-cofactor model](https://pubmed.ncbi.nlm.nih.gov/42905822/): Explore how better classical methods change the case for quantum computing.
- [IBM Quantum Learning · Phase estimation](https://quantum.cloud.ibm.com/learning/en/courses/fundamentals-of-quantum-algorithms/phase-estimation-and-factoring/phase-estimation-procedure): Derive the output distribution for an arbitrary eigenphase.
- [Initial state preparation for quantum chemistry](https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.5.040339): Compare state preparation cost with the number of repetitions it saves.
- [Evaluating the evidence for exponential quantum advantage in ground-state quantum chemistry](https://www.nature.com/articles/s41467-023-37587-6): Examine which assumptions a speedup depends on.

# 00 · Why quantum computing?
Compare two molecular shapes in a simple model. Learn to read a circuit, predict measurements and test what the evidence supports.

## Why can a small molecule be hard to model?
id: quantum_start
difficulty: easy
minutes: 7
summary: Find out where the work goes in a chemistry calculation and when a shortcut changes everything.
concepts: computational cost, quantum simulation, classical algorithms

<span class="qc-tag">Unit 0 · Why quantum computing? · 1 of 8</span>

Imagine a chemist who can hold the same molecule in two shapes, A and B. She asks you to calculate **which shape has the lower electronic energy**. You have a computer, a description of the two shapes and a weekend. Where would you start?

First, fix the positions of the nuclei in each shape. The electrons feel the pull of the nuclei and repel one another. Moving one electron changes what the others experience. To estimate the energy well, we may need to describe how they behave together.

<figure class="quantum-photo">
<img class="quantum-art" src="/static/quantum-light.webp" alt="A wave splitting into two paths.">
<figcaption>Our first model will have just two places for an electron to go. The way its two wave contributions combine will let us read an energy from a single bit.</figcaption>
</figure>

#### A calculation that grows faster than it looks

Start with an easier counting problem. Give each of three switches two positions. With one switch you have two settings. A second switch doubles the list. A third doubles it again.

```text
0     →    00    →    000   001
           01    →    010   011
1     →    10    →    100   101
           11    →    110   111
```

Suppose a program stores one 16-byte number for every setting. At 30 switches the list has 2³⁰ entries and fills 16 GiB. Ten more switches multiply that by 1,024, bringing the total to 16 TiB.

In chemistry, one such switch might record whether a particular electron state is occupied. A fixed electron count already rules out many settings. For exactly two occupied states among four, the possible strings are 1100, 1010, 1001, 0110, 0101 and 0011.

**Try a shortcut.** If each occupied state contributes its own fixed energy and the electrons do not interact, do you need to check all six strings to find the lowest energy?

<details class="qc-prep"><summary>Compare your reasoning</summary><p>Choose the two cheapest states. For energies 1, 2, 4 and 8, the minimum is 3. Now charge an extra 5 whenever the first two are occupied together. Their cost rises to 8 and the first and third win at 5. Interactions can spoil a simple shortcut. Other classical shortcuts may still work.</p></details>

That distinction will matter throughout the course. An enormous list tells us how expensive one method would be. To argue for a speedup we have to compare with the best method we can actually use.

#### Our plan for the course

A **quantum computer** uses controlled quantum systems to process information. We’ll use a tiny one to model another quantum system. We can check its answers by hand before trusting it with a harder problem.

In these eight lessons you’ll build and test a model of shapes A and B. In the next five units you’ll learn how to verify a preparation, protect it from errors, read out an energy and estimate the cost. Your final assignment is to review a published quantum chemistry proposal.

#### What are researchers trying to make possible?

Imagine three teams working on the chemist’s problem. One tries to make a physical system reveal something hard to calculate. Another tries to keep that system accurate long enough to use it. A third writes a faster program for the computer already on the chemist’s desk. Progress by any team changes what experiment is worth doing next.

**Five research seminars · December 2026.** Each advanced unit returns to a real study. In your notebook, separate what the team measured from what it predicted. Then name a test that could change your verdict.

<details class="qc-prep"><summary>Preview the five research questions</summary>
<ol>
<li><a href="#/gym/quantum-computing/atom_correlations">Simulation</a> · Can photographs of atoms reveal how a disturbance spreads?</li>
<li><a href="#/gym/quantum-computing/logical_hardware">Hardware</a> · When does adding more imperfect parts make a computer more reliable?</li>
<li><a href="#/gym/quantum-computing/noisy_phase">Algorithms</a> · Could extra measurements let us work with a smaller machine?</li>
<li><a href="#/gym/quantum-computing/hybrid_subspace">Chemistry</a> · Which part of the calculation should a quantum device do?</li>
<li><a href="#/gym/quantum-computing/moving_benchmark">Evidence</a> · What if an ordinary computer catches up?</li>
</ol>
</details>

**Before each experiment**, predict a result. Then write down what you saw and one assumption that matters. Arithmetic is enough to begin. Later units use complex numbers, matrices, tensor products, probability and Python. Six optional review tracks follow the main course.

**Next.** [How can one physical system stand in for another?](#/gym/quantum-computing/physical_qubit)

## How can a particle carry information?
id: physical_qubit
difficulty: easy
minutes: 5
summary: Choose two physical states, label the outcomes and interpret a record of repeated runs.
concepts: qubits, preparation, measurement, sampling

<span class="qc-tag">Unit 0 · Why quantum computing? · 2 of 8</span>

In the chemist’s model, keep just one electron and two sites, left and right. If we put detectors at the sites, which one will click? Call the left result 0 and the right result 1. Assume a perfect detector and exactly one click per run.

A **bit** is the answer we record. A **qubit** is the two-level quantum system we control before we read that answer. For instance, a processor can use two internal energy levels of a trapped ion. The ion stays in the trap. We choose one level to represent the electron on the left and the other to represent it on the right.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 168" role="img" aria-label="Left site maps to the lower ion level and bit zero. Right site maps to the upper level and bit one.">
<g class="q-label"><text x="64" y="22">Model site</text><text x="215" y="22">Ion level</text><text x="349" y="22">Record</text></g>
<path class="q-guide" d="M101 64H330 M101 127H330"/>
<g class="q-gate"><rect x="26" y="109" width="76" height="36" rx="12"/><circle cx="349" cy="127" r="18"/></g>
<g class="q-invert"><rect x="26" y="46" width="76" height="36" rx="12"/><circle cx="349" cy="64" r="18"/></g>
<path class="q-link" d="M168 127H262"/><path stroke="#ffb57b" stroke-width="2" d="M168 64H262"/>
<g class="q-symbol"><text x="64" y="70">Right</text><text x="64" y="133">Left</text><text x="349" y="133">0</text><text x="349" y="70">1</text></g>
<g class="q-label"><text x="215" y="56">Upper</text><text x="215" y="119">Lower</text></g>
</svg>
<figcaption>The labels are our choice. The actual energy gap in the ion need not equal the energy gap in the molecule. We must program the dynamics of our model.</figcaption>
</figure>

#### One shot at a time

We **prepare** the ion by putting it in a chosen starting state. A controlled pulse can change that state. Finally we **measure** it and record a bit. This complete run is a **shot**. To repeat the experiment, start again with a fresh preparation.

Suppose you repeat the same procedure twelve times and get this record.

```text
0   1   1   0   0   0   1   0   0   1   0   0
```

**In your notebook**, estimate the chance of a left click. Would you expect the next twelve runs to produce the same sequence?

<details class="qc-prep"><summary>Count the clicks</summary><p>Eight zeros in twelve runs give an estimate of 8/12, about 67%. The next batch can differ even when the preparation is identical. This short record cannot establish that the underlying chance is exactly ⅔.</p></details>

A classical device could produce the same record by tossing a biased coin. We need a way to tell whether our quantum system stores information beyond the odds of a left click.

**Next.** [What can the probabilities leave out?](#/gym/quantum-computing/reading_amplitudes)

## From probabilities to amplitudes
id: reading_amplitudes
difficulty: easy
minutes: 6
summary: Turn a pair of signed numbers into a prediction, then test it with repeated measurements.
concepts: state vector, amplitudes, Born rule, normalization

<span class="qc-tag">Unit 0 · Why quantum computing? · 3 of 8</span>

A classical coin with a 36% chance of heads has a 64% chance of tails. Those two numbers tell us everything we need to predict the next toss. Let’s make a quantum preparation with the same odds.

For the pure states in this lesson we can use a pair of real numbers, written `[a, b]`. The first number belongs to the left site and the second to the right. They are **amplitudes**. In this measurement, square each one to get the corresponding probability.

<section class="qc-example">
<span class="qc-tag">Worked example · Reading a state</span>
<h4>What does [0.6, −0.8] predict?</h4>
<ol>
<li><b>Left.</b> Square 0.6 to get 0.36. Expect about 36 zeros in 100 shots.</li>
<li><b>Right.</b> Square −0.8 to get 0.64. A negative amplitude can give a positive probability.</li>
<li><b>Check the total.</b> The two probabilities add to 1. This is called normalization.</li>
</ol>
<details><summary>Would [0.5, 0.5] give even odds?</summary><p>Its squares add to only 0.5, so it is not a normalized state. For two equal positive amplitudes we need 2s² = 1. That gives s = 1/√2, about 0.707.</p></details>
</section>

#### Try the measurement

Press **Run 100 shots** twice. Record the number of zeros each time. The Chance column is the theoretical prediction. Count shows what happened in your sample. The simulator lets us inspect the amplitudes because it calculated them. A detector on the device returns just the bit.

```widget
quantum mode=shots
```

The dot sits on a circle because its coordinates satisfy a² + b² = 1. Choose the last two preparations. Watch the dot move while the chances stay fixed. We’ll use the shorthand **s = 1/√2** from here on.

**Predict.** If a colleague secretly picks either `[s, s]` or `[s, −s]` and gives you a million left/right readings, how would you identify the sign?

<details class="qc-prep"><summary>Check the limit of this measurement</summary><p>You cannot. Each preparation gives equal probabilities for both results. More trials make the estimate more precise but leave the two predictions identical.</p></details>

The rule extends to complex amplitudes by taking the squared magnitude. For example, the imaginary number i has magnitude 1, so i × s and s have the same squared magnitude. This probability rule is called the **Born rule**.

**Next.** [Can we turn a hidden sign into a visible difference?](#/gym/quantum-computing/wave_signs)

## How can two possibilities cancel?
id: wave_signs
difficulty: easy
minutes: 7
summary: Predict how interference changes the result of a one-qubit experiment.
concepts: superposition, interference, relative phase, Hadamard gate

<span class="qc-tag">Unit 0 · Why quantum computing? · 4 of 8</span>

Imagine two ripples on a pond meeting at a point. Two crests raise the water higher. A crest meeting an equal trough leaves the surface level. In a quantum calculation we add amplitudes for indistinguishable alternatives leading to the same outcome. We square the magnitude **after** adding them.

A state like `[s, s]` is a **superposition** of left and right. Both sites contribute to a single quantum state. The relative sign between the contributions is information we can use. A gate is a controlled operation on that state.

#### Build a measurement that can see the sign

The **Hadamard gate**, H, combines the two amplitudes. It sends their sum to output 0 and their difference to output 1. Divide both by √2 to keep the state normalized.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 182" role="img" aria-label="Equal signs give a sum of one and a difference of zero after scaling. Opposite signs give a sum of zero and a difference of one.">
<g class="q-label"><text x="72" y="23">Input</text><text x="201" y="23">Sum / √2</text><text x="328" y="23">Difference / √2</text></g>
<path class="q-guide" d="M16 98H384"/>
<g class="q-symbol"><text x="72" y="66">[s, s]</text><text x="72" y="139">[s, −s]</text></g>
<g class="q-gate"><rect x="155" y="47" width="92" height="24" rx="6"/><rect x="282" y="120" width="92" height="24" rx="6"/></g>
<g class="q-vector"><text x="201" y="65">1</text><text x="328" y="138">1</text></g>
<g class="q-label"><text x="328" y="65">0</text><text x="201" y="138">0</text><text x="201" y="88">reinforce</text><text x="328" y="88">cancel</text><text x="201" y="161">cancel</text><text x="328" y="161">reinforce</text></g>
</svg>
<figcaption>Each row is a separate experiment. Since s = 1/√2, the two equal contributions give 2s/√2 = 1.</figcaption>
</figure>

Set **Middle gate** to **No gate**. At step 2 the state is `[s, s]`. Run 100 shots. Now choose **Z**, which flips the sign of the second amplitude, and run again. Both batches should look like fair coin tosses.

**Before you change steps**, predict which output will disappear for each preparation. Select step 3 to apply H and run both choices again. Each shot starts fresh. We never measure midway through a shot that continues to step 3.

```widget
quantum mode=gates step=2
```

<details class="qc-prep"><summary>Explain the two results</summary><p>With no middle gate, subtraction cancels the two terms for output 1. Every shot gives 0. With Z, addition cancels the two terms for output 0. Every shot gives 1. This is interference. We made a difference in sign affect the odds of an observable result.</p></details>

That change of sign on one component is an example of a **relative phase**. Flipping both signs together would just flip both final amplitudes too. Their squared magnitudes would stay the same.

**Next.** [Read the experiment as a program and predict a new one.](#/gym/quantum-computing/circuit_trace)

## How to read a quantum circuit
id: circuit_trace
difficulty: medium
minutes: 6
summary: Follow a state through a sequence of gates and decide when a measurement would change the answer.
concepts: circuit diagrams, state vectors, gates, measurement

<span class="qc-tag">Unit 0 · Why quantum computing? · 5 of 8</span>

A **circuit** is a program for a quantum system. Read the wire from left to right. Each box applies a gate. The meter on the right turns the final state into an ordinary bit.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 129" role="img" aria-label="A qubit starting at zero passes through H, then Z, then H and is measured.">
<path class="q-wire" d="M38 58H363"/>
<g class="q-gate"><rect x="63" y="37" width="42" height="42" rx="8"/><rect x="225" y="37" width="42" height="42" rx="8"/></g>
<rect class="q-invert" x="144" y="37" width="42" height="42" rx="8"/>
<rect class="q-node" x="312" y="37" width="48" height="42" rx="8"/>
<path class="q-link" d="M322 66A14 14 0 0 1 350 66M336 66L346 47"/>
<g class="q-symbol"><text x="21" y="64">|0⟩</text><text x="84" y="64">H</text><text x="165" y="64">Z</text><text x="246" y="64">H</text><text x="380" y="64">?</text></g>
<g class="q-label"><text x="84" y="104">Split</text><text x="165" y="104">Flip sign</text><text x="246" y="104">Combine</text><text x="336" y="104">Read</text></g>
</svg>
<figcaption>One wire carries one qubit through time. The three boxes act on that same qubit.</figcaption>
</figure>

#### Translate a diagram into numbers

The symbol |0⟩, read “ket zero,” is shorthand for the column vector `[1, 0]`. Likewise |1⟩ means `[0, 1]`. We write the columns sideways to save space. The expression a|0⟩ + b|1⟩ means `[a, b]`.

| After | Rule | State |
|---|---|---|
| Preparation | Start on the left | [1, 0] |
| First H | Sum and difference, each divided by √2 | [s, s] |
| Z | Change the second sign | [s, −s] |
| Last H | Combine again | [0, 1] |

Try replacing Z by **X**. This gate exchanges the two components. Predict the final bit before selecting X in the simulator. Click each numbered step to check your intermediate states.

```widget
quantum mode=gates step=0
```

<details class="qc-prep"><summary>Why does exchanging the components do nothing here?</summary><p>Just before X, the two numbers are equal. Exchanging them leaves [s, s] unchanged. The last H gives [1, 0], so the result is 0. If we applied X to [1, 0] instead, we would get [0, 1]. A gate’s effect depends on its input.</p></details>

#### A measurement in the middle

Return to the Z circuit. Suppose we actually measure after Z, keep the resulting qubit and then apply the last H. Half the time the intermediate measurement leaves |0⟩. The other half it leaves |1⟩. H sends these to `[s, s]` and `[s, −s]`. Either way the final bit is now random.

That is why the simulator’s numbered steps are separate experiments. Reading every intermediate value on real hardware can destroy the interference you wanted to use.

**Next.** [Add a second wire and make the results agree.](#/gym/quantum-computing/joint_states)

## When do two qubits need a joint description?
id: joint_states
difficulty: medium
minutes: 8
summary: Build a pair one gate at a time and show why independent state vectors cannot describe it.
concepts: tensor product, controlled gates, entanglement, Bell state

<span class="qc-tag">Unit 0 · Why quantum computing? · 6 of 8</span>

Imagine a second detector, B. We now write two bits, A first. The four possible readings are 00, 01, 10 and 11. A pure state needs four amplitudes in that order. Start with both qubits at zero. The vector is `[1, 0, 0, 0]`.

#### First try separate preparations

If A has amplitudes `[a, b]` and B has `[c, d]`, a separate preparation gives the joint vector `[ac, ad, bc, bd]`. Choose the component for each bit and multiply. This construction is the **tensor product**, written ⊗.

For example, put H on A and leave B at zero. The two vectors are `[s, s]` and `[1, 0]`. Their product gives `[s, 0, s, 0]`. Only 00 and 10 can appear. Which bit is certain?

<details class="qc-prep"><summary>Read the two possible strings</summary><p>The right bit, B, is always 0. The left bit is equally likely to be 0 or 1. If we also prepared B with H independently, all four amplitudes would be s² = ½ and all four probabilities would be ¼.</p></details>

#### Let A control what happens to B

A controlled X gate, or **CNOT**, flips B on the components where A is 1. Applied to our vector, it moves the amplitude for 10 to 11. Nothing reads A along the way.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 157" role="img" aria-label="H on qubit A followed by a controlled X targeting B moves amplitude from 10 to 11, leaving 00 unchanged.">
<path class="q-wire" d="M55 46H346 M55 112H346"/>
<rect class="q-gate" x="102" y="27" width="38" height="38" rx="8"/>
<path class="q-link" d="M222 46V112"/>
<circle cx="222" cy="46" r="6" fill="#5df3d4"/>
<circle class="q-gate" cx="222" cy="112" r="17"/>
<path class="q-link" d="M209 112H235M222 99V125"/>
<g class="q-symbol"><text x="121" y="52">H</text><text x="29" y="52">A |0⟩</text><text x="29" y="118">B |0⟩</text></g>
<g class="q-label"><text x="222" y="23">Control</text><text x="222" y="149">Target</text><text x="310" y="32">00 → 00</text><text x="310" y="99">10 → 11</text></g>
</svg>
<figcaption>The dot and the circled plus form one gate. The output has equal positive amplitudes for 00 and 11.</figcaption>
</figure>

Leave **Error** at **None**. Move from step 1 to step 2. Find the bar that moved. Predict how many times the bits will disagree, then run 100 shots.

```widget
quantum mode=bell step=1
```

#### Why can’t we split the result back into two vectors?

Our answer is `[s, 0, 0, s]`, a **Bell state**. Suppose it came from two separate vectors. Then ac and bd would both equal s. That forces all four numbers a, b, c and d to be nonzero. But now ad and bc cannot be zero. The proposed factorization is impossible. We call this pure state **entangled**.

**A limit on what we’ve proved.** We knew the full vector because we followed the ideal circuit. If you saw only the recorded bits, a friend could fake the pattern by flipping a fair coin and writing the answer twice. Unit 1 will test that alternative with a second measurement.

**Next.** [Does a hard-to-describe state make a calculation faster?](#/gym/quantum-computing/fair_comparison)

## When would a quantum computer be worth using?
id: fair_comparison
difficulty: medium
minutes: 6
summary: Compare the cost of reliable answers and identify what a genuine speedup would require.
concepts: quantum advantage, repetition, classical baselines, precision

<span class="qc-tag">Unit 0 · Why quantum computing? · 7 of 8</span>

A general pure state of 40 qubits takes 2⁴⁰ amplitudes to write out in full. Yet 20 independent Bell pairs have a short recipe. Prepare each pair with H and CNOT. To reproduce their ordinary bit measurements on a laptop, toss 20 coins and copy each result once.

This is a useful warning. Even an experiment with many entangled pairs can ask a question that a classical computer answers easily.

#### What makes chemistry promising?

The chemist needs one small quantity, the energy difference between two shapes. A quantum algorithm can encode information about energy in a relative phase and then use interference to turn that phase into measurable bits. It can leave the vast majority of the state unobserved. In Unit 3 you’ll build the phase measurement. In Unit 4 you’ll see how energy sets the rate of phase change.

Whether this helps depends on how well a classical method can approximate the answer and how often the quantum machine produces a useful result. Let’s price a hypothetical experiment.

<section class="qc-example">
<span class="qc-tag">Worked example · Time to a reliable answer</span>
<h4>Does a two-minute run beat eight minutes?</h4>
<p>A classical calculation meets the requested accuracy in eight minutes. A quantum run takes two minutes and independently succeeds half the time. Assume we can recognize success for free. Reserve enough time for at least a 95% chance of success.</p>
<ol>
<li><b>Try four runs.</b> All four fail with probability ½ × ½ × ½ × ½ = 1/16. An eight-minute budget gives only 93.75% success.</li>
<li><b>Try five.</b> The chance of five failures is 1/32. Success reaches 96.875%.</li>
<li><b>Price the schedule.</b> Five runs need a ten-minute budget. The classical option meets the reliability goal sooner.</li>
</ol>
<details><summary>What if a better preparation raises success to 80% at the same cost?</summary><p>Two failures now have probability 0.2² = 0.04. Two runs take four minutes and give 96% success. The comparison reverses. This is why state preparation matters.</p></details>
</section>

**For your notebook.** Write one assumption that could change the verdict. What if checking a candidate energy costs more than preparing it? What if a classical shortcut works for shape A but fails for B?

For the research perspective, [Lee and colleagues](https://www.nature.com/articles/s41467-023-37587-6) examine what would justify an exponential speedup for ground-state chemistry. In the final assignment you’ll audit a proposal using published gate counts and explicit assumptions about preparation.

**Next.** [Run the chemist’s two-site experiment.](#/gym/quantum-computing/energy_lab)

## Guided lab · Which shape has lower energy?
id: energy_lab
difficulty: medium
minutes: 9
summary: Compare position and energy measurements, choose a shape and defend the limits of the result.
concepts: measurement basis, energy, interference, experimental design

<span class="qc-tag">Unit 0 · Why quantum computing? · 8 of 8</span>

Return to the chemist’s two shapes. We’ll model one electron on two sites. Both sites have energy 2 in our chosen units. The electron can move between them. A number t, called the **coupling**, describes the strength of that connection. Shape A has t = 1. Shape B has t = 0.6. Assume everything else contributes equally to both totals.

Recall that s = 1/√2. For this model, take the following rule as given. You’ll derive it in [Unit 4](#/gym/quantum-computing/two_level_model).

| Preparation | Energy | Bit after H |
|---|---|---|
| Equal signs [s, s] | 2 − t | 0 |
| Opposite signs [s, −s] | 2 + t | 1 |

The lower energy is called the **ground energy**. Your job is to compare the ground energies, using the same procedure on both shapes.

#### 1 · Decide what to measure

Choose **Shape A** and **Site**. Compare **Equal signs** with **Opposite signs**. For each, run 100 shots and note the fraction of zeros. Would a detector that only reports the site tell you which preparation had lower energy?

#### 2 · Choose a different readout

Predict what happens if you apply H before reading the bit. Select **Energy** and test both preparations. The apparatus reports a bit. The table above tells you how to convert it to energy for the chosen shape.

```widget
quantum mode=sites
```

<details class="qc-prep"><summary>Check your observations for A</summary><p>Both states predict a 50% chance of a left click. In the energy setting, equal signs always give 0, which means 2 − 1 = 1. Opposite signs always give 1, which means 2 + 1 = 3. The final H is the same operation that exposed the hidden sign earlier.</p></details>

#### 3 · Return a result to the chemist

Switch to **Shape B**. Write down both possible energies before looking at the labels. Prepare the lower-energy state and verify your prediction. In your notebook, give the winning shape, the energy difference and one reason the conclusion might fail for a real molecule.

<details class="qc-prep"><summary>Compare with the lab report</summary><p>For B the energies are 2 − 0.6 = 1.4 and 2 + 0.6 = 2.6. Shape A has the lower ground energy by 0.4 model units. We assumed equal contributions from everything outside the model. If those raise A relative to B by 0.5, B wins by 0.1. This tiny calculation is also easy to solve classically.</p></details>

#### 4 · Test a preparation you cannot trust

Keep **Shape B** and **Energy**. Prepare **Left only**. The final H sends `[1, 0]` to `[s, s]`. Predict the two peaks, then run 100 shots. Estimate the average energy by multiplying each energy by its observed count, adding and dividing by 100.

<details class="qc-prep"><summary>Could the average be an energy you never saw?</summary><p>Yes. With 47 zeros and 53 ones, the average would be (47 × 1.4 + 53 × 2.6)/100 = 2.036. The theoretical mean is 2. Neither is an individual reading. A low average and a reliable ground-state preparation are different claims.</p></details>

#### Before you leave the lab

Close the simulator and try to describe your measurement to another student. Which gate did you add, what did you measure, and what did you learn that a site detector could never tell you?

<details class="qc-prep"><summary>Check your explanation before Unit 1</summary><p>Both energy states put half the probability on each site. H combines the amplitudes so that equal signs give 0 and opposite signs give 1. The choice of measurement determines which distinction we can see. If that step is unclear, <a href="#/gym/quantum-computing/wave_signs">replay the interference experiment</a>.</p></details>

The chemist now wants to include a second particle. Before trusting a calculation with two qubits, she needs to check whether the device can prepare them in the right joint state. We’ll test it on a pair whose behavior we can predict by hand.

**Continue to Unit 1.** [Can two detectors tell an entangled pair from a shared coin?](#/gym/quantum-computing/quantum_intro)

# 01 · Entanglement and measurement
Derive a state-independent Bell fidelity bound, simulate a partial trace and quantify how decoherence and sampling affect the claim.

## What can you learn from two bits?
id: quantum_intro
difficulty: medium
minutes: 11
summary: Run a two-qubit experiment and discover why the choice of measurement matters.
concepts: qubits, measurement basis, interference, entanglement

In the [two-site lab](#/gym/quantum-computing/energy_lab), one qubit represented two possible locations. Now we use **two qubits**. Each shot produces two bits, one from A and one from B. Our question changes from “Which site clicked?” to “Do the two bits agree?”

Recall the [pair we built with CNOT](#/gym/quantum-computing/joint_states). Its amplitudes in the order 00, 01, 10, 11 were [s, 0, 0, s], with s = 1/√2. Each bit looks random on its own. Together they always agree in a direct measurement.

One possibility is **entanglement**. An entangled pair has a joint quantum state that we cannot reproduce by preparing the two qubits separately, even if we coordinate those preparations with a shared coin. Before we accept that explanation, let’s see how far the coin alone can get us.

<aside class="qc-objective"><span class="qc-tag">Unit 01 of 05 · Learning goal</span><p>Design a measurement that distinguishes two sources, then use noisy data to estimate how often each source was used.</p></aside>

#### Two sources, identical results

One source flips a fair coin and prepares both qubits as 0 for heads or both as 1 for tails. The other prepares an entangled state called a **Bell pair**. Read both qubits in the usual way, called a Z measurement. Either source produces a record like this.

```text
00   11   11   00   11   00   00   11
```

One **shot** means preparing a fresh pair and measuring it once. The two sources give exactly the same probabilities. Even a million shots in this setting could not tell them apart.

#### Change what you measure

We’ll use the same last gate as in the chemistry lab. **Z readout** means measuring directly. **X readout** means applying H to each qubit and then measuring. The X here names the measurement basis. Leave the simulator’s Error menu at **None**.

1. **Predict.** If we apply H to each member of a fixed 00 pair, how often should the two bits disagree? List the four possible outputs first.
2. **Measure in Z.** The simulator prepares the Bell pair. At step 3 select **Run 100 shots**. Add the counts for 01 and 10 to find the number of disagreements.
3. **Measure in X.** Select **H on both** at step 4. Run 100 fresh shots. Compare the number of disagreements with your prediction for 00.

```widget
quantum mode=bell step=3
```

#### Why does the coin give a different answer?

For a fixed 00 input, H gives each qubit equal odds independently. All four strings occur with probability ¼. Two of them, 01 and 10, disagree. Starting from 11 changes some signs but leaves all four probabilities at ¼. So the shared coin gives **50% disagreements** in X.

A Bell pair contains both contributions in the same state. We add their amplitudes before squaring, just as we did with one qubit. Follow the paths to a single mismatch, 01.

<details class="qc-prep"><summary>Work through the cancellation for 01</summary><p>Each component starts with amplitude s. From 00 the two H gates contribute s × s = ½ to the path to 01. From 11 they contribute s × (−s) = −½. The combined amplitude is s/2 − s/2 = 0. Swapping A and B gives the same cancellation for 10. That leaves only matching outcomes.</p></details>

**Check yourself.** In 100 X shots, how many disagreements would you expect from a batch with 80 Bell trials and 20 coin trials?

<details class="qc-prep"><summary>Count the trials that can disagree</summary><p>Only the coin trials contribute, giving 20 × ½ = 10 expected disagreements. Now reverse that reasoning. If you observe the disagreements, can you estimate the number of coin trials?</p></details>

#### Read a laboratory record

Suppose an unknown device sends a Bell pair on some trials and a shared coin on the rest. Assume ideal detectors. Here are illustrative counts from fresh preparations, with the same mixing fraction in both settings.

| Setting | 00 | 01 | 10 | 11 | Total |
|---|---|---|---|---|---|
| Z | 98 | 0 | 0 | 102 | 200 |
| X | 83 | 16 | 14 | 87 | 200 |

<section class="qc-example">
<span class="qc-tag">Worked example 01</span>
<h4>How often did the source send a Bell pair?</h4>
<p>Let f be the fraction of Bell trials. Use the X row to estimate f.</p>
<ol>
<li><b>Count disagreements.</b> The 01 and 10 columns give 16 + 14 = 30. The observed rate is 30/200 = 0.15.</li><li><b>Write the prediction.</b> A Bell trial never disagrees in X. A coin trial disagrees half the time. The predicted rate is 0 × f + ½ × (1 − f).</li><li><b>Solve and check.</b> Set 0.15 = ½ × (1 − f). This gives f = 0.70. Of 200 trials, about 60 would be coin trials, producing 30 disagreements on average.</li>
</ol>
<details><summary>Could the Z row alone give the same estimate?</summary><p>No. Both sources always match in Z, so every value of f predicts the same Z distribution. The 70% estimate also depends on our two-source model. We will drop that assumption in the next lecture.</p></details>
</section>

**Your turn.** [Interpret a new pair of measurements](#/gym/quantum-computing/bell_counts).

**Next lesson.** [Can a different source explain these same 30 disagreements?](#/gym/quantum-computing/same_counts)

## Lab notebook · Infer the mixture
id: bell_counts
difficulty: medium
minutes: 5
concepts: measurement basis, conditional probability, statistical inference

<p class="qc-practice">Problem set 01 · <a href="#/gym/quantum-computing/quantum_intro">Revisit the worked example</a></p>

A device sends a positive-sign Bell pair with probability f and a shared random bit otherwise. An ideal X measurement gives a mismatch with probability zero on a Bell trial and ½ on a shared-bit trial. In Z, the bits always match for both sources.

| Setting | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| Z | 149 | 0 | 0 | 151 |
| X | 121 | 29 | 31 | 119 |

Estimate f by matching the predicted X mismatch rate to the observed frequency. Then use the fitted model to predict the **expected number** of X mismatches in 500 fresh trials. Give both rates as decimals between 0 and 1.

### Blanks
Observed X mismatch rate [[0.20 ± 0.0001]]. Estimated Bell fraction [[0.60 ± 0.0001]]. Expected number of mismatches [[100]].

### Hints
- Only the 01 and 10 columns count as mismatches. Use the X row alone for the denominator.
- Only the shared-bit trials can disagree, and half of them do so on average.
- Multiply the predicted mismatch probability by the number of future trials.

### Explanation
The X row contains 300 trials with 29 + 31 = 60 mismatches. The observed rate is 0.20. Because only half the shared-bit trials are expected to disagree, their estimated fraction is twice 0.20, or 0.40. That leaves 0.60 for Bell pairs. The model predicts 500 × 0.20 = 100 disagreements on average.

You estimated the fraction under the stated two-source model. In the [next lesson](#/gym/quantum-computing/same_counts), try a different explanation for the disagreements in the worked example.

## Can two different sources explain the same counts?
id: same_counts
difficulty: medium
minutes: 5
summary: Use the same measurement record to test two explanations and identify what the data actually determine.
concepts: statistical inference, phase errors, model assumptions

Return to the [worked example](#/gym/quantum-computing/quantum_intro). In Z all 200 pairs agreed. In X we saw 30 disagreements out of 200. We estimated that the source sent our target Bell pair 70% of the time. A lab partner looks at the same numbers and gets **85%**. Where did the extra 15 percentage points come from?

Let’s use the observed rates as if they were exact while we compare the explanations. We’ll account for the uncertainty from 200 shots later.

#### Two explanations for 30 disagreements

Our target has equal signs on the amplitudes for 00 and 11. Call it the **plus pair**. A Z gate on the first qubit changes the sign on 11. Call that the **minus pair**. Both pairs still give only 00 and 11 in Z.

**Make a prediction.** What will the minus pair do in X? In the simulator choose **Z on A** under Error. Compare step 3 with step 4, **H on both**. Run 100 shots at each step. Switch back to **None** to check the plus pair.

```widget
quantum mode=bell step=3
```

<details class="qc-prep"><summary>Which outcomes changed?</summary><p>In X the plus pair always agrees. The minus pair always disagrees. Changing the sign switches which outputs cancel, just as it did in the one-qubit interference experiment.</p></details>

Now count how many trials each explanation needs to produce 30 disagreements on average.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 182" role="img" aria-label="Of 200 trials, model A uses 140 plus pairs and 60 coin trials. Model B uses 170 plus pairs and 30 minus pairs. Both predict 30 disagreements in X.">
<g class="q-label"><text x="200" y="21">A · Half the coin trials disagree</text><text x="200" y="108">B · Every minus pair disagrees</text></g>
<g class="q-gate"><rect x="20" y="33" width="250" height="36" rx="6"/><rect x="20" y="120" width="304" height="36" rx="6"/></g>
<g class="q-invert"><rect x="274" y="33" width="106" height="36" rx="6"/><rect x="328" y="120" width="52" height="36" rx="6"/></g>
<g class="q-symbol"><text x="145" y="57">140 plus</text><text x="327" y="57">60 coin</text><text x="172" y="144">170 plus</text><text x="354" y="144">30</text></g>
</svg>
<figcaption>Expected counts for 200 trials. Both explanations give 170 agreements in X, but they assign those agreements to different preparations.</figcaption>
</figure>

- **A · Shared coin.** Of the 60 coin trials, about 30 agree and 30 disagree. The other 140 trials are plus pairs. The fraction prepared as plus pairs is 140/200 = 70%.
- **B · Sign error.** All 30 minus pairs disagree. The remaining 170 trials are plus pairs. Now the fraction is 170/200 = 85%.

**Try a new record.** Suppose 10 of 100 pairs disagree in X and none disagree in Z. What fraction of plus pairs would each explanation predict?

<details class="qc-prep"><summary>Check both estimates</summary><p>A needs 20 coin trials, leaving 80 plus pairs. B needs 10 minus pairs, leaving 90 plus pairs. Even perfectly precise disagreement rates cannot tell us which recipe the source used.</p></details>

#### Change the question

The chemist needs to know how well the output will work in the next calculation. She can test the state that arrived even if the device kept no record of how it was made. Imagine an ideal test that accepts the plus pair with certainty and rejects every state perpendicular to it. The probability of passing this test is called **fidelity** to the plus pair. We use the squared-overlap convention throughout.

A coin trial can also pass that test. In the next lesson you’ll calculate its chance and see why both recipes above give the same fidelity.

**Next.** [Build a matrix for each recipe](#/gym/quantum-computing/bell_matrix).

## From a hidden sign to a density matrix
id: bell_matrix
difficulty: medium
minutes: 8
summary: Build a small matrix one entry at a time and use it to distinguish the source recipe from the state it produces.
concepts: outer product, density matrix, coherence, fidelity

In the [two explanations for the same data](#/gym/quantum-computing/same_counts), one source sometimes sent a shared coin and the other sometimes sent a minus pair. Let’s calculate what arrives at the detector.

In Z, these two sources produce only 00 and 11. For the next few steps, keep just those two entries in that order. In this smaller table, [1, 0] means 00 and [0, 1] means 11. The plus pair is [s, s] and the minus pair is [s, −s], with s = 1/√2.

#### 1 · Make a table of products

For a single pure state, put the amplitudes down the left and their complex conjugates across the top. Multiply the row and column labels to fill each cell. This is an **outer product**. Our numbers are real, so conjugating them changes nothing.

| Plus pair | 00 (s) | 11 (s) |
|---|---|---|
| 00 (s) | s × s = ½ | s × s = ½ |
| 11 (s) | s × s = ½ | s × s = ½ |

The diagonal gives the ordinary Z probabilities. The other two entries track how the components can interfere. We call these entries **coherences**.

**Your turn.** Replace the second s with −s on both edges. Which cells change sign?

<details class="qc-prep"><summary>Check the minus pair</summary><p>The diagonal still reads ½, ½ because each sign there appears twice. Both off-diagonal entries become −½. The Z probabilities alone hide the difference.</p></details>

#### 2 · Average over preparations

When the source randomly chooses a preparation, make its product table first, then average the tables with the source probabilities. The result is a **density matrix**, written ρ. A fair shared coin gives 00 half the time and 11 otherwise. Each individual table has a single 1 on its diagonal. Their average has zeros off the diagonal.

| State | Diagonal entries | Off-diagonal entries |
|---|---|---|
| Plus | ½, ½ | ½, ½ |
| Coin | ½, ½ | 0, 0 |
| Minus | ½, ½ | −½, −½ |

All three have the same diagonal. We can compare the recipes by working out just the top right entry. The bottom left is its complex conjugate.

- **A.** 70% plus and 30% coin give 0.70 × ½ + 0.30 × 0 = 0.35.
- **B.** 85% plus and 15% minus give 0.85 × ½ − 0.15 × ½ = 0.35.

Both recipes give the same matrix. That’s a stronger result than matching two sets of counts. **No measurement on the delivered pair alone can distinguish these recipes.**

#### 3 · Ask how well the state matches the target

To test for a normalized target vector, multiply the density matrix by that vector. Then take the inner product of the target with the result. We call this number F. Here the target is the plus pair.

<section class="qc-example">
<span class="qc-tag">Worked example · Fidelity</span>
<h4>How often would the plus-pair test pass?</h4>
<ol>
<li><b>Multiply the first row.</b> For the target [s, s], we get 0.50s + 0.35s = 0.85s.</li>
<li><b>Multiply the second row.</b> We get 0.35s + 0.50s = 0.85s. The result is [0.85s, 0.85s].</li>
<li><b>Take the inner product.</b> Multiply corresponding entries by the conjugated target entries and add. This gives F = 0.85s² + 0.85s² = 0.85.</li>
</ol>
<details><summary>What would the shared coin alone score?</summary><p>Set the off-diagonal entries to zero. Each row gives 0.50s, so F = 0.50. That explains recipe A’s score. The plus trials contribute 0.70 and the coin trials contribute 0.30 × 0.50 = 0.15.</p></details>
</section>

In symbols, the target column is called |Φ⁺⟩ and its conjugate row is ⟨Φ⁺|. The calculation you just did is $F=\langle\Phi^+|\rho|\Phi^+\rangle$.

**Check your understanding.** Suppose the two diagonal entries stay at ½ but the off-diagonal entries fall to 0.20. Predict F before opening the answer.

<details class="qc-prep"><summary>Check your multiplication</summary><p>Each row gives 0.70s. The target therefore passes with probability 0.70. The sum of the diagonal entries is still one. This sum is called the trace.</p></details>

#### 4 · Bring back the missing outcomes

Put 01 and 10 back between 00 and 11. For our two recipes the extra rows and columns are zero. The four corners still contain the numbers you calculated.

$$\rho=\begin{pmatrix}
0.50&0&0&0.35\\
0&0&0&0\\
0&0&0&0\\
0.35&0&0&0.50
\end{pmatrix}.$$

A real device might also produce 01 or 10 in Z. Then our two-entry shortcut fails. We’ll keep all four outcomes and see how much we can prove without reconstructing every cell. For more practice, see [IBM Quantum Learning on density matrices](https://quantum.cloud.ibm.com/learning/en/courses/general-formulation-of-quantum-information/density-matrices/density-matrix-basics).

**Next.** [Bound the fidelity when either measurement can fail](#/gym/quantum-computing/certify_bell).

## Can two measurement settings certify entanglement?
id: certify_bell
difficulty: hard
minutes: 15
summary: Bound the Bell fidelity of an arbitrary two-qubit state using two commuting observables.
concepts: density operators, entanglement witness, Born rule, stabilizers, Bell fidelity

In the [matrix calculation](#/gym/quantum-computing/bell_matrix) we found a fidelity of 0.85 by writing down the whole state. Now the device sometimes produces 01 and 10 too. We have only two sets of counts. Can we say how low the fidelity could be, even in the worst case?

Our target remains the plus pair $\lvert\Phi^+\rangle=(\lvert00\rangle+\lvert11\rangle)/\sqrt2$. A source that prepares A and B separately produces a **product state**. If the source uses a shared random choice to decide which product state to send, it produces a **mixture of product states**. We’ll prove that none of these mixtures can score above ½ on the plus-pair test.

Out of 800 pairs measured in Z, 36 disagree. On a fresh batch of 800 measured in X, 56 disagree. **Can you rule out every mixture of product states?** Assume repeated independent preparations of the same two-qubit state and trusted, ideal measurements. You have no model of the preparation errors.

#### First, reason with counts

For a moment, imagine the source chooses among four types of pairs. Each type has a definite answer to two yes/no questions. Would the bits agree in X? Would they agree in Z? We want the fraction that pass both.

If the true failure rates were 36/800 and 56/800, at most 92 out of every 800 in the population would fail at least one test, on average. A pair that fails twice would be counted twice in that sum. Even in the worst case, at least 708/800 = 0.885 would pass both.

**What still needs proof?** We measured different pairs in each setting. We need to show that the two agreement tests admit a common set of outcomes for an arbitrary quantum state. Then we need to allow for sampling uncertainty.

#### Turn an agreement test into a matrix

Call a matching pair a pass. Label each measured 0 with +1 and each 1 with −1. Multiplying the two signs gives +1 for a pass and −1 for a failure. This product is called the **parity**.

A **projector** keeps components that pass and sets the others to zero. For agreement in Z we keep 00 and 11, so the projector is diagonal with entries [1, 0, 0, 1]. In the last lesson's matrix, the first and last diagonal entries were each 0.50. The pass probability was their sum, 1.

More generally, multiply the density matrix ρ by the projector P and add the diagonal entries of the result. This gives the pass probability $\operatorname{Tr}(\rho P)$. For the projector onto our target it gives exactly the fidelity F.

<details class="qc-prep"><summary>Read the notation used in the proof</summary><p>I is the identity matrix. A ket |ψ⟩ is a column of amplitudes and a bra ⟨ψ| is its conjugate row. Their outer product |ψ⟩⟨ψ| projects onto the normalized state ψ. Averaging such products with preparation probabilities gives a density matrix of trace one.</p><p>A matrix M is positive semidefinite, written M ⪰ 0, if ⟨v|M|v⟩ is nonnegative for every vector v. A projector has this property because this expression is the squared length of the part that passes.</p></details>

#### Why can we combine the two checks?

X exchanges |0⟩ and |1⟩. Z leaves |0⟩ unchanged and negates |1⟩. Consequently $Z\otimes Z$ has diagonal [1, −1, −1, 1]. Adding the identity and dividing by two turns its signs into the pass/fail entries [1, 0, 0, 1].

Write XX for $X\otimes X$ and similarly for ZZ. A check passes when the two local measurement signs multiply to +1. The pass projectors are $P_X=(I+XX)/2$ and $P_Z=(I+ZZ)/2$. Measure X locally by applying H before a Z readout.

On one qubit XZ = −ZX. Try it on |0⟩. Applying Z first and then X gives |1⟩. Reversing the order gives −|1⟩. On two qubits, exchanging XX and ZZ introduces a minus sign on each wire. The signs cancel. The two **agreement checks** commute, even though the individual X and Z measurements on a single qubit do not.

That means we can find states with definite outcomes for both agreement checks. If applying XX leaves a vector unchanged, write +1. If it reverses its sign, write −1. These numbers are its eigenvalues. For example, XX swaps 00 and 11, leaving their sum unchanged and reversing their difference.

| Bell vector, normalization omitted | XX | ZZ |
|---|---|---|
| 00 + 11 | +1 | +1 |
| 00 − 11 | −1 | +1 |
| 01 + 10 | +1 | −1 |
| 01 − 10 | −1 | −1 |

**Read one row.** Which pair passes Z but fails X? The second row is the minus pair you tested in the [sign-error experiment](#/gym/quantum-computing/same_counts). The four rows form the common basis we needed for the counting argument.

#### Prove the bound

Only the target passes both. Thus $P_XP_Z=\lvert\Phi^+\rangle\langle\Phi^+\rvert$. If P tests for a pass, I − P tests for a failure. Because the checks commute, multiplying their failure projectors tests for failing both. Its expectation cannot be negative.

$$(I-P_X)(I-P_Z)\succeq0$$

Expanding gives $I-P_X-P_Z+P_XP_Z\succeq0$. Move the first three terms to the right. The product on the left tests for both passes. The right side counts each pass once and subtracts one. Write $q_X,q_Z$ for the true disagreement probabilities. Taking expectations yields $F\ge (1-q_X)+(1-q_Z)-1$, or

$$F\geq 1-q_X-q_Z.$$

The measurements came from different pairs. We could combine them because they estimate expectations on the same ρ. Multiplying the two pass probabilities would impose an unjustified independence assumption about the two checks.

#### Why one half is the critical value

For any normalized product vector $\lvert a\rangle\otimes\lvert b\rangle$, the squared overlap with the target is $|a_0 b_0+a_1 b_1|^2/2$. Cauchy–Schwarz bounds it by ½. Each vector has length one, so the magnitude of the sum in the numerator is at most 1. Averaging numbers no larger than ½ cannot give a number larger than ½. This proves the ceiling for every mixture of product states. A lower bound above ½ certifies entanglement.

Inserting the observed frequencies gives 0.885. That is a **sample estimate**. Before signing off, derive the tightest interval consistent with exact checks and then account for finite data. [Kalev, Kyrillidis and Linke](https://arxiv.org/abs/1808.10786) treat the general stabilizer-state validation problem.

#### Stress test the certificate

To see how much the sample size matters, switch to a second source with observed disagreement rates of 12% and 20%. Ignoring uncertainty gives a floor of 1 − 0.12 − 0.20 = 0.68. For N shots per setting, add a statistical margin $\sqrt{\log(40)/(2N)}$ to each rate. This one-sided Hoeffding bound allows a 2.5% chance of underestimating each true rate, at most 5% for either. Also add b to each rate if the readout could bias it by up to b in absolute probability.

```widget
quantum mode=certificate
```

Find two ways to lose the certificate without changing either observed frequency. Can collecting more shots compensate for every bias? Interpret each point as a separate fixed-size experiment. Stopping as soon as the curve crosses ½ would need a bound valid under repeated looks at the data.

<details class="qc-prep"><summary>Check two ways to lose the certificate</summary><p>At 800 shots per setting with no bias the floor is about 58.4%. Lower the sample size to 200 and it falls to 48.8%. Alternatively, restore 800 shots and allow 5 percentage points of bias in each rate. The floor drops to 48.4%. More shots shrink the sampling margin, but a bias allowance of 9 percentage points per setting already consumes all 18 points above the threshold.</p></details>

**Next.** [Find the range allowed by exact rates](#/gym/quantum-computing/bell_interval), then [return to the two batches of 800](#/gym/quantum-computing/finite_certificate). If you’re following the lectures, [see what a single detector can tell you](#/gym/quantum-computing/schmidt_spectrum).

## Construct the two worst-case states
id: bell_interval
difficulty: hard
minutes: 8
concepts: convex optimization, Bell diagonal states, identifiability

Suppose the exact failure probabilities for XX and ZZ are 0.12 and 0.20. The target is the unique joint +1,+1 eigenstate. Let d be the weight of the joint −1,−1 eigenspace. The four joint eigenspaces span the two-qubit space. Every nonnegative assignment of weights summing to one is realized by a mixture of Bell states.

Find the **tight** range of target fidelities. To establish tightness, construct a valid distribution at each endpoint before entering the values.

### Blanks
The minimum F is [[0.68 ± 0.0001]]. The maximum F is [[0.80 ± 0.0001]]. At the maximum, the double-failure weight d is [[0.12 ± 0.0001]].

### Hints
- Order the weights as pass both, fail X only, fail Z only, fail both.
- Each marginal counts the double failure once. Express all four weights in terms of d and impose nonnegativity.

### Explanation
The weights are `[0.68 + d, 0.12 − d, 0.20 − d, d]`. Hence d ranges from 0 to 0.12. The endpoint mixtures are `[0.68, 0.12, 0.20, 0]` and `[0.80, 0, 0.08, 0.12]`. Coherences in the Bell basis cannot widen this interval because all three observables are diagonal in that basis. This solves a small optimization problem over density matrices without assuming the source was Bell diagonal.

## Put a confidence level on the certificate
id: finite_certificate
difficulty: hard
minutes: 8
concepts: Hoeffding inequality, multiple comparisons, entanglement certification

The XX measurement gives 56 disagreements in 800 independent shots. ZZ gives 36 in 800. Assume the state is stationary and the measurements ideal. The true fidelity obeys $F\ge1-q_X-q_Z$.

For either check, one-sided Hoeffding gives $\Pr(q-\hat q\ge t)\le e^{-2Nt^2}$. Use the union bound and split a total failure budget of 0.05 equally across both checks. What **95% lower confidence bound** on F follows? Give a decimal. Use natural logarithms.

### Answer
- 0.78896772 ± 0.0005

### Hints
- Each of the two upper bounds on an error rate may fail with probability at most 0.025.
- Add a radius to each measured failure frequency before subtracting both from one.

### Explanation
The common radius is `sqrt(log(40)/1600) ≈ 0.048016`. The bound is `1 − 92/800 − 2 × 0.048016 ≈ 0.78897`. This exceeds ½. Under repeated sampling the procedure covers the true fidelity at least 95% of the time. Calibration bias and drift are outside that guarantee.

## What disappears when you trace out a subsystem?
id: schmidt_spectrum
difficulty: hard
minutes: 14
summary: Relate the reduced density matrix to the singular values of a wavefunction.
concepts: partial trace, Schmidt decomposition, entropy, tensor networks

The [certificate](#/gym/quantum-computing/certify_bell) relied on comparing two detectors. What if detector B goes offline? In Z, A reads 0 for 00 or 01. To get its probability, add those two diagonal entries of the joint density matrix. For the plus pair, that gives ½ + 0 = ½.

We can apply the same rule to the other entries. Keep only terms with the same B label on both sides, then sum over that label. The corner linking 00 to 11 disappears because the B labels differ. So A alone has two equal probabilities and zero coherence. Its matrix is I/2, called the **maximally mixed state**. The pair as a whole still has a single state vector, so it is **pure**.

#### Compute just the information A needs

In the [matrix lesson](#/gym/quantum-computing/bell_matrix) we built a full table of products. The Python lab asks you to skip that large table. Instead, arrange the four amplitudes as two rows, one for each value of A. For the plus pair the rows are [s, 0] and [0, s]. Each row has squared length ½ and their inner product is zero. Those three numbers already give the reduced matrix.

Write a normalized bipartite state as $\lvert\psi\rangle=\sum_{a,b} C_{ab}\lvert a\rangle\lvert b\rangle$. Put A on the rows and B on the columns of C. To predict an observable O acting only on A, expand its expectation and use the orthogonality of the B basis. Terms with different b vanish.

$$\begin{aligned}
(\rho_A)_{aa'}&=\sum_b C_{ab}C^*_{a'b}\\
&=(CC^\dagger)_{aa'}.
\end{aligned}$$

This **partial trace** retains every local expectation because $\langle O\otimes I\rangle=\operatorname{Tr}(O\rho_A)$. For a Bell pair $C=I/\sqrt2$, so $\rho_A=I/2$. The classical mixture of 00 and 11 also gives I/2 locally. Any protocol confined to A, even with arbitrarily many copies, sees identical statistics.

#### Derive the Schmidt coefficients

Take the compact singular value decomposition $C=U\Sigma V^\dagger$. Each singular value gives one term in the Schmidt decomposition,

$$|\psi\rangle=\sum_j\sigma_j|u_j\rangle\otimes|v_j^*\rangle.$$

The complex conjugate on the right vector comes from the adjoint in the matrix factorization. Both sets of vectors are orthonormal. Tracing out B kills the cross terms and gives $\rho_A=U\Sigma^2 U^\dagger$. The nonzero eigenvalues of either reduced state are the squared singular values $p_j=\sigma_j^2$. In the pure-state case the entanglement entropy across the cut is

$$S(A)=-\sum_{p_j>0}p_j\log_2 p_j.$$

For the coefficient matrix with rows `[0.6, 0]` and `[0, 0.8]` the spectrum is 0.36, 0.64. The entropy is about 0.943 bits. The purity is `0.36² + 0.64² = 0.5392`. A local basis change can alter every entry of C while leaving these numbers fixed.

<section class="qc-example">
<span class="qc-tag">Worked example · Partial trace</span>
<h4>Can a single minus sign change the entanglement?</h4>
<ol>
<li><b>Start with equal odds.</b> Take the two rows of C to be [½, ½] and [½, −½]. Each joint outcome has probability ¼. Each row contributes ¼ + ¼ = ½ to its diagonal entry in the reduced matrix.</li>
<li><b>Compute the upper-right entry.</b> Multiply the first row by the conjugate of the second, column by column. The sum is ¼ − ¼ = 0. The reduced matrix is diagonal with eigenvalues ½ and ½.</li>
<li><b>Read the spectrum.</b> The purity is ¼ + ¼ = ½ and the entropy is −2 × ½ × log₂(½) = 1 bit. A is maximally mixed even though the joint state is pure.</li>
</ol>
<details><summary>What changes if you erase the minus sign?</summary><p>The joint counts stay the same. The off-diagonal entries become ½. Both rows of the reduced matrix are now identical, so its eigenvalues are 1 and 0. Its purity is 1 and the entropy falls to zero.</p></details>
</section>

**For the [partial trace lab](#/gym/quantum-computing/reduced_qubit).** Try replacing −½ with i/2. The upper-right entry should be (1 − i)/4. A plus sign on i here means you conjugated the other row.

#### What a classical simulator can discard

A rank-χ approximation retains at most χ Schmidt terms. The optimal squared overlap with a normalized rank-χ state equals the sum of the χ largest weights. To see why, any candidate lives on some χ-dimensional subspace of A. Its squared overlap cannot exceed the weight projected there. In the eigenbasis of ρ the diagonal entries of a rank-χ projector lie in [0,1] and sum to χ. Placing all that budget on the largest eigenvalues maximizes the projected weight. Normalizing the projected state attains the bound.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 147" role="img" aria-label="Schmidt weights 0.58, 0.26, 0.12 and 0.04. Retaining two terms captures 84 percent of the weight.">
<g class="q-label"><text x="143" y="28">Keep two terms</text><text x="335" y="28">Discard</text></g>
<rect class="q-gate" x="16" y="44" width="212" height="42" rx="5"/><rect class="q-gate" x="230" y="44" width="94" height="42" rx="5"/>
<rect class="q-invert" x="326" y="44" width="42" height="42" rx="4"/><rect class="q-invert" x="370" y="44" width="14" height="42" rx="3"/>
<g class="q-symbol"><text x="122" y="71">58%</text><text x="277" y="71">26%</text></g>
<path class="q-link" d="M16 95v7h308v-7"/><path class="q-wire" d="M326 95v7h58v-7"/>
<g class="q-label"><text x="170" y="127">84% retained</text><text x="355" y="127">16%</text></g>
</svg>
<figcaption>Area represents squared singular value. A rank-two approximation on this cut can reach fidelity 0.84.</figcaption>
</figure>

A matrix product state with bond dimension χ has Schmidt rank at most χ across that bond. A slowly decaying spectrum can make a small χ inadequate. One easy cut cannot guarantee an easy simulation. You must examine the other cuts and how the spectra evolve.

## Find a memory bottleneck from a spectrum
id: schmidt_budget
difficulty: hard
minutes: 6
concepts: Schmidt rank, approximation error, tensor networks

Across one cut of a pure many-body state, the largest Schmidt weight is 0.60. Another 400 weights are equal and exhaust the remaining probability. A normalized approximation of rank χ across this cut has maximum squared overlap equal to the sum of the χ largest weights.

What is the minimum χ compatible with a squared overlap of at least 0.995?

### Answer
- 396 ± 0.001

### Hints
- The tail carries 0.40 in total. How much squared overlap do you gain with each extra term?
- Include the leading term in your final rank.

### Explanation
Each tail weight is 0.001. Capturing 0.395 more requires 395 tail terms. With the leading term that gives 396. The state has one dominant coefficient, yet almost the whole tail is needed at this accuracy. This lower bound applies to any matrix product representation using this cut.

## Python lab · Compute the reduced state without the full projector
id: reduced_qubit
difficulty: hard
minutes: 18
concepts: partial trace, complex amplitudes, eigenvalues, numerical linear algebra

The input is a normalized pure state on one qubit A and a D-dimensional system B. `rows` has shape `[2, D, 2]`. Each innermost pair stores a real and an imaginary part of the coefficient C[a,b]. D ranges from 1 to 4,096.

Return `[rho00, Re(rho01), Im(rho01), purity, entropy]` for A. Use base-two entropy and omit zero eigenvalues. Use only the Python standard library. Work in O(D) time with constant auxiliary storage. Building the full joint density matrix would require O(D²) entries.

For `rows = [[[0.6, 0]], [[0, 0.8]]]` return `[0.36, 0, -0.48, 1, 0]`. Use the **upper-right** entry for the coherence. Small floating-point differences are allowed.

### Starter
```python
import math

def solve(rows):
    # Each column is one environment outcome.
    pass
```

### Hints
- The upper-right entry is the sum of C[0,b] times the conjugate of C[1,b]. Python accepts complex(real, imag).
- For a trace-one Hermitian matrix with diagonal p, 1−p and coherence c, the eigenvalue gap is the square root of (2p−1)² + 4|c|².
- Clip a gap a few rounding units above 1 before taking logarithms.

### Solution
```python
import math

def solve(rows):
    p = 0.0
    c = 0j
    for left, right in zip(*rows):
        a, b = complex(*left), complex(*right)
        p += abs(a)**2
        c += a * b.conjugate()
    gap = min(1.0, math.hypot(2*p - 1, 2*abs(c)))
    eig = [(1+gap)/2, (1-gap)/2]
    purity = sum(v*v for v in eig)
    entropy = -sum(v * math.log2(v) for v in eig if v > 0)
    return [p, c.real, c.imag, purity, entropy]
```

### Tests
```python
solve([[[0.6, 0]], [[0, 0.8]]]) == [0.36, 0, -0.48, 1, 0]
solve([[[0, 0]], [[1, 0]]]) == [0, 0, 0, 1, 0]
solve([[[0.7071067811865476, 0], [0, 0]], [[0, 0], [0.7071067811865476, 0]]]) == [0.5, 0, 0, 0.5, 1]
solve([[[0.6, 0], [0, 0]], [[0, 0], [0, 0.8]]]) == [0.36, 0, 0, 0.5392, 0.9426831893]
solve([[[0, 0.5], [0.5, 0]], [[0.5, 0], [0, -0.5]]]) == [0.5, 0, 0.5, 1, 0]
solve([[[0.5, 0], [0, 0], [0, 0.5], [0, 0]], [[0, 0], [0.5, 0], [0, 0], [-0.5, 0]]]) == [0.5, 0, 0, 0.5, 1]
```

### Editorial
Accumulate one diagonal entry and the upper-right coherence as you stream through the columns. The other diagonal follows from normalization. The characteristic polynomial is `λ² − λ + p(1−p) − |c|²`. Its two roots give the entropy and purity. Conjugating the wrong factor flips the imaginary part while leaving the eigenvalues unchanged. A test that checks entropy alone would miss that bug.

## Can a quantum simulator answer a question about matter?
id: atom_correlations
difficulty: hard
minutes: 7
summary: Extract a correlation from atom counts and design a fair test of a sampling advantage.
concepts: analog simulation, many-body dynamics, correlations, classical simulation

<span class="qc-tag">Research seminar 1 of 5 · Quantum simulation</span>

The [reduced-state lab](#/gym/quantum-computing/reduced_qubit) showed how two states can look identical at one detector. Now imagine a row of atoms. If you disturb the left end, how far does the disturbance spread? A picture of the average density can hide the answer.

An **analog quantum simulator** uses one controllable physical system to imitate another. Light forms a grid of wells. An experimentalist adjusts how readily atoms hop between wells and how strongly they interact, lets the atoms evolve, then photographs the occupation of each site. Each fresh run gives one sample.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 173" role="img" aria-label="Four example snapshots across six sites. At sites A and B the occupancy bits are 11, 00, 11 and 00. Both sites are occupied half the time and they always agree.">
<g class="q-label"><text x="51" y="18">Shot</text><text x="158" y="18">A</text><text x="296" y="18">B</text><text x="51" y="49">1</text><text x="51" y="83">2</text><text x="51" y="117">3</text><text x="51" y="151">4</text></g>
<g class="q-gate"><rect x="140" y="26" width="36" height="138" rx="12"/><rect x="278" y="26" width="36" height="138" rx="12"/></g>
<path class="q-guide" d="M88 44H365M88 78H365M88 112H365M88 146H365"/>
<circle cx="112" cy="44" r="9" fill="#5df3d4"/><circle cx="158" cy="44" r="9" fill="#5df3d4"/><circle cx="204" cy="44" r="9" fill="#122439" stroke="#829ab3"/><circle cx="250" cy="44" r="9" fill="#122439" stroke="#829ab3"/><circle cx="296" cy="44" r="9" fill="#5df3d4"/><circle cx="342" cy="44" r="9" fill="#122439" stroke="#829ab3"/>
<circle cx="112" cy="78" r="9" fill="#122439" stroke="#829ab3"/><circle cx="158" cy="78" r="9" fill="#122439" stroke="#829ab3"/><circle cx="204" cy="78" r="9" fill="#5df3d4"/><circle cx="250" cy="78" r="9" fill="#5df3d4"/><circle cx="296" cy="78" r="9" fill="#122439" stroke="#829ab3"/><circle cx="342" cy="78" r="9" fill="#5df3d4"/>
<circle cx="112" cy="112" r="9" fill="#122439" stroke="#829ab3"/><circle cx="158" cy="112" r="9" fill="#5df3d4"/><circle cx="204" cy="112" r="9" fill="#5df3d4"/><circle cx="250" cy="112" r="9" fill="#122439" stroke="#829ab3"/><circle cx="296" cy="112" r="9" fill="#5df3d4"/><circle cx="342" cy="112" r="9" fill="#122439" stroke="#829ab3"/>
<circle cx="112" cy="146" r="9" fill="#5df3d4"/><circle cx="158" cy="146" r="9" fill="#122439" stroke="#829ab3"/><circle cx="204" cy="146" r="9" fill="#122439" stroke="#829ab3"/><circle cx="250" cy="146" r="9" fill="#5df3d4"/><circle cx="296" cy="146" r="9" fill="#122439" stroke="#829ab3"/><circle cx="342" cy="146" r="9" fill="#5df3d4"/>
</svg>
<figcaption>Four invented snapshots. A filled circle means a site is occupied. Cover all but column A, then reveal B. What information did the second column add?</figcaption>
</figure>

<section class="qc-example">
<span class="qc-tag">Worked example · A connected correlation</span>
<h4>Do the sites fill together more often than chance predicts?</h4>
<ol>
<li><b>Count separately.</b> Set A and B to 1 for any occupied site and 0 otherwise. Each column averages ½.</li>
<li><b>Count together.</b> The product AB is 1 in shots 1 and 3. Its mean is ½. Independent sites with those same averages would give ½ × ½ = ¼.</li>
<li><b>Subtract.</b> The connected correlation is the mean of AB minus the product of the means. Here it is ½ − ¼ = ¼.</li>
</ol>
<details><summary>Reorder B to 1, 1, 0, 0. Which measurement changes?</summary><p>Each individual mean stays at ½. Now only the first shot has AB = 1, so the correlation is ¼ − ¼ = 0. Four shots illustrate the statistic. They give little confidence about its value in the population. Even a strong correlation could come from shared classical randomness.</p></details>
</section>

#### Why go beyond two sites?

In a [2026 experiment with ultracold atoms](https://journals.aps.org/prx/abstract/10.1103/5mqb-3by1), researchers drove systems of up to 20 atoms on 64 sites and extracted correlations involving as many as 14 sites. These helped distinguish a regime that loses local memory from one that retains it. Each image can contribute to many such estimates. Strong entanglement can make the [small-rank approximations](#/gym/quantum-computing/schmidt_spectrum) used by classical simulators expensive.

**Read the abstract.** Underline the claim about the sampling rate and circle the claim about the observed correlations. Which one would help you identify the physical regime? Which one compares machines?

<details class="qc-prep"><summary>Separate the two results</summary><p>The pattern of correlations distinguishes the regimes. The team reported roughly 1,000 times the sampling rate of their supercomputer comparison. A rate alone tells you neither which regime you observed nor how accurately a particular correlation is known.</p></details>

**Suppose you only need one correlation.** What would you time before choosing the machine?

<details class="qc-prep"><summary>Design the comparison</summary><p>Fix the sites, evolution time, allowed error and confidence. Let a classical method estimate that one number directly. On the atom device count preparation, rejected images, readout and analysis. Check both against small systems you can solve exactly, then track cost as the system grows. A fast source of full snapshots could still lose this race.</p></details>

**Next.** A weak correlation could be a feature of the atoms or a fault in the apparatus. [Use a known input to measure the noise](#/gym/quantum-computing/channel_identification).

## Which noise channel produced the data?
id: channel_identification
difficulty: hard
minutes: 13
summary: Distinguish channels that agree on computational-basis measurements.
concepts: Kraus operators, dephasing, amplitude damping, channel identification

In the [atom experiment](#/gym/quantum-computing/atom_correlations), noise could hide a correlation. Let’s isolate one source of noise using the single-qubit description from the [reduced-state lab](#/gym/quantum-computing/reduced_qubit). Now ask how its matrix changes as the qubit interacts with its surroundings. A rule that takes an input density matrix to an output density matrix in a physically allowed way is a **quantum channel**.

For example, let the qubit pass unchanged half the time and apply Z the other half. The two versions have identical diagonal entries and opposite off-diagonal entries. Their average has zero coherence, just like the shared coin. We can write the average as (ρ + ZρZ)/2. Absorbing the factor of ½ into the two sides of each product gives the operators I/√2 and Z/√2.

A single-qubit channel admits a Kraus representation $\mathcal E(\rho)=\sum_j K_j\rho K_j^\dagger$ with $\sum_j K_j^\dagger K_j=I$ for trace preservation. The latter identity follows by moving each factor around inside the trace. The Kraus form guarantees positivity even when the qubit is entangled with a reference.

Take an input with excited-state population b and upper-right coherence c. Amplitude damping with probability γ uses

$$K_0=\begin{pmatrix}1&0\\0&\sqrt{1-\gamma}\end{pmatrix},
\quad K_1=\begin{pmatrix}0&\sqrt\gamma\\0&0\end{pmatrix}.$$

Multiplying through gives $b'=(1-\gamma)b$ and $c'=\sqrt{1-\gamma}\,c$. Follow this by a stochastic Z gate with probability p. It leaves both populations alone and changes the sign of the coherence on a fraction p of runs. Thus the combined channel obeys

$$c''=(1-2p)\sqrt{1-\gamma}\,c.$$

#### Identify what the experiment can learn

Prepare 1 and measure Z. The fraction of zeros estimates γ. Repeat this measurement a billion times and it still carries no information about p. Every p gives exactly the same likelihood for those data.

Now prepare the plus state and measure X. The mean of the ±1 outcomes equals twice the real part of the final coherence, so the X contrast is $(1-2p)\sqrt{1-\gamma}$. This separates the parameters unless γ = 1. Near that endpoint, dividing by a tiny number amplifies the uncertainty. The model can be identifiable in principle and poorly conditioned in practice.

These two experiments assume this specific channel family and ideal preparation and readout. An extra coherent Z rotation could also reduce the X contrast. To check for it, measure Y on another plus-state batch. A nonzero Y expectation contradicts the two-parameter model in the absence of statistical or calibration error.

<section class="qc-example">
<span class="qc-tag">Worked example · Recover two noise rates</span>
<h4>How much of the lost contrast came from random Z gates?</h4>
<ol>
<li><b>Measure survival.</b> Prepare 1 on 100 fresh trials. If 81 survive, estimate γ = 1 − 0.81 = 0.19. Damping alone would leave √0.81 = 0.90 of the initial contrast.</li>
<li><b>Convert counts to contrast.</b> On 100 new plus-state trials, suppose X gives 68 positive and 32 negative outcomes. The mean is (68 − 32)/100 = 0.36.</li>
<li><b>Remove the damping factor.</b> Divide 0.36 by 0.90 to obtain 1 − 2p = 0.40. Solve for p = 0.30. Substituting back gives 0.90 × 0.40 = 0.36.</li>
</ol>
<details><summary>Could you still estimate p if every excited state decayed?</summary><p>If γ = 1, the contrast is zero for every p. A larger sample of these two measurements cannot recover the lost information.</p></details>
</section>

**Your turn.** [Test a competing explanation](#/gym/quantum-computing/noise_inverse). Then ask [what we can measure while a computation is still running](#/gym/quantum-computing/parity_probe).

## Diagnose the channel and a competing explanation
id: noise_inverse
difficulty: hard
minutes: 6
concepts: channel estimation, dephasing, identifiability

An amplitude damping channel of strength γ is followed by a random Z gate of probability p. Preparing 1 gives a final probability 0.64 of reading 1. Preparing the plus state gives probability 0.74 of the +1 outcome in X. Treat the frequencies as exact.

The survival probability is `1 − γ` and the X expectation is `(1 − 2p)√(1 − γ)`. In a competing model replace the random Z by a fixed rotation around Z through angle θ. Its X expectation is `cos(θ)√(1 − γ)`.

### Blanks
The damping strength is [[0.36 ± 0.001]]. The stochastic Z probability is [[0.20 ± 0.001]]. A fixed rotation gives the same data when cos(θ) is [[0.60 ± 0.001]].

### Hints
- An expectation of a ±1 variable is twice the probability of +1 minus one.
- Divide the X expectation by the surviving amplitude before interpreting the phase noise.

### Explanation
The X expectation is 0.74 − 0.26 = 0.48. Damping accounts for a factor of 0.8. That leaves 0.6, so p = 0.20. A coherent rotation with cosine 0.6 predicts exactly the same two numbers but a Y expectation of magnitude 0.8 × 0.8 = 0.64. The stochastic model predicts zero. A third measurement tests the assumption that made the original inference possible.


## How can we detect an error without reading the answer?
id: parity_probe
difficulty: medium
minutes: 4
summary: Detect a bit flip with a helper qubit and explain why one flag cannot tell you which wire flipped.
concepts: parity measurement, syndrome, coherence

<span class="qc-tag">Unit 1 → 2 · From measurement to correction</span>

To estimate noise rates we prepared fresh qubits and measured them at the end of each trial. The chemist now wants to catch a bit flip **during** a calculation. In the [Bell experiment](#/gym/quantum-computing/quantum_intro) we read two bits and checked whether they matched. This time we need both qubits for the next gate. Reading both would destroy the superposition. Could we record just their agreement?

Suppose the data are a|00⟩ + b|11⟩. Add a helper qubit in |0⟩. Use each data qubit in turn to control a flip of the helper, just as in the [CNOT circuit](#/gym/quantum-computing/joint_states). Both gates target the same helper. We read only the helper at the end.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 170" role="img" aria-label="The first and second data wires each control a flip on the bottom helper wire. Only the helper is measured.">
<path class="q-wire" d="M85 30H378M85 78H378M85 132H341"/>
<path class="q-link" d="M142 30V132M242 78V132"/>
<g fill="#5df3d4"><circle cx="142" cy="30" r="6"/><circle cx="242" cy="78" r="6"/></g>
<g class="q-gate"><circle cx="142" cy="132" r="16"/><circle cx="242" cy="132" r="16"/></g>
<path class="q-link" d="M130 132H154M142 120V144M230 132H254M242 120V144"/>
<rect class="q-node" x="310" y="114" width="45" height="36" rx="7"/>
<path class="q-link" d="M320 140A12 12 0 0 1 344 140M332 140L342 122"/>
<g class="q-label"><text x="43" y="35">Data A</text><text x="43" y="83">Data B</text><text x="43" y="137">Helper |0⟩</text><text x="330" y="101">Read here</text></g>
<text class="q-symbol" x="377" y="138">?</text>
</svg>
<figcaption>The helper records whether an odd number of flips occurred. Both data wires continue to the right.</figcaption>
</figure>

<section class="qc-example">
<span class="qc-tag">Worked example · Trace the helper</span>
<h4>Can the helper flag a flip while keeping both branches intact?</h4>
<ol>
<li><b>Follow 00.</b> Neither control fires. The helper stays at 0.</li>
<li><b>Follow 11.</b> The first gate flips the helper to 1. The second flips it back to 0. Both branches end with the same helper, so reading it reveals nothing about a or b.</li>
<li><b>Flip the first data qubit before the check.</b> The state becomes a|10⟩ + b|01⟩. Each branch flips the helper once. We read 1 with certainty, and the two amplitudes stay together.</li>
</ol>
<details><summary>What if we read the helper between gates?</summary><p>At that point 00 has left it at 0 and 11 has flipped it to 1. Reading it would reveal the branch and destroy their interference. Waiting for both gates matters.</p></details>
</section>

**In your notebook.** If the helper reads 1 and exactly one bit flipped, which data qubit should you correct?

<details class="qc-prep"><summary>Check whether the evidence is sufficient</summary><p>Either flip produces 1. Guessing the wrong qubit exchanges the two encoded components. A second independent comparison could tell us where the flip happened.</p></details>

**Continue to Unit 2.** [Add a third data qubit and locate the error](#/gym/quantum-computing/symplectic_checks).

# 02 · Quantum error correction
Use binary symplectic algebra to audit a five-qubit code, classify logical failures and implement exact maximum-likelihood decoding.

## From Pauli strings to a binary check matrix
id: symplectic_checks
difficulty: hard
minutes: 17
summary: Derive the symplectic syndrome rule and distinguish a code's stabilizer from its logical operators.
concepts: Pauli group, stabilizer codes, symplectic form, syndrome, logical operators

<aside class="qc-objective"><span class="qc-tag">Unit 02 of 05 · Learning goal</span><p>Translate a Pauli error into four check results and explain why more than one error can produce them.</p></aside>

In the [two-wire experiment](#/gym/quantum-computing/parity_probe), one parity flag could detect a bit flip but left us guessing which wire to correct. Add a third data qubit. Can two overlapping comparisons locate the error while keeping the encoded state private?

The Bell certificate used two commuting observables whose joint +1 eigenspace has dimension one. Quantum error correction deliberately leaves a larger eigenspace so an unknown state can live inside it. Our task is to discover which physical errors act identically on that space.

#### A check you can compute by hand

Encode a qubit as $a|000\rangle+b|111\rangle$. Both branches have matching neighbors. Check whether bits 1 and 2 agree, then whether bits 2 and 3 agree. Record 0 for a match and 1 for a mismatch. The two flags together are a **syndrome**.

If the middle bit flips, the state becomes $a|010\rangle+b|101\rangle$. Both branches give 11 for the flags. Neither flag tells us which branch we had. Applying X to the middle bit again restores the original state.

<details class="qc-prep"><summary>What could the two flags miss?</summary><p>Z on the first qubit changes the sign of the 111 component. Both flags remain 0. A code that protects an arbitrary qubit needs sensitivity to phase errors too. The five-qubit code below combines X and Z checks.</p></details>

#### Encode the checks as bits

Use binary arithmetic throughout. Represent an n-qubit Pauli string by a row $(x\mid z)$ of length 2n, suppressing the overall phase. A local pair of bits represents I = 00, X = 10, Z = 01 or Y = 11. The last choice works because Y equals iXZ. Products reduce to XOR of the rows when phases are irrelevant.

#### Derive the commutator

To commute $X^xZ^z$ past $X^{x'}Z^{z'}$, count the swaps of an X with a Z on the same wire. The exchange sign is $(-1)^\omega$ with

$$\omega=x\cdot z'+z\cdot x'\pmod2.$$

For example, XZI is (100 | 010) and ZXI is (010 | 100). The first dot product pairs 100 with 100 and gives 1. The other pairs 010 with 010 and also gives 1. Their sum is 0 modulo two. The operators anticommute locally on two wires and commute globally. The matrix J below simply swaps the two halves of a row before the dot product. If the check matrix G contains the generator rows and e is an error row, the syndrome is

$$s=GJe^\mathsf{T}\pmod2,\qquad J=\begin{pmatrix}0&I\\I&0\end{pmatrix}.$$

Why is this measurable? Let g be a check with $g\lvert\psi\rangle=\lvert\psi\rangle$. Then $gE\lvert\psi\rangle=(-1)^\omega E\lvert\psi\rangle$. A check returning −1 contributes syndrome bit 1. The eigenvalue is independent of the logical amplitudes.

<section class="qc-example">
<span class="qc-tag">Worked example · Audit a small code</span>
<h4>How many logical qubits do XX and ZZ leave us?</h4>
<ol>
<li><b>Check commutation.</b> X and Z anticommute on both wires. Two minus signs cancel, so the checks commute.</li>
<li><b>List the products.</b> Ignoring overall phases, the two checks generate II, XX, ZZ and YY. Neither check is a product of the other, so there are two independent constraints.</li>
<li><b>Count dimensions.</b> Two wires give four dimensions. Each independent check halves that number. The joint +1 space has dimension 4/2² = 1. It fixes a Bell state and leaves zero logical qubits.</li>
</ol>
<details><summary>Would including YY add another independent constraint?</summary><p>No. The binary row for YY is the XOR of the other two. Keep track of signs when specifying eigenvalues. XX times ZZ equals −YY, so the joint +1 state has YY eigenvalue −1.</p></details>
</section>

In the [code audit lab](#/gym/quantum-computing/audit_code), the same count on n wires with r independent commuting checks gives $2^{n-r}$ dimensions, enough for n − r logical qubits.

#### The five-qubit code

Use these generators in order, reading words from left to right. Their phases are positive. We ignore phases when comparing error actions up to a global phase, but the check signs still define which eigenspace encodes the data.

```text
g1   X Z Z X I
g2   I X Z Z X
g3   X I X Z Z
g4   Z X I X Z
```

Verify $GJG^\mathsf{T}=0$ by counting mismatches of nonidentity letters. The four rows are independent. Each new independent check halves the dimension. Equivalently, expand the code projector $\prod_j(I+g_j)/2$. Only the identity term has nonzero trace, giving `32/16 = 2`. We encode one qubit.

The stabilizer S contains the 16 products of generators. The set of Paulis commuting with every check is the **centralizer**. It has binary dimension 10 − 4 = 6. Modulo S, four actions remain. Representatives are I, logical X = XXXXX, logical Z = ZZZZZ and their product. Logical X and Z commute with every check but anticommute with each other because there are five local exchanges.

**Critical distinction.** A zero syndrome says the state is in the code space. A logical operation can preserve the space while changing the encoded information. For the general construction, see [IBM's stabilizer code notes](https://quantum.cloud.ibm.com/learning/en/courses/foundations-of-quantum-error-correction/stabilizer-formalism/stabilizer-codes).

<section class="qc-example">
<span class="qc-tag">Worked example 02</span>
<h4>Which checks detect a flip on wire three?</h4>
<p>An X error on the third wire is written IIXII. Read the third column of the four checks above.</p>
<ol>
<li><b>Extract the column.</b> From top to bottom it reads Z, Z, X, I. The other four wires have identity errors, so they contribute zero.</li><li><b>Compare with X.</b> Each Z anticommutes with X and contributes 1. The X and I commute with X and contribute 0.</li><li><b>Write the syndrome.</b> In generator order the result is <code>1100</code>. It tells you which checks changed sign.</li>
</ol>
<details><summary>What would a Y on that same wire produce?</summary><p>Y anticommutes with both X and Z. The first three checks now change sign, giving 1110. Equivalently, XOR the X syndrome 1100 with the Z syndrome 0010.</p></details>
</section>

**Your turn.** [Diagnose a two-qubit error](#/gym/quantum-computing/syndrome_collision).

## Find a collision the decoder cannot resolve
id: syndrome_collision
difficulty: hard
minutes: 7
concepts: syndrome, logical errors, decoding ambiguity

<p class="qc-practice">Problem set 02 · <a href="#/gym/quantum-computing/symplectic_checks">Revisit the worked example</a></p>

The checks are `XZZXI, IXZZX, XIXZZ, ZXIXZ` in that order. Each contributes bit 1 if an odd number of sites contain distinct nonidentity letters. The true error is `XXIII`. The decoder chooses a single-qubit correction with the same syndrome.

Determine the syndrome and the single-qubit correction. Write the syndrome as four digits and the correction as a five-letter Pauli word.

### Blanks
The syndrome is [[1001]]. The correction is [[IIIZI]].

### Hints
- The syndrome of a product is the bitwise XOR of the individual syndromes.
- A Z on one wire anticommutes with every generator containing X on that wire. Compare the columns.

### Explanation
The first X gives 0001 and the second gives 1000. Only the fourth wire contains X in exactly rows one and four. The residual after correction is `XXIZI`. It commutes with all checks but anticommutes with XXXXX and commutes with ZZZZZ. Those are the signatures of logical Z. A second perfect syndrome measurement now gives 0000, even though the encoded relative phase has flipped.

## Python lab · Audit a stabilizer code
id: audit_code
difficulty: hard
minutes: 22
concepts: Python, stabilizer codes, binary rank, code distance, exhaustive search

Given a nonempty list of equal-length Pauli strings, return `[k, d]`, the number of logical qubits and the minimum weight of a nontrivial logical Pauli. Use n ≤ 6 wires and at most n generators. Reject dependent rows and anticommuting checks by returning `[-1, -1]`. Inputs use only I, X, Y and Z. Treat Paulis as binary words up to phase. For a valid code with k = 0 return `[0, 0]` by convention.

Use I = 00, X = 10, Z = 01 and Y = 11 at each site. Multiplication modulo phase is bitwise XOR. Weight counts **sites** with a nonidentity, so Y has weight one. Two words anticommute when they have an odd number of distinct nonidentity pairs.

For r independent commuting generators, k = n − r. The distance d is the smallest weight among words that commute with every generator but lie outside the binary span of the generators.

For `solve(["ZZI", "IZZ"])` return `[1, 1]`. A single Z commutes with both checks and lies outside their span. This code protects against bit flips only.

### Starter
```python
def solve(generators):
    n = len(generators[0])
    pass
```

### Hints
- Start the span with the identity. For each new generator, reject it if it is already present. Otherwise extend the span with every old element multiplied by it.
- Enumerate at most 4⁶ candidates with itertools.product. Test membership in the span separately from commutation.
- Searching in alphabetical order does not imply increasing weight. Keep the minimum or generate by weight.

### Solution
```python
from itertools import product

def solve(generators):
    n = len(generators[0])
    def anticommutes(a, b):
        return sum(x != y and x != 'I' and y != 'I'
                   for x, y in zip(a, b)) % 2

    def multiply(a, b):
        letters = "IZXY"
        return "".join(letters[letters.index(x) ^ letters.index(y)]
                       for x, y in zip(a, b))

    span = {"I"*n}
    for i, g in enumerate(generators):
        if g in span or any(anticommutes(g, h) for h in generators[:i]):
            return [-1, -1]
        span |= {multiply(g, h) for h in span}
    k = n - len(generators)
    if not k:
        return [0, 0]
    d = n + 1
    for chars in product("IXYZ", repeat=n):
        word = "".join(chars)
        if word not in span and not any(anticommutes(word, g) for g in generators):
            d = min(d, n-word.count("I"))
    return [k, d]
```

### Tests
```python
solve(["ZZI", "IZZ"]) == [1, 1]
solve(["XX", "ZZ"]) == [0, 0]
solve(["IX", "IZ"]) == [-1, -1]
solve(["III"]) == [-1, -1]
solve(["XXI", "ZZI", "YYI"]) == [-1, -1]
solve(["XXXX", "ZZZZ"]) == [2, 2]
solve(["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"]) == [1, 3]
solve(["XXXXXX", "ZZZZZZ"]) == [4, 2]
```

### Editorial
The span doubles at each independent row, so a set of words is enough for this small audit. Enumerate the centralizer and remove the span. The minimum remaining weight is d. For the five-qubit code you should find a weight-three logical operator and no smaller one.

The brute-force search takes O(4ⁿrn) time and O(2ʳn) storage for r rows. Binary Gaussian elimination scales better for the rank and span tests. It does not automatically solve the minimum-weight search.

## What does a decoder actually optimize?
id: logical_cosets
difficulty: hard
minutes: 15
summary: Derive the maximum-likelihood recovery rule by summing over stabilizer-equivalent errors.
concepts: degeneracy, maximum likelihood, logical cosets, Bayesian decoding

Suppose a decoder finds the most probable physical error compatible with its syndrome. Is its recovery necessarily optimal? Two different physical errors can have the same effect on every encoded state. The objective is to maximize the probability of restoring the **logical** information.

Fix a syndrome s. Choose any Pauli $T_s$ with that syndrome. Every compatible error can be written, up to phase, as

$$E=T_s L g,\qquad g\in S,$$

where L is one of the four logical representatives for our one encoded qubit. Indeed, multiplying by $T_s$ removes the syndrome and leaves a centralizer element. Dividing the centralizer into cosets of S leaves the four possible logical actions.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 165" role="img" aria-label="One syndrome partitions compatible errors into four logical classes. Class I has one event of 0.30. Class X has two events of 0.19 each. Classes Z and Y have 0.18 and 0.14.">
<g class="q-label"><text x="26" y="32">I</text><text x="26" y="67">X</text><text x="26" y="102">Z</text><text x="26" y="137">Y</text></g>
<rect class="q-invert" x="50" y="14" width="210" height="25" rx="5"/>
<g class="q-gate"><rect x="50" y="49" width="133" height="25" rx="5"/><rect x="183" y="49" width="133" height="25" rx="5"/></g>
<g class="q-node"><rect x="50" y="84" width="126" height="25" rx="5"/><rect x="50" y="119" width="98" height="25" rx="5"/></g>
<g class="q-label"><text x="155" y="32">0.30</text><text x="116" y="67">0.19</text><text x="250" y="67">0.19</text><text x="113" y="102">0.18</text><text x="99" y="137">0.14</text></g>
<text class="q-vector" x="354" y="67">0.38</text>
</svg>
<figcaption>Conditional probabilities for one illustrative syndrome. The single most likely event favors I. The largest combined probability favors X.</figcaption>
</figure>

#### Derive the risk

For each syndrome and logical class, sum the **unconditional** prior masses $p_{s,L}=\sum_{g\in S}\Pr(T_s L g)$. Dividing by the probability of the syndrome would multiply all four classes by the same constant. It cannot change the winner.

Choose the recovery that inverts the winning class. All its constituent errors leave a stabilizer after recovery. The total probability of a nontrivial residual logical Pauli is

$$P_{\rm fail}=1-\sum_s\max_L p_{s,L}.$$

This is a minimum over all syndrome-dependent Pauli recoveries for the specified stochastic Pauli noise and ideal checks. It counts any residual logical Pauli as failure even if a special input happens to be its eigenstate.

<section class="qc-example">
<span class="qc-tag">Worked example · From one syndrome to total risk</span>
<h4>How much does the syndrome in the chart contribute to failure?</h4>
<ol>
<li><b>Set the frequency.</b> Suppose this syndrome occurs in 10% of trials. The bars show probabilities conditional on being in that 10%.</li>
<li><b>Group equivalent events.</b> The two X events together have probability 0.19 + 0.19 = 0.38. This exceeds 0.30 for I. Inverting the X class succeeds on 0.10 × 0.38 = 0.038 of all trials.</li>
<li><b>Count the misses.</b> This syndrome contributes 0.10 − 0.038 = 0.062 to the failure probability. Repeat for each other syndrome and add the contributions.</li>
</ol>
<details><summary>What would choosing the most likely single event cost?</summary><p>Choosing I contributes 0.10 × (1 − 0.30) = 0.070 to failure. The extra 0.008 means eight more failures per thousand trials on average.</p></details>
</section>

#### A shortcut that avoids choosing representatives

For each physical word E, record the four syndrome bits and two more bits telling whether it anticommutes with XXXXX and ZZZZZ. At **fixed syndrome**, equal pairs of extra bits identify the same logical class. To prove it, multiply the two words. The product now commutes with the four checks and both logical generators. Those six independent constraints leave dimension 10 − 6 = 4, exactly the dimension of S, which is contained in that kernel.

For nonzero syndrome, the labels depend on the convention for the logical representatives. Their grouping and maximum mass are what matter. This reasoning also works for a correlated prior if you know the full distribution of words.

**Before the [decoder lab](#/gym/quantum-computing/optimal_recovery).** Suppose a burst flips all five qubits with probability 0.10. Otherwise, each qubit independently suffers X with probability 0.20. What mass should you assign to XXXXX before grouping the words?

<details class="qc-prep"><summary>Check both routes to the same word</summary><p>The burst contributes 0.10. Independent noise contributes 0.90 × 0.20⁵ = 0.000288. Put their sum, 0.100288, into one class. Every other word receives only its independent contribution, weighted by 0.90.</p></details>

## What fails at second order?
id: leading_failure
difficulty: hard
minutes: 7
concepts: distance three, depolarizing noise, asymptotic analysis

For the five-qubit code there are 15 nonzero syndromes, each occupied by a unique weight-one Pauli. Every nonidentity stabilizer has weight four. The decoder inverts the weight-one representative of each nonzero syndrome.

Each qubit independently has a nonidentity Pauli with total probability p, split uniformly among X, Y and Z. The checks are perfect. In the small-p expansion $P_{\rm fail}=c p^2+O(p^3)$, what is c?

### Answer
- 10 ± 0.001

### Hints
- Could a weight-two error have zero syndrome? A nontrivial logical has weight at least three.
- Correcting a weight-two error with a weight-one Pauli leaves weight at most three. Can that product be a stabilizer?

### Explanation
Every weight-two error has nonzero syndrome. Its correction produces a nonidentity centralizer word of weight at most three. A nonidentity stabilizer would require weight four, so all such errors cause logical failure. The probability of exactly two faulty sites is `10 p²(1−p)³`. The leading coefficient is 10. The three possible letters on each faulty site were already included in p.

## Python lab · Decode all 1,024 physical errors
id: optimal_recovery
difficulty: hard
minutes: 25
concepts: Python, optimal decoding, Pauli channel, stabilizer degeneracy

Compute the minimum probability of a nontrivial logical Pauli after recovery on the five-qubit code. Assume ideal syndrome measurement. `rates` gives probabilities in order **I, X, Y, Z** for one site. The entries are nonnegative and sum to one. With probability `burst`, all five sites undergo X together. Otherwise the five sites are independent with identical rates. The two branches are mutually exclusive and `burst` ranges from 0 to 1.

Use these checks in order.

```text
XZZXI
IXZZX
XIXZZ
ZXIXZ
```

Enumerate every five-letter error word. Weight the product of the five site probabilities by 1 − burst. Add the burst probability to XXXXX, which can arise through either branch. For each check, the syndrome bit is the parity of positions with distinct nonidentity letters. Use the same rule against XXXXX and ZZZZZ to obtain two additional bits. For a fixed syndrome, words with the same extra bits are corrected together.

Choose one class per syndrome to maximize total restored mass. Return the minimum failure probability, a single float. For `solve([0.25, 0.25, 0.25, 0.25], 0)` return `0.75`. Never assume the most likely word has weight one.

### Starter
```python
from itertools import product

def solve(rates, burst):
    checks = ["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"]
    pass
```

### Hints
- Use a dictionary from syndrome to another dictionary of class masses. Add a word's probability to its class before taking a maximum.
- Keep the masses unconditional. Their sum over all syndromes and all classes should be one.
- A deterministic error can be inverted even if it affects all five sites.

### Solution
```python
from itertools import product
from math import prod

def solve(rates, burst):
    checks = ["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ", "XXXXX", "ZZZZZ"]
    prior = dict(zip("IXYZ", rates))
    mass = {}
    for e in product("IXYZ", repeat=5):
        p = (1-burst) * prod(prior[a] for a in e)
        if e == tuple("XXXXX"):
            p += burst
        bits = tuple(sum(a != b and a != "I" and b != "I"
                         for a, b in zip(e, g)) % 2 for g in checks)
        groups = mass.setdefault(bits[:4], {})
        label = bits[4:]
        groups[label] = groups.get(label, 0) + p
    return max(0.0, 1 - sum(max(groups.values()) for groups in mass.values()))
```

### Tests
```python
solve([0.25, 0.25, 0.25, 0.25], 0) == 0.75
solve([1, 0, 0, 0], 0) == 0.0
solve([0, 0, 0, 1], 0) == 0.0
solve([0.97, 0.01, 0.01, 0.01], 0) == 0.0084142848
solve([0.85, 0.05, 0.05, 0.05], 0) == 0.15864
solve([0.8, 0.2, 0, 0], 0) == 0.05792
solve([0.7, 0.01, 0.04, 0.25], 0) == 0.3083582325
solve([0.4, 0.1, 0.15, 0.35], 0) == 0.7304678125
solve([1, 0, 0, 0], 0.8) == 0.2
solve([1, 0, 0, 0], 0.5) == 0.5
```

### Editorial
Group each word by its six commutation bits. The first four select the observation and the last two select a correctable class within it. Sum within classes, maximize within each observation, then sum across observations. Interchanging those operations changes the decision problem.

With identity-only independent noise and an 80% burst probability, the syndrome is always zero. The best correction is XXXXX. A minimum-weight decoder would choose identity and fail four times as often.

For the five-qubit code there are 16 syndromes and four classes per syndrome, each containing 16 physical words. A direct generalization costs O(4ⁿnr) time for r tested strings. Exact enumeration is a useful baseline for a small code. It becomes impractical when the number of physical qubits grows.

## Would you call this a threshold?
id: threshold_claim
difficulty: hard
minutes: 7
concepts: fault tolerance, pseudothreshold, experimental design

An exact decoder gives logical failure 0.0084143 at physical error probability 0.03 and 0.15864 at 0.15. Both points use the same five-qubit code, one round of independent depolarizing noise, perfect stabilizer measurements and perfect recovery.

A team concludes that any processor below 3% physical error can run arbitrarily deep circuits with negligible overhead. Which **two** statements are justified?

### Choices
- [x] The results bracket a crossing of the logical and physical error curves for this fixed code and model, assuming continuity.
- [ ] The crossing gives the universal threshold for circuits with noisy syndrome extraction.
- [x] A scaling claim needs a family of increasing protection levels and a specified fault model covering the operations used in correction.
- [ ] Exact maximum-likelihood decoding guarantees efficient classical processing for an arbitrarily large code.
- [ ] A residual logical Pauli always changes the measured computational-basis bit.

### Explanation
For this fixed code the difference between logical and physical error changes sign. That crossing is a model-specific **pseudothreshold**. A threshold claim concerns how logical errors behave as protection increases. Faults during checks, correlations, leakage, decoder latency and the logical gate implementation matter. A logical Z can leave a Z measurement unchanged while corrupting a superposition.

For an experimental comparison, inspect [the surface-code memory experiment](https://pubmed.ncbi.nlm.nih.gov/39653125/). Identify what changed between code sizes, what the authors measured per cycle and which extra evidence would be needed to forecast a long computation.


## When does adding more imperfect qubits help?
id: logical_hardware
difficulty: hard
minutes: 8
summary: Interpret a measured error suppression factor, then test which hardware advances could sustain a computation.
concepts: fault tolerance, surface code, logical operations, calibration, modular computing

<span class="qc-tag">Research seminar 2 of 5 · Fault-tolerant hardware</span>

The [five-qubit decoder](#/gym/quantum-computing/optimal_recovery) got perfect check results. On a chip the extra gates used to check for faults can introduce faults of their own. If you had twice as many physical qubits, would you spend them on more calculations or on protecting the first one?

A **surface code** spreads a logical qubit over a grid and repeats local checks. The decoder uses their history to distinguish a faulty check from damaged data. Increasing the code distance makes an undetected logical error require a longer chain of physical errors. It also adds more places for faults to occur. The decisive measurement is whether the logical error per cycle falls as the distance grows.

#### Read the experimental result

In the [Willow memory experiment](https://www.nature.com/articles/s41586-024-08449-y), the team reported a suppression factor of 2.14 ± 0.02 for each increase of two in distance over the sizes studied. Its distance-7 memory used 101 physical qubits and had a logical error rate of 0.143% per cycle. A factor above one makes a powerful strategy plausible. With sufficiently low physical noise, each extra layer of protection can buy another multiplicative improvement.

<section class="qc-example">
<span class="qc-tag">Worked example · Where the data end</span>
<h4>Would two more increases get us below 0.04% per cycle?</h4>
<ol>
<li><b>Start at the measurement.</b> The distance-7 rate is 0.143%, or 0.00143 as a probability.</li>
<li><b>Project one step.</b> If the factor holds, distance 9 gives 0.143% / 2.14 ≈ 0.0668%.</li>
<li><b>Project a second step.</b> Distance 11 would give about 0.0312%. Under this assumption the answer is yes.</li>
</ol>
<details><summary>What if a new error mechanism limits the second improvement to a factor of 1.2?</summary><p>The projected rate rises to 0.0668% / 1.2 ≈ 0.0557%. The target slips away. The uncertainty on the measured factor says little about a new source of correlated faults on larger chips. Both larger distances here are forecasts from this model.</p></details>
</section>

**Read Figure 1d of the memory paper.** In the inset, separate the simulated points from the measurements. The team used a noise model and a particular decoder to extend the curve. What would you want to know about rare faults before extrapolating it again?

#### From storage to computation

**Keep it calibrated.** A decoder interprets the current pattern of flags. A controller can also use flag statistics to tune future gates. In a [2026 control experiment](https://www.nature.com/articles/s41586-026-10759-2), a reinforcement learning system used this feedback to compensate for deliberately introduced drift. The team reported a 3.5-fold improvement in stability under that test. This measures resilience to changing conditions. It does not mean every gate became 3.5 times more accurate. A useful next test is how long it maintains performance during changing workloads with natural drift.

**Do work on the protected state.** In [reconfigurable arrays of neutral atoms](https://www.nature.com/articles/s41586-025-09848-5), researchers demonstrated repeated correction, entangling operations on encoded qubits and teleportation of logical states between encoded blocks. Here teleportation uses shared entanglement and measurement results to transfer quantum information. Different codes can make different gates easier. Measure the error of the entire sequence, including transfers and recovery from lost atoms.

**Connect smaller processors.** Another team [linked two trapped-ion modules with light](https://www.nature.com/articles/s41586-024-08404-x). A shared entangled pair, local operations and classical messages let them apply a gate across modules. They reported about 86% gate fidelity and 71% success on a small [Grover search](#/gym/quantum-computing/grover_search). Modular construction could let engineers add capacity without fitting every qubit on one chip.

**Lab meeting.** A colleague ranks these devices by comparing 0.143%, 86% and 71%. How would you redesign the test?

<details class="qc-prep"><summary>Pick a common workload</summary><p>Those numbers describe memory errors per cycle, agreement with an ideal gate and success on a whole algorithm. Run the same sequence of logical gates at increasing depths, count correct answers per hour and report physical resources. Include waits for entanglement, restarts and decoder delays. Compare with the same qubits held idle for the same time to isolate the cost of operating on them.</p></details>

**Next.** Even one missed fault can change an answer. [Follow a logical phase error through a measurement](#/gym/quantum-computing/logical_phase).

## Which error would spoil a phase measurement?
id: logical_phase
difficulty: medium
minutes: 5
summary: Follow a logical sign error through the final gate of an interference experiment.
concepts: logical error, relative phase, interference, measurement basis

<span class="qc-tag">Unit 2 → 3 · From correction to phase estimation</span>

In the [hardware seminar](#/gym/quantum-computing/logical_hardware) we counted logical faults. Which of them would change a result? The [decoder lab](#/gym/quantum-computing/optimal_recovery) counted a residual logical Z as a failure even when every check passed. Let’s see what that failure would do to the chemist’s calculation.

Think of the protected block as one logical qubit. For this experiment the simulator shows its ideal logical action. It omits the physical wires and the decoder. A logical Z reverses the sign of the second amplitude, just like Z on one physical qubit.

**Predict first.** Prepare equal positive amplitudes. Would the error change the counts if we measured immediately? What if we applied H first?

Choose **No gate** and run 100 shots at step 2. Repeat with **Z**, then compare both choices again at step 3.

```widget
quantum mode=gates step=2
```

<section class="qc-example">
<span class="qc-tag">Worked example · A silent error</span>
<h4>How does a sign error change a batch of readings?</h4>
<ol>
<li><b>Without the last H.</b> Either preparation gives equal odds for 0 and 1. A sign error is invisible in these counts.</li>
<li><b>With the last H.</b> The equal signs give 0 with certainty. Opposite signs give 1 with certainty.</li>
<li><b>Mix the runs.</b> Suppose the only fault is a residual logical Z with probability 0.03 per run. Over 200 fresh runs we expect 200 × 0.03 = 6 ones after H.</li>
</ol>
<details><summary>Would six ones prove a decoder fault?</summary><p>No. A deliberate Z in the program on six trials would give the same record. We need a known reference circuit to separate a fault from an intended operation.</p></details>
</section>

#### A sign can also carry the answer

Until now, the sign change was an error. Suppose instead the program is designed to reveal whether a particular operation multiplies a state by +1 or −1. Multiplying the **whole** state by −1 leaves every measurement probability unchanged. To detect the sign we must apply the operation on just one branch and leave another branch as a reference.

**Readiness check.** Let s = 1/√2. Which vector will the final H distinguish from [s, s] in a single ideal shot, [−s, −s] or [s, −s]?

<details class="qc-prep"><summary>Check the reference branch</summary><p>H maps [−s, −s] to [−1, 0], still giving 0. It maps [s, −s] to [0, 1]. The measurable difference is the phase of one branch relative to the other.</p></details>

**Continue to Unit 3.** [Replace the sign with a rotation through an unknown angle](#/gym/quantum-computing/phase_kickback).

# 03 · Phase estimation
Recover a hidden phase from controlled gates, derive the inverse Fourier transform readout and simulate finite precision.

## How can an invisible phase become measurable?
id: phase_kickback
difficulty: medium
minutes: 11
summary: Derive phase kickback by following the two branches of a controlled operation.
concepts: eigenstates, complex numbers, controlled gates, phase kickback

<aside class="qc-objective"><span class="qc-tag">Unit 03 of 05 · Learning goal</span><p>Recover the direction of a phase using two interference experiments.</p></aside>

In the [logical qubit experiment](#/gym/quantum-computing/logical_phase), the final H exposed a relative sign. Can we use the same reference branch to read a quarter turn instead of a half turn? Suppose a machine applies a gate U to a particular state and returns that state multiplied by i. You can run U as often as you like. Measuring just that output gives exactly the same statistics as doing nothing. **How could you tell whether the machine worked?**

You need access to a **controlled** version of the operation. We will derive why that changes the experiment. You’ll reuse the [Hadamard rule](#/gym/quantum-computing/wave_signs) and the idea of a [control wire](#/gym/quantum-computing/joint_states). The main new mathematical tool is a rotating arrow.

#### Read a complex number as a direction

A complex number $x+iy$ is a point with horizontal coordinate x and vertical coordinate y. A unit arrow making φ turns counterclockwise from the positive horizontal axis has the value

$$z=e^{2\pi i\phi}=\cos(2\pi\phi)+i\sin(2\pi\phi).$$

Multiplying by z rotates an amplitude by φ turns without changing its magnitude. A quarter turn gives i, a half turn gives −1, and a whole turn brings you back to 1. Two successive rotations add their angles. We report phases in turns from 0 up to, but excluding, 1.

A state $\lvert u\rangle$ is an **eigenstate** of U if $U\lvert u\rangle=z\lvert u\rangle$ for some number z called the eigenvalue. A unitary gate preserves length, so z has magnitude one. Its angle in turns is the **eigenphase**. For example, the S gate maps `[a, b]` to `[a, ib]`. The state `[0, 1]` is its eigenstate with eigenphase ¼.

#### Put the operation on one branch

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 148" role="img" aria-label="A control starting at zero goes through H, controls U on an eigenstate, then goes through H before readout. The target returns to the same eigenstate.">
<path class="q-wire" d="M43 41H354M43 109H354"/>
<g class="q-symbol"><text x="22" y="47">|0⟩</text><text x="22" y="115">|u⟩</text><text x="376" y="115">|u⟩</text></g>
<g class="q-gate"><rect x="72" y="23" width="36" height="36" rx="8"/><rect x="266" y="23" width="36" height="36" rx="8"/></g>
<path class="q-link" d="M187 41V91"/><circle class="q-halo" cx="187" cy="41" r="13"/><circle cx="187" cy="41" r="6" fill="#69f4d2"/>
<rect class="q-invert" x="169" y="91" width="36" height="36" rx="8"/>
<g class="q-symbol"><text x="90" y="47">H</text><text x="284" y="47">H</text><text x="187" y="115">U</text><text x="370" y="47">?</text></g>
<g class="q-label"><text x="90" y="80">Split</text><text x="187" y="18">Control</text><text x="284" y="80">Combine</text></g>
</svg>
<figcaption>Only the control's 1 branch applies U. The target factors out, leaving a relative phase on the control.</figcaption>
</figure>

After the first H, the two control branches have equal amplitude. The 0 branch leaves the target alone. The 1 branch applies U. Since the target is an eigenstate, both branches contain the same target state and we can factor it out.

$$\frac{\lvert0\rangle\lvert u\rangle+\lvert1\rangle U\lvert u\rangle}{\sqrt2}$$

Substitute $U|u\rangle=z|u\rangle$ in the second term. Pulling the common target outside the sum leaves

$$\frac{\lvert0\rangle+z\lvert1\rangle}{\sqrt2}\lvert u\rangle.$$

This is **phase kickback**. The control has amplitudes $[1,z]/\sqrt2$. Compare the [interference experiment](#/gym/quantum-computing/wave_signs), where the second component could only change sign. Now it can rotate by any angle.

Apply the sum and difference rule for H. Each amplitude acquires another factor of $1/\sqrt2$, giving `[(1+z)/2, (1−z)/2]`. Multiply the first by its complex conjugate to find the probability of zero.

$$P(0)=\frac{(1+z)(1+\bar z)}4.$$

Expand the numerator. The cross terms are z and its conjugate.

$$P(0)=\frac{1+z+\bar z+|z|^2}4.$$

Since $|z|^2=1$ and the imaginary parts in $z+\bar z$ cancel, we get

$$P(0)=\frac{1+\cos(2\pi\phi)}{2}.$$

**Check the extremes.** For z = 1 the control always reads 0. For z = −1 it always reads 1. For z = i the answer is random. Unfortunately z = −i gives exactly the same distribution. One experiment has revealed something about the phase while leaving a genuine ambiguity.

<section class="qc-example">
<span class="qc-tag">Worked example 03</span>
<h4>Which way did the phase rotate?</h4>
<p>Suppose the first experiment gives P(0) = 0.75 exactly. Restrict the phase to one turn.</p>
<ol>
<li><b>Recover the cosine.</b> Twice the probability minus one gives cos(2πφ) = 0.5. Both ⅙ and ⅚ of a turn fit.</li><li><b>Rotate the reference.</b> Insert a gate that multiplies the second branch by −i before the last H. This subtracts a quarter turn. The new cosine is the original sine.</li><li><b>Compare predictions.</b> At ⅙ of a turn the sine is √3/2, giving P(0) ≈ 0.933. At ⅚ the sine is negative, giving P(0) ≈ 0.067.</li>
</ol>
<details><summary>In 200 shots you see 14 zeros. Which direction fits?</summary><p>The observed frequency is 14/200 = 0.07, close to the prediction for ⅚ of a turn. Sampling makes this evidence for that candidate rather than an exact phase determination.</p></details>
</section>

**Your turn.** [Recover the missing direction](#/gym/quantum-computing/sine_probe).

## Recover the missing direction
id: sine_probe
difficulty: hard
minutes: 5
concepts: phase kickback, quadrature, complex phase

<p class="qc-practice">Problem set 03 · <a href="#/gym/quantum-computing/phase_kickback">Revisit the worked example</a></p>

The control before its final H is `[1, z]/√2` with $z=e^{2\pi i\phi}$. The standard experiment gives a 50% chance of zero. The only candidates are φ = ¼ and φ = ¾.

You repeat the experiment, this time inserting the inverse S gate before the final H. It multiplies the second entry by −i. Now the ideal probability of zero is 1. What is φ in **turns**, as a decimal?

### Answer
- 0.25 ± 0.0001

### Hints
- H produces zero with certainty when its two input amplitudes are equal.
- What value of z makes −iz equal to 1?

### Explanation
A quarter turn gives z = i. Multiplication by −i changes that to 1. A three-quarter turn gives −i, which becomes −1 and would yield a certain 1 at readout. In general the modified experiment has `P(0) = (1 + sin(2πφ))/2`. Together the two settings give the horizontal and vertical components of the phase.

## Encode several bits in one register
id: controlled_powers
difficulty: hard
minutes: 9
summary: Use powers of U to write a phase pattern across a superposition of integers.
concepts: controlled powers, binary representation, phase estimation, query cost

One control measures a single interference pattern. What happens if three controls apply different powers of U to the **same** eigenstate?

Start the controls in 000. Apply H to each so every integer k from 0 through 7 has amplitude ${1/\sqrt8}$. Let the left bit control $U^4$, the middle bit control $U^2$ and the right bit control U. Each power acts only when its bit is 1.

| Bits | Powers that act | Phase factor |
|---|---|---|
| 000 | None | 1 |
| 001 | U | z |
| 011 | U² and U | z³ |
| 101 | U⁴ and U | z⁵ |
| 111 | U⁴, U² and U | z⁷ |

For 101, the exponents add to 5. The same binary rule works for every branch. After kickback, branch k carries the factor $z^k=e^{2\pi i k\phi}$. Adjacent entries differ by the same rotation. This is a **phase ramp**.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 117" role="img" aria-label="For phase one quarter, eight arrows point right, up, left, down and repeat. All have equal length.">
<g class="q-node"><circle cx="32" cy="44" r="19"/><circle cx="80" cy="44" r="19"/><circle cx="128" cy="44" r="19"/><circle cx="176" cy="44" r="19"/><circle cx="224" cy="44" r="19"/><circle cx="272" cy="44" r="19"/><circle cx="320" cy="44" r="19"/><circle cx="368" cy="44" r="19"/></g>
<path class="q-link" d="M32 44h14l-5-5m5 5-5 5 M80 44V30l-5 5m5-5 5 5 M128 44h-14l5-5m-5 5 5 5 M176 44v14l-5-5m5 5 5-5 M224 44h14l-5-5m5 5-5 5 M272 44V30l-5 5m5-5 5 5 M320 44h-14l5-5m-5 5 5 5 M368 44v14l-5-5m5 5 5-5"/>
<g class="q-vector"><text x="32" y="86">1</text><text x="80" y="86">i</text><text x="128" y="86">−1</text><text x="176" y="86">−i</text><text x="224" y="86">1</text><text x="272" y="86">i</text><text x="320" y="86">−1</text><text x="368" y="86">−i</text></g>
</svg>
<figcaption>With φ = ¼, every step rotates by 90°. The arrows show the phase factors for k = 0 through 7. Each amplitude has the same magnitude.</figcaption>
</figure>

**Try measuring now.** Every integer would occur with probability ⅛ for every φ. The information is in how the arrows turn from one branch to the next. We need a final operation to compare their directions.

<section class="qc-example">
<span class="qc-tag">Worked example · Binary powers</span>
<h4>Where does the arrow for branch 110 point?</h4>
<ol>
<li><b>Read the bits.</b> With three controls, 110 selects U⁴ and U². Together they act as U⁶ on this branch.</li>
<li><b>Accumulate the phase.</b> Take φ = 3/8 of a turn. Six applications produce 18/8 turns, or two complete turns and a quarter.</li>
<li><b>Recover the amplitude.</b> The remaining quarter turn points up, so the factor is i. The amplitude is i/√8. Its squared magnitude is still ⅛.</li>
</ol>
<details><summary>Which way does the arrow for 010 point?</summary><p>Only U² acts. Two times 3/8 gives ¾ of a turn, pointing down. The two arrows cancel if added with equal weights.</p></details>
</section>

#### Count the work

For m readout qubits, write $M=2^m$. There are m controlled powers, ending at $U^{M/2}$. If we build those powers by repeating controlled-U, the count is `1 + 2 + … + M/2 = M − 1`, where each term doubles. Adding one readout bit almost doubles that cost. Some structured operations admit faster implementations of their powers, so check how a paper prices them.

## Follow a single branch
id: branch_phase
difficulty: hard
minutes: 4
concepts: modular arithmetic, controlled powers

The register is ordered from most to least significant bit. Its four controls apply U⁸, U⁴, U² and U to an eigenstate with eigenphase 3/8 of a turn. What is the **fractional turn** on branch 1011 after removing all complete turns? Give a decimal in the interval from 0 inclusive to 1 exclusive.

### Answer
- 0.125 ± 0.0001

### Hints
- Add the exponents controlled by the 1 bits.
- Multiply that sum by 3/8. Two phases separated by an integer number of turns describe the same arrow.

### Explanation
The exponent is 8 + 2 + 1 = 11. The total is 33/8 turns. Four full turns leave 1/8. Counting the three enabled controls as three identical applications would miss the binary weights.

## How the inverse Fourier transform finds a peak
id: fourier_readout
difficulty: hard
minutes: 11
summary: Derive a measurement distribution by lining up complex arrows and adding them.
concepts: inverse QFT, phase estimation, spectral leakage, finite precision

Think of each possible readout y as a proposed phase y/M. The **inverse quantum Fourier transform** (inverse QFT) compares the incoming ramp with every proposed ramp through interference.

To calculate one output by hand, rotate the arrow for branch k backward by ky/M turns. Add the resulting arrows and divide by M. One factor of ${1/\sqrt M}$ comes from preparation and one from the inverse transform. The result is the complex amplitude

$$A_y=\frac{1}{M}\sum_{k=0}^{M-1} e^{2\pi i k(\phi-y/M)}.$$

The probability of measuring y is $|A_y|^2$. The hardware performs a single transform and a measurement returns one integer. The simulator calculates all of these probabilities so you can inspect them.

#### Work a four-arrow example

Set M = 4 and φ = ¼. The incoming factors are `[1, i, −1, −i]`. For y = 0, nothing rotates back and the sum is zero. For y = 1, the inverse factors are `[1, −i, −1, i]`. Multiplying entry by entry gives `[1, 1, 1, 1]`. The mean is 1, so the measurement must give 1. Divide by 4 to recover the phase.

**Try a phase between bins.** Start with three readout qubits. At 24/64 of a turn, predict the peak. Move to 20/64, then change only the number of readout qubits to four.

```widget
quantum mode=phase
```

With eight bins, 20/64 lands at coordinate 2.5. Bins 2 and 3 each get about 41.1% and the rest receive smaller probabilities. This spread is called **spectral leakage**. With sixteen bins the same phase lands exactly at bin 5. The distribution sharpens because the grid changed. The input phase stayed fixed.

#### Why exact cancellation works

Write δ = φ − y/M and $r=e^{2\pi i\delta}$. The sum is `1 + r + … + r^(M−1)`. Multiply by `1 − r` and all the middle terms cancel, leaving `1 − r^M`. When the phase lies exactly on the grid, every wrong bin has $r^M=1$ and $r\ne1$, so its amplitude vanishes. At the correct bin r = 1, and all M terms add.

For phases off the grid, taking the squared magnitude of the geometric sum gives

$$P(y)=\left(\frac{\sin(\pi M\delta)}{M\sin(\pi\delta)}\right)^2.$$

When δ is an integer use the original sum, which gives probability 1. The sine ratio would divide zero by zero. Move the slider to 63/64 with five readout qubits. The two nearest bins lie at opposite ends of the chart because phases wrap around.

<section class="qc-example">
<span class="qc-tag">Worked example · Check the simulator</span>
<h4>Why did the two tallest bars each reach about 41%?</h4>
<ol>
<li><b>Find the mismatch.</b> Take M = 8 and φ = 20/64. For bin 2 the offset is 20/64 − 2/8 = 1/16. For bin 3 it is −1/16. Squaring the ratio removes the sign.</li>
<li><b>Substitute in radians.</b> For bin 2 the numerator is sin(π/2) = 1. The denominator is 8 sin(π/16) ≈ 1.561. Squaring the ratio gives about 0.41053 per bin.</li>
<li><b>Account for every shot.</b> Using the unrounded probabilities, the other six bins together receive about 0.17893. In 1,000 shots expect about 179 outside the two peaks.</li>
</ol>
<details><summary>What does the sine formula give at M = 16 and y = 5?</summary><p>The offset is zero. Both sines vanish, so go back to the sum. All sixteen arrows line up and the probability is 1. This is a useful test for your phase estimator.</p></details>
</section>

#### How reliable is a single readout?

Take a closest bin, wrapping δ into the interval from −½ to ½. Then $|\delta|\le1/(2M)$. Concavity of sine on the first quadrant gives $\sin u\ge 2u/\pi$ there. Apply that bound to the numerator with $u=\pi M|\delta|$ and use $|\sin v|\le |v|$ in the denominator. For a nonzero offset,

$$P(y)\ge\left(\frac{2M|\delta|}{M\pi|\delta|}\right)^2=\frac{4}{\pi^2}.$$

At zero offset the probability is one. Even with an exact eigenstate, asking for the closest bin does not guarantee a majority in that bin. This matters when [budgeting energy precision](#/gym/quantum-computing/walk_budget).

## The missing probability
id: leakage_tail
difficulty: hard
minutes: 5
concepts: spectral leakage, error bounds, phase estimation

A two-qubit readout has four bins. The true phase is 1/8 of a turn, halfway between bins 0 and 1. Let δ = φ − y/4. Each bin has probability `[sin(4πδ) / (4 sin(πδ))]²`.

What is the probability that one measurement lands **outside** the two nearest bins? Give a decimal. Use radians on your calculator.

### Answer
- 0.14644661 ± 0.0005

### Hints
- For the two nearest bins, δ is either 1/8 or −1/8. The two squared ratios are equal.
- Subtract the combined probability of these two bins from one.

### Explanation
Each nearest bin receives `1 / (16 sin²(π/8)) ≈ 0.426777`. The remaining probability is about 0.146447. Even an ideal machine can return a distant answer. An error estimate for a real experiment must account for this algorithmic uncertainty as well as hardware noise.

## Python lab · Build a phase estimator
id: qpe_distribution
difficulty: hard
minutes: 14
summary: Implement the complex interference sum and test exact, off-grid and wrapped phases.
concepts: Python, complex numbers, inverse QFT, simulation

Return the probabilities of all output bins in increasing order y = 0 through M − 1. The input `bits` is an integer from 1 through 6, `M = 2**bits` and `phase` is in turns between 0 and 1 inclusive. Phase 1 is equivalent to phase 0.

For each y, average the M complex numbers `exp(2πi k (phase − y/M))` for k from 0 to M − 1. Return the squared magnitude of that average. Python uses `1j` for i, `cmath.exp` for the complex exponential and `abs(z)` for magnitude.

For `solve(2, 0.25)` return `[0, 1, 0, 0]`. Small floating-point differences are fine. Do not round phases to the nearest bin.

### Starter
```python
import cmath
import math

def solve(bits, phase):
    m = 2 ** bits
    pass
```

### Hints
- Form a complex sum before calling abs. Every individual exponential has magnitude one.
- At phase zero the first probability must be one. At every phase the probabilities must sum to one.

### Solution
```python
import cmath
import math

def solve(bits, phase):
    m = 2 ** bits
    result = []
    for y in range(m):
        angle = 2j * math.pi * (phase - y/m)
        amplitude = sum(cmath.exp(k * angle) for k in range(m)) / m
        result.append(abs(amplitude) ** 2)
    return result
```

### Tests
```python
solve(2, 0.25) == [0, 1, 0, 0]
solve(1, 0.0) == [1, 0]
solve(1, 0.25) == [0.5, 0.5]
solve(2, 1.0) == [1, 0, 0, 0]
solve(2, 0.125) == [0.4267766953, 0.4267766953, 0.0732233047, 0.0732233047]
solve(2, 0.875) == [0.4267766953, 0.0732233047, 0.0732233047, 0.4267766953]
solve(3, 0.3125) == [0.0226009796, 0.0506223251, 0.4105334745, 0.4105334745, 0.0506223251, 0.0226009796, 0.0162432208, 0.0162432208]
solve(4, 0.3125) == [0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
```

### Editorial
For each frequency y, use `angle = 2j * math.pi * (phase - y/m)`. Sum `cmath.exp(k * angle)` over k, divide by m, then square the magnitude. Moving abs inside the sum would erase the cancellation. This direct classical simulation uses O(M²) time and O(M) output space. A classical FFT can produce the distribution in O(M log M) time. The quantum circuit samples a bin, so comparing these runtimes alone cannot establish a speedup.

**Next.** [What if noise weakens the interference signal?](#/gym/quantum-computing/noisy_phase)

## Can more measurements compensate for a smaller processor?
id: noisy_phase
difficulty: hard
minutes: 7
summary: Derive the sampling cost of recovering a faint interference signal and compare two proposed machines.
concepts: early fault tolerance, phase estimation, error mitigation, bias, sampling cost

<span class="qc-tag">Research seminar 3 of 5 · Algorithms under noise</span>

Your [phase estimator](#/gym/quantum-computing/qpe_distribution) used ideal gates. Suppose the first machine you can book has too few qubits to protect the whole calculation as well as you hoped. Could you use a smaller code, tolerate some logical faults and recover the phase by repeating the experiment?

**Error correction** tries to protect the state while a circuit runs. **Error mitigation** uses extra information about noise and the measured data to reduce bias in an estimate. Researchers are asking how much of each to use together.

#### A small model you can solve

Return to the [single-control experiment](#/gym/quantum-computing/phase_kickback). Score bit 0 as +1 and bit 1 as −1. The ideal mean is x = 2P(0) − 1 = cos(2πφ). Suppose noise replaces a fraction of the outcomes with fair coin tosses. If the surviving fraction is c, the observed mean is cx. We call c the contrast.

<section class="qc-example">
<span class="qc-tag">Worked example · The cost of restoring contrast</span>
<h4>Can we recover a signal that has shrunk by half?</h4>
<ol>
<li><b>Measure.</b> In 400 independent shots, 240 outcomes are positive and 160 negative. The observed mean is 80/400 = 0.20.</li>
<li><b>Correct the mean.</b> With known contrast c = 0.50, estimate x as 0.20 / 0.50 = 0.40. You still need the sine experiment to resolve the direction of the phase.</li>
<li><b>Propagate uncertainty.</b> Each outcome has variance at most 1. The mean has standard error at most 1/√400 = 0.05. Dividing by c doubles that bound to 0.10.</li>
</ol>
<details><summary>How many shots restore the original 0.05 bound?</summary><p>Require 1/(c√N) ≤ 0.05. With c = ½ this takes 1,600 shots. With c = ¼ it takes 6,400. The cost grows as 1/c² for a fixed bound.</p></details>
</section>

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 166" role="img" aria-label="To bound the standard error at 0.05, contrast 1 needs 400 shots, contrast one half needs 1600, and contrast one quarter needs 6400.">
<g class="q-label"><text x="49" y="21">Contrast</text><text x="202" y="21">Shots for the same bound</text><text x="49" y="57">1</text><text x="49" y="99">½</text><text x="49" y="141">¼</text></g>
<path class="q-guide" d="M102 31V155"/>
<g fill="#5df3d4"><rect x="102" y="38" width="13" height="26" rx="4"/><rect x="102" y="80" width="52" height="26" rx="4"/><rect x="102" y="122" width="208" height="26" rx="4"/></g>
<g class="q-label"><text x="144" y="57">400</text><text x="193" y="99">1,600</text><text x="348" y="141">6,400</text></g>
</svg>
<figcaption>A model prediction for independent shots with known contrast. Cutting contrast in half quadruples the shot budget.</figcaption>
</figure>

**Stress test.** Suppose the true contrast has drifted to 0.40 while you keep dividing by 0.50. Will a million shots fix the estimate?

<details class="qc-prep"><summary>Take the limit as the sample grows</summary><p>The estimate converges to 0.40x / 0.50 = 0.80x. More shots make the wrong answer more precise for nonzero x. Interleave reference circuits with a known signal to check the calibration.</p></details>

#### Would you book the machine?

A [2025 study of early fault-tolerant phase estimation](https://journals.aps.org/prxquantum/abstract/10.1103/mlmy-yskj) modeled more sophisticated estimators for molecular and lattice problems. In their resource estimates, roughly halving the physical qubit count could cost about ten times as much elapsed time. The authors found a steep penalty for further reductions. Those figures come from their circuit and noise models. Our one-control calculation explains one reason a trade-off arises.

**Read the last part of the abstract.** Use the authors’ approximate factors to reprice a hypothetical calculation requiring 40,000 physical qubits for one hour. You can reserve 25,000 qubits for twelve hours. Which design fits? Which uses fewer qubit-hours?

<details class="qc-prep"><summary>Check both constraints</summary><p>The original design needs more qubits than you can book. The alternative needs about 20,000 for ten hours, which fits. It consumes 200,000 qubit-hours against 40,000 originally. A fivefold increase in total use can be worth accepting if it makes the experiment possible. The device sizes and booking limits here are illustrative.</p></details>

**Next.** Suppose your estimate is reliable. [What does a phase bin mean to a chemist?](#/gym/quantum-computing/phase_to_energy)

## What physical quantity does a phase bin measure?
id: phase_to_energy
difficulty: medium
minutes: 5
summary: Calibrate the phase register using a known energy and identify an ambiguity that more bins cannot fix.
concepts: calibration, phase estimation, energy, aliasing

<span class="qc-tag">Unit 3 → 4 · From a phase to an energy</span>

Your [phase estimator](#/gym/quantum-computing/qpe_distribution) reports a bin number. The chemist wants an energy difference. What information do you need to put an energy scale on the horizontal axis?

Imagine an arrow attached to a state of definite energy. During a fixed waiting time, the arrow rotates relative to a reference. Higher energy means faster rotation. For this calibration, suppose each unit of energy turns the arrow **one eighth of a turn clockwise**. The phase estimator counts counterclockwise turns and drops whole turns. Assume the phase lies exactly on the eight-bin grid.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 190" role="img" aria-label="Eight bins on a circle with zero on the right. One clockwise step lands on bin seven. Three clockwise steps land on bin five.">
<circle class="q-node" cx="101" cy="94" r="64"/>
<path class="q-guide" d="M37 94H165M101 30V158M56 49L146 139M56 139L146 49"/>
<g class="q-label"><text x="182" y="99">0</text><text x="158" y="42">1</text><text x="101" y="17">2</text><text x="44" y="42">3</text><text x="20" y="99">4</text><text x="44" y="156">5</text><text x="101" y="180">6</text><text x="158" y="156">7</text></g>
<path class="q-link" d="M101 94L146 139L145 128M146 139L135 138"/>
<path stroke="#ffb57b" stroke-width="2.5" fill="none" d="M101 94L56 139L57 128M56 139L67 138"/>
<circle cx="101" cy="94" r="4" fill="white"/>
<g class="q-label"><text x="295" y="50">1 clockwise step</text><text x="295" y="122">3 clockwise steps</text></g>
<text class="q-vector" x="295" y="75">E = 1 → bin 7</text>
<text x="295" y="147" fill="#ffb57b" text-anchor="middle" font-size="16">E = 3 → bin 5</text>
</svg>
<figcaption>Read the numbers counterclockwise from zero. Our simulated time evolution moves clockwise, so a larger positive energy can give a smaller bin.</figcaption>
</figure>

<section class="qc-example">
<span class="qc-tag">Worked example · Calibrate the register</span>
<h4>The two peaks sit at 7 and 5. What is the gap?</h4>
<p>We know independently that both energies lie between 0 inclusive and 8 exclusive.</p>
<ol>
<li><b>Bin 7.</b> Seven eighths of a counterclockwise turn is one eighth clockwise. The energy is 1.</li>
<li><b>Bin 5.</b> Five eighths counterclockwise is three eighths clockwise. The energy is 3.</li>
<li><b>Subtract.</b> The gap is 3 − 1 = 2 energy units. The taller peak need not be the lower energy.</li>
</ol>
<details><summary>If the allowed range extended to 12, what else could bin 7 mean?</summary><p>Energy 9 adds a whole clockwise turn to energy 1. The two arrows coincide. More bins cannot separate them at this waiting time.</p></details>
</section>

**Try it.** With three readout qubits, set the eigenphase to 56/64, then 40/64. Check both peaks. Now switch to four qubits. Predict the two new bin labels before looking.

```widget
quantum mode=phase
```

<details class="qc-prep"><summary>Did doubling the bin count double the energy?</summary><p>The labels double to 14 and 10. Dividing by 16 gives the same phases as 7/8 and 5/8. The calibration and energies stay fixed.</p></details>

Those energies are the ones we used for shape A in the [introductory lab](#/gym/quantum-computing/energy_lab). We assumed them there. Now we can derive them from the way the two sites interact.

**Continue to Unit 4.** [Find the two states whose energies we just read](#/gym/quantum-computing/two_level_model).

# 04 · Energy spectroscopy
Solve a two-level Hamiltonian, identify ambiguous measurements and compare the cost of two ground-state experiments.

## What does it mean to measure energy?
id: two_level_model
difficulty: hard
minutes: 11
summary: Find the eigenstates of a two-site Hamiltonian and connect them to a circuit.
concepts: Hamiltonian, eigenvalues, ground state, matrix multiplication

<aside class="qc-objective"><span class="qc-tag">Unit 04 of 05 · Learning goal</span><p>Find an energy gap and predict which energies a measurement can return.</p></aside>

Our [calibrated register](#/gym/quantum-computing/phase_to_energy) turned bins 7 and 5 into energies 1 and 3. Why those two energies? Let’s derive the lookup table for shape A in the [two-site experiment](#/gym/quantum-computing/energy_lab). The particle can live on a left site or a right site. We represent the two locations by `[1, 0]` and `[0, 1]`. You prepare the particle on the left. Does it have a definite energy?

The energy operator is called the **Hamiltonian**. We will write it as K to keep H free for the Hadamard gate. Here is a two-site model, with energies in arbitrary units.

$$K=\begin{pmatrix}2&-1\\-1&2\end{pmatrix}$$

The diagonal terms assign the same local energy to each site. The off-diagonal terms couple the two sites. To apply the matrix to `[a, b]`, multiply each row by the column of amplitudes and add across the row. The result is `[2a − b, −a + 2b]`. This calculation describes the energy operator. K itself need not preserve length, so we cannot simply put it into a circuit as a gate.

An **energy eigenstate** satisfies $K\lvert u\rangle=E\lvert u\rangle$. The matrix only scales the vector. Its scale factor E is the energy you would measure with certainty.

#### Try two relative signs

Set `s = 1/√2`. For `[s, s]` the output is `[s, s]`, so E = 1. For `[s, −s]` the output is `[3s, −3s]`, so E = 3. These two perpendicular vectors span the whole two-dimensional space. The lower energy belongs to the **ground state**.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 176" role="img" aria-label="The excited state has opposite signs and energy three. The ground state has equal signs and energy one. Both give equal odds for the left and right sites.">
<path class="q-wire" d="M34 150V22l-5 6m5-6 5 6"/>
<path class="q-link" d="M55 125H200"/>
<path stroke="#ffb57b" stroke-width="2" d="M55 48H200"/>
<g class="q-label"><text x="20" y="18">E</text><text x="18" y="53">3</text><text x="18" y="130">1</text><text x="125" y="37">Excited</text><text x="125" y="114">Ground</text><text x="263" y="159">Left</text><text x="341" y="159">Right</text></g>
<path class="q-wire" d="M263 48H341M263 125H341"/>
<g class="q-gate"><circle cx="263" cy="48" r="19"/><circle cx="263" cy="125" r="19"/><circle cx="341" cy="125" r="19"/></g>
<circle class="q-invert" cx="341" cy="48" r="19"/>
<g class="q-symbol"><text x="263" y="54">+</text><text x="341" y="54">−</text><text x="263" y="131">+</text><text x="341" y="131">+</text></g>
</svg>
<figcaption>Both states put half the probability on each site. Their relative signs give different energies. The plus and minus symbols show amplitude signs.</figcaption>
</figure>

#### Derive the two rows of the lab table

Let the coupling be t. Replace the two off-diagonal entries −1 by −t. On the equal-sign input, both output components become $2s-ts=(2-t)s$. On the opposite-sign input the first becomes $2s+ts$ and the second $-ts-2s$. Factoring out $2+t$ leaves the original vector [s, −s].

So for positive t the ground energy is 2 − t, and the gap to the other level is 2t. For shape B we used t = 0.6. This gives the two peaks 1.4 and 2.6. Including shape A, the ground-energy difference is 1.4 − 1 = 0.4. Our bit labels worked because H separates these same two eigenvectors for both shapes.

<details class="qc-prep"><summary>Would this readout still work if the right site cost 3 instead of 2?</summary><p>Try [s, s] for shape A. The output becomes [s, 2s]. There is no common scale factor, so this is no longer an energy eigenstate. The old H readout no longer measures energy exactly.</p></details>

#### Return to the left site

K takes `[1, 0]` to `[2, −1]`. This is not a scalar multiple of the input. The left state equals the sum of the ground and excited states divided by √2. An energy measurement gives 1 or 3 with probability ½ each. The **mean** is 2, even though a single ideal energy measurement can never return 2.

For this little model, H sends the ground state to 0 and the excited state to 1. You can measure the energy with one H and a bit measurement because you already know the eigenbasis. The interesting problem is what to do when you can implement time evolution but do not know the full eigenbasis.

<section class="qc-example">
<span class="qc-tag">Worked example 04</span>
<h4>Predict a spectrum before running the circuit</h4>
<p>Use the two-site model above. The preparation has probability ¼ of being in the ground state and ¾ in the excited state.</p>
<ol>
<li><b>Find the peaks.</b> The energy eigenvalues are 1 and 3. Their difference, the spectral gap, is 2.</li><li><b>Predict the counts.</b> Over 80 shots, expect 20 readings at 1 and 60 at 3. The initial state determines these weights.</li><li><b>Compute the mean.</b> The predicted sample mean is (20 × 1 + 60 × 3)/80 = 2.5. No individual measurement of this model can return 2.5.</li>
</ol>
<details><summary>If both diagonal entries increase by 5, which numbers change?</summary><p>Adding 5 times the identity preserves the eigenvectors. The peaks move to 6 and 8 and the mean to 7.5. The gap remains 2 and the weights stay the same.</p></details>
</section>

**Your turn.** [Calculate a new spectral gap](#/gym/quantum-computing/coupling_gap).

## Change the coupling
id: coupling_gap
difficulty: medium
minutes: 4
concepts: eigenstates, spectral gap, coupling

<p class="qc-practice">Problem set 04 · <a href="#/gym/quantum-computing/two_level_model">Revisit the worked example</a></p>

A new two-site Hamiltonian maps `[a, b]` to `[4a − 1.5b, −1.5a + 4b]`. Its two eigenstates are `[s, s]` and `[s, −s]` with `s = 1/√2`. An eigenvalue is the factor by which the matrix scales its eigenstate.

What is the **spectral gap**, the higher energy minus the lower energy?

### Answer
- 3 ± 0.001

### Hints
- Substitute each vector into the rule. Divide the first output component by the first input component.
- Check your result with the second component, keeping its sign.

### Explanation
The equal-sign state has eigenvalue 4 − 1.5 = 2.5. The opposite-sign state has eigenvalue 4 + 1.5 = 5.5. The gap is 3. Adding the same constant to both diagonal entries shifts both energies equally and preserves the gap.

## Turn a clock into an energy measurement
id: energy_spectrum
difficulty: hard
minutes: 11
summary: Map an eigenvalue to a phase, interpret a histogram and expose aliasing.
concepts: time evolution, phase estimation, aliasing, spectral decomposition

Use units where the reduced Planck constant is one. For a time-independent Hamiltonian K, the gate for evolution over time t is $U(t)=e^{-iKt}$. To understand the matrix exponential here, use just one rule. On an energy eigenstate with energy E, the gate multiplies the state by $e^{-iEt}$. Its angle in turns is

$$\phi=\left(-\frac{Et}{2\pi}\right)\bmod 1.$$

The minus sign comes from our time-evolution convention. Taking the result modulo one means discarding whole turns. For example −⅛ and ⅞ give the same arrow. A controlled implementation of this gate lets [phase estimation](#/gym/quantum-computing/fourier_readout) read the angle.

#### Predict the peaks

Take t = π/4 and three readout qubits, so M = 8. The two energies from our model map exactly onto the grid.

| Energy | Raw turns | Wrapped phase | Bin y |
|---|---|---|---|
| 1 | −1/8 | 7/8 | 7 |
| 3 | −3/8 | 5/8 | 5 |

Now prepare a state with amplitude ½ on the ground state and √3/2 on the excited state. The squared amplitudes, called the **weights**, are ¼ and ¾. Phase estimation acts on both components. The energy states are orthogonal, so when you read only the phase register, the probabilities from the two components add. Here you obtain 7 on 25% of shots and 5 on 75%.

```widget
quantum mode=spectrum
```

Move the ground-state weight to 75%. Which feature changes, the locations of the peaks or their heights? Then choose **π** as the evolution time. Move the weight again. Can you recover it from the readout?

At t = π, energies 1 and 3 produce −½ and −3/2 turns. Both wrap to ½, giving bin 4. This is **aliasing**. Even infinitely many readout qubits at this same time would give the same phase for both energies. Choose a shorter base time or combine data from different times.

#### A design trade-off

Energies separated by ${2\pi/t}$ share a phase. If the possible energies lie in a known interval narrower than that spacing, you can unwrap the result uniquely for an exact phase. Within that interval, neighboring bins are separated by ${2\pi/(Mt)}$ energy units.

Longer t improves the spacing while narrowing the unambiguous range. Increasing M keeps the range but can make the controlled evolution expensive. Grid spacing describes resolution. It does not guarantee that a finite-precision measurement lands in the nearest bin.

<section class="qc-example">
<span class="qc-tag">Worked example · Choose a range and a register</span>
<h4>Can bin 7 tell us that the energy is 9?</h4>
<ol>
<li><b>Recover the possible energies.</b> Keep t = π/4 and M = 8. Bin 7 gives phase 7/8 for an exact grid point. The energy could be 1, 9, 17 or any other value differing from 1 by a multiple of 8.</li>
<li><b>Use independent information.</b> Suppose a separate estimate places the energy between 8.5 and 15. Only 9 fits. The prior resolved the ambiguity.</li>
<li><b>Refine the grid.</b> For another run at the same t, aim for spacing at most 0.30. We need 8/M ≤ 0.30, so M must be at least 27. The next power of two is 32. Five readout qubits give spacing 0.25 and cost 31 base calls by repetition.</li>
</ol>
<details><summary>Could the larger register distinguish 1 from 9 without the prior?</summary><p>Both energies still give phase 7/8, now at bin 28. To separate them we could halve the waiting time. That doubles the range to 16 and doubles the grid spacing at fixed M.</p></details>
</section>

#### Account for approximate evolution

For $K=A+B$ with noncommuting terms, replace a short evolution of duration h by $e^{-iAh}e^{-iBh}$. Expand each exponential to second order and subtract $e^{-iKh}$. The leading difference is $-h^2[A,B]/2$, where $[A,B]=AB-BA$. For A = X and B = Z the commutator has norm 2, so the leading local error has norm h².

For r steps of size t/r, expand the difference of the two rth powers as a telescoping sum. Unitary factors preserve the operator norm, so the total error is at most r times the local error. This gives order $t^2/r$ at fixed t as r grows. A phase-estimation circuit uses a sequence of longer controlled evolutions. Giving each a fixed step count can make the longest evolution dominate the error. The [walk construction](#/gym/quantum-computing/block_encoding) offers a different way to encode the energy.

## Decode a wrapped energy
id: unwrap_energy
difficulty: hard
minutes: 4
concepts: energy estimation, aliasing, prior information

A controlled evolution uses t = π/4 and the convention `φ = (−Et / 2π) mod 1`. Four readout qubits give M = 16. For an eigenstate known to lie exactly on the phase grid, you observe y = 6, so φ = 6/16.

Independent physics tells you the energy lies between 10 and 16. What is the energy?

### Answer
- 13 ± 0.001

### Hints
- Here −E/8 differs from 6/16 by an integer.
- Find one positive solution first. Other solutions are separated by 8 energy units.

### Explanation
The equation is `−E/8 = 3/8 + n` for an integer n. Rearranging gives `E = −3 − 8n`. The possibilities include 5, 13 and 21. Only 13 lies in the specified interval. A precise phase reading alone leaves all three possibilities open.

## Design a readout register
id: energy_precision
difficulty: hard
minutes: 5
concepts: precision, quantum resources, controlled powers

The base evolution time is π/8. Your target energies lie in the interval from 0 to 10. A register of m readout qubits gives M = 2ᵐ bins across an energy range of 2π/t. The required **grid spacing** is at most 0.05 energy units.

You synthesize each controlled power by repeating the base controlled operation. Use the smallest register that meets the target.

### Blanks
Use [[9 ± 0.001]] readout qubits. The controlled powers together need [[511 ± 0.001]] calls to the base operation per attempt.

### Hints
- Divide the energy range by M to get the spacing. Round M up to a power of two.
- Count all the powers, including the first one. Their exponents are 1, 2, 4 and so on through M/2.

### Explanation
The range is 16, wide enough for the stated interval. We need `16/M ≤ 0.05`, hence M ≥ 320. Eight qubits give only 256 bins. Nine give 512 bins and a spacing of 0.03125. The controlled powers cost `1 + 2 + 4 + … + 256 = 511` base calls. That count excludes state preparation, inverse QFT and readout.

## When a better starting state pays for itself
id: overlap_budget
difficulty: hard
minutes: 9
summary: Turn a ground-state overlap into a repetition budget and assess a research estimate.
concepts: state preparation, ground-state overlap, confidence, resource estimation

The lowest energy may be a small peak. If your prepared state is $\lvert\psi\rangle$ and the ground state is $\lvert g\rangle$, their inner product $\langle g\vert\psi\rangle$ is the amplitude along the ground state. Compute it by conjugating each entry of g, multiplying by the corresponding entry of ψ and adding. For real entries this is the ordinary dot product.

Assume a unique ground state and suppose every populated energy lands exactly on the phase grid without aliasing. Then ideal phase estimation returns the ground energy with probability

$$w=|\langle g\vert\psi\rangle|^2.$$

For example, take `g = [s, s]` and `ψ = [0.8, −0.6]`, with `s = 1/√2`. Their inner product is `0.2s`, giving w = 0.02. Two large input amplitudes can nearly cancel when projected onto a particular eigenstate.

#### Budget for a 95% chance of seeing the ground energy

Prepare a fresh state on each run. If the runs are independent, the chance of missing the ground energy R times is $(1-w)^R$. Take the smallest R with $(1-w)^R\leq0.05$. For w strictly between zero and one you can compute it as

$$R=\left\lceil\frac{\log(0.05)}{\log(1-w)}\right\rceil.$$

The ceiling rounds up. With w = 1 you need one run. With w = 0 repetition cannot help.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 152" role="img" aria-label="At 95 percent target confidence, 10 percent ground weight requires 29 runs, 25 percent needs 11 runs, and 50 percent needs 5 runs.">
<g class="q-label"><text x="42" y="21">Weight</text><text x="216" y="21">Independent runs needed</text><text x="42" y="53">10%</text><text x="42" y="92">25%</text><text x="42" y="131">50%</text></g>
<rect class="q-invert" x="85" y="36" width="261" height="23" rx="5"/>
<g class="q-gate"><rect x="85" y="75" width="99" height="23" rx="5"/><rect x="85" y="114" width="45" height="23" rx="5"/></g>
<g class="q-symbol"><text x="368" y="54">29</text><text x="207" y="93">11</text><text x="149" y="132">5</text></g>
</svg>
<figcaption>Each bar gives the minimum number of ideal runs needed for at least a 95% chance of observing the ground energy once.</figcaption>
</figure>

<section class="qc-example">
<span class="qc-tag">Worked example · Plan a full batch</span>
<h4>When is better preparation worth paying for?</h4>
<ol>
<li><b>Cheap preparation.</b> Pay 2 units to achieve w = 0.10. The ratio of logs is about 28.43. Round up to 29 runs. After 28 the miss probability is still 0.9²⁸ ≈ 0.0523.</li>
<li><b>Careful preparation.</b> Pay 15 units to achieve w = 0.50. Four misses have probability 0.0625, five just 0.03125. Plan five runs.</li>
<li><b>Include readout.</b> Suppose each measurement costs 8 units. The cheap plan costs 29 × (2 + 8) = 290. The careful plan costs 5 × (15 + 8) = 115.</li>
</ol>
<details><summary>How expensive could the careful preparation become before the plans tie?</summary><p>Solve 5 × (cost + 8) = 290. At 50 units per preparation they tie. At 60 the careful plan would cost 340. In the experiment planner, compute the measurement cost from the number of calls instead of assuming 8.</p></details>
</section>

#### Read the assumptions in a paper

[A study of initial states for quantum chemistry](https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.5.040339) estimates how paying more to prepare a state can reduce the total work for iron–sulfur models. These are algorithmic resource estimates. Our numbers above are illustrative.

In a real problem the true ground state is usually unknown. Observing a low energy does not certify that no lower state exists. Finite resolution, noise and several close levels complicate the inference. The repetition formula gives a conditional probability of sampling the target component under the model. It cannot certify an unknown overlap.

## Python lab · Price a phase-estimation experiment
id: price_experiment
difficulty: hard
minutes: 13
summary: Select the cheapest feasible preparation for a fixed confidence target.
concepts: Python, resource estimation, state preparation, repetitions

A simulation team has several state preparations. Each entry in `plans` is `[prep_cost, weight_percent]`. The weight is already the **squared** overlap as an integer percentage from 0 to 100. All runs use the same readout register of `bits` qubits. Each of the `2**bits − 1` repeated controlled operations costs `unit_cost`. Ignore other costs.

For each plan choose the smallest positive number of independent runs R giving at least `confidence` percent chance of observing the target energy once. With `p = weight_percent / 100` the chance is `1 − (1 − p)**R`. All planned runs are paid for, even if an early run succeeds. Each run uses the same preparation. Assume exact grid phases, perfect gates and no aliasing.

Return `[plan_index, runs, total_cost]` for the cheapest feasible plan. Indices start at zero. Prefer the earlier index on a tie. Return `[-1, 0, 0]` if none is feasible. There are 0 to 100 plans, 1 to 20 readout qubits, integer confidence from 1 to 99, nonnegative integer preparation costs and a positive integer unit cost.

For `solve([[2, 10], [15, 50]], 3, 1, 95)` the second plan needs five runs at 15 + 7 units each. Return `[1, 5, 110]`.

### Starter
```python
def solve(plans, bits, unit_cost, confidence):
    evolution = (2**bits - 1) * unit_cost
    pass
```

### Hints
- A plan with zero weight never succeeds. For any positive weight, keep multiplying the miss probability until it meets the limit.
- To handle exact thresholds, keep the miss probability as a fraction. After R runs its numerator is (100 − weight) raised to R and its denominator is 100 raised to R.
- Compare full batch costs. Replace your current winner only on a strict improvement.

### Solution
```python
def solve(plans, bits, unit_cost, confidence):
    evolution = (2**bits - 1) * unit_cost
    best = [-1, 0, 0]
    for i, (prep, weight) in enumerate(plans):
        if weight == 0:
            continue
        miss, scale, runs = 1, 1, 0
        while 100 * miss > (100 - confidence) * scale:
            miss *= 100 - weight
            scale *= 100
            runs += 1
        cost = runs * (prep + evolution)
        if best[0] == -1 or cost < best[2]:
            best = [i, runs, cost]
    return best
```

### Tests
```python
solve([[2, 10], [15, 50]], 3, 1, 95) == [1, 5, 110]
solve([], 2, 1, 95) == [-1, 0, 0]
solve([[1, 0], [2, 0]], 1, 1, 50) == [-1, 0, 0]
solve([[0, 0], [0, 100]], 20, 2, 99) == [1, 1, 2097150]
solve([[2, 50], [5, 100]], 1, 1, 75) == [0, 2, 6]
solve([[1, 10]], 2, 3, 19) == [0, 2, 20]
solve([[0, 1]], 1, 1, 99) == [0, 459, 459]
solve([[2, 10], [60, 50]], 3, 1, 95) == [0, 29, 261]
solve([[2, 10], [60, 50]], 8, 1, 95) == [1, 5, 1575]
```

### Editorial
Use `miss / scale` for the probability of failing every run. Start at 1/1 and multiply by `(100 − weight) / 100` until `100 * miss ≤ (100 − confidence) * scale`. The integer comparison avoids adding a run when the target is met exactly. A weight of zero must be skipped before the loop.

The cost per run is `prep + (2**bits − 1) * unit_cost`. Multiply by the number of runs, then keep the lowest total. The loop takes at most 459 iterations per positive-weight plan under these bounds. It stores a fixed number of integers whose bit lengths grow with the number of repetitions.

## Review a claim of exponential advantage
id: advantage_review
difficulty: hard
minutes: 6
summary: Evaluate which assumptions could overturn a proposed quantum speedup.
concepts: quantum advantage, asymptotic cost, classical algorithms, ground-state overlap

A hypothetical paper considers systems of size n. It estimates that one ideal phase-estimation run at the required precision takes n³ operations, including preparation. A direct classical state-vector calculation costs 2ⁿ operations in the authors' model. The paper concludes that ground-state energy estimation has an exponential quantum advantage.

The appendix says the ground-state **amplitude** is ${2^{-n/2}}$, and the authors budget enough independent runs for at least a 95% chance of sampling the ground energy once. Assume exact, unambiguous readout and no additional amplification. For small probability p, the required number of trials at a fixed high confidence grows proportionally to 1/p.

Which **two** objections are supported?

### Choices
- [x] The squared overlap is 2⁻ⁿ, so the proposed repetition scheme can require exponentially many runs.
- [ ] The amplitude is ${2^{-n/2}}$, so the required number of runs grows only as ${2^{n/2}}$.
- [x] A direct classical state-vector calculation can miss a faster classical algorithm that exploits the structure of these systems.
- [ ] Doubling the number of readout bits necessarily doubles the ground-state weight.
- [ ] The comparison proves that no quantum algorithm can help this class of systems.

### Hints
- Separate the cost of one run from the cost of seeing the desired energy with high confidence.
- Ask whether the paper gives a lower bound for every classical approach or the cost of one approach.

### Explanation
Squaring the amplitude gives `p = 2^(-n)`. At fixed confidence the proposed batch costs on the order of `n³ × 2^n` operations. The single-run estimate hid the dominant cost. On the classical side, the cost of one simulation method supplies no lower bound on every method.

A better preparation could change the argument. It would need its own cost and overlap analysis. For a real example, revisit [the iron–molybdenum benchmark](#/gym/quantum-computing/evidence) and compare the assumptions with [the analysis of ground-state quantum advantage](https://www.nature.com/articles/s41467-023-37587-6). Ask which quantities were measured, which were extrapolated and which might change with a better algorithm.


## Could a quantum sampler help a classical chemist?
id: hybrid_subspace
difficulty: hard
minutes: 8
summary: Solve a projected Hamiltonian by hand and isolate the contribution of quantum sampling.
concepts: hybrid algorithms, sample-based quantum diagonalization, active spaces, variational principle

<span class="qc-tag">Research seminar 4 of 5 · Hybrid chemistry</span>

The [experiment planner](#/gym/quantum-computing/price_experiment) priced the repeated controlled operations needed to read a phase. What if the machine could prepare an interesting state, but lost coherence long before the last controlled power?

Consider a smaller job for it. A chemist picks a set of orbitals whose occupations can change during a reaction. This is the **active space**. Each allowed occupation string labels one possible arrangement of the electrons. There may be far too many to include in a classical eigenvalue calculation.

In **sample-based quantum diagonalization** (SQD), a quantum circuit prepares and measures a trial state. The most useful samples suggest which arrangements to keep. A classical computer builds the Hamiltonian restricted to the selected configurations and solves for its lowest eigenvalue. That last step recovers superpositions of the selected arrangements even though each measurement returned just one string.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 157" role="img" aria-label="A quantum device samples L, L, R, L. A classical solver keeps the distinct states L and R, builds the two by two matrix, and finds its lowest energy, one.">
<g class="q-label"><text x="60" y="23">Sample</text><text x="202" y="23">Keep L and R</text><text x="342" y="23">Solve</text></g>
<g class="q-gate"><rect x="14" y="42" width="92" height="76" rx="10"/><rect x="151" y="42" width="102" height="76" rx="10"/></g>
<g class="q-symbol"><text x="42" y="72">L</text><text x="78" y="72">L</text><text x="42" y="101">R</text><text x="78" y="101">L</text><text x="182" y="72">2</text><text x="221" y="72">−1</text><text x="182" y="101">−1</text><text x="221" y="101">2</text></g>
<path class="q-link" d="M112 80H142L134 72M142 80L134 88M260 80H290L282 72M290 80L282 88"/>
<rect class="q-invert" x="297" y="56" width="90" height="48" rx="12"/>
<text class="q-symbol" x="342" y="86">E = 1</text>
<g class="q-label"><text x="60" y="144">Quantum</text><text x="269" y="144">Classical calculation</text></g>
</svg>
<figcaption>A toy version of the workflow. Repeated samples of L add no new basis vector. The coupling of −1 comes from the physical model.</figcaption>
</figure>

<section class="qc-example">
<span class="qc-tag">Worked example · Recover the missing coupling</span>
<h4>What is the first R sample worth?</h4>
<ol>
<li><b>Keep only L.</b> For shape A the left diagonal entry is 2. Restricting the matrix to L gives a one-dimensional problem with energy 2.</li>
<li><b>Add R.</b> The two diagonal entries are both 2, so averaging the measured site energies still gives 2. But the full matrix also couples the sites. Acting on [1, 1] gives [1, 1], while [1, −1] gives [3, −3]. The lower eigenvalue is 1.</li>
<li><b>Estimate the waiting time.</b> Suppose a biased sampler gives R with probability 0.10 independently on each shot. Starting with L already in hand, the chance of still missing R after 20 shots is 0.9²⁰ ≈ 12.2%.</li>
</ol>
<details><summary>Can adding a configuration ever raise the lowest energy?</summary><p>For the same exact Hamiltonian, with every previous configuration retained and an exact solve, no. The old minimizing vector is still allowed with a zero in the new position. The minimum can stay put or fall. This gives an upper bound on the true ground energy, but the size of the remaining error is unknown.</p></details>
</section>

#### Which part deserves credit?

A [2026 study of oxygen reduction on battery electrodes](https://www.nature.com/articles/s41598-026-58228-0) used circuits mapped to as many as 80 qubits. The team could compare small active spaces of up to 12 orbitals against full diagonalization within that space. For larger spaces they used approximate classical comparisons. Their extended method also added configurations generated by classical rules.

**Read Figure 6 alongside Table 2.** Follow the energy estimates as the number of orbitals increases, then check how many configurations the classical solver must handle. Why might faster quantum sampling have little effect on the total time?

<details class="qc-prep"><summary>Locate the bottleneck</summary><p>The projected space grows as the calculation includes more orbitals. A better energy can come at the price of a much larger classical solve. Record the time for each stage separately. The sampler earns its place if it finds useful configurations efficiently enough to reduce the total work at the requested error.</p></details>

**Design a control.** The quantum sampler beats uniformly random strings at finding arrangements with the right electron count. Does that justify putting the quantum step in the workflow?

<details class="qc-prep"><summary>Change only the proposal method</summary><p>A classical sampler can enforce electron count from the start. Try a classical method that selects promising configurations using the Hamiltonian. Give both routes the same solver, expansion rules and subspace size. Compare the energy errors first. Then include sampling, filtering and solving time at matched accuracy. A reproducible gain on the harder instances would make a strong reason to keep the quantum step.</p></details>

**Next.** SQD shifts work into a classical solver. The phase method puts much of its cost inside a quantum gate. [Open up the cost of one controlled call](#/gym/quantum-computing/price_a_call).

## How much work is hidden in one controlled operation?
id: price_a_call
difficulty: medium
minutes: 5
summary: Reprice the same experiment under two implementations and identify what a gate count must include.
concepts: query cost, gate count, precision, resource estimates

<span class="qc-tag">Unit 4 → 5 · From an experiment to a circuit</span>

In the [experiment planner](#/gym/quantum-computing/price_experiment), you entered a number called <code>unit_cost</code>. Imagine the chemist asking where that number came from. How many elementary gates will it take to apply the controlled operation even once?

Keep the model, initial state and accuracy target fixed. Two teams propose different circuits. Both get a usable result on half of their independent attempts. Assume both meet the required precision on a successful run. These figures are illustrative.

| Design | Calls per attempt | Gates per call |
|---|---|---|
| A | 63 | 200 |
| B | 31 | 500 |

<section class="qc-example">
<span class="qc-tag">Worked example · Compare two designs</span>
<h4>Should we choose the circuit with fewer calls?</h4>
<ol>
<li><b>Check the repetition budget.</b> Aim for at least a 95% chance of one usable result. Four attempts miss with probability 1/16. Five miss with probability 1/32. Use five to stay below 5%.</li>
<li><b>Price each attempt.</b> A uses 63 × 200 = 12,600 gates. B uses 31 × 500 = 15,500. Ignore other costs for now.</li>
<li><b>Price the full batch.</b> A uses 63,000 gates and B uses 77,500. B makes fewer calls, but each call costs more than twice as much.</li>
</ol>
<details><summary>What is the largest whole number of gates per call at which B beats A?</summary><p>Both need five attempts, so compare 31 × cost with 12,600. At 406 gates B uses 12,586 per attempt. At 407 it uses 12,617. The break-even point lies between them.</p></details>
</section>

#### Why the circuit design matters

Recall shape A. Its energy operator sends a left-site input [1, 0] to [2, −1]. The length changes from 1 to √5. A quantum gate must preserve length. In Unit 4 we handled that restriction by using time evolution. Could we instead fit a scaled copy of the energy operator inside a larger gate?

**Predict.** Divide [2, −1] by 3 and square the magnitudes. How much probability is left for the other outputs of the larger gate?

<details class="qc-prep"><summary>Check the missing probability</summary><p>The selected outputs carry 4/9 + 1/9 = 5/9. That leaves 4/9. In the next circuit a helper qubit tells us which group of outputs we are looking at.</p></details>

**Continue to Unit 5.** [Build the larger gate and follow both paths](#/gym/quantum-computing/block_encoding).

# 05 · Qubitization and resource estimates
Build a unitary that encodes a Hamiltonian, derive its walk spectrum and audit the cost of a proposed chemistry calculation.

## How can a unitary encode a Hamiltonian?
id: block_encoding
difficulty: hard
minutes: 15
summary: Derive a block encoding from a signed sum of Pauli operators.
concepts: linear combination of unitaries, block encoding, Hamiltonian simulation, ancillas

<aside class="qc-objective"><span class="qc-tag">Unit 05 of 05 · Learning goal</span><p>Build a block encoding and predict how a change in normalization affects the measured signal.</p></aside>

In the [circuit comparison](#/gym/quantum-computing/price_a_call), the cheaper call won even though we needed more calls. To estimate what a call costs, we need to see inside the circuit. We’ll build an alternative to time evolution, then show how to read energies from its phases.

#### Start with the chemist’s two sites

The matrix for shape A is $K=2I-X$. Recall that K stretches the left-site input [1, 0] to length √5, which a gate cannot do. Instead we will arrange for **one part** of a larger circuit output to equal $K|\psi\rangle/3$. The other part will account for the remaining probability.

Add a helper qubit, called the index. Give its 0 branch probability ⅔ and its 1 branch probability ⅓. On the first branch leave the system alone. On the second apply −X. Undo the helper preparation. The amplitude for returning the helper to 0 now contains two contributions.

The first path picks up $\sqrt{2/3}$ on the way in and again on the way out. The second picks up $\sqrt{1/3}$ twice and carries the minus sign from −X. Add the two contributions before squaring.

$$\frac23 I|\psi\rangle-\frac13 X|\psi\rangle
=\frac{K}{3}|\psi\rangle.$$

For the left input the selected component is [2/3, −1/3], giving probability 5/9. The other helper result has probability 4/9. The full operation preserves length. This selected portion of a larger unitary is a **block encoding**.

#### Generalize to many terms

Start with a Hermitian Hamiltonian $K=\sum_j a_j P_j$ where the $P_j$ are Pauli strings and the coefficients are real and nonzero. Define $\lambda=\sum_j |a_j|$. The triangle inequality guarantees $\|K\|\le\lambda$ in operator norm.

Use an index register alongside the system. PREPARE is any unitary A that maps the all-zero index to

$$A\lvert0\rangle=\sum_j\sqrt{|a_j|/\lambda}\,\lvert j\rangle.$$

SELECT applies $V_j=\operatorname{sgn}(a_j)P_j$ to the system conditional on index j. Use the identity on unused indices. Each branch squares to the identity and is Hermitian. So is the conjugated unitary $U=(A^\dagger\otimes I)\,\mathrm{SELECT}\,(A\otimes I)$.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 157" role="img" aria-label="The index passes through preparation, controlled selection and inverse preparation. On the zero index output the system contains the scaled Hamiltonian applied to the input.">
<path class="q-wire" d="M38 43H362 M38 110H362"/>
<path class="q-link" d="M195 43V110"/>
<circle cx="195" cy="43" r="5" fill="#58e7ce"/>
<rect class="q-gate" x="53" y="22" width="81" height="42" rx="9"/>
<rect class="q-invert" x="151" y="89" width="88" height="42" rx="9"/>
<rect class="q-gate" x="256" y="22" width="81" height="42" rx="9"/>
<g class="q-symbol"><text x="94" y="49">A</text><text x="296" y="49">A†</text><text x="195" y="116">Vⱼ</text></g>
<g class="q-label"><text x="20" y="48">|0⟩</text><text x="20" y="115">|ψ⟩</text><text x="379" y="48">⟨0|</text><text x="195" y="24">index j</text><text x="195" y="149">SELECT</text></g>
</svg>
<figcaption>Reading the zero-to-zero block. Each path contributes its preparation amplitude twice, once conjugated, and a signed Pauli action.</figcaption>
</figure>

#### Follow one path through the circuit

Project the final index onto zero. Each j contributes $|\langle j|A|0\rangle|^2 V_j$. Summing paths gives the operator identity

$$(\langle0|\otimes I)U(|0\rangle\otimes I)=K/\lambda.$$

The square roots in A are essential. Using amplitudes proportional to the coefficients would square their magnitudes in this block. The sign must enter SELECT because the preparation phase cancels.

For $K=3X+4Z$, λ = 7. Since XZ + ZX = 0, $K^2=25I$. An input of unit norm gives probability $\|K|\psi\rangle\|^2/\lambda^2=25/49$ of measuring index zero. The other outcome carries the remaining probability. Qubitization keeps both branches coherent and uses a reflection to turn the energy into a phase.

<section class="qc-example">
<span class="qc-tag">Worked example 05</span>
<h4>Price a known energy offset</h4>
<p>Encode K = 6I + 3Z. On the state |1⟩, the Z eigenvalue is −1. Compare a direct encoding with one that removes the known offset.</p>
<ol>
<li><b>Direct encoding.</b> The energy is 6 − 3 = 3. Adding the absolute coefficients gives λ = 9. The zero-index probability is (3/9)² = 1/9.</li><li><b>Shifted encoding.</b> For 3Z alone the energy is −3 and λ = 3. The same probability becomes (−3/3)² = 1.</li><li><b>Recover the energy.</b> Add 6 to the signed estimate of −3 to recover 3. A larger success probability alone cannot tell you the sign.</li>
</ol>
<details><summary>Does this establish a ninefold reduction in runtime?</summary><p>No. This ratio describes one projection. A coherent walk uses both branches. Compare its query count, cost per query and state preparation overhead before claiming a time saving.</p></details>
</section>

**Your turn.** [Compare two encodings of the same problem](#/gym/quantum-computing/identity_shift).

## Remove an expensive identity term
id: identity_shift
difficulty: hard
minutes: 6
concepts: spectral shift, normalization, postselection

<p class="qc-practice">Problem set 05 · <a href="#/gym/quantum-computing/block_encoding">Revisit the worked example</a></p>

For $K=8I+3X+4Z$, prepare an eigenstate of $K-8I$ with eigenvalue −5. Compare two block encodings. The direct one uses all three terms. The shifted one omits the known 8I, then adds 8 to the final energy estimate. In each case use the sum of absolute coefficients as λ.

For an eigenstate of energy E relative to the encoded operator, the probability of measuring the index back at zero is $(E/\lambda)^2$. Compute both probabilities and the ratio of direct λ to shifted λ.

### Blanks
Direct probability [[0.04 ± 0.0001]], shifted probability [[0.510204 ± 0.0001]], normalization ratio [[2.142857 ± 0.0001]].

### Hints
- The eigenvectors survive a scalar shift. The eigenvalues move by the shift.
- Check whether the numerator and denominator both change.

### Explanation
The direct eigenvalue is 3 with λ = 15. This gives 9/225. The shifted eigenvalue is −5 with λ = 7, giving 25/49. The ratio 15/7 enters the worst-case query bound for a fixed absolute energy precision. A real circuit cost comparison also needs the cost per query.

## Derive the two-dimensional walk
id: walk_spectrum
difficulty: hard
minutes: 20
summary: Prove the eigenphase map and the Chebyshev recurrence using two reflections.
concepts: qubitization, invariant subspace, Chebyshev polynomials, quantum phase estimation

The helper can come back as 0 or leave by a different path. If we keep both paths available, amplitude can leave on one step and return on the next. We’ll follow that return and use it to recover an energy. The key is that, for one energy eigenstate, just two directions are enough to describe the entire motion.

Let U be the Hermitian involution from the [block encoding](#/gym/quantum-computing/block_encoding). Define $\Pi=|0\rangle\langle0|\otimes I$ and one walk step $Q=(2\Pi-I)U$. Both factors are reflections. For an eigenvector u of K with eigenvalue E, put $|a\rangle=|0\rangle|u\rangle$ and $x=E/\lambda$. The block identity gives $\Pi U|a\rangle=x|a\rangle$.

For $|x|<1$, set $s=\sqrt{1-x^2}$ and define

$$|b\rangle=(U|a\rangle-x|a\rangle)/s.$$

Apply Π to the numerator. It vanishes, so b is orthogonal to the entire zero-index subspace. Its norm is one because U preserves norm and the discarded component has squared norm x². From $U^2=I$ we get $U|b\rangle=s|a\rangle-x|b\rangle$. The reflection preserves a and negates b. In the ordered basis (a,b),

$$Q=\begin{pmatrix}x&s\\-s&x\end{pmatrix}.$$

The eigenvalues are $x\pm is=e^{\pm i\theta}$ with $\theta=\arccos x$. The initial a has equal squared overlap with the two eigenvectors. At $x=\pm1$, a is already an eigenvector and there is no need to define b.

<section class="qc-example">
<span class="qc-tag">Worked example · Trace two walk steps</span>
<h4>How much amplitude returns through the second path?</h4>
<ol>
<li><b>Choose an energy.</b> Take E = 2 and λ = 4. Then x = ½ and s = √3/2. Starting in a, the first column of Q gives amplitudes [½, −√3/2] after one step.</li>
<li><b>Follow both paths back.</b> Multiply by the first row of Q. Staying in a contributes ½ × ½ = ¼. Returning through b contributes (√3/2)(−√3/2) = −¾.</li>
<li><b>Combine before measuring.</b> The return amplitude is ¼ − ¾ = −½. The probability of finding a after two steps is ¼.</li>
</ol>
<details><summary>What if we keep only runs that measure a after each step?</summary><p>Each projection succeeds with probability ¼ conditional on reaching it. Only 1/16 of the original runs survive both. The intermediate measurement removes the return path through b.</p></details>
</section>

#### Two ways to use the rotation

**Estimate an energy.** Phase estimation reads turns. For bin y out of M return $\hat E=\lambda\cos(2\pi y/M)$. The two branches give the same exact energy because cosine is even. On the event that the nearest bin is observed, the angular error is at most π/M. Since the absolute slope of cosine is at most one,

$$|\hat E-E|\le\pi\lambda/M.$$

Using binary powers with M a power of two costs M − 1 controlled walk applications per run if each power is made by repetition. This precision bound is conditional. [Spectral leakage](#/gym/quantum-computing/fourier_readout), input overlap and synthesis errors still affect success.

<section class="qc-example">
<span class="qc-tag">Worked example · Price a walk</span>
<h4>How many gates do we need for a nearest-bin error bound of 0.10?</h4>
<p>Count just one expensive type of gate. A Toffoli flips its target when both of its controls are 1. We’ll use this same cost measure to read a chemistry paper.</p>
<ol>
<li><b>Reserve accuracy.</b> Suppose the total tolerance is 0.12 and approximating K can cost 0.02. Adding worst-case errors leaves 0.10 for phase readout.</li>
<li><b>Choose the register.</b> With λ = 4, require M ≥ 4π/0.10 ≈ 125.66. Seven bits give 128 bins and a bound of about 0.0982.</li>
<li><b>Count the gates.</b> If each controlled step costs 300 Toffoli gates, the walk uses 127 × 300 = 38,100 Toffolis per attempt.</li>
</ol>
<details><summary>Does this guarantee an answer within 0.12 on every attempt?</summary><p>No. We assumed the target eigenstate and a nearest-bin outcome. A preparation failure or a readout in the tail can spoil an attempt.</p></details>
</section>

**Transform a spectrum.** After k steps, the component along a is $\cos(k\theta)=T_k(x)$. By the spectral theorem the zero-index block of $Q^k$ equals $T_k(K/\lambda)$. The cosine addition law gives

$$T_{k+1}(x)=2xT_k(x)-T_{k-1}(x),$$

with $T_0=1$ and $T_1=x$. Projecting after every step would instead give powers of x as unnormalized amplitudes. The return paths through b create the difference. Compare this construction with [Low and Chuang's qubitization paper](https://arxiv.org/abs/1610.06546).

**Before the [filter lab](#/gym/quantum-computing/spectral_filter).** Check the recurrence on a diagonal matrix B with diagonal [½, 0] and vector v = [2, 3]. The first two vectors are v and Bv = [1, 0]. Predict the third.

<details class="qc-prep"><summary>Check the vector and the return amplitude</summary><p>Multiplying [1, 0] by 2B gives [1, 0]. Subtract [2, 3] to get [−1, −3]. The first coordinate has been multiplied by −½, exactly the two-step return amplitude we computed above.</p></details>

## What does an intermediate measurement destroy?
id: coherent_return
difficulty: hard
minutes: 7
concepts: measurement backaction, Chebyshev polynomials, postselection

Take an eigenstate with $x=E/\lambda=0.6$. Experiment A takes two coherent walk steps and accepts if the final index is zero. Experiment B measures after each step and accepts only if both outcomes are zero. The step matrix in the initial and orthogonal directions is $\left(\begin{smallmatrix}x&s\\-s&x\end{smallmatrix}\right)$ where $s=\sqrt{1-x^2}$.

### Blanks
The signed return amplitude in A is [[-0.28 ± 0.0001]]. The acceptance probability in A is [[0.0784 ± 0.0001]]. The joint acceptance probability in B is [[0.1296 ± 0.0001]].

### Hints
- Add the amplitudes for staying in the initial direction and leaving then returning.
- In B the first accepted measurement resets the system to the initial ray.

### Explanation
The two paths contribute 0.36 and −0.64, so the coherent amplitude is −0.28. Squaring gives 0.0784. In B the second path is discarded. The first success has probability 0.36 and so does the second given the first, giving 0.1296. Postselection can increase this particular acceptance probability by eliminating destructive interference.

## Python lab · Apply a polynomial spectral filter
id: spectral_filter
difficulty: hard
minutes: 22
concepts: matrix functions, Chebyshev recurrence, spectral methods, Python

Implement a classical reference for testing a proposed quantum filter. Given a real symmetric matrix B with spectrum in [−1,1], a real vector v and coefficients c in **increasing Chebyshev degree**, return the vector $\sum_{k=0}^d c_k T_k(B)v$. Use $T_0(B)=I$, $T_1(B)=B$ and $T_{k+1}=2BT_k-T_{k-1}$.

The matrix is a list of n rows of length n with 1 ≤ n ≤ 64. There are 1 to 101 coefficients. Use only the standard library, at most d matrix-vector products and O(n) auxiliary storage. Do not form matrix powers. For example, with B = `[[0,1],[1,0]]` and v = [2,3], the filter with coefficients [0,0,1] returns [2,3] because B² = I.

### Starter
```python
def solve(matrix, vector, coeffs):
    # Keep only two neighboring degrees and a running sum.
    pass
```

### Hints
- Start from T₀(B)v = v. If there is only one coefficient, no multiplication is needed.
- Write a helper for the dot product of each matrix row with the current vector.
- Rotate the previous and current vector references only after computing every entry of the next vector.

### Solution
```python
def solve(matrix, vector, coeffs):
    def apply(v):
        return [sum(a*b for a, b in zip(row, v)) for row in matrix]

    prev = vector
    total = [coeffs[0]*a for a in prev]
    if len(coeffs) == 1:
        return total
    curr = apply(prev)
    for k in range(1, len(coeffs)):
        total = [t + coeffs[k]*a for t, a in zip(total, curr)]
        if k + 1 < len(coeffs):
            prev, curr = curr, [2*a - b for a, b in zip(apply(curr), prev)]
    return total
```

### Tests
```python
solve([[0, 1], [1, 0]], [2, 3], [0, 0, 1]) == [2, 3]
solve([[0.5]], [3], [2]) == [6]
solve([[0.6]], [1], [0, 0, 1]) == [-0.28]
solve([[0.5, 0], [0, -0.5]], [2, -1], [1, 2, 3, 4]) == [-7, -2.5]
solve([[0, 1], [1, 0]], [2, 3], [1, -1, 2, 0.5]) == [4.5, 8]
solve([[0, 0.5, 0], [0.5, 0, 0.5], [0, 0.5, 0]], [1, 0, 0], [0, 0, 1]) == [-0.5, 0, 0.5]
solve([[1, 0], [0, -1]], [1, 2], [0, 0, 0, 0, 0, 1]) == [1, -2]
```

### Editorial
For each eigencomponent the recurrence evolves as cos(kθ) with θ = arccos(x). Linearity lets us do this for every component with the same matrix-vector products. The running sum uses the coefficient for the current degree before advancing the recurrence. The dense cost is O(dn² + n) time and O(n) extra space.

The classical calculation permits any coefficients. A unitary block must have norm at most one. If your polynomial exceeds one in magnitude on the spectrum, you need a normalization before proposing that block. Its scale can affect the probability of a successful projection.

## From energy precision to a circuit budget
id: walk_budget
difficulty: hard
minutes: 9
concepts: query complexity, phase resolution, error budget, resource estimation

You need an absolute energy error of at most 0.01 on the nearest-bin event. Reserve 0.002 for Hamiltonian approximation and combine errors by the triangle inequality. For the remaining error use the conservative bound $\pi\lambda/M$ for the walk of the approximate Hamiltonian. M must be a power of two and one run uses M − 1 controlled steps.

Two encodings implement the same approximation. A has λ = 15 and uses 900 Toffoli gates per controlled step. B has λ = 7 and uses 2,100 per controlled step. Ignore all other gates. Choose the smallest M satisfying the bound in each case. Enter the total Toffoli count for the cheaper run.

### Blanks
M for A [[8192]], M for B [[4096]], lower Toffoli count [[7371900]].

### Hints
- Allocate the remaining error before rounding M upward.
- Compare the products of step counts and per-step costs.

### Explanation
The grid must satisfy $M\ge\pi\lambda/0.008$. The continuous requirements are about 5,890.5 and 2,748.9. Rounding gives 8,192 and 4,096. A costs 8,191 × 900 = 7,371,900 gates. B costs 4,095 × 2,100 = 8,599,500. B wins on queries while A wins on gates. Even this ordering could change when depths, available qubits and state preparation are priced.

## Read a resource estimate like a referee
id: chemistry_resources
difficulty: hard
minutes: 14
summary: Separate algorithmic cost, logical width, physical overhead and evidence of advantage.
concepts: quantum chemistry, tensor hypercontraction, fault tolerance, Toffoli count

We’ve seen how the number of walk steps and the price of each step combine. Now imagine a research team hands you its totals. Before comparing two numbers, check which molecule, model and accuracy each calculation used.

In [Lee et al., PRX Quantum 2, 030305, p. 6](https://journals.aps.org/prxquantum/pdf/10.1103/PRXQuantum.2.030305#page=6), two FeMoCo Hamiltonians describe different choices of active orbitals. Keep the Hamiltonian fixed when comparing algorithms. The paper estimates the resources needed for phase estimation at a target chemical accuracy.

| Model and encoding | Logical qubits | Billions of Toffolis |
|---|---|---|
| Reiher, sparse | 2,190 | 88 |
| Reiher, THC | 2,142 | 5.3 |
| Li, sparse | 2,489 | 44 |
| Li, THC | 2,196 | 32 |

#### Where does the saving come from?

A two-electron integral tensor has four orbital indices. A schematic tensor hypercontraction (THC) approximation writes it as

$$V_{pqrs}\approx \sum_{\mu,\nu} B_{pq,\mu} Z_{\mu\nu} B_{rs,\nu},$$

where $B_{pq,\mu}=\chi_{p\mu}\chi_{q\mu}$ for real factors. With n orbitals and R auxiliary indices, storing χ and Z takes nR + R² numbers instead of n⁴ dense entries. The circuit can use this structure to select orbital combinations. The savings depend on how large R must be for the required accuracy, the normalization and the cost of implementing each walk step.

A smaller tensor residual in a convenient norm does not by itself specify the ground-energy error. For a Hermitian perturbation ΔK, minimize the Rayleigh quotient of K + ΔK and use $|\langle v|\Delta K|v\rangle|\le\|\Delta K\|$ for every unit vector v. Applying the argument in both directions gives

$$|E_0(K+\Delta K)-E_0(K)|\le\|\Delta K\|.$$

This explains why an audit should ask how the fitting error was translated into energy error. The operator-norm bound may be conservative.

#### Convert counts into a testable claim

A logical Toffoli is a reversible controlled-controlled-X gate. Its cost on a fault-tolerant machine depends on the implementation. With a sustained supply of at most r Toffolis per second, G gates require at least G/r seconds. Dependencies, data movement and decoding may make execution slower. A logical qubit count also omits the overhead of encoding each qubit and supplying auxiliary states.

Finally, consider the initial state. If the desired energy is obtained independently with probability w per run, limiting the chance of missing it to δ requires at least $\lceil\log(\delta)/\log(1-w)\rceil$ runs for 0 < w < 1. A cost per phase estimate is only one factor in the cost of a reliable answer.

<section class="qc-example">
<span class="qc-tag">Worked example · Referee’s notebook</span>
<h4>Does a 60-second lower bound beat a 90-second classical run?</h4>
<ol>
<li><b>Plan the attempts.</b> Consider a hypothetical circuit with independent success probability 0.40 per ideal run. Five runs miss with probability 0.6⁵ ≈ 0.0778. Six bring it down to 0.046656, within a 5% sampling budget.</li>
<li><b>Compute the time bound.</b> At two million Toffolis per attempt, six runs require twelve million. A ceiling of 200,000 Toffolis per second gives a minimum of 60 seconds. At half that rate the same gates take at least 120 seconds.</li>
<li><b>Budget faults separately.</b> Suppose every gate has fault probability at most p. The chance of any fault is at most the sum of the gate probabilities, even for correlated faults. To keep that sum within 0.006, require p ≤ 0.006/12,000,000 = 5 × 10⁻¹⁰.</li>
</ol>
<details><summary>What can you tell the authors about their speedup claim?</summary><p>The 60-second floor allows runtimes on either side of 90 seconds. Ask for a sustained rate, a schedule including overhead, and a classical comparison at matching accuracy and confidence. The combined failure bound is 0.046656 + 0.006 = 0.052656, so it also falls short of certifying 95% overall success.</p></details>
</section>

**Before you write the report.** [Set a fault budget for the Li calculation](#/gym/quantum-computing/fault_budget), then [see how far classical methods have come on that model](#/gym/quantum-computing/moving_benchmark).

## Charge every repetition to the error budget
id: fault_budget
difficulty: hard
minutes: 8
concepts: union bound, non-Clifford gates, repetition, logical error probability

Consider the Li model with THC. For this **hypothetical machine**, take 32 billion logical Toffolis per run, a throughput ceiling of 100,000 per second and a per-run probability of ¼ of observing the target energy in an otherwise ideal run. Runs are independent for energy sampling. Make the ideal probability of missing the target at most 5%.

Allocate a separate 1% budget to the probability of **any** Toffoli fault over the whole experiment. Use a union bound with a common per-gate probability ceiling, allowing correlated faults. Ignore other fault sources. Give the minimum number of runs, the throughput lower bound in hours, and the largest per-gate ceiling justified by this bound in units of 10⁻¹⁴.

### Blanks
Runs [[11]], hours [[977.7778 ± 0.01]], coefficient of 10⁻¹⁴ [[2.84091 ± 0.001]].

### Hints
- Compare successive powers of 0.75 with 0.05.
- Divide 0.01 by the gate count across every run before changing units.

### Explanation
Ten misses have probability 0.05631 and eleven have probability 0.04224. The minimum schedule uses 352 billion gates, taking at least 3,520,000 seconds. The union bound requires $p\cdot352\times10^9\le0.01$, giving $p\le2.84091\times10^{-14}$ to the displayed precision. Sampling failure and any gate fault together have probability at most about 5.224% under this model. The two separate budgets do not guarantee a combined 5% bound.

## What happens when the classical benchmark improves?
id: moving_benchmark
difficulty: hard
minutes: 9
summary: Compare uncertainty estimates for a real chemistry benchmark and choose a follow-up experiment.
concepts: classical algorithms, benchmarking, extrapolation, chemical accuracy, research design

<span class="qc-tag">Research seminar 5 of 5 · Evidence for advantage</span>

The [resource estimate](#/gym/quantum-computing/chemistry_resources) told us how expensive a quantum calculation might be. Now imagine you are deciding whether to build that experiment. A classical team has just published a new estimate for the same model. How does that change your proposal?

#### A result that changes the question

The iron–molybdenum cofactor helps an enzyme convert nitrogen into ammonia. One computational target is the lowest energy of the Li model of this cluster, often called LLDUC after its authors. The model fixes the geometry and restricts the orbitals. Knowing its ground energy would help benchmark a solver. Explaining the entire reaction would take more evidence.

In [a 2026 classical study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13685976/), Zhai and colleagues exploited a feature of this problem. Several competing arrangements of electron spins could each be approximated starting from one dominant configuration. The team could rank candidates, refine them with two different methods and extrapolate beyond the calculations they could afford. One method, the density matrix renormalization group, uses the kind of [entanglement compression](#/gym/quantum-computing/schmidt_spectrum) you studied in Unit 1.

<section class="qc-example">
<span class="qc-tag">Worked example · Read the uncertainty</span>
<h4>Would you call this benchmark solved?</h4>
<p>For one candidate, BS8-237, the paper discusses two ways to summarize the uncertainty. The target is about 1.6 millihartrees (mH). One hartree is 1,000 mH.</p>
<ol>
<li><b>Combine the extrapolations.</b> The authors give −22140.4106 ± 0.0005 hartrees. The half-width is 0.5 mH, inside the target.</li>
<li><b>Allow more uncertainty.</b> Their conservative estimate is −22140.4091 ± 0.0020 hartrees. Its half-width is 2.0 mH, slightly wider than the target.</li>
<li><b>Read the qualification.</b> The central values differ by 1.5 mH, nearly the tolerance itself. The estimates rely on choices about extrapolation. Neither interval is a statistical guarantee of 95% coverage.</li>
</ol>
<details><summary>Does this overturn the quantum resource estimate?</summary><p>The gate count for the proposed quantum circuit still describes that design. What changes is the evidence needed to justify using it. A classical method now gives an estimate near the target precision. Ask how much it costs, how its uncertainty was checked and whether it still works on a harder family of related problems.</p></details>
</section>

**Read Figure 3A and its caption.** Which calculated point did the authors leave out of the fit, and why does the choice matter?

<details class="qc-prep"><summary>Check the extrapolation</summary><p>The calculation with bond dimension 18,000 had yet to converge fully. Including it as if it were converged could distort the trend used to predict an energy beyond the computed points. Ask whether other reasonable fits change which spin arrangement appears lowest.</p></details>

#### Propose the next experiment

Go back to the two molecular shapes from [the first lesson](#/gym/quantum-computing/quantum_start). Suppose we need their energy **difference** to within 1.6 mH. Each separate energy has a guaranteed absolute error of at most 1.0 mH. Is that enough?

<details class="qc-prep"><summary>Check the worst case</summary><p>One estimate might be high by 1.0 mH and the other low by 1.0 mH. The difference could be wrong by 2.0 mH. A bound of 0.8 mH on each energy would suffice. A direct calculation of the difference might do better if you can show that errors cancel. These are hypothetical bounds, distinct from the paper’s estimated uncertainties.</p></details>

**Your research proposal.** Choose a sequence of geometries where the dominant electronic arrangement changes. A classical shortcut that works well near one geometry may struggle near a crossing. A quantum method also faces a risk there. Its prepared state may lose overlap with the state of interest. Predict which effect will matter first, then name an observation that would change your mind.

<details class="qc-prep"><summary>Compare with one possible proposal</summary><p>I would test whether the hybrid sampler continues to find both competing configurations as the energy gap shrinks. On small instances I would compute the exact gap and measure how often each sampler misses an important configuration. I would drop the quantum step if a classical selector with the same solver matched its accuracy in less total time. I would expand the trial if the quantum samples consistently reduced the required subspace enough to pay for their preparation.</p></details>

#### Take a position at the lab meeting

Which result would you fund next? Follow one question back to the evidence.

- [Quantum simulation](#/gym/quantum-computing/atom_correlations) can expose hard-to-model dynamics. Can a classical solver compute the one observable you need?
- [Fault-tolerant hardware](#/gym/quantum-computing/logical_hardware) can suppress errors as protection grows. Will the gain survive gates and communication?
- [Noise-aware phase estimation](#/gym/quantum-computing/noisy_phase) can reduce hardware needs. Can you afford the measurements and keep the calibration stable?
- [Hybrid chemistry](#/gym/quantum-computing/hybrid_subspace) can shrink an eigenvalue problem. Does quantum sampling improve on a strong classical selector?

**Next.** [Test a proposed follow-up study](#/gym/quantum-computing/research_decision), then [write your referee report](#/gym/quantum-computing/referee_report). If you’re following the lectures, close your notebook with one measured result, one projection and the experiment you would run to tell whether the projection holds.

## Which follow-up would settle the claim?
id: research_decision
difficulty: hard
minutes: 5
summary: Select controls that distinguish a useful quantum contribution from an improvement elsewhere.
concepts: research design, classical baselines, uncertainty, hybrid algorithms

A team reports that on its largest molecule a hybrid workflow is twice as fast as last year’s classical calculation. The team changed both the configuration sampler and the classical solver. It quotes the time after sampling and estimates error from the spread across five runs. On a smaller molecule an exact reference is available.

Which **two** follow-ups would most directly test whether quantum sampling makes the calculation faster at a fixed target accuracy?

### Choices
- [x] Compare quantum and competitive classical configuration selection with the same new solver and selection budget. Include sampling and all subsequent work on the clock.
- [ ] Keep the old solver for the classical route and the new one for the hybrid route, then repeat each run until the timing estimates are precise.
- [x] Test each workflow against exact energies on small instances, then use independent accuracy checks as the system grows and compare time to the target error.
- [ ] Replace the energy target with the number of distinct strings per second, because a larger set always reduces the energy error by a known amount.
- [ ] Accept the five-run spread as the total error if the runs are statistically independent.

### Hints
- Which component must be held fixed to attribute the gain to the sampler?
- Imagine that every run misses the same low-energy configuration.

### Explanation
Changing two components together leaves the cause of the improvement ambiguous. Holding the solver fixed isolates the sampler. Including preparation and post-processing tests whether the gain survives the entire workflow. A repeatable estimate can be systematically wrong. Use the exact reference where available and test the error model as the instances grow. A separate comparison with the strongest complete classical workflow is still needed to establish practical advantage.

## Final assignment · Does the speedup survive?
id: referee_report
difficulty: hard
minutes: 20
words: 120-320
pass_score: 0.8
concepts: peer review, quantum advantage, chemistry, classical baselines

<aside class="qc-objective"><span class="qc-tag">Final assignment · Referee report</span><p>Use your lab notebook to separate the reported measurement, the model assumptions and the conclusion. Your reader is deciding whether to fund a larger calculation.</p></aside>

A proposal claims **“Tensor hypercontraction makes the Li calculation 16.6 times faster and establishes quantum advantage.”** Write a referee report of 120–320 words. Recommend accepting, qualifying or rejecting the claim. State the strongest narrower result the data support.

The [published comparison](https://journals.aps.org/prxquantum/pdf/10.1103/PRXQuantum.2.030305#page=6) gives sparse and THC Toffoli counts of 88 and 5.3 billion for Reiher, and 44 and 32 billion for Li. On Li the corresponding logical widths are 2,489 and 2,196. For this exercise treat these as costs per attempt. Assume identical throughput and negligible setup. Under a **hypothetical** preparation strategy, each Li sparse attempt succeeds with probability ½ and each Li THC attempt with probability ¼. Use independent repetitions until the chance of missing the target is at most 5% for each design.

Check both ratios, compute the two full budgets, identify what could change the timing and propose a fair classical comparison. Use [a classical FeMoCo calculation](https://pubmed.ncbi.nlm.nih.gov/42905822/) as a starting point. Explain what must match before its results can be compared.

### Rubric
1. Identifies the 16.6 ratio with Reiher and computes the Li per-attempt ratio of 1.375.
2. Finds five attempts for sparse and eleven for THC using the miss probability.
3. Compares 220 billion with 352 billion gates and identifies the reversal under the hypothetical assumptions.
4. Distinguishes logical resources from elapsed time and names a relevant implementation constraint.
5. Rejects an established quantum advantage without a classical baseline matched on Hamiltonian, target observable and accuracy.

### Explanation
I would reject the headline. The 88/5.3 ≈ 16.6 reduction in Toffoli count belongs to the Reiher Hamiltonian. For Li, THC reduces the estimated count per attempt by a factor of 44/32 = 1.375 and uses 293 fewer logical qubits. Those are useful savings.

For the proposed preparations, five sparse attempts leave a miss probability of 1/32. THC needs eleven because 0.75 raised to the tenth power still exceeds 0.05. At the stated confidence, sparse therefore costs 220 billion gates and THC 352 billion. At equal sustained throughput the THC schedule takes 1.6 times as long. The reversal depends on the assumed overlaps. I would request measured overlaps, preparation costs, achievable gate throughput and a schedule accounting for circuit dependencies and error correction.

Both estimates describe quantum methods. To assess advantage I would run a competitive classical solver on the same active-space Hamiltonian, targeting the same energy and error tolerance. I would compare validated errors, elapsed time and resources, including any extrapolation needed by the classical solver.

# Review · One qubit at a time
Read a state vector, calculate the odds of each outcome and interpret a sample of measurements.

## What comes out of a quantum computer?
id: first_shot
minutes: 6
summary: Run the same preparation 100 times and explain why the counts vary.
concepts: qubits, measurement, amplitudes, Born rule, shots

Return to the [course introduction](#/gym/quantum-computing/quantum_start) or continue to the [two-qubit experiment](#/gym/quantum-computing/quantum_intro).

<img class="quantum-art" src="/static/quantum-light.webp" alt="A glass sphere splitting a wave of light into two strands, illustrating the two possible outcomes of a qubit measurement.">

A machine prints a string of bits. You ask for one bit at a time and see `1 0 1 1 0 1`. Could you predict the next bit? Could you predict how many ones will appear in the next thousand runs? Those are different questions.

A quantum circuit prepares **qubits**, changes their state with operations called **gates**, then measures them to produce ordinary bits. One complete run is a **shot**. Our first circuit prepares just one qubit. Each shot starts fresh.

#### Read the two numbers

For the pure states in these experiments, a qubit has a pair of **amplitudes** `[a, b]`. The first belongs to outcome 0, the second to outcome 1. In the usual measurement, called the computational or Z basis, **square the magnitude** of each amplitude to get the probability of that outcome. This is the Born rule.

Try `[0.6, −0.8]`. The probabilities are 0.36 and 0.64. Their sum is 1, as it must be. The negative sign will matter when we combine amplitudes later.

**Predict first.** In 100 shots, how often do you expect a 1? Press **Run 100 shots** twice. Compare the counts, then select `[1, 0]` and try again.

```widget
quantum mode=shots
```

**Follow the dot.** Its horizontal position is a and its vertical position is b. For real amplitudes, the rule a² + b² = 1 puts the dot on a circle. Switch between the last two preparations. The dot moves across the horizontal axis while both probabilities stay the same.

For the original state the expected count is 64 ones. Getting 60 is ordinary sampling variation. For `[1, 0]` even one result of 1 would contradict the ideal model. The simulator can show the amplitudes because it calculates them. A single measurement on a device gives you just the outcome.

#### Translate the notation

Physicists write the same state as $a\lvert 0\rangle + b\lvert 1\rangle$. Read $\lvert 0\rangle$ as “ket zero.” It names the state `[1, 0]`. Likewise $\lvert 1\rangle$ means `[0, 1]`. A state with both amplitudes nonzero is a **superposition** of these basis states.

Amplitudes can be complex. If an amplitude is $x+iy$, where $i^2=-1$, its squared magnitude is $x^2+y^2$. For instance, `0.6 + 0.8i` has squared magnitude 1. The first simulator uses real amplitudes. In [phase estimation](#/gym/quantum-computing/phase_kickback), you will use the direction of a complex amplitude to measure a physical quantity.

**How to take this course.** Try each prediction before moving a control. You can follow the whole argument without programming. Each section ends with an optional Python lab for building and checking the calculation yourself.

## Which preparation is possible?
id: valid_state
difficulty: easy
minutes: 2
concepts: normalization, amplitudes

Which pair is a normalized qubit state? The squares of the magnitudes must sum to 1.

### Choices
- [ ] `[0.5, 0.5]`
- [ ] `[1, −1]`
- [x] `[−0.8, 0.6]`
- [ ] `[0.2, 0.8]`

### Explanation
The squares of −0.8 and 0.6 sum to 0.64 + 0.36 = 1. The other sums are 0.5, 2 and 0.68. A pair that adds to one can describe probabilities directly, but it still needs a separate check if you want to use it as amplitudes.

## Predict a count
id: expected_count
difficulty: easy
minutes: 2
concepts: Born rule, expectation

Prepare `[−0.6, 0.8]` independently 250 times. Each time, measure in the computational basis. What is the expected number of **zeros**?

### Answer
- 90 ± 0.001

### Hints
- Use the first amplitude. Multiply its squared magnitude by the number of shots.

### Explanation
The chance of a zero is (−0.6)² = 0.36. Over 250 shots the expected count is 250 × 0.36 = 90. An individual batch can fall above or below 90.

## A second look at the same qubit
id: repeat_measurement
difficulty: easy
minutes: 3
concepts: projective measurement, state preparation

An ideal computational-basis measurement leaves the qubit in the basis state it reported. You measure an equal superposition and see 1. Immediately measure **that same qubit** again in the same basis, with no intervening gate or noise. What happens?

### Choices
- [ ] The two outcomes are equally likely again.
- [x] The second result is certainly 1.
- [ ] The second result is certainly 0 because the first was 1.
- [ ] The second measurement reveals the original amplitudes.

### Explanation
The first measurement left the state `[0, 1]`. Its probability of 1 is now one. To sample the original distribution again, repeat the preparation. That is what the simulator does for every shot.

## Python lab · Predict the histogram
id: histogram
difficulty: easy
minutes: 7
concepts: Python, complex amplitudes, expected counts

Each amplitude is a pair `[real, imaginary]`. Its squared magnitude is `real**2 + imaginary**2`. Given a normalized list of amplitudes and a nonnegative integer `shots`, return the **expected counts** in input order. Keep fractional values. Do not draw random samples.

For `solve([[0.6, 0], [0, -0.8]], 10)` return `[3.6, 6.4]`. The list may represent more than one qubit.

### Starter
```python
def solve(amplitudes, shots):
    pass
```

### Hints
- Unpack each entry into two numbers, then square them separately.
- Check that your counts add up to the number of shots, allowing for rounding.

### Solution
```python
def solve(amplitudes, shots):
    return [shots * (x*x + y*y) for x, y in amplitudes]
```

### Tests
```python
solve([[0.6, 0], [0, -0.8]], 10) == [3.6, 6.4]
solve([[0, 0], [0, 1]], 0) == [0, 0]
solve([[-1, 0], [0, 0]], 7) == [7, 0]
solve([[0.5, -0.5], [-0.5, -0.5]], 5) == [2.5, 2.5]
solve([[0, 0.5], [0.5, 0], [0, -0.5], [-0.5, 0]], 100) == [25, 25, 25, 25]
solve([[0, 0], [0, 0], [0.3, 0.4], [0.5, 0], [0, 0], [0, 0.5], [0, 0], [-0.5, 0]], 8) == [0, 0, 2, 2, 0, 2, 0, 2]
```

### Editorial
Multiply the squared length of each complex number by the batch size. Squaring the sum of the two components would add a spurious cross term. Each entry takes constant work, so time is linear in the number of amplitudes.

```python
return [shots * (x*x + y*y) for x, y in amplitudes]
```

# Review · Gates and interference
Trace the sign of an amplitude through three gates and turn it into a predictable bit.

## Two states with identical odds
id: interference
minutes: 8
summary: Use a Hadamard gate to reveal a relative phase.
concepts: Hadamard, Pauli X, Pauli Z, relative phase, interference

Consider `[s, s]` and `[s, −s]`, with $s=1/\sqrt{2}$, about 0.707. Both give a 50% chance of 1. Can one more gate tell them apart with certainty?

A gate transforms the amplitudes. Ideal gates are **unitary**, meaning they preserve inner products. For our examples, you can check two consequences by hand. The probabilities still sum to one, and each gate has an inverse.

| Gate | Output for input `[a, b]` | What changes |
|---|---|---|
| X | `[b, a]` | Swaps the two amplitudes |
| Z | `[a, −b]` | Reverses the sign of the second amplitude |
| H (Hadamard) | `[(a+b)s, (a−b)s]` | Combines the two paths by adding and subtracting |

Read a circuit from left to right. Each box uses both amplitudes from the previous step.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 162" role="img" aria-label="H, Z, H applied to zero. Amplitudes change from 1 and 0 to s and s, then s and minus s, then 0 and 1.">
<path class="q-wire" d="M43 39H356M348 34l8 5-8 5"/>
<path class="q-guide" d="M40 62v23M144 62v23M248 62v23M352 62v23"/>
<g class="q-gate"><rect x="124" y="19" width="40" height="40" rx="10"/><rect x="332" y="19" width="40" height="40" rx="10"/></g>
<rect class="q-invert" x="228" y="19" width="40" height="40" rx="10"/>
<circle class="q-node" cx="40" cy="39" r="20"/>
<g class="q-symbol"><text x="40" y="45">|0⟩</text><text x="144" y="45">H</text><text x="248" y="45">Z</text><text x="352" y="45">H</text></g>
<g class="q-label"><text x="40" y="98">Start</text><text x="144" y="98">Split</text><text x="248" y="98">Flip sign</text><text x="352" y="98">Combine</text></g>
<g class="q-vector"><text x="40" y="134">[1, 0]</text><text x="144" y="134">[s, s]</text><text x="248" y="134">[s, <tspan fill="#ffb57b">−s</tspan>]</text><text x="352" y="134">[0, 1]</text></g>
<path class="q-arrow" d="M83 129h18m-4-4 4 4-4 4M187 129h18m-4-4 4 4-4 4M291 129h18m-4-4 4 4-4 4"/>
</svg>
<figcaption>Follow the amplitudes below the wire. The middle gate changes one sign. The last gate turns that difference into a definite 1.</figcaption>
</figure>

**Trace it.** Start at `[1, 0]`. The first H gives `[s, s]`. Z turns it into `[s, −s]`. At the last H, the first output is `(s − s)s = 0`. The second is `(s + s)s = 1`. Measuring now gives 1 with certainty.

```widget
quantum mode=gates
```

Select the chart for step 2. Each chart shows the amplitudes in order, with negative values below the line. Switch the middle gate between Z and no gate. Which column changes? Now move to 3 and switch again. Adding amplitudes before squaring lets two contributions cancel or reinforce each other. This is **interference**.

#### Which signs matter?

A sign change on just one of two nonzero amplitudes changes their **relative phase**. Multiplying the entire vector by −1 changes only the **global phase**. Every subsequent linear gate carries that overall minus sign along, and squaring removes it. No measurement can distinguish two states that differ only by global phase.

Try measuring right after the first H instead. The result leaves either `[1, 0]` or `[0, 1]`. Each gives a 50/50 split after Z and the final H. That early measurement destroys the certainty we just engineered.

## Identify a gate by its output
id: identify_gate
difficulty: easy
minutes: 3
concepts: gates, state vectors

Start each experiment at `[0.6, 0.8]`. Match each gate to its output, using `s = 1/√2`. X swaps the entries, Z negates the second, and H returns the sum and difference scaled by s.

### Match
| Operation | Result |
|---|---|
| X | `[0.8, 0.6]` |
| Z | `[0.6, −0.8]` |
| H | `[1.4s, −0.2s]` |
| | `[−0.6, −0.8]` |

### Explanation
H uses the old entries for both calculations. In particular the difference is 0.6 − 0.8 = −0.2. The spare option multiplies both amplitudes by −1 and preserves their relative sign.

## Which change is invisible?
id: global_sign
difficulty: medium
minutes: 3
concepts: global phase, relative phase

You receive a qubit in `[0.6, −0.8]`. Which replacement would give the same measurement probabilities after **every** possible sequence of gates?

### Choices
- [ ] `[0.6, 0.8]`
- [ ] `[−0.8, 0.6]`
- [x] `[−0.6, 0.8]`
- [ ] `[0.8, 0.6]`

### Explanation
Negating both entries multiplies every later amplitude by the same −1. The first choice changes only the relative sign. H exposes that difference because the two sums are −0.2 and 1.4. The other two choices already give different odds without any gate.

## A detector in the middle
id: early_read
difficulty: medium
minutes: 3
concepts: interference, measurement

Start in `[1, 0]`. Apply H, measure in the computational basis and discard the result, then apply H again. What is the probability of a final 0? H maps each basis state to a 50/50 superposition.

### Answer
- 0.5 ± 0.001

### Explanation
The intermediate reading leaves either basis state with probability ½. Each branch then has a ½ chance of 0, giving ½ × ½ + ½ × ½ = ½. Without that measurement the two H gates would undo each other, producing 0 every time.

## Tell two complex phases apart in one shot
id: phase_detective
difficulty: medium
minutes: 4
summary: Choose a circuit that converts an imaginary amplitude into a definite bit.
concepts: complex amplitudes, S gate, interference, measurement basis

A colleague sends you one qubit. They promise it is either **A** = `[s, is]` or **B** = `[s, −is]`, where `s = 1/√2` and `i² = −1`. You only get one shot. Measuring directly gives a fair coin for either input.

You can use a new gate called **S**. It multiplies just the second amplitude by i. For example, S takes `[s, s]` to `[s, is]`. Applying S twice has the same effect as Z because multiplying by i twice reverses the sign.

H still maps `[a, b]` to `[(a+b)s, (a−b)s]`. For a complex amplitude `x + iy`, the probability is `x² + y²`.

Which sequence makes **A produce 1 and B produce 0** with certainty? Read the gates left to right, then measure.

### Choices
- [ ] H then S
- [ ] Z then H
- [x] S then H
- [ ] S then S

### Hints
- Work backward. Which two real input states does H take to the two basis states?
- Compare i × i with i × (−i). Keep the sign when the result becomes real.

### Explanation
S changes A to `[s, −s]` and B to `[s, s]`. H then gives `[0, 1]` and `[1, 0]` respectively. Reversing the gate order fails. H first gives amplitudes of the form `(1 ± i)/2`, each with squared magnitude ½. A final S preserves those probabilities.

## Python lab · Run a one-qubit circuit
id: run_gates
difficulty: medium
minutes: 10
concepts: Python, simulation, interference

Given a real initial state `[a, b]` and a string of gates in execution order, return the two final **amplitudes**. X swaps the entries, Z negates the second, and H maps them to `[(a+b)/√2, (a−b)/√2]`. The empty string leaves the state unchanged.

For `solve([1, 0], "HZH")` return `[0, 1]`. Preserve the sign even when two answers would differ only by global phase. Floating-point roundoff is allowed.

### Starter
```python
def solve(state, gates):
    a, b = state
    # Apply one gate at a time.
    return [a, b]
```

### Hints
- Python evaluates both right-hand expressions in a simultaneous assignment before updating either variable.
- Each of X, Z and H undoes itself. Test pairs of identical gates.

### Solution
```python
def solve(state, gates):
    a, b = state
    s = 2 ** -0.5
    for gate in gates:
        if gate == "X":
            a, b = b, a
        elif gate == "Z":
            b = -b
        else:
            a, b = (a+b)*s, (a-b)*s
    return [a, b]
```

### Tests
```python
solve([1, 0], "HZH") == [0, 1]
solve([-0.6, 0.8], "") == [-0.6, 0.8]
solve([0, 1], "H") == [0.7071067811865476, -0.7071067811865476]
solve([0.6, 0.8], "XZ") == [0.8, -0.6]
solve([0.6, 0.8], "ZX") == [-0.8, 0.6]
solve([0.6, -0.8], "HHZZXXHH") == [0.6, -0.8]
solve([0, 1], "HXH") == [0, -1]
solve([1, 0], "XZXZ") == [-1, 0]
```

### Editorial
Walk through the string once. On H, compute both outputs from the same original pair with `a, b = (a+b)*s, (a-b)*s`. On X use `a, b = b, a`, and on Z use `b = -b`. The two variables are all the state you need. Runtime grows linearly with the number of gates and extra storage stays constant.

# Review · Entanglement
Build a Bell pair and design a test that distinguishes it from two copies of a random classical bit.

## When two random bits always agree
id: bell_pair
minutes: 8
summary: Build a Bell state with H and CNOT and compare it with independent qubits.
concepts: Bell state, tensor product, CNOT, entanglement

Two people each receive a random bit. When they compare records, their bits always agree. One explanation is that someone flipped a single coin and sent them both the result. Here is a quantum way to produce the same data.

#### Keep four amplitudes

Write the top qubit A first, then B. Our list is always in the order **00, 01, 10, 11**. For instance `[0, 0, 1, 0]` means A is 1 and B is 0. A measurement gives one two-bit string.

For independently prepared qubits `[a, b]` and `[c, d]`, multiply the entries in pairs. Their joint state is `[ac, ad, bc, bd]`. This operation is called a **tensor product**. With `s = 1/√2`, preparing A in `[s, s]` and B in `[1, 0]` gives `[s, 0, s, 0]`.

#### Connect the wires

A **controlled X** (CNOT) flips B on exactly the branches where A is 1. It swaps the amplitudes for 10 and 11, leaving 00 and 01 alone.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 166" role="img" aria-label="H on A followed by a CNOT from A to B. Joint readout gives 00 or 11 with equal probability.">
<path class="q-wire" d="M64 49H230M64 119H230"/>
<g class="q-label"><text x="18" y="54">A</text><text x="18" y="124">B</text></g>
<g class="q-symbol"><text x="45" y="55">|0⟩</text><text x="45" y="125">|0⟩</text></g>
<rect class="q-gate" x="86" y="30" width="38" height="38" rx="9"/>
<text class="q-symbol" x="105" y="55">H</text>
<path class="q-link" d="M177 49V119"/>
<circle class="q-halo" cx="177" cy="49" r="13"/><circle fill="#5df3d4" cx="177" cy="49" r="6"/>
<circle class="q-gate" cx="177" cy="119" r="15"/>
<path class="q-link" d="M162 119h30m-15-15v30"/>
<g class="q-label"><text x="177" y="25">Control</text><text x="177" y="153">Target</text><text x="327" y="25">Read both</text></g>
<rect class="q-node" x="220" y="35" width="36" height="98" rx="10"/>
<path class="q-wire" d="M228 88a10 10 0 0 1 20 0m-10 0 7-13"/>
<path class="q-link" d="M256 84C274 84 269 61 289 61M256 84C274 84 269 108 289 108"/>
<rect class="q-gate" x="288" y="44" width="99" height="34" rx="9"/>
<rect class="q-gate" x="288" y="91" width="99" height="34" rx="9"/>
<g class="q-vector"><text x="310" y="66">00</text><text x="310" y="113">11</text></g>
<g class="q-symbol"><text x="357" y="67">50%</text><text x="357" y="114">50%</text></g>
</svg>
<figcaption>The dot and circled plus form one CNOT gate. The meter reads both wires together. Only matching pairs appear.</figcaption>
</figure>

The output `[s, 0, 0, s]` is a **Bell state**. The probability that A is 0 is the sum for 00 and 01, or ½. The same holds for B. Once you learn A is 0, however, B must be 0 too.

```widget
quantum mode=bell
```

Slide from step 1 to 2. Follow the amplitude that moves from 10 to 11. Run 100 shots. How many unequal pairs do you see? Save steps 3 and 4 for the next lesson.

#### Why call it entangled?

A pure state is entangled if you cannot write it as a product of individual states. Suppose `[s, 0, 0, s]` were `[ac, ad, bc, bd]`. Both ac and bd are nonzero, so all four factors must be nonzero. Then ad cannot be zero. That contradiction proves the claim for this state.

This argument uses the **amplitudes** we know from the preparation. Matching measurement records alone leave the shared-coin explanation open.

## Reverse the control
id: control_wire
difficulty: easy
minutes: 2
concepts: CNOT, bit order

You start in 01, with A on the left and B on the right. This time **B controls A**. A CNOT flips the target exactly when the control is 1. Which string comes out?

### Choices
- [ ] 00
- [ ] 01
- [ ] 10
- [x] 11

### Explanation
B is 1 and stays 1. It triggers the flip of A from 0 to 1. The result 01 would be correct if A were the control.

## Recover one qubit's odds
id: marginal
difficulty: medium
minutes: 3
concepts: joint probability, marginal probability

A pair has real amplitudes `[0.5, −0.5, 0.7, 0.1]` in order 00, 01, 10, 11. What is the probability of measuring **B = 1** regardless of the outcome for A?

### Answer
- 0.26 ± 0.001

### Hints
- B is the right digit. The two distinct strings are mutually exclusive measurement results.

### Explanation
The strings ending in 1 are 01 and 11. Add their probabilities to get (−0.5)² + 0.1² = 0.26. Adding the amplitudes first would mix two distinct outcomes.

## A second test for the shared coin
id: second_basis
minutes: 6
summary: Compare direct measurements with measurements after H on both qubits.
concepts: measurement basis, coherence, classical mixture, Bell state

A source either makes the Bell state `[s, 0, 0, s]` or randomly prepares 00 or 11 with equal odds, where `s = 1/√2`. The second process is a **mixture**. Each shot starts from one of two different states. There is no coherent sum between shots.

To distinguish these two sources, apply H to **both** qubits just before measuring. This is an X-basis measurement. Work out what each original basis state contributes using the tensor product rule.

| Input | After H on both, in order 00, 01, 10, 11 |
|---|---|
| 00 | `[½, ½, ½, ½]` |
| 11 | `[½, −½, −½, ½]` |

**Bell source.** Multiply each row by s and add the rows before squaring. The middle entries cancel, leaving `[s, 0, 0, s]`. The bits still agree.

**Shared coin.** For either row separately, squaring gives four chances of ¼. Averaging these probabilities still gives ¼ each. The bits disagree half the time.

```widget
quantum mode=bell step=4
```

Keep the error setting at **None**. Compare step 2 with step 4. Then choose **Z on A** and compare again. At step 3 the second row has acquired a minus sign relative to the first. Predict which two entries now cancel before moving to step 4.

An unequal pair after H rules out the ideal positive-sign Bell state. A single equal pair is compatible with both sources. Repeating the test on fresh pairs makes a long run of perfect agreement increasingly unlikely under the shared-coin model.

## How surprising is a streak?
id: coin_streak
difficulty: medium
minutes: 3
concepts: independence, hypothesis testing

After applying H to both qubits, a shared-coin source gives equal bits with probability ½ on each independent shot. What is the probability that **all five pairs** agree in this test? Give a decimal between 0 and 1.

### Answer
- 0.03125 ± 0.00001

### Explanation
The joint probability is (½)⁵ = 1/32. A streak is evidence against this particular model. It does not by itself give the probability that the source is entangled.

## How often did the source prepare a Bell pair?
id: estimate_bell_fraction
difficulty: hard
minutes: 5
summary: Separate preparation errors from errors in a detector's report.
concepts: Bell state, mixtures, readout error, inference

A source prepares a positive-sign Bell pair on an unknown fraction of shots. On the rest it sends 00 or 11 with equal probability. You apply H to both qubits and measure. The Bell pair always gives matching bits in this setting. The other preparation gives unequal bits half the time.

There is a catch. After comparing the two bits, the detector **reverses its equal/unequal report** with probability 0.10, independently on each shot. That error can turn a match into a mismatch or hide a real mismatch.

You see 180 reports of unequal bits in 1,000 shots. Treat that frequency as your estimate of the reporting probability. What fraction of shots do you estimate were Bell pairs? Give a decimal between 0 and 1.

### Answer
- 0.8 ± 0.001

### Hints
- Imagine using each source alone. What fraction of unequal reports would each produce after the detector error?
- The observed rate is a weighted average of the two reporting rates. The weights are the Bell fraction and its complement.

### Explanation
The Bell source produces 10% unequal reports. For the other source, false mismatches and hidden mismatches balance, so it still produces 50%. If f is the Bell fraction, then `0.18 = 0.10f + 0.50(1 − f)`. Solving gives **0.80**.

Check the estimate with counts. Of 800 Bell shots you expect 80 unequal reports. Of 200 shared-coin shots you expect 100. Together they account for all 180. Ignoring detector error would give 0.64, making the source look worse than it is.

## Python lab · Change the measurement basis
id: both_h
difficulty: medium
minutes: 12
concepts: Python, Hadamard, two-qubit simulation

Apply H to A and then H to B. Return the four real amplitudes in the original order **00, 01, 10, 11**. H maps a pair `[u, v]` to `[(u+v)/√2, (u−v)/√2]`. For each gate, pair entries whose strings differ only in the bit that gate acts on. Put the entry with bit 0 first.

For `solve([1, 0, 0, 0])` return `[0.5, 0.5, 0.5, 0.5]`. Return amplitudes including their signs. Floating-point roundoff is allowed.

### Starter
```python
def solve(state):
    a, b, c, d = state
    pass
```

### Hints
- H on A mixes indices 0 and 2, then 1 and 3. H on B mixes adjacent indices.
- Two scale factors of 1/√2 give a single factor of ½.

### Solution
```python
def solve(state):
    a, b, c, d = state
    p, q, r, t = a+c, b+d, a-c, b-d
    return [(p+q)/2, (p-q)/2, (r+t)/2, (r-t)/2]
```

### Tests
```python
solve([1, 0, 0, 0]) == [0.5, 0.5, 0.5, 0.5]
solve([0, 1, 0, 0]) == [0.5, -0.5, 0.5, -0.5]
solve([0, 0, 1, 0]) == [0.5, 0.5, -0.5, -0.5]
solve([0, 0, 0, 1]) == [0.5, -0.5, -0.5, 0.5]
solve([0.7071067811865476, 0, 0, -0.7071067811865476]) == [0, 0.7071067811865476, 0.7071067811865476, 0]
solve([0.5, -0.5, 0.7, 0.1]) == [0.4, 0.8, -0.4, 0.2]
```

### Editorial
Defer the common scale until the end. H on A produces the unscaled entries `p, q, r, t = a+c, b+d, a-c, b-d`. H on B yields `[p+q, p-q, r+t, r-t]`. Divide each entry by two. This fixed two-qubit transform takes constant time and space. Applying it twice should recover any starting state.

# Review · Grover's search
Find one marked string among four, then test when an extra round helps or hurts.

## Make one answer stand out
id: grover_search
minutes: 8
summary: Use a phase oracle and a reflection to turn four equal chances into one certain outcome.
concepts: Grover search, phase oracle, amplitude amplification, diffusion

Someone has chosen one of 00, 01, 10 and 11. They lend you a circuit that reverses the sign of the chosen string's amplitude. You can use the circuit without seeing how it is wired. This **phase oracle** is the only part of your algorithm that depends on their secret.

Can you identify the string with one use of the oracle? Let's use 10 as the secret so we can check each step.

#### Prepare, mark and reflect

1. Start at 00. H on both qubits prepares `[½, ½, ½, ½]`.
2. Call the oracle. Now you have `[½, ½, −½, ½]`. Measuring now would still give each candidate a ¼ chance.
3. Compute the mean amplitude m after marking. Here m = (½ + ½ − ½ + ½) / 4 = ¼. **Reflect** each amplitude a about the mean by replacing it with `2m − a`. This operation is called diffusion.
4. Each unmarked amplitude becomes ½ − ½ = 0. The marked amplitude becomes ½ − (−½) = 1. Measure to get 10.

```widget
quantum mode=search
```

Compare steps 0 and 1. The marked bar drops below zero while all four chances stay equal. Move to step 2, then change the marked string. The same reflection works for every secret. Predict what a second round will do before moving to step 4.

#### How can a gate know the mean?

The arithmetic above describes a fixed linear operation. A circuit can implement it without reading any amplitudes. Apply H to both qubits, keep the sign of 00 and negate the other three, then apply H to both again. The first H layer collects the sum into the 00 amplitude. The last layer mixes that sum back into each output. You can check the sequence with the previous Python lab.

#### Why the success probability oscillates

For M marked items out of N, use the uniform states on marked and unmarked items as an ordered orthonormal basis. Assume 0 < M < N. The starting vector is $v=(\sin\theta,\cos\theta)^T$ where $\sin^2\theta=M/N$. The oracle O negates the first coordinate. Diffusion is the reflection $D=2vv^T-I$. Multiplying the matrices gives

$$DO=\begin{pmatrix}\cos 2\theta&\sin 2\theta\\-\sin 2\theta&\cos 2\theta\end{pmatrix}.$$

Every round adds twice θ to the angle measured from the unmarked axis. After k rounds success is $\sin^2((2k+1)\theta)$. The first peak lies near $k=\pi/(4\theta)-1/2$. Round to a neighboring integer and check both sides. This same two-dimensional geometry reappears in [qubitization](#/gym/quantum-computing/walk_spectrum).

#### What got faster?

For a single marked item among N unstructured candidates, Grover search needs on the order of $\sqrt{N}$ oracle calls for high success probability. Classical search with a yes/no checker needs on the order of N checks for a comparable chance of success. An ideal four-item case happens to succeed exactly in one round.

This comparison counts calls. Building the oracle, preparing inputs and running the other gates all cost time. The simulator itself updates a list of N entries on a classical computer. Doubling the qubit count from 10 to 20 takes that list from 1,024 to 1,048,576 entries. A useful speedup depends on the full problem and implementation.

## Reconstruct the search
id: search_order
difficulty: easy
minutes: 2
concepts: algorithm design, Grover search

Start with two qubits in 00 and a phase oracle that marks one of four strings. Arrange the operations to find the marked string with certainty in the ideal model.

### Order
1. Prepare the uniform state by applying H on both wires.
2. Reverse the sign of the marked amplitude with the oracle.
3. Reflect all amplitudes about their new mean.
4. Measure both qubits in the computational basis.

### Explanation
The oracle gives the target a distinct sign. The reflection turns that difference into a distinct probability. Measuring between these two operations would lose the information stored in the sign.

## What if two strings are marked?
id: two_targets
difficulty: medium
minutes: 4
concepts: diffusion, multiple solutions

A four-item oracle marks 00 and 11. After marking, the vector is `[−0.5, 0.5, 0.5, −0.5]`. Apply one reflection `a → 2m − a` with m equal to the mean of this vector. What is the total probability of measuring **either** marked string?

### Answer
- 0.5 ± 0.001

### Explanation
The mean is zero, so the reflection negates every amplitude. Each marked entry still has probability ¼. Adding those two probabilities gives ½. The guarantee for a unique target does not carry over to this case.

## Know when to stop
id: overshoot
difficulty: medium
minutes: 4
concepts: Grover iterations, overshoot

After one successful round the state is `[0, 0, 1, 0]`. You have not measured yet. The next oracle call changes it to `[0, 0, −1, 0]`. What is the chance of 10 after another reflection `a → 2m − a` about the new mean m?

### Answer
- 0.25 ± 0.001

### Explanation
The new mean is −¼. The marked amplitude becomes −½ − (−1) = ½, giving a ¼ chance. The other amplitudes are all −½. Repeating the round took probability away from the target. The number of rounds is part of the algorithm.

**Try a harder question.** If each round takes time, could a lower success probability actually get you an answer sooner? [Compare two search strategies](#/gym/quantum-computing/time_to_answer).

## Python lab · Simulate amplitude amplification
id: amplify
difficulty: hard
minutes: 14
concepts: Python, Grover search, state vector simulation

Start with `n` equal real amplitudes, each `1/√n`. The list `marked` contains distinct zero-based indices. For each round, negate every marked amplitude, then reflect **all** amplitudes about their mean after marking. Return the final probability of measuring any marked index.

`n` is a power of two from 2 to 1,024. There are 0 to 50 rounds. The marked list can be empty or include all indices. Use a deterministic calculation.

For `solve(4, [2], 1)` return `1.0`. For zero rounds return the initial chance of success.

### Starter
```python
def solve(n, marked, rounds):
    state = [n ** -0.5] * n
    pass
```

### Hints
- Compute the mean once per round. Updating it midway changes the operation.
- Square only after the last round. Add the probabilities for the marked indices.

### Solution
```python
def solve(n, marked, rounds):
    state = [n ** -0.5] * n
    for _ in range(rounds):
        for i in marked:
            state[i] *= -1
        m = sum(state) / n
        state = [2*m - a for a in state]
    return sum(state[i] ** 2 for i in marked)
```

### Tests
```python
solve(4, [2], 1) == 1.0
solve(4, [0], 2) == 0.25
solve(4, [0, 3], 1) == 0.5
solve(8, [1], 1) == 0.78125
solve(8, [7], 2) == 0.9453125
solve(16, [1, 2, 15], 0) == 0.1875
solve(16, [], 10) == 0.0
solve(2, [0, 1], 3) == 1.0
solve(1024, [0, 77, 511, 1023], 12) == 0.9999470421032736
```

### Editorial
Use the sign change in place, compute `m = sum(state) / n`, then build `[2*m - a for a in state]`. At the end sum the squares at the marked indices. Each simulated round costs linear time in n. The vector needs linear space. This is a classical simulation of a quantum query algorithm.

# Review · Errors and evidence
Separate sampling variation from circuit faults, then diagnose a Bell source with two measurement settings.

## When a wrong answer is evidence
id: error_checks
minutes: 7
summary: Use forbidden outcomes and parity checks to locate a bit flip.
concepts: noise, shot noise, bit flips, parity, error correction

An ideal Bell pair produces 00 or 11 at random. Suppose a device returns 53 copies of 00 and 47 copies of 11. A 50/50 prediction allows that imbalance. Now suppose it returns even one 01. That event had **zero probability** in the ideal circuit. Something about the preparation, measurement or model needs investigation.

An X error on A turns 00 into 10 and 11 into 01. A Z error on A changes the relative sign but keeps the direct probabilities intact. The second measurement setting from the Bell experiment gives us a way to look for that hidden error.

#### Check agreement without reading the data

We can also design a simple code to correct a specific kind of fault. Start with `a|0⟩ + b|1⟩` and two extra qubits in zero. Use the original as control for two CNOTs, one to each extra qubit. This encodes one logical qubit as `a|000⟩ + b|111⟩`. The three qubits jointly carry the information.

Assume at most one X error. Ask two **parity** questions. Do A and B differ? Do B and C differ? Write 1 for different and 0 for equal. The two bits form the **syndrome**.

| Error | Branch from 000 | Branch from 111 | AB, BC |
|---|---|---|---|
| None | 000 | 111 | 00 |
| X on A | 100 | 011 | 10 |
| X on B | 010 | 101 | 11 |
| X on C | 001 | 110 | 01 |

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 174" role="img" aria-label="A flip on B turns 000 into 010 and 111 into 101. In each branch, A differs from B and B differs from C, so both checks report 1.">
<g class="q-label"><text x="42" y="28">Start</text><text x="122" y="28">A</text><text x="162" y="28">B</text><text x="202" y="28">C</text><text x="315" y="28">AB</text><text x="361" y="28">BC</text></g>
<path class="q-arrow" d="M69 68h22m-5-5 5 5-5 5M69 126h22m-5-5 5 5-5 5"/>
<g class="q-vector"><text x="42" y="73">000</text><text x="42" y="131">111</text></g>
<path class="q-wire" d="M122 68h80M122 126h80"/>
<g class="q-node"><circle cx="122" cy="68" r="16"/><circle cx="202" cy="68" r="16"/><circle cx="122" cy="126" r="16"/><circle cx="202" cy="126" r="16"/></g>
<g class="q-invert"><circle cx="162" cy="68" r="16"/><circle cx="162" cy="126" r="16"/></g>
<g class="q-symbol"><text x="122" y="74">0</text><text x="162" y="74">1</text><text x="202" y="74">0</text><text x="122" y="132">1</text><text x="162" y="132">0</text><text x="202" y="132">1</text></g>
<path class="q-link" d="M225 68C257 68 248 97 277 97H292M225 126C257 126 248 97 277 97"/>
<g class="q-gate"><rect x="296" y="78" width="38" height="38" rx="9"/><rect x="342" y="78" width="38" height="38" rx="9"/></g>
<g class="q-symbol"><text x="315" y="103">1</text><text x="361" y="103">1</text></g>
<path class="q-guide" d="M315 36v34M361 36v34"/>
</svg>
<figcaption>After a flip on B, both branches give the same syndrome. The checks reveal the error location while keeping the encoded value private.</figcaption>
</figure>

Apply X to B again to restore the encoded state. To measure AB parity, use A and B as controls for two CNOTs targeting the same fresh helper qubit initially in 0. Measure only the helper. Use another helper for BC. Because the two branches give the same syndrome, these ideal checks preserve their superposition.

Measuring all three data bits directly would reveal which branch you have and destroy the superposition. This code also misses a Z error, and two X errors can imitate a single X on the remaining wire. Error correction depends on which errors you expect.

## Read a syndrome
id: decode_syndrome
difficulty: medium
minutes: 3
concepts: bit-flip code, syndrome

A three-qubit code starts in a superposition of 000 and 111. At most one X error occurs. The parity checks report A = B and B ≠ C. Which recovery restores the state?

### Choices
- [ ] Flip A.
- [ ] Flip B.
- [x] Flip C.
- [ ] Measure all three data bits and prepare the majority result.

### Explanation
A and B agree, and C is the odd one out. X on C restores both branches while preserving their relative phase. A majority vote on the measured data would discard the encoded superposition.

## When the code fails
id: logical_failure
difficulty: medium
minutes: 4
concepts: independent errors, logical error rate

Each of three qubits flips independently with probability 0.1. All other operations are perfect. A majority decoder fails if exactly two or all three flip. What is the probability of failure?

### Answer
- 0.028 ± 0.0001

### Hints
- Exactly two flips can happen in three ways. All three can flip in only one way.

### Explanation
The probability of exactly two flips is 3 × 0.1² × 0.9 = 0.027. Add 0.1³ = 0.001 for three flips. The total is 0.028. Correlated errors or faulty checks would require a different model.

## When majority voting makes things worse
id: paired_flips
difficulty: hard
minutes: 4
summary: Infer a better recovery rule when faults come in pairs.
concepts: correlated errors, repetition code, syndrome, decoding

Three qubits encode a bit as 000 or 111. The device either leaves all three alone or flips **exactly two**. The pairs AB, AC and BC are equally likely when a fault occurs. No other faults occur. Each individual qubit flips on 10% of all runs.

The usual decoder trusts the majority. It corrects the odd bit to match the other two. A different decoder can use the fact that single flips never happen here. Both decoders get perfect parity checks, which tell them whether A differs from B and whether B differs from C.

### Blanks
Give probabilities as decimals. The probability that a pair flips is [[0.15 ± 0.001]]. The usual majority decoder fails with probability [[0.15 ± 0.001]]. The lowest failure probability achievable by a decoder that knows this noise model is [[0 ± 0.0001]].

### Hints
- In what fraction of the three possible pairs does A appear?
- Suppose A and B agree but C differs. Which two bits could have flipped together?

### Explanation
A participates in two of the three pairs, so `0.10 = (2/3) × P(pair)`. The pair probability is 0.15. Every pair flip defeats the majority. A single unencoded bit would fail only 10% of the time.

With this noise model, the odd bit is the one that survived. If A and B agree but C differs, flip A and B back. The same argument works for every odd bit. When all agree, do nothing. This restores every allowed input. If single flips were possible too, the syndrome alone could no longer distinguish a flip on C from a flip on AB.

## Capstone · Diagnose a Bell source
id: bell_diagnosis
minutes: 7
summary: Design two batches of shots that reveal different kinds of errors.
concepts: Bell state, phase flips, measurement basis, diagnosis

A source is meant to prepare `(|00⟩ + |11⟩)/√2`. A faulty setting applies the same operation to A on every shot. The candidates are no error, X, Z or X followed by Z. Your job is to identify the setting using only measurement records.

**First batch.** Measure directly after the suspected error, at step 3. Count unequal pairs, 01 and 10. X swaps which bit appears on A, so this count detects the X part of the fault.

**Second batch.** Prepare fresh pairs. Apply H to both after the suspected error, then measure at step 4. H turns a relative sign into a change in which strings survive. This count detects the Z part.

```widget
quantum mode=bell step=3
```

Choose **X on A**, run 100 shots at each of steps 3 and 4 and record the two unequal counts. Repeat with each remaining setting. For an extra challenge, use only the grid of measured bits and ignore the predictions above it.

#### Allow occasional bad readings

Suppose the direct batch gives counts `[7, 42, 48, 3]` for 00, 01, 10, 11. That is 90 unequal pairs out of 100. The second batch gives `[48, 4, 3, 45]`, only 7 unequal pairs. The majorities suggest X alone.

This rule assumes a stable fault from the four candidates and reliable enough measurements for each majority to be meaningful. A tie gives no preference. Even a narrow majority can be weak evidence. Real devices can mix several noise processes, and these two summaries cannot uniquely identify arbitrary noise.

## Which error did the first batch hide?
id: hidden_fault
difficulty: medium
minutes: 4
concepts: evidence, phase error, Bell state

The four columns are counts of measured strings. A fixed X on A causes mostly unequal pairs in direct measurements. A fixed Z on A causes mostly unequal pairs after H on both qubits. Either or both errors can be present. Which setting best matches these batches?

| Measurement | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| Direct | 46 | 1 | 3 | 50 |
| H on both | 2 | 48 | 47 | 3 |

### Choices
- [ ] No error
- [ ] X alone
- [x] Z alone
- [ ] Both X and Z

### Explanation
Only 4% of direct outcomes disagree, but 95% disagree after the basis change. That pattern points to Z. The first batch alone looks almost ideal and would have missed the phase error.

## Python lab · Write the diagnostic
id: classify_bell
difficulty: hard
minutes: 10
concepts: Python, measurement counts, error diagnosis

Two lists contain nonnegative integer counts in order **00, 01, 10, 11**. The batches may have different sizes. In each batch compare unequal pairs (01 and 10) with equal pairs (00 and 11).

- A strict unequal majority in `direct` indicates an X error.
- A strict unequal majority in `rotated` indicates a Z error.
- Return `"I"` for neither, `"X"` or `"Z"` for just one, or `"XZ"` for both.
- Return `"uncertain"` if either batch is tied, including a batch with no shots.

For `solve([7, 42, 48, 3], [48, 4, 3, 45])` return `"X"`. You are classifying the observed majorities under this model. The result does not assign a confidence level.

### Starter
```python
def solve(direct, rotated):
    pass
```

### Hints
- Subtract the number of equal pairs from the number of unequal pairs in each batch.
- Check for a tie before converting the two signs to a diagnosis.

### Solution
```python
def solve(direct, rotated):
    def margin(counts):
        a, b, c, d = counts
        return b + c - a - d

    x, z = margin(direct), margin(rotated)
    if x == 0 or z == 0:
        return "uncertain"
    return ("X" if x > 0 else "") + ("Z" if z > 0 else "") or "I"
```

### Tests
```python
solve([7, 42, 48, 3], [48, 4, 3, 45]) == "X"
solve([5, 0, 0, 5], [1, 0, 0, 0]) == "I"
solve([46, 1, 3, 50], [2, 48, 47, 3]) == "Z"
solve([0, 0, 1, 0], [1, 7, 8, 2]) == "XZ"
solve([1, 1, 1, 1], [3, 0, 0, 3]) == "uncertain"
solve([0, 0, 1, 0], [0, 0, 0, 0]) == "uncertain"
solve([50000, 49999, 50001, 50000], [0, 1, 0, 0]) == "uncertain"
solve([3, 3, 3, 2], [3000, 2000, 2999, 2000]) == "X"
```

### Editorial
Calculate `counts[1] + counts[2] - counts[0] - counts[3]` separately for each batch. A zero margin means the rule cannot decide. Otherwise append X for a positive first margin and Z for a positive second one, returning I for an empty result. The input has eight counts regardless of the number of shots, so time and storage are constant for fixed-width counters.

**Final experiment.** Replace the strict majority with a rule that requires at least 70% agreement or disagreement in each batch. Which previous classifications would become uncertain? This is a way to request more evidence before acting on a close result.

# Review · What does the benchmark prove?
Compare search strategies, estimate the reliability of a long run and decide how much a published speedup tells you.

## Can a less accurate circuit finish sooner?
id: time_to_answer
difficulty: hard
minutes: 10
summary: Optimize the restart angle for Grover search and derive the leading constant in its expected query cost.
concepts: Grover search, expected time, verification, retries

For one target among N candidates, the first success peak takes about $(\pi/4)\sqrt N$ oracle calls. Can a strategy that deliberately stops early beat that constant? Work out the optimum before reading the derivation below. For the full research sequence, [start with the two-qubit experiment](#/gym/quantum-computing/quantum_intro).

You need one correct answer. You can check a candidate cheaply and retry from scratch if it fails. Should you always run the circuit with the highest chance of success?

Take the four-item search again. One **round** means a mark followed by a reflection. One **attempt** includes preparation, your chosen number of rounds, measurement and verification.

```widget
quantum mode=search step=0
```

Compare steps 0 and 2. With zero rounds you guess, so each attempt succeeds with probability ¼. With one round you succeed every time in the ideal circuit. Suppose the fixed work takes 2 microseconds per attempt and a round costs another 8 microseconds. These are invented timings.

| Strategy | Time per attempt | Success chance | Mean time to a verified answer |
|---|---|---|---|
| Guess and check | 2 µs | ¼ | 8 µs |
| One round | 10 µs | 1 | 10 µs |

**Why divide by the success probability?** Let T be the expected total time. Every attempt takes time t. With probability 1 − p you pay for a fresh start, which takes another T on average. So `T = t + (1 − p)T`. Rearranging gives **T = t / p** for p greater than zero. This assumes independent, identically distributed attempts and perfect verification.

Now raise the fixed cost to 4 µs. Guessing takes 16 µs on average and one round takes 12 µs. The better strategy changed even though the quantum states stayed exactly the same.

This compares two ways to run a circuit. To argue for a quantum speedup you would also need a strong classical competitor. For example, a classical search could remember which candidates it had already ruled out.

#### Derive the optimal restart angle

Let $\theta=\arcsin(1/\sqrt N)$ and $y=(2k+1)\theta$ after k rounds. By the [two-dimensional rotation formula](#/gym/quantum-computing/grover_search), success is $\sin^2 y$. Charge one query per round and a fixed positive cost for preparation and verification. For fixed y in the first lobe and large N, $k\sim y\sqrt N/2$. The expected cost in units of √N tends to

$$f(y)=\frac{y}{2\sin^2 y}.$$

Differentiate. The sign of the derivative before the first peak is the sign of $\sin y-2y\cos y$. The optimum inside that interval solves $\tan y=2y$. The tangent starts with slope one and is strictly convex there, so it crosses the line exactly once away from zero. After the peak the cost is at least π/4 because success cannot exceed one.

The positive root is about 1.16556 radians. Each attempt now succeeds about 84.46% of the time and the expected cost is $\approx 0.690\sqrt N$ queries, compared with $\approx 0.785\sqrt N$ at the first peak. For finite N, evaluate the two neighboring integers and restore the fixed cost. If preparation itself grows like √N, it changes the leading constant. How would you modify the stationarity equation in that case?

## Find the break-even point
id: search_crossover
difficulty: hard
minutes: 5
concepts: expected time, amplitude amplification, break-even analysis

Search eight candidates with one marked item. A one-round Grover attempt succeeds with probability 100/128. Two rounds raise it to 121/128. You can reproduce those probabilities with the [amplitude amplification lab](#/gym/quantum-computing/amplify).

Each round costs 21 µs. Every attempt also pays a fixed cost F for preparation, measurement and perfect verification. Failed attempts restart independently. The expected time to success equals the time per attempt divided by its success probability.

At what **fixed cost F in microseconds** do the two strategies tie?

### Answer
- 79 ± 0.01

### Hints
- The two attempt times are F + 21 and F + 42.
- Set the expected times equal. Cancel the common factor of 128 and cross-multiply.

### Explanation
The equality reduces to `121(F + 21) = 100(F + 42)`. Subtracting gives `21F = 1,659`, so F = 79 µs. Both strategies then take 128 µs on average. Above that point, avoiding expensive retries makes the second round worth paying for.

## Beat a deadline with two different circuits
id: search_deadline
difficulty: hard
minutes: 5
summary: Choose a retry schedule when the chance of finishing on time matters most.
concepts: Grover search, independent trials, expected time, scheduling

You have **147 µs** to find one marked item among eight. These are the only two circuits available. Each time includes preparation and perfect verification.

| Attempt | Duration | Success chance |
|---|---|---|
| Short · one Grover round | 63 µs | 100/128 |
| Long · two Grover rounds | 84 µs | 121/128 |

With unlimited retries, repeating Short takes 80.64 µs on average. Repeating Long takes about 88.86 µs. Now the goal is to **maximize the probability of a verified answer by the deadline**.

Run one attempt at a time. Stop on success. Each retry starts fresh and independent. Finishing exactly at 147 µs counts. If two schedules have the same chance of success, pick the one with **lower expected time spent**, including failed runs. Stop when the schedule ends.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 144" role="img" aria-label="One short attempt uses three of seven available time slots. One long attempt uses four. Each slot lasts 21 microseconds.">
<g class="q-label"><text x="42" y="53">Short</text><text x="42" y="99">Long</text><text x="80" y="22">0</text><text x="206" y="22">63</text><text x="248" y="22">84</text><text x="355" y="22">147 µs</text></g>
<path class="q-guide" d="M80 30v86M122 30v86M164 30v86M206 30v86M248 30v86M290 30v86M332 30v86"/>
<path class="q-link" d="M374 30v86"/>
<rect class="q-gate" x="80" y="34" width="126" height="28" rx="6"/>
<rect class="q-invert" x="80" y="80" width="168" height="28" rx="6"/>
<g class="q-symbol"><text x="143" y="54">63 µs</text><text x="164" y="100">84 µs</text></g>
<text class="q-label" x="226" y="134">Each interval is 21 µs</text>
</svg>
<figcaption>Compare the time left after a failed first attempt. Only completed attempts can deliver a verified result.</figcaption>
</figure>

Which schedule meets both goals?

### Choices
- [ ] Short, then Short if needed
- [ ] Long only
- [ ] Long, then Short if needed
- [x] Short, then Long if needed

### Hints
- For a two-attempt schedule, multiply the two failure probabilities and subtract the result from one.
- The first attempt always costs time. Weight the second duration by the probability that the first attempt fails.

### Explanation
Two short attempts succeed by the deadline with probability `1 − (28/128)² ≈ 95.21%`. A single long attempt succeeds about 94.53% of the time. A third short attempt or a second long one would run past the deadline.

Both mixed schedules fit exactly and succeed with probability `1 − (28/128)(7/128) ≈ 98.80%`. Their expected times differ.

- Short first costs `63 + (28/128) × 84 = 81.375 µs` on average.
- Long first costs `84 + (7/128) × 63 ≈ 87.45 µs` on average.

Short first wins the tie. The deadline changes which circuit you should use **after a failure**, even though the success probabilities never change.

## How long can a logical qubit last?
id: logical_lifetime
difficulty: medium
minutes: 4
summary: Turn a reported error per correction cycle into a prediction with explicit assumptions.
concepts: logical qubits, surface codes, drift, reliability

In the three-qubit code, two parity checks diagnosed a single bit flip. A **surface code** uses a grid of physical qubits and repeated local checks to protect a logical qubit against both bit and phase errors. A decoder interprets the history of check results to infer likely errors.

One research problem is **drift**. Settings that gave accurate gates this morning can give worse results later. In a [2026 experiment on the Willow processor](https://pubmed.ncbi.nlm.nih.gov/42420457/), researchers used reinforcement learning to adjust controls during operation. They reported an average logical error rate of about 0.000772 per correction cycle for their surface code. That number describes the tested memory under particular conditions.

#### From one cycle to a long run

Imagine a simplified model. Each cycle independently introduces a logical error with fixed probability p. To pass an error-free test, every cycle must succeed. For N cycles the chance of zero errors is

$$P(\text{zero errors})=(1-p)^N.$$

Using the reported rate as a model input, 100 cycles give `(1 − 0.000772)¹⁰⁰ ≈ 0.926`. That 92.6% is **our calculation**. The researchers did not need to run this particular test for us to estimate it.

<figure class="diagram quantum-figure">
<svg viewBox="0 0 400 211" role="img" aria-label="Modeled probability of zero errors falls from 100 percent to about 21 percent over 2,000 independent cycles at error rate 0.000772.">
<text x="51" y="23" fill="#dbf5ff" font-size="14" font-weight="600">Chance of zero errors</text>
<path class="q-guide" d="M51 42H375M51 102H375M51 162H375"/>
<path class="q-halo" d="M51,42.00 57.48,45.65 63.96,49.19 70.44,52.62 76.92,55.95 83.4,59.17 89.88,62.30 96.36,65.34 102.84,68.28 109.32,71.13 115.8,73.89 122.28,76.57 128.76,79.17 135.24,81.69 141.72,84.13 148.2,86.50 154.68,88.80 161.16,91.02 167.64,93.18 174.12,95.28 180.6,97.31 187.08,99.27 193.56,101.18 200.04,103.03 206.52,104.83 213,106.57 219.48,108.25 225.96,109.89 232.44,111.47 238.92,113.01 245.4,114.50 251.88,115.94 258.36,117.35 264.84,118.70 271.32,120.02 277.8,121.30 284.28,122.54 290.76,123.74 297.24,124.90 303.72,126.03 310.2,127.12 316.68,128.18 323.16,129.21 329.64,130.21 336.12,131.18 342.6,132.12 349.08,133.02 355.56,133.91 362.04,134.76 368.52,135.59 375,136.39 L375 162H51Z"/>
<polyline class="q-link" points="51,42.00 57.48,45.65 63.96,49.19 70.44,52.62 76.92,55.95 83.4,59.17 89.88,62.30 96.36,65.34 102.84,68.28 109.32,71.13 115.8,73.89 122.28,76.57 128.76,79.17 135.24,81.69 141.72,84.13 148.2,86.50 154.68,88.80 161.16,91.02 167.64,93.18 174.12,95.28 180.6,97.31 187.08,99.27 193.56,101.18 200.04,103.03 206.52,104.83 213,106.57 219.48,108.25 225.96,109.89 232.44,111.47 238.92,113.01 245.4,114.50 251.88,115.94 258.36,117.35 264.84,118.70 271.32,120.02 277.8,121.30 284.28,122.54 290.76,123.74 297.24,124.90 303.72,126.03 310.2,127.12 316.68,128.18 323.16,129.21 329.64,130.21 336.12,131.18 342.6,132.12 349.08,133.02 355.56,133.91 362.04,134.76 368.52,135.59 375,136.39"/>
<g class="q-label"><text x="25" y="47">100%</text><text x="25" y="107">50%</text><text x="25" y="167">0%</text><text x="51" y="181">0</text><text x="132" y="181">500</text><text x="213" y="181">1,000</text><text x="294" y="181">1,500</text><text x="375" y="181">2,000</text><text x="211" y="203">Correction cycles</text></g>
<circle fill="#ffbd84" cx="67.2" cy="50.92" r="4"/>
<path stroke="#ffbd84" fill="none" d="M67.2 51 92 34h27"/>
<text x="123" y="39" fill="#ffbd84" font-size="13">92.6% after 100 cycles</text>
</svg>
<figcaption>Model prediction using a fixed error rate of 0.000772 per cycle. The curve assumes independent errors.</figcaption>
</figure>

An error-free history is a stricter requirement than a correct final bit. Two flips can cancel. Errors can also occur in bursts, violating independence. A memory experiment alone cannot tell you the error rate of a complete algorithm that also performs logical gates.

## Budget for a thousand cycles
id: thousand_cycles
difficulty: medium
minutes: 3
concepts: logical error rate, independence, compounding

Assume a logical memory has an independent error probability of 0.000772 per cycle. Over 1,000 cycles, what is the probability of **at least one** logical error? Give a decimal between 0 and 1. A calculator or Python is fine.

### Answer
- 0.53805 ± 0.001

### Hints
- First calculate the probability that every cycle succeeds. Subtract that from one.

### Explanation
`1 − (1 − 0.000772)¹⁰⁰⁰ ≈ 0.53805`. The product 1,000 × 0.000772 = 0.772 is the expected **number** of errors. Some runs have several errors and still count as just one run with an error.

## Read a quantum advantage claim
id: evidence
difficulty: medium
minutes: 5
summary: Compare a fast quantum sampler with a case where classical methods improved.
concepts: quantum simulation, quantum advantage, classical baselines, benchmarking

The Bell experiment used correlations between two bits. Imagine asking how groups of atoms move together as they interact. A classical simulator that stores every amplitude of n qubits needs ${2^n}$ entries. A quantum experiment can let the atoms evolve and estimate a particular correlation from repeated measurements. That is one reason **quantum simulation** is promising.

A large state vector alone settles very little. Recall that two independent qubits needed only two pairs of numbers to describe their product state. Classical algorithms can sometimes exploit structure to avoid storing the full vector. And a quantum experiment may need many samples to estimate a small effect accurately.

<figure class="quantum-photo">
<img class="quantum-art" src="/static/quantum-lattice.webp" alt="An illustration of glowing atoms occupying selected sites in an optical lattice.">
<figcaption>In an optical lattice, light creates a grid of potential wells for atoms. This illustration shows one possible arrangement.</figcaption>
</figure>

#### Two results worth reading together

**An experiment.** In a [2026 study of ultracold atoms](https://journals.aps.org/prx/abstract/10.1103/5mqb-3by1), a team studied up to 20 atoms on 64 sites. They reported a sampling rate about 1,000 times their supercomputer comparison for that task. They used the samples to study correlations that distinguish two regimes of the system. The rate measures how quickly samples arrive. The time needed to reach a particular precision also depends on how many samples you need.

**A stronger classical competitor.** In [a separate 2026 chemistry study](https://pubmed.ncbi.nlm.nih.gov/42905822/), researchers estimated the lowest energy of a model of an iron–molybdenum cluster, a common quantum computing benchmark. They exploited the structure of competing electronic states and used classical calculations with extrapolation to reach an estimated uncertainty around the target chemical accuracy. This result changes the comparison for that model. It addresses a different problem from the atom experiment.

When reading a result, write down the output you need, the allowed error, the best competing method and the costs included in the clock. Try that on the next claim.

## Review the headline
id: review_headline
difficulty: hard
minutes: 4
concepts: end-to-end speedup, sampling, experimental design

A fictional press release says “Quantum simulation delivers answers 1,000 times faster.” Both teams estimate the same correlation. They report the following costs to reach the same precision and confidence. Setup happens once per job. Ignore other overhead.

| Method | Setup | Samples per second | Samples needed |
|---|---|---|---|
| Quantum | 8 s | 100,000 | 500,000 |
| Classical | 1 s | 100 | 2,000 |

Which **two** conclusions follow from the table?

### Choices
- [x] The quantum sampling rate is 1,000 times the classical rate.
- [ ] The quantum job finishes 1,000 times faster at the requested precision.
- [x] The quantum job finishes about 1.62 times as fast when setup is included.
- [ ] The classical method wins because it needs fewer samples.
- [ ] The ratio is enough to predict the winner for a system twice as large.

### Hints
- Divide the required samples by the sampling rate, then add setup once for each method.
- For a speedup factor, divide the classical time by the quantum time.

### Explanation
The quantum job takes 8 + 5 = 13 seconds. The classical job takes 1 + 20 = 21 seconds. The end-to-end speedup is 21/13 ≈ 1.62. The sampling-rate ratio is 100,000/100 = 1,000. Both numbers are correct, but only the first answers the question in the headline. A larger problem needs new measurements or a justified scaling model.

## Python lab · Pick a search strategy
id: choose_rounds
difficulty: hard
minutes: 8
concepts: Python, optimization, verification, expected time

A simulator gives you a list `success`. Entry k is the exact chance of a verified answer after k Grover rounds, expressed as an integer numerator over a **common** denominator. For example, `[16, 100, 121]` with denominator 128 represents the zero-, one- and two-round strategies for eight candidates.

Each attempt costs `fixed + k * per_round` microseconds. A failed attempt restarts independently with the same strategy. Return the **index k** with the smallest expected time to success. Skip zero chances. Return the smaller k on a tie, or −1 if every chance is zero.

Both costs are positive integers. The list contains 1 to 10,000 nonnegative integers. You can compare the ratios exactly without knowing the shared denominator.

For `solve([16, 100, 121], 79, 21)` return `1`. One and two rounds tie and both beat guessing.

### Starter
```python
def solve(success, fixed, per_round):
    pass
```

### Hints
- The common denominator multiplies every expected time by the same amount. Leave it out.
- For positive b and d, compare a/b and c/d by comparing a × d and c × b. Update only on a strict improvement.

### Solution
```python
def solve(success, fixed, per_round):
    best = -1
    for k, weight in enumerate(success):
        if weight == 0:
            continue
        cost = fixed + k * per_round
        if best == -1 or cost * success[best] < (fixed + best * per_round) * weight:
            best = k
    return best
```

### Tests
```python
solve([16, 100, 121], 79, 21) == 1
solve([16, 100, 121], 80, 21) == 2
solve([16, 100, 121], 78, 21) == 1
solve([1, 4, 1], 2, 8) == 0
solve([1, 4, 1], 4, 8) == 1
solve([0], 9, 3) == -1
solve([0, 0, 3, 4], 1, 1) == 2
solve([0, 1, 5, 0, 2, 11, 4, 6, 1, 2, 0, 0], 20, 1) == 5
```

### Editorial
The objective is proportional to `(fixed + k * per_round) / success[k]`. Keep the first feasible index. Replace it only if the new cost times the old weight is strictly smaller than the old cost times the new weight. This preserves the earliest tie and uses one pass with constant extra storage.

**One last check.** What if the list came from just ten hardware shots per strategy? A zero count would no longer establish zero probability. You would want more shots and uncertainty estimates before ruling a strategy out.
