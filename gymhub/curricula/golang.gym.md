---
id: golang
title: Go
publish: upload
langs: go
gpu: false
order: 2.25
---

Build a ferry booking system in Go. Start with a fare calculation, then work with slices, maps, methods, errors, interfaces and channels. Eight browser coding labs include a downloadable Go module and native tests.

- [A Tour of Go](https://go.dev/tour/): Practice the syntax and standard examples.
- [Effective Go](https://go.dev/doc/effective_go): Read about control flow, methods and interfaces.
- [Go pipelines and cancellation](https://go.dev/blog/pipelines): Explore how goroutines finish when a consumer stops reading.

# 1 · From a price to a program
Run a function, name its inputs and make a decision at a fare boundary.

## Your first crossing
id: crossing
minutes: 7
summary: Trace typed parameters, integer arithmetic and a returned result.
concepts: Go, Golang, functions, variables

A ferry charges 350 cents per adult. A family asks how much three adult tickets cost. Write the calculation once and let the ticket desk supply the head count.

```go
package main

import "fmt"

func Cost(people int) int {
    const price = 350
    return people * price
}

func main() {
    total := Cost(3)
    fmt.Println(total)
}
```

**Follow the call.** Go starts an executable at `main` in package `main`. The first `int` describes the input to `Cost`. The second describes its result. The expression `Cost(3)` evaluates to 1050. The short declaration `:=` creates a local variable with the inferred type. Use `=` to assign another value to the same variable. `fmt.Println` prints the result.

**Try the program.** Save it as `main.go` and run `go run main.go`. A capitalized name like `Cost` can be used from other packages when declared in an importable package. Keep helper names lowercase when they belong inside one package.

**Practice here.** The labs supply the function declaration. Edit the body, run the tests and save your progress. The browser runs a Go interpreter with builtins only. Your draft stays in this browser. Test results check your work locally and the completion box records practice.

For the official compiler, [download all eight labs](/static/go-lab/ferry.zip). Extract the archive, enter the `ferry` directory and run `go test ./labs/fare` with Go 1.22 or newer. A failing starter is expected. Edit `labs/fare/solution.go`, format it with `gofmt -w labs/fare/solution.go` and repeat. Run `go test ./answers/...` to check the worked solutions.

**Predict** · What happens if the next line in `main` is `total := Cost(2)`?

<details><summary>Show the reasoning</summary>

That second short declaration has no new variables in the same block, so the Go compiler rejects it. Write `total = Cost(2)`. The new total is 700.

</details>

## Choose a fare rule
id: fare_rule
minutes: 5
summary: Combine comparisons and a group discount.
concepts: if, arithmetic, booleans

A sale starts with the ordinary total. Apply a discount once if the group qualifies. Ticket counts and money in cents are integers.

```go
func Discount(total, count int) int {
    if count >= 4 && total >= 100 {
        total -= 100
    }
    return total
}
```

Parameters of the same type can share the type name. Both comparisons must hold for `&&` to be true. The `if` condition needs no parentheses, and the opening brace belongs on the same line. There is no automatic conversion from integers to booleans.

**Predict** · What is `Discount(800, 4)`? What about `Discount(800, 3)`?

<details><summary>Show the reasoning</summary>

The first group qualifies at exactly four people and pays 700. The second pays 800. A boundary test tells you whether the comparison includes equality.

</details>

## Go lab · Calculate a group fare
id: fare
minutes: 10
difficulty: easy
summary: Implement Fare and run the Go tests.
concepts: Go, functions, conditions

Charge 350 cents per adult and 150 per child. Groups of 6 or more people receive 200 cents off the total once. Counts are nonnegative.

`Fare(5, 1)` starts at 1900 cents. Six passengers qualify, so the result is 1700. Check the group just below the cutoff too.

### Hints
- Compute the two prices before adding them.
- Compare the total number of people with the threshold.

### Checklist
- I passed the tests in the browser or with `go test ./labs/fare` in the [native kit](/static/go-lab/ferry.zip).

## Split the manifest into boats
id: division
difficulty: easy
minutes: 3
concepts: integer division, remainder

The dock has 17 passengers and each boat holds 5. Which values does this declaration produce?

```go
full, left := 17/5, 17%5
```

### Choices
- [x] `full = 3` and `left = 2`
- [ ] `full = 3.4` and `left = 0`
- [ ] `full = 4` and `left = 2`

### Explanation
Division of two positive integers drops the fractional part. The remainder counts people left over. With two remaining, dispatch a fourth boat if everyone must depart.

# 2 · Slices and sailing times
Find a departure, follow shared storage and decide when to copy.

## Iterate over a slice
id: slice_loop
minutes: 7
summary: Use a range loop and choose a sentinel outside the valid index range.
concepts: slices, range, loops

A slice `[]int` describes part of an underlying array. It has a length, a capacity and a connection to the backing storage. A slice can be empty, so check its length before indexing position 0.

```go
func FirstQuiet(counts []int) int {
    for i, count := range counts {
        if count == 0 {
            return i
        }
    }
    return -1
}
```

The loop assigns the zero-based index to `i` and a copy of the element to `count`. A return ends the search. For an empty slice the loop runs zero times, so the function returns −1. If you need only the value, write `for _, count := range counts`.

Go also uses `for` for a condition-controlled loop. `for n > 0 { n-- }` counts down until the condition fails. A loop with no condition runs until something such as `break` or `return` stops it.

**Predict** · Why is zero a poor choice for the “absent” result?

<details><summary>Show the reasoning</summary>

The very first sailing could be quiet. Its index is 0, while −1 can never be a valid slice position.

</details>

## Go lab · Find the first full sailing
id: first_full
minutes: 10
difficulty: easy
summary: Implement FirstFull and run the Go tests.
concepts: Go, slices, range

Return the first zero-based index where the passenger count reaches or exceeds capacity. Return -1 when the slice has no such entry.

For `[]int{3, 8, 9}` with capacity 8, the answer is 1. The first matching position wins.

### Hints
- Return the index as soon as a match appears.
- Keep the absent result after the loop.

### Checklist
- I passed the tests in the browser or with `go test ./labs/first_full` in the [native kit](/static/go-lab/ferry.zip).

## Share or copy a queue
id: shared_slice
minutes: 7
summary: Reason about length, capacity and append.
concepts: slices, append, copy

```go
queue := []int{3, 5, 7}
head := queue[:2]
head[0] = 9
head = append(head, 4)
```

The upper bound is exclusive. The first two positions of `head` share storage with `queue`. Its length is two and its capacity is three. The append fits in that capacity and writes into the third slot. Both slices now show `[9 5 4]`.

Always keep the result of `append`. If capacity is insufficient it allocates a new backing array. To copy the numbers deliberately, allocate a new destination with `clone := make([]int, len(queue))` and call `copy(clone, queue)`. Copying a slice of slices still shares the nested elements.

**Predict** · What changes if you use `head := queue[:2:2]`?

<details><summary>Show the reasoning</summary>

The third index limits capacity to two. The assignment to index 0 still reaches the original. The append now needs a new array, so `queue` ends as `[9 5 7]`.

</details>

## Trace an update through range
id: range_copy
minutes: 3
difficulty: easy
concepts: slices, range

What is the final value of `counts[1]`?

```go
counts := []int{2, 4}
for _, n := range counts {
    n++
}
counts[1] += 3
```

### Answer
- 7

### Explanation
The increments affect the local integer copy. Only the explicit indexed assignment changes the slice. To increment the elements, use `for i := range counts { counts[i]++ }`.

# 3 · Maps and cancellations
Store a single booking per ID and handle a missing key without guessing.

## Check membership in a map
id: pass_map
minutes: 7
summary: Distinguish presence from a zero value and build a set.
concepts: maps, strings, zero values

A group can have a reservation with zero paid tickets, so a zero lookup cannot answer whether the booking exists.

```go
paid := map[string]int{"A": 0, "B": 2}
n, found := paid["A"]
missing, exists := paid["C"]
```

The first pair is `0, true`. The second pair is `0, false`. The second result is usually called `ok`. A lookup on a nil map is valid, but inserting into one panics. Initialize it with `make(map[string]int)` or a literal.

When you need membership alone, use `seen := make(map[string]bool)`. Assign `seen[id] = true` on every scan. Writing the same key twice replaces its value. `len(seen)` counts distinct keys. Map iteration order is unspecified, so keep a separate slice if arrival order matters.

**Predict** · What is `len(paid)` after `delete(paid, "C")`?

<details><summary>Show the reasoning</summary>

It stays two. Deleting a missing key has no effect and the earlier lookup did not insert the key.

</details>

## Go lab · Count distinct passes
id: unique_passes
minutes: 12
difficulty: easy
summary: Implement CountPasses and run the Go tests.
concepts: Go, maps, strings

Count distinct nonempty pass IDs. Keep IDs case-sensitive. Empty input returns zero.

`[]string{"A", "A", "B", ""}` represents two distinct passes.

### Hints
- Initialize your map before writing to it.
- Repeated writes to the same key do not increase the map length.

### Checklist
- I passed the tests in the browser or with `go test ./labs/unique_passes` in the [native kit](/static/go-lab/ferry.zip).

## Read the zero value
id: map_check
minutes: 3
difficulty: easy
concepts: maps, zero values

```go
var seats map[string]int
```

Which operations can run safely on this nil map? Select all that apply.

### Choices
- [x] `len(seats)`
- [x] `delete(seats, "X")`
- [x] `n, ok := seats["X"]` followed by using both variables
- [ ] `seats["X"] = 3`

### Explanation
Reads and deletes work on nil maps. Writing a key requires an initialized map. Initialize the map once before the first insert.

## Go lab · Cancel an active pass
id: cancel
minutes: 12
difficulty: medium
summary: Implement Cancel and run the Go tests.
concepts: Go, maps, mutation

Remove an existing pass and return the number of seats released. Unknown IDs release zero. The check cancels the same pass twice and reports both releases and the remaining number of active passes.

The caller starts with `map[string]int{"a": 3, "b": 1}`. Canceling `"a"` twice should produce `[]int{3, 0, 1}`. Changes to map entries are visible to the caller.

### Hints
- Read the original seat count before deletion.
- Deleting an unknown ID is already safe.

### Checklist
- I passed the tests in the browser or with `go test ./labs/cancel` in the [native kit](/static/go-lab/ferry.zip).

# 4 · Model a ferry
Give a struct methods, interpret an error and depend on behavior through an interface.

## Update a struct through a pointer
id: ferry_methods
minutes: 8
summary: Choose a method receiver based on whether the original value must change.
concepts: structs, methods, pointers

Use a struct to give related values a name. A method declares a receiver before the method name. A value receiver works on a copy of the struct. A pointer receiver can update the original.

```go
type Ferry struct {
    Name string
    Free int
}

func (f Ferry) Fits(n int) bool {
    return n > 0 && n <= f.Free
}

func (f *Ferry) Release(n int) {
    f.Free += n
}
```

For `boat := Ferry{Name: "North", Free: 2}`, calling `boat.Release(3)` changes the free count to five. Go can take the address of this variable for the call. The field expression `f.Free` follows the pointer automatically. `boat.Fits(5)` now returns true.

**Predict** · If `Release` had receiver `(f Ferry)`, would the call still compile?

<details><summary>Show the reasoning</summary>

Yes, but the change would apply to the copy. The original would still have two free seats. Test the state after a method call as well as its return value.

</details>

## Go lab · Board a whole group
id: board_group
minutes: 14
difficulty: medium
summary: Implement Board and run the Go tests.
concepts: Go, structs, methods, pointers

Implement the pointer receiver method. Accept a positive group if it fits, subtract its size and return 1. Otherwise leave Free unchanged and return 0. The check reports [accepted, free seats].

On a ferry with five seats, a request for three gives `[]int{1, 2}`. A rejected group of six gives `[]int{0, 5}`.

### Hints
- Check all invalid sizes before writing to the receiver.
- Subtract only after you know the group fits.

### Checklist
- I passed the tests in the browser or with `go test ./labs/board_group` in the [native kit](/static/go-lab/ferry.zip).

## Return an error the caller can handle
id: errors
minutes: 7
summary: Parse a seat count with a second return value and reject invalid input.
concepts: error, multiple returns, strconv

A ticket kiosk supplies text. The ferry method expects an integer. A blank string and a negative number both fail, but they fail at different steps.

```go
import (
    "fmt"
    "strconv"
)

func Seats(s string) (int, error) {
    n, err := strconv.Atoi(s)
    if err != nil {
        return 0, fmt.Errorf("seat count %q: %w", s, err)
    }
    if n <= 0 {
        return 0, fmt.Errorf("seat count must be positive")
    }
    return n, nil
}
```

Go represents an error as a value. Check `err != nil` before using `n`. The `%w` verb preserves the original error for inspection by callers. The positive-count check expresses a separate rule. A caller can show a friendly message, skip a line or return the error to another layer.

**Predict** · Which check fails for `"-2"` and which for `"2.5"`?

<details><summary>Show the reasoning</summary>

`"-2"` parses, then fails the positivity rule. `"2.5"` cannot be converted by `Atoi`, so the function returns the wrapped conversion error.

</details>

## Guard the conversion
id: error_guard
minutes: 3
difficulty: easy
concepts: errors, nil

Complete the condition using the inequality operator and the zero value of an error interface.

### Blanks
```go
n, err := Seats(text)
if err [[!=]] [[nil]] {
    return err
}
use(n)
```

### Explanation
A nil error indicates success by convention. Returning early on failure leaves the rest of the function free to handle valid input.

## Accept any pricing policy
id: pricing
minutes: 8
summary: Write a small interface and recognize implicit implementation.
concepts: interfaces, method sets, generics

A ferry can charge per group or per passenger. The checkout loop only needs a method that prices a group. Express this requirement where the loop consumes it.

```go
type Pricing interface {
    Price(int) int
}

type PerSeat struct{}

func (PerSeat) Price(size int) int {
    return 100 * size
}

func CostFor(p Pricing, n int) int {
    return p.Price(n)
}
```

`PerSeat{}` satisfies `Pricing` because it has the required method. There is no explicit implementation declaration. If `Price` were defined on a pointer receiver only, pass `&PerSeat{}`.

Sometimes the algorithm is identical and the values differ only in type. A generic function such as `func Last[T any](xs []T) T { return xs[len(xs)-1] }` can preserve the element type for both integers and strings. It needs a nonempty slice. An interface fits the pricing problem because each policy supplies its own behavior.

**Predict** · Can a method named `Price` returning `float64` satisfy the interface?

<details><summary>Show the reasoning</summary>

No. The complete method signature must match, including its result type. A different policy can implement the same signature while calculating a completely different price.

</details>

## Go lab · Use a pricing interface
id: quote
minutes: 14
difficulty: medium
summary: Implement Quote and run the Go tests.
concepts: Go, interfaces, loops

Call the supplied pricing policy once per passenger group and sum the quotes. Zero groups cost nothing. The two test policies are flat per group and proportional to group size.

`Flat{}` charges 250 per group and `PerSeat{}` charges 100 per passenger. The same sizes `[]int{3, 4, 5}` should yield 750 and 1200 respectively.

### Hints
- Use the method on the interface parameter.
- A zero-initialized running sum handles an empty slice.

### Checklist
- I passed the tests in the browser or with `go test ./labs/quote` in the [native kit](/static/go-lab/ferry.zip).

# 5 · Coordinate a stream of updates
Trace communication between goroutines and give one producer responsibility for closing the channel.

## Follow a channel to completion
id: channel
minutes: 9
summary: Use a goroutine, a receive-only channel and a range loop that terminates.
concepts: goroutines, channels, close

A ticket scanner sends a positive change for a boarding and a negative change for a departure. It can send zero when a group pauses. How does the receiver know the stream has finished?

```go
func Scan(ch chan<- int) {
    defer close(ch)
    for _, delta := range []int{4, 0, -1} {
        ch <- delta
    }
}

func Balance() int {
    ch := make(chan int)
    go Scan(ch)
    total := 0
    for delta := range ch {
        total += delta
    }
    return total
}
```

`go Scan(ch)` starts a goroutine. On this unbuffered channel, a send waits for a receiver. The send-only parameter `chan<- int` documents the producer’s role. `defer` schedules the close for when `Scan` returns. A range loop receives until all sent values have been read and the channel is closed. The result is 3.

A channel with capacity two, `make(chan int, 2)`, can hold two values before the sender needs a receiver to free space. Closing preserves buffered values. Give the sending side ownership of the close. A send on a closed channel panics.

**Predict** · Why would replacing `go Scan(ch)` with `Scan(ch)` block this program?

<details><summary>Show the reasoning</summary>

The first send needs a receiver, but the only goroutine cannot reach the receiving loop until the call returns. A buffer might postpone a block. A concurrent receiver lets the two sides make progress.

</details>

## Read the final receive
id: channel_check
minutes: 4
difficulty: medium
concepts: channel buffering, close

```go
ch := make(chan int, 1)
ch <- 0
close(ch)
a, okA := <-ch
b, okB := <-ch
```

The caller uses all four variables. What are their values?

### Choices
- [ ] `a=0, okA=false, b=0, okB=false`
- [x] `a=0, okA=true, b=0, okB=false`
- [ ] The second receive blocks forever.
- [ ] Closing the channel discards the buffered value.

### Explanation
The first zero was sent by the producer. The second is the zero value of an int returned by a closed and empty channel. The status flag distinguishes the two.

## Go lab · Drain a channel
id: drain
minutes: 14
difficulty: medium
summary: Implement Total and run the Go tests.
concepts: Go, channels, range

Read signed passenger changes until the producer closes the channel. Return the final sum. Zero is a valid change.

The helper fills and closes a buffered channel before calling your function. For `3, 0, -1, 4` the result is 6. A receive-only parameter lets you read without taking ownership of the close.

### Hints
- Range directly over the channel.
- The end of the stream is independent of the last numeric value.

### Checklist
- I passed the tests in the browser or with `go test ./labs/drain` in the [native kit](/static/go-lab/ferry.zip).

## Shut down without a stranded sender
id: cancellation
minutes: 7
summary: Select between a send and a cancellation signal.
concepts: select, cancellation, goroutines

The display can stop early after showing the last available seat. A scanner blocked on its next send needs a way to leave. This producer is the sole sender on `out`. The caller owns the `done` channel and closes it to request cancellation.

```go
func Forward(xs []int, out chan<- int, done <-chan struct{}) {
    defer close(out)
    for _, x := range xs {
        select {
        case out <- x:
        case <-done:
            return
        }
    }
}
```

`select` waits until a communication can proceed. Closing `done` makes its receive ready even when no receiver remains on `out`. A `defer` runs on either exit path. For applications with deadlines or multiple layers of calls, a `context.Context` provides a similar signal through `ctx.Done()`.

**Predict** · If sending and cancellation are both ready, which branch is guaranteed to win?

<details><summary>Show the reasoning</summary>

Neither. The selection chooses among ready cases. Avoid relying on source order to give cancellation priority. A protocol that needs an exact stopping point must coordinate acceptance with the receiver.

</details>

# 6 · Project — reconcile the manifest
Apply bookings in order, verify an invariant and write a regression test for a cancellation.

## Make the ledger testable
id: ledger_design
minutes: 8
summary: Design a single owner for shared state and test the balance after every event.
concepts: testing, state, invariants

Each request contains an ID and a group size. A positive number books seats. Zero cancels an active booking. A single loop owns the map so that checking the available space and reserving it happen together.

| Event | Active groups | Occupied |
|---|---|---|
| A asks for 3 of 4 seats | A holds 3 | 3 |
| B asks for 2 | A holds 3 | 3 |
| A cancels | Empty | 0 |
| B retries with 2 | B holds 2 | 2 |

Keep the invariant `0 <= used && used <= capacity`. Check that `used` equals the sum of all active sizes. A failed request changes neither the total nor the map. A booking ID can be used again after cancellation.

**Test locally.** In the native kit, add a file named `retry_test.go` to `labs/manifest`. Run `go test ./labs/manifest` from the module root. Tests use the same package as your implementation.

```go
package ferry

import "testing"

func TestRetry(t *testing.T) {
    events := []Request{{"A", 3}, {"B", 2}, {"A", 0}, {"B", 2}}
    if got := Occupied(4, events); got != 2 {
        t.Errorf("occupied = %d, want 2", got)
    }
}
```

**Predict** · What bug could a final balance hide?

<details><summary>Show the reasoning</summary>

A bad reservation and a later cancellation could cancel each other out. Test each prefix separately. For the example the four expected balances are 3, 3, 0 and 2.

</details>

## Catch a duplicate reservation
id: duplicate_check
difficulty: medium
minutes: 3
concepts: maps, state

A has booked two of five seats. A second request for A tries to book one more seat and is rejected. B then books two seats. A cancels. How many seats are occupied now?

### Answer
- 2

### Explanation
The rejected request must leave A’s original size unchanged. Releasing two seats for A leaves only B.

## Go lab · Close the ferry manifest
id: manifest
minutes: 25
difficulty: hard
summary: Implement Occupied and run the Go tests.
concepts: Go, maps, structs, invariants

Apply events in order. Positive size books an inactive nonempty ID if everyone fits. Zero cancels an active booking. A negative size or invalid request is ignored. Return the number of seats occupied after the last event.

Capacity and group sizes range from 0 to 10,000 except for invalid negative sizes. A duplicate active ID must leave the original booking intact. An ID may be reused after cancellation. Try the four-event trace from the previous lesson, then test an empty crossing.

### Hints
- Store the accepted size under each active ID. Use the comma-ok lookup to check membership.
- On cancellation, subtract the stored size and delete the entry.
- Check that the new group fits before inserting its ID. An earlier rejection must not block a later retry.

### Checklist
- I passed the tests in the browser or with `go test ./labs/manifest` in the [native kit](/static/go-lab/ferry.zip).
