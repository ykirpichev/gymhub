import {course} from "./refresher-course.js";

export default course("Rattle", [
  ["1 · Read a contract", [
    {exercises: "dock_contract caller_check removal_spec space_left", lesson: "dock_contract",
      title: "The two sides of a contract",
      rule: "A verified caller establishes requires. The function establishes ensures on return. Totality also rules out panic and requires termination under the scheduling assumptions.",
      trace: "used ≤ capacity\nfree + used ≡ capacity",
      pitfall: "A precondition adds no runtime check for a bad input."},
  ]],
  ["2 · Make arithmetic safe", [
    {exercises: "byte_math choose_load first_overflow saturating_arrival", lesson: "byte_math",
      title: "Check the available space first",
      rule: "An AnTT sum of natural numbers can exceed 255. Every addition in the byte implementation must fit.",
      trace: "stock = 250 → room = 5\noffer = 6 → return 255",
      pitfall: "Taking a minimum after computing the sum can be too late."},
    {exercises: "trip_math count_trips", lesson: "trip_math",
      title: "Round up without a large numerator",
      rule: "Divide by a positive width. A partial load takes one more trip.",
      trace: "13 / 5 = 2, remainder 3 → 3 trips",
      pitfall: "The usual rounded-up numerator can overflow even when the answer fits."},
  ]],
  ["3 · Record a state change", [
    {exercises: "dock_borrow permit_check receipt_spec dequeue", lesson: "dock_borrow",
      title: "Before and after a borrow",
      rule: "Read a shared value through .now in a contract. Relate .old and .new for exclusive access. Consume a linear permit once per path.",
      trace: "stock.old = 20, order = 7\nstock.new = 13",
      pitfall: "A receipt read after a write may report the wrong snapshot."},
  ]],
  ["4 · Verify a dock controller", [
    {exercises: "admission_policy refusal_check admit_batch", lesson: "admission_policy",
      title: "Safety and the acceptance policy",
      rule: "Specify the largest batch that fits and account for every accepted crate in the new inventory.",
      trace: "used = 6, capacity = 10, offer = 8\naccepted = 4, final use = 10",
      pitfall: "An always-closed dock also meets a capacity bound."},
    {exercises: "native_proof addition_goal evidence_check", lesson: "native_proof",
      title: "Read the evidence",
      rule: "Run and Submit both check the Rattle proof before executing cases. An open goal can need more reasoning or indicate a real counterexample.",
      trace: "stock < 255 → stock + 1 < 256",
      pitfall: "Running examples with --unproved skips the contract proof."},
  ]],
]);
