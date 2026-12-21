---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
order: 2.35
---

Learn formal verification in Anthropic’s Rattle programming language. Write contracts and use AnTT to check proofs for a loading dock controller. Prevent byte overflow and update a borrowed inventory counter. Each coding lab runs the verified binary on a Linux CPU worker.

- [Rattle language guide](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md)
- [AnTT primer](https://github.com/anthropics/rattle/blob/main/antt/docs/primer.md)

# 1 · Read a contract
Separate the caller’s obligations from the function’s promises.

## A dock with one byte of memory
id: dock_contract
minutes: 6
summary: Read the code and specification of a total function.
concepts: Rattle, AnTT, contracts, u8

The dock records its inventory in an unsigned byte. A `u8` holds values from 0 to 255. A forklift arrives carrying one crate. Can you increase the count?

```rattle
#[total]
pub fn receive(count: u8) -> u8
    requires { count < 255 }
    ensures { result ≡ count + 1 }
{
    count + 1
}
```

Read this program twice. First, follow the machine. A public function takes a byte and returns a byte. The final expression supplies its return value. A semicolon there would discard it.

Next, follow the argument for correctness. A verified **caller** must establish `count < 255`. The **function** can assume that fact, so the largest sum it computes is 255. On return, the answer must be exactly one more than the input. The `#[total]` attribute adds termination under the language’s scheduling assumptions and rules out panic.

Inside the contract you are writing **AnTT**, Rattle’s proof language. Here `≡` means equality. The sum in the specification is a mathematical natural number. The sum inside the body must fit in eight bits. A precondition introduces a proof obligation at the call site. It never inserts an input check.

**Try a boundary.** At 254 the call is valid and returns 255. At 255 the caller must do something else first, such as send the crate to another dock. Which part of the code would you change if the dock must accept a call even when full?

**How the labs work.** Edit the body of `solution.rt`, keeping the supplied signature and clauses. Run and Submit both ask a native Rattle worker to check your function and its test driver. AnTT must accept the proof before the worker runs the executable and compares its answers with independent examples. Run shows the cases. Submit records progress. If a goal remains open, look at the reported branch and its assumptions. Use `prove! { ... };` to state an intermediate fact. These labs accept a single function with `//` comments and use the core default tactic.

## Who must stop the forklift?
id: caller_check
summary: Decide what the caller must establish before incrementing an unsigned byte from a scanner.
minutes: 2
difficulty: easy
concepts: preconditions, callers

A caller reads an arbitrary byte from a scanner. It wants to call `receive(count)` with the contract from the lesson. Which change establishes the required fact?

### Choices
- [ ] Call first and check that the returned byte is at most 255.
- [x] Branch on count < 255 and call only inside the true branch.
- [ ] Remove the precondition and keep the same body and postcondition.
- [ ] Rely on the return type to reject invalid inputs.

### Explanation
The branch supplies a bound before addition. A check after the call arrives too late, and the byte type admits 255.

## Specify a removal
id: removal_spec
summary: Specify the precondition and return value for removing one crate from a dock.
minutes: 3
difficulty: easy
concepts: requires, ensures, equality

A truck takes exactly one crate. Complete the clause names and the name of the returned value.

### Blanks
```rattle
#[total]
pub fn remove(count: u8) -> u8
    [[requires]] { 0 < count }
    [[ensures]] { [[result]] + 1 ≡ count }
{
    count - 1
}
```

### Explanation
The strict lower bound rules out underflow. Adding one back to the result must reconstruct the input. A bound like `result ≤ count` would also allow an implementation that always returns zero.

## Count empty slots
id: space_left
summary: Use a capacity precondition to prove that subtracting the occupied count cannot underflow.
difficulty: easy
minutes: 6
concepts: preconditions, subtraction

Return the number of free slots. The caller has checked that the occupied count never exceeds capacity. A dock with 12 slots and 5 occupied should report 7. A full dock should report 0.

Keep the supplied contract and replace the last expression. Before running the code, try an empty dock with capacity 255.

### Hints
- Read the postcondition as an equation with one unknown.
- Which operand is guaranteed to be at least as large as the other?

### Starter
```rattle
#[total]
pub fn solve(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    0
}
```

### Solution
```rattle
#[total]
pub fn solve(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    capacity - used
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(capacity, used):
    if not (used <= capacity):
        raise ValueError("requires used ≤ capacity")
    return capacity - used

def cases():
    return [dict(zip(['capacity', 'used'], values)) for values in [(12, 5), (12, 12), (0, 0), (1, 0), (255, 0), (255, 254), (255, 255)]]

def build():
    return Problem(slug="space_left", title="Count empty slots", difficulty="easy",
                   summary="preconditions, subtraction", params=['capacity', 'used'], reference=reference, functional_cases=cases)
```

### Editorial
The precondition puts the difference in the range 0 through capacity. Adding the occupied count back gives exactly capacity. Returning capacity alone would pass every case with zero use.

```rattle
#[total]
pub fn solve(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    capacity - used
}
```

# 2 · Make arithmetic safe
Keep intermediate values in range even when the mathematical answer fits.

## Choose a branch before you add
id: byte_math
minutes: 7
summary: Derive a safe branch from the remaining space.
concepts: arithmetic, min, overflow, proof obligations

Suppose two trucks offer 200 and 70 crates. The manifest should show at most 255. A tempting implementation is

```rattle
let combined = first + second;
if combined > 255 { 255 } else { combined }
```

The sum reaches 270 before the comparison. In plain Rattle a verified addition needs a proof that it fits. A later branch cannot provide that proof. On the board the proof fails before any example runs.

Start with a subtraction that is always safe. If `first` is a byte, then `255 - first` fits. Call this value `room`. Split on whether `second` exceeds it.

| first | second | room | Safe result |
|---|---|---|---|
| 200 | 54 | 55 | Add to get 254 |
| 200 | 55 | 55 | Add to get 255 |
| 200 | 70 | 55 | Return 255 directly |

A branch is an expression. You can bind it with `let n = if a < b { a } else { b };`. In a contract the corresponding expression is `min a b`. AnTT applies functions with spaces. In `min (a + b) 255` the parentheses group one argument, and the sum can exceed 255.

**Proof habit.** At each arithmetic operator, write down what the current branch says. For division or remainder you also need a nonzero divisor. For an index you need a position strictly below the length.

## Decide how much fits
id: choose_load
summary: Prove that a forklift accepts as many crates as possible within the offer and capacity limits.
difficulty: easy
minutes: 7
concepts: branches, AnTT application

A forklift offers a batch. Return the largest count that fits in the available room without taking more than was offered. Use the byte method `a.min(b)` or try an `if` expression. With an offer of 6 and room for 8 the result is 6. Swap those inputs and it is still 6.

### Hints
- The method call and AnTT’s space-separated application use different syntax.
- When the offer is larger than the room, which quantity limits acceptance?

### Starter
```rattle
#[total]
pub fn solve(offered: u8, room: u8) -> u8
    ensures { result ≡ min offered room }
{
    offered
}
```

### Solution
```rattle
#[total]
pub fn solve(offered: u8, room: u8) -> u8
    ensures { result ≡ min offered room }
{
    offered.min(room)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(offered, room):
    return min(offered, room)

def cases():
    return [dict(zip(['offered', 'room'], values)) for values in [(6, 8), (8, 6), (7, 7), (255, 0), (0, 255), (255, 255), (1, 2), (254, 253)]]

def build():
    return Problem(slug="choose_load", title="Decide how much fits", difficulty="easy",
                   summary="branches, AnTT application", params=['offered', 'room'], reference=reference, functional_cases=cases)
```

### Editorial
The core method promises exactly the mathematical minimum in the contract. When the counts tie, both choices give the same byte.

```rattle
#[total]
pub fn solve(offered: u8, room: u8) -> u8
    ensures { result ≡ min offered room }
{
    offered.min(room)
}
```

## Find the first failing offer
id: first_overflow
summary: Find the first delivery size that makes an intermediate byte addition overflow.
minutes: 2
difficulty: easy
concepts: counterexamples, overflow

The dock already holds 218 crates. An implementation adds an offer to 218 in a byte before capping the result. What is the smallest nonnegative offer that breaks the addition?

### Answer
- 38

### Explanation
An offer of 37 yields exactly 255. The next one needs 256. This pair of neighboring cases distinguishes the largest legal sum from the first illegal one.

## Repair an overflowing manifest
id: saturating_arrival
summary: Repair a byte addition that overflows before the result can be capped at 255.
difficulty: medium
minutes: 10
concepts: saturation, intermediate values

The starter adds two bytes, then tries to cap the result. Repair it so it returns the sum when representable and 255 otherwise. Keep the arithmetic in `u8`. Try a guard or the core library’s saturating addition method. For `(250, 5)` and `(250, 6)` the answer is 255 in both cases. Explain why only one of those sums can be computed directly.

### Hints
- Subtract stock from the largest byte before touching the offer.
- In the branch that adds, you should already know that the offer fits.

### Starter
```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { result ≡ min (stock + offered) 255 }
{
    let sum = stock + offered;
    if sum > 255 { 255 } else { sum }
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { result ≡ min (stock + offered) 255 }
{
    stock.saturating_add(offered)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, offered):
    return min(255, stock + offered)

def cases():
    return [dict(zip(['stock', 'offered'], values)) for values in [
        (12, 6), (250, 5), (250, 6), (255, 255), (0, 0), (0, 255),
        (127, 128), (128, 128), (255, 1), (254, 0), (210, 60),
    ]]

def build():
    return Problem(slug="saturating_arrival", title="Repair an overflowing manifest", difficulty="medium",
                   summary="saturation, intermediate values", params=['stock', 'offered'], reference=reference, functional_cases=cases)
```

### Editorial
The method’s contract caps the mathematical sum at the maximum byte. To see how a guard could implement it, subtract stock from 255. This cannot underflow. If the offer is greater than that difference, return the limit immediately. Otherwise the sum is at most 255. A wrapping sum would incorrectly send 250 + 6 back to zero.

```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { result ≡ min (stock + offered) 255 }
{
    stock.saturating_add(offered)
}
```

## Plan the number of trips
id: trip_math
minutes: 5
summary: Work backward from the quotient and remainder.
concepts: division, remainder, bounds

Each forklift trip can move up to `width` crates. With 13 crates and width 5, two full trips leave three crates for a third trip. Write `items / width` for whole trips and `items % width` for what remains. Test equality in a body with `==`.

A familiar formula for rounding up is `(items + width - 1) / width`. The specification uses the equivalent quotient plus `min 1 (items % width)` on natural numbers. At 255 crates and width 2, the intermediate addition in a byte would already exceed its limit.

**Why can the quotient safely grow by one?** When the remainder is positive, at least one item is outside the full trips. Every full trip used at least one item. The quotient is therefore strictly less than the item count and at most 254. When the remainder is zero, leave the quotient alone.

## Schedule the last forklift trip
id: count_trips
summary: Round up the number of forklift trips while keeping every intermediate value within one byte.
difficulty: medium
minutes: 12
concepts: integer division, remainder

Return the minimum number of trips to move all items, with each trip taking up to `width` items. Width is positive. For 13 items and width 5 return 3. For 0 items return 0. Work with byte-sized intermediates. Include `(255, 1)` and `(255, 2)` in your reasoning.

### Hints
- Split the count into complete loads and a remainder.
- Only a nonzero remainder needs an extra trip. Look for the `div_ceil` method on bytes.

### Starter
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    items / width
}
```

### Solution
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    items.div_ceil(width)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(items, width):
    if not (0 < width):
        raise ValueError("requires 0 < width")
    return (items + width - 1) // width

def cases():
    return [dict(zip(['items', 'width'], values)) for values in [
        (13, 5), (0, 1), (0, 255), (1, 255), (20, 5), (21, 5),
        (255, 1), (255, 2), (255, 254), (255, 255), (254, 255),
    ]]

def build():
    return Problem(slug="count_trips", title="Schedule the last forklift trip", difficulty="medium",
                   summary="integer division, remainder", params=['items', 'width'], reference=reference, functional_cases=cases)
```

### Editorial
The precondition makes division and remainder safe. The full quotient can reach 255 only for 255 items and width 1. That leaves no remainder, so the increment never sees 255. Rattle’s `div_ceil` contract expresses that extra trip as `min 1 (items % width)`. The positive width rules out its panic condition.

```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    items.div_ceil(width)
}
```

# 3 · Record a state change
Use ownership and exclusive access to account for every crate.

## One writer, two snapshots
id: dock_borrow
minutes: 7
summary: Relate a borrowed byte before and after an update.
concepts: ownership, borrowing, old, new

A local copy of the dock count lets you calculate a shipment. To change the real record you need a mutable reference. Compare these contracts.

```rattle
#[total]
pub fn inspect(stock: &u8) -> u8
    ensures { result ≡ stock.now }
{
    *stock
}

#[total]
pub fn clear(stock: &mut u8) -> u8
    ensures { (result ≡ stock.old) × (stock.new ≡ 0) }
{
    let shipped = *stock;
    *stock = 0;
    shipped
}
```

A shared reference permits reading. The contract uses `.now`. A mutable borrow grants exclusive access. Its `.old` is the value on entry and `.new` is the value when the borrow ends. The star in the body accesses the byte through the reference. The symbol `×` joins two propositions, both of which must hold.

With initial stock 12, the return value is 12 and the final stock is 0. Reversing the first two statements would still empty the dock, but the receipt would say 0. The next labs check both observations in the order `[return value, final stock]`.

**What can disappear?** A byte implements `Copy`, so reading it into a local preserves the original. In plain Rattle your own types start out linear. A linear dispatch permit must be consumed exactly once along each path. Deriving `Drop` permits a value to go out of scope. A business rule requiring explicit redemption is a good reason to keep a permit linear.

## Keep a dispatch permit linear
id: permit_check
summary: Reason about ownership when a dispatcher must consume a permit exactly once.
minutes: 3
difficulty: medium
concepts: linearity, Drop, Copy

An owned permit with no Drop or Copy implementation may be passed by value to either `redeem` or `cancel`. Both consume it. What should the dispatcher do if the dock is empty?

### Choices
- [ ] Return immediately, leaving the permit in a local variable.
- [ ] Call both functions with the same permit to log both outcomes.
- [x] Call cancel on the empty branch and redeem on the other branch.

### Explanation
Each executed path consumes the permit once. A shared read can inform the decision but leaves the ownership obligation outstanding.

## Audit a receipt
id: receipt_spec
summary: Relate the stock before and after a shipment to the number of crates on a receipt.
minutes: 3
difficulty: medium
concepts: conservation, mutable borrow

A transfer returns how many crates left. Complete the two snapshots so that adding the shipment back reconstructs the initial stock.

### Blanks
```rattle
ensures { stock.[[new]] + result ≡ stock.[[old]] }
```

### Explanation
If 7 crates leave a dock holding 20, the equality reads 13 + 7 ≡ 20. By itself this permits shipping zero every time. A useful contract also specifies how many must leave.

## Ship an exact order
id: dequeue
summary: Update stock through a mutable reference and return the original count for an audit.
difficulty: medium
minutes: 10
concepts: mutable references, receipts

A caller has checked that an order fits the available stock. Subtract the order through the mutable reference and return the stock **before** shipment as the audit receipt. The harness reports both the receipt and the final stock. With stock 9 and order 4 expect `[9, 5]`. A zero order must preserve the record.

### Hints
- The caller lends one byte. Read it with a star before changing it.
- Save a copy in a local, assign through the star and return the saved copy.

### Starter
```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    requires { order ≤ stock.old }
    ensures { (result ≡ stock.old) × (stock.new + order ≡ stock.old) }
{
    *stock
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    requires { order ≤ stock.old }
    ensures { (result ≡ stock.old) × (stock.new + order ≡ stock.old) }
{
    let before = *stock;
    *stock = before - order;
    before
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, order):
    if not (order <= stock):
        raise ValueError("requires order ≤ stock.old")
    return [stock, stock - order]

def cases():
    return [dict(zip(['stock', 'order'], values)) for values in [(9, 4), (9, 9), (0, 0), (9, 0), (255, 255), (255, 1), (23, 17)]]

def build():
    return Problem(slug="dequeue", title="Ship an exact order", difficulty="medium",
                   summary="mutable references, receipts", params=['stock', 'order'], reference=reference, functional_cases=cases)
```

### Editorial
The saved byte is independent of the mutation. The caller guarantees the subtraction is valid. The two clauses would catch different bugs if you returned the updated count or forgot to write through the reference.

```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    requires { order ≤ stock.old }
    ensures { (result ≡ stock.old) × (stock.new + order ≡ stock.old) }
{
    let before = *stock;
    *stock = before - order;
    before
}
```

# 4 · Verify a dock controller
Combine a bounded decision with a state change, then inspect a native proof.

## Write the policy before the update
id: admission_policy
minutes: 6
summary: Turn a loading policy into a precise postcondition and a safety argument.
concepts: specification, invariants, proof goals

The dock can have fewer than 255 slots. For each offer, accept as many crates as fit, report the accepted count and update the inventory.

Start with the invariant `used ≤ capacity`. A caller establishes it for the first call. To make another call, show it still holds afterward.

1. Let `room = capacity - used`. The invariant justifies the subtraction.
2. Choose `accepted = min offered room`. This is the policy. A function that always refuses every crate would preserve safety but violate the policy.
3. Because `accepted ≤ room`, the sum `used + accepted` is bounded by `capacity`, which fits in a byte.
4. Record the sum, return the accepted count and keep the invariant for the next offer.

**Trace two calls.** Capacity is 10 and initial use is 6. Offers of 3 then 5 return 3 then 1. The stored counts are 9 then 10. A third offer cannot change the count.

In a larger program you could put a bound in a `ghost` field of a struct. It contributes a proof obligation whenever the struct is built or changed, without occupying space in the running program. Here the two snapshots make the bound visible at the function boundary.

## Reject a weak specification
id: refusal_check
summary: Find a counterexample to a contract that enforces safety but leaves the admission policy unspecified.
minutes: 3
difficulty: medium
concepts: postconditions, counterexamples

A proposed contract only demands `used.new ≤ capacity` and `used.new ≡ used.old + result`. Which implementation passes these two requirements for every valid input but violates the policy?

### Choices
- [x] Return 0 and leave the inventory unchanged.
- [ ] Return the offer and always add the whole offer.
- [ ] Update the inventory by one but return zero.

### Explanation
With 6 of 10 slots occupied and an offer of 3, refusing all three keeps both weak clauses true. Requiring the minimum of the offer and the available space excludes this counterexample.

## Project · Admit a batch and issue a receipt
id: admit_batch
summary: Verify that the dock accepts the largest batch that fits and updates its borrowed counter by exactly that amount.
difficulty: hard
minutes: 16
concepts: invariants, contracts, bounded updates

Implement one admission decision. The caller lends the occupied count, supplies capacity and offers a batch. Return the number accepted. Update the borrowed byte by exactly the accepted amount. The caller guarantees the starting count is valid.

The harness shows `[accepted, final use]`. With `(used, capacity, offered) = (6, 10, 8)`, expect `[4, 10]`. With `(250, 254, 255)`, expect `[4, 254]`. Test a full dock and a zero offer too. Can you justify both arithmetic operations without computing an overflowing sum?

### Hints
- Compute the available space from the original use. Decide which of the two counts limits the transfer.
- Add only the accepted amount. Use a local for the receipt so that the write cannot change it.

### Starter
```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, offered: u8) -> u8
    requires { used.old ≤ capacity }
    ensures { (result ≡ min offered (capacity - used.old)) × (used.new ≡ used.old + result) }
{
    0
}
```

### Solution
```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, offered: u8) -> u8
    requires { used.old ≤ capacity }
    ensures { (result ≡ min offered (capacity - used.old)) × (used.new ≡ used.old + result) }
{
    let room = capacity - *used;
    let accepted = offered.min(room);
    *used = *used + accepted;
    accepted
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(used, capacity, offered):
    if not (used <= capacity):
        raise ValueError("requires used.old ≤ capacity")
    return [min(offered, capacity - used), min(capacity, used + offered)]

def cases():
    return [dict(zip(['used', 'capacity', 'offered'], values)) for values in [
        (6, 10, 8), (6, 10, 3), (9, 10, 5), (10, 10, 1), (0, 0, 255),
        (250, 254, 255), (255, 255, 255), (0, 255, 255), (30, 40, 0),
        (100, 200, 100), (20, 255, 234), (127, 255, 129), (254, 255, 1),
    ]]

def build():
    return Problem(slug="admit_batch", title="Project · Admit a batch and issue a receipt", difficulty="hard",
                   summary="invariants, contracts, bounded updates", params=['used', 'capacity', 'offered'], reference=reference, functional_cases=cases)
```

### Editorial
The subtraction is safe by the precondition. The minimum of the offer and room is at most the remaining capacity. That bounds the final sum by capacity and hence by 255. The two clauses specify maximal acceptance and conservation. Since the new use still fits, it is a valid starting state for the next call.

```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, offered: u8) -> u8
    requires { used.old ≤ capacity }
    ensures { (result ≡ min offered (capacity - used.old)) × (used.new ≡ used.old + result) }
{
    let room = capacity - *used;
    let accepted = offered.min(room);
    *used = *used + accepted;
    accepted
}
```

## Workshop · Ask Rattle for a proof
id: native_proof
minutes: 12
summary: Run a real verification, break a postcondition, then isolate the open goal.
concepts: AnTT, proofs, Bazel, tactics

Reopen **Count empty slots**. Run a correct solution once. The worker first builds a theorem for your Rattle source, then checks the verdict that produces the executable. Finally it runs the examples. The proof covers every input admitted by the contract under the [toolchain’s trust assumptions](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).

**Create a proof failure without changing a return value.** Put this statement immediately before the final expression and press Run.

```rattle
prove! { used < capacity };
```

The worker must stop before execution. A completely full dock satisfies the precondition, but it contradicts the new goal. Replace the strict inequality with `used ≤ capacity` and try again. The directive adds a goal and makes the fact available to later steps. It adds no runtime branch.

**Distinguish the evidence.** Remove the directive and change the final expression to `capacity`. Which postcondition fails when the dock holds one crate? Restore the difference and Submit. Both the intermediate goal and the postcondition require proof even if the examples do not happen to expose a bug.

An unclosed goal can mean a bug, a missing assumption or a fact that the default tactic cannot derive. The worker supplies this tactic in `proofs/Lib.antt`. Larger projects can add mathematical definitions in `specs/Lib.antt` and [handwritten proofs](https://github.com/anthropics/rattle/blob/main/rattle/docs/BY_HAND.md). The board never uses `--unproved`.

## Isolate the addition goal
id: addition_goal
summary: State a proof obligation for adding two crates at the upper limit of a byte.
minutes: 3
difficulty: medium
concepts: prove!, bounds, AnTT

In native Rattle, expose the safety argument for accepting **two** crates at once. Complete the directive and use the smallest strict upper bound on the sum that still allows every legal input.

### Blanks
```rattle
#[total]
pub fn pair(stock: u8) -> u8
    requires { stock ≤ 253 }
    ensures { result ≡ stock + 2 }
{
    [[prove]]! { stock + 2 < [[256]] };
    stock + 2
}
```

### Explanation
At stock 253 the exact result is 255. The strict bound must allow that value. The directive creates an intermediate proof goal and leaves the executable computation unchanged.

## Close the review
id: evidence_check
summary: Decide what running an unproved build can establish about a Rattle program’s contract.
minutes: 2
difficulty: medium
concepts: verification, totality, testing

A teammate runs a local copy of every example using only a build with `--unproved`. What can the team conclude?

### Choices
- [ ] Every legal caller gets the promised result because the source contains an ensures clause.
- [ ] The program terminates on all inputs because the examples finished.
- [x] The cases passed on that local build. The team still needs a proof-checking build for the contract.

### Explanation
An unchecked build supplies no proof. Even a checked postcondition describes what holds on return. The totality attribute introduces additional obligations. Revisit the refusal example to see why the exact wording of the contract still matters.
