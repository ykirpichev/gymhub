// Each fixture contains the scalar printed by the original and by each
// replacement line, in order. Native Python tests check every combination.
// Cases are versioned independently of drills. Change the ID for a new task.
export const cases = [
  {
    id:"stations", topic:"broadcast", title:"The weather station report",
    task:"Each row belongs to a station. Add that station’s offset to every reading in its row. The report prints the first reading from the second station.",
    source:"import numpy as np\nreadings = np.zeros((2, 2))\noffset = np.array(INPUT)\nPATCH\nprint(report[1, 0])",
    original:"report = readings + offset",
    prediction:"The vector aligns to the columns. Column zero gets 3 in every row.",
    cause:[
      ["The offset varies by column instead of by row.","A vector of length two lines up with the trailing axis. A square input hides the error."],
      ["NumPy adds the two offsets together first.","Elementwise addition has no reduction step. Look at which cells share the same offset."],
      ["Zeros cause NumPy to skip the addition.","Adding a nonzero value to zero gives that value. Try tracing a single column."]
    ],
    patches:[
      ["report = readings + offset[:, None]","Shape (2, 1) gives each row one offset, repeated across columns."],
      ["report = readings + offset[None, :]","Shape (1, 2) still varies across columns."],
      ["report = readings + offset.sum()","Every cell would get the total of both offsets."]
    ],
    tests:[
      ["[3, 8]",[3,8,3,11]],["[4, 4]",[4,4,4,8]],["[0, 0]",[0,0,0,0]],["[-2, 5]",[-2,5,-2,3]]
    ],
    rule:"Use different offsets on a square input so swapping the axes changes the values.",
    hints:["Which offset lines up with column zero?","Which side of the shape gets aligned first?","Give the vector a singleton column axis.","Can you tell a row from a column if all offsets match?"]
  },
  {
    id:"photo", topic:"strides", title:"The disappearing pixel",
    task:"An editor erases a pixel in a thumbnail. The source image must stay unchanged. The last line checks the corresponding source pixel.",
    source:"import numpy as np\nimage = np.array(INPUT)\nPATCH\nthumb[0, 0] = 0\nprint(image[0, 1])",
    original:"thumb = image[:, 1:]",
    prediction:"The first thumbnail pixel shares the second source column, so assigning zero erases the source pixel too.",
    cause:[
      ["The slice and image share storage.","Basic slicing makes a view of the original data buffer."],
      ["NumPy clears the entire image on assignment.","Only the selected cell changes. Check whether that cell has two names."],
      ["The column index starts at one.","Index 1 is the second column. Check which array owns the underlying data."]
    ],
    patches:[
      ["thumb = image[:, 1:].copy()","The slice is copied into a new buffer before editing."],
      ["thumb = image[:, 1:].view()","A second view still points at the same data."],
      ["thumb = np.asarray(image[:, 1:])","With this already compatible ndarray, asarray can reuse the same storage."]
    ],
    tests:[
      ["[[2, 9], [5, 7]]",[0,9,0,0]],["[[5, 0], [1, 8]]",[0,0,0,0]],["[[0, 0], [0, 0]]",[0,0,0,0]],["[[0, 6], [0, 0]]",[0,6,0,0]]
    ],
    rule:"Put a nonzero sentinel in the exact source cell that an accidental write would erase.",
    hints:["Trace thumb[0, 0] back to its original column.","A new array object can point to the same bytes.","Which operation guarantees independent storage?","What value would hide a write of zero?"]
  },
  {
    id:"votes", topic:"indexing", title:"The missing votes",
    task:"Each ID earns one vote per appearance. The tally prints the total number of votes earned by all three candidates.",
    source:"import numpy as np\nids = np.array(INPUT)\nvotes = np.zeros(3, dtype=int)\nPATCH\nprint(votes.sum())",
    original:"votes[ids] += 1",
    prediction:"The two occurrences of ID 1 both write back the value 1. Only two distinct bins increase.",
    cause:[
      ["Repeated indices overwrite buffered increments.","Advanced indexing gathers the old values before the updates are written back."],
      ["Integer arrays discard increments of one.","These are whole-number increments. Check what happens to an ID that appears twice."],
      ["The sum omits the last bin.","sum() includes every bin. The count has already gone wrong when the update finishes."]
    ],
    patches:[
      ["np.add.at(votes, ids, 1)","add.at applies an increment for every occurrence, including repeats."],
      ["votes[np.unique(ids)] += 1","Removing duplicates throws away legitimate repeat votes."],
      ["votes[ids] = 1","Setting a flag counts distinct candidates, not individual votes."]
    ],
    tests:[
      ["[1, 1, 2]",[2,3,2,2]],["[0, 1, 2]",[3,3,3,3]],["[1]",[1,1,1,1]],["[0, 2, 0, 2]",[2,4,2,2]]
    ],
    rule:"Include a repeated ID. A test with unique IDs cannot expose a lost update.",
    hints:["Start with three zero bins. What values are gathered before writing?","Consider two writes to the same address.","Find the operation that accumulates without buffering.","Try making the number of votes differ from the number of occupied bins."]
  },
  {
    id:"teacher", topic:"autograd", title:"The moving teacher",
    task:"A student should learn toward a target computed from its own weight. Treat the target as fixed during backward. The last line prints the weight gradient.",
    source:"import torch\nvalue, gain = INPUT\nw = torch.tensor(value, requires_grad=True)\nPATCH\nloss = (w - target) ** 2\nloss.backward()\nprint(w.grad.item())",
    original:"target = gain * w",
    prediction:"At w = 2 the error is −4. Its derivative is 1 − 3 = −2, so the gradient is 2 × (−4) × (−2) = 16.",
    cause:[
      ["The target sends a gradient back to w.","Both paths reach the same leaf. Only the direct student path should contribute."],
      ["The square has a zero derivative everywhere.","The derivative of the square is twice its input. Look at the derivative of the input too."],
      ["The gradient includes an earlier batch.","This tensor is brand new. Count the paths to w in this single loss."]
    ],
    patches:[
      ["target = (gain * w).detach()","Detach preserves the target value while cutting the path from target back to w."],
      ["target = (gain * w).clone()","Cloning allocates storage but preserves the gradient connection."],
      ["target = gain * w + 0","Adding zero preserves both the value and the unwanted slope."]
    ],
    tests:[
      ["(2., 3.)",[16,-8,16,16]],["(0., 3.)",[0,0,0,0]],["(2., 0.)",[4,4,4,4]],["(-1., 3.)",[-8,4,-8,-8]]
    ],
    rule:"Use a nonzero error and check the gradient. Looking only at the forward loss misses a detached branch.",
    hints:["Differentiate w − 3w before applying the square rule.","Trace every path from w to the loss.","Keep the forward value and cut the target branch.","If the error is zero, both gradients vanish."]
  },
  {
    id:"batches", topic:"accumulation", title:"Yesterday’s gradient",
    task:"Two batches run independent gradient checks on the same weight. Only the second batch should contribute to the printed gradient.",
    source:"import torch\nw = torch.tensor(1., requires_grad=True)\nfirst, second = INPUT\n(w * first).backward()\nPATCH\n(w * second).backward()\nprint(w.grad.item())",
    original:"# prepare the second batch",
    prediction:"The first call stores 5. The second adds −2 to that buffer, leaving 3.",
    cause:[
      ["Backward adds to the existing gradient buffer.","A fresh expression makes a fresh graph, but the leaf’s .grad survives."],
      ["Backward modifies the weight itself.","No optimizer stepped here. Look at the field being printed."],
      ["The first graph is used a second time.","Each multiplication builds a different graph. The shared object is the leaf w."]
    ],
    patches:[
      ["w.grad = None","The next backward starts a fresh gradient on the leaf."],
      ["w.requires_grad_(True)","The leaf is already tracking gradients. Its accumulated value remains."],
      ["w.grad = w.grad.clone()","Copying the old contributions keeps their numerical value."]
    ],
    tests:[
      ["(5., -2.)",[3,-2,3,3]],["(0., 4.)",[4,4,4,4]],["(0., 0.)",[0,0,0,0]],["(-3., 3.)",[0,3,0,0]]
    ],
    rule:"Make the first contribution nonzero. Opposite signs make a stale contribution especially easy to see.",
    hints:["The gradient of w times a constant is that constant.","What lives on the leaf after the first backward?","Clear the gradient between the calls.","Make the first batch leave a visible trace."]
  },
  {
    id:"epoch", topic:"batching", title:"A suspicious epoch loss",
    task:"The last batch can be shorter. The dashboard should report the mean loss per sample across both batches.",
    source:"import torch\na, b = [torch.tensor(x) for x in INPUT]\nPATCH\nprint(metric.item())",
    original:"metric = (a.mean() + b.mean()) / 2",
    prediction:"The batch means are 2 and 8. Giving each batch half the weight produces 5.",
    cause:[
      ["The batches have equal weight despite different sizes.","The short batch contributes as much as the long one. Each of its samples gets extra weight."],
      ["Mean always rounds to an integer.","These are floating-point tensors. Compare the coefficients on individual samples."],
      ["Tensor creation pads both batches to the same length.","These are separate tensors. Neither has been padded."]
    ],
    patches:[
      ["metric = torch.cat([a, b]).mean()","Concatenating gives every sample one vote in the mean."],
      ["metric = (a.sum() + b.sum()) / 2","Two is the number of batches. The denominator should count samples."],
      ["metric = torch.stack([a.mean(), b.mean()]).mean()","Stacking the two means still gives each batch half the weight."]
    ],
    tests:[
      ["[[2., 2., 2.], [8.]]",[5,3.5,7,5]],["[[1., 3.], [5., 7.]]",[4,4,8,4]],["[[3., 3.], [3.]]",[3,3,4.5,3]],["[[0., 0., 0.], [4.]]",[2,1,2,2]]
    ],
    rule:"Use batches with different sizes and different means. Either equality can hide the weighting bug.",
    hints:["Evaluate each mean before adding them.","How much weight does a single example get in each batch?","Combine samples before taking a mean.","Make the batch sizes and the batch means disagree."]
  }
];

export function sourceFor(item,fixture,patch=-1) {
  return item.source.replace("INPUT",item.tests[fixture][0]).replace("PATCH",patch < 0 ? item.original : item.patches[patch][0]);
}
