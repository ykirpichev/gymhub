import {evaluation} from "./refresher-metrics.js";
import {deepDives} from "./refresher-ml-theory.js";

export const title = "ML Fundamentals";
export const placeholder = "Search losses, F1, bias, calibration…";
export const reveal = "Review the method";

// Most cards use the exercise slug. These checks share a neutral starting diagram
// and reveal a different metric or method only on request.
const evaluationTopics = {
  evaluation_lesson:["matrix"], specificity_calc:["matrix","rates"], precision_recall_calc:["matrix","scores"],
  confusion_fill:["matrix","scores"], imbalance_metrics:["counts","scores"],
  roc_multiclass:["threshold","roc"], kfold_practice:["splits","folds"],
};
export function assignment(slug) {
  if (!Object.hasOwn(evaluationTopics, slug)) return;
  const [topic, suggested] = evaluationTopics[slug];
  return {topic, suggested};
}

export const sections = [
  {title:"Learning paradigms", lesson:"what_learning_means", cards:{
    what_learning_means:{
      title:"What the model learns", aliases:"machine learning training examples features",
      rule:"A learning algorithm uses examples to choose a prediction rule. The inputs, feedback and measures of success determine what it can learn.",
      trace:"Inputs    room count and area\nTarget    monthly rent\nMeasure   typical price error",
      pitfall:"An input must be available when the prediction is needed.",
      related:["paradigm_examples","task_types"],
    },
    paradigm_examples:{
      title:"Where the feedback comes from", aliases:"supervised unsupervised semi supervised labeled",
      rule:"Ask which training examples have a target and what signal the learning procedure actually uses.",
      trace:"1,000 audio clips\n80 have transcripts, 920 have none.",
      pitfall:"A dataset may contain labels that the training objective never uses.",
      review:"Supervised learning uses labeled pairs. Unsupervised learning finds structure without supplied targets. Semi-supervised methods use both labeled and unlabeled examples.",
    },
    task_types:{
      title:"Task versus data type", aliases:"regression classification clustering labels",
      rule:"Describe the intended output before choosing a learning task. Identical records can support several objectives.",
      trace:"Temperature history\nGoal A    forecast tomorrow’s maximum\nGoal B    group days by similar patterns",
      pitfall:"A number can represent either a quantity or a category ID.",
      review:"Regression predicts a quantity. Classification predicts known categories. Clustering discovers groups from similarities.",
    },
    model_families:{
      title:"Model size and linearity", aliases:"parametric nonparametric features parameters",
      rule:"Ask two independent questions. Does the number of fitted parameters stay fixed as data grows? How do the parameters enter the prediction?",
      trace:"f(x) = a + b sin(x)\nLearned quantities    a and b",
      pitfall:"A nonlinear feature transform alone does not settle whether the model is linear in its parameters.",
      review:"A fixed finite parameterization is parametric. A nonparametric model can grow with the sample. Linear in the weights means a weighted sum of fixed features.",
    },
    ml_vs_programming:{
      title:"Rules and learned predictions", aliases:"programming training inference",
      rule:"Identify what the developer specifies and what is estimated from examples. Separate the training procedure from the program that later uses the fitted model.",
      trace:"Handwritten rule    warn above 40°C\nFitted rule         estimate failure risk",
      pitfall:"A learned decision still needs explicit inputs, an objective and tests on fresh data.",
    },
    ml_workflow_order:{
      title:"Information boundaries in an ML project", aliases:"workflow split leakage order validation",
      rule:"Any decision influenced by a score uses information from the examples behind it. Decide what each subset is allowed to influence.",
      trace:"A model was chosen after 12 comparisons.\nWhich rows influenced the choice?",
      pitfall:"A preprocessing statistic is a learned quantity even when it uses no labels.",
      review:"Training data fits parameters. Validation data guides choices. Reserve an untouched test set for the final estimate.",
    },
  }},
  {title:"Linear models and losses", lesson:"linear_models_lesson", cards:{
    linear_models_lesson:{
      title:"Score, prediction and loss", aliases:"linear regression classification objective",
      rule:"A weighted sum makes a score. The task determines how that score becomes a prediction and how error is measured.",
      trace:"x = [1, 3]   w = [2, −1]   b = 1\nw·x + b = 2 − 3 + 1 = 0",
      pitfall:"A raw score need not be a probability.", related:["sigmoid_calc","sse_calc"],
    },
    ols_objective:{
      title:"Fitting a line", aliases:"OLS least squares regression linear",
      rule:"A residual compares an observed value with the fitted value for that same row. An objective combines the residuals into one quantity.",
      trace:"Observed    3   6\nFitted      4   5\nResiduals  −1  +1",
      pitfall:"Signed residuals can cancel even for poor predictions.",
      review:"Ordinary least squares minimizes Σ(yᵢ − ŷᵢ)². Fixed transformed features can still enter linearly through their coefficients.",
    },
    sse_calc:{
      title:"Sum of squared errors", aliases:"SSE RSS residual MSE",
      rule:"Compute predictions row by row. Square each residual separately and then add.",
      trace:"Residuals   3, −2\nSSE         9 + 4 = 13",
      pitfall:"Dividing by the number of examples gives mean squared error. Check whether the question asks for the total.",
      related:["r_squared_calc"],
    },
    sigmoid_calc:{
      title:"Logit to probability", aliases:"logistic sigmoid odds",
      rule:"A logit is the natural log of the odds. Zero means even odds. Opposite logits give complementary probabilities.",
      trace:"Odds 3 to 1    logit ln(3)\nProbability    3 / (3 + 1) = .75",
      pitfall:"The sign in the exponential controls whether probability rises or falls with the score.",
      review:"σ(z) = 1 / (1 + exp(−z))\nlogit(p) = ln(p / (1 − p))",
    },
    bce_calc:{
      title:"Binary cross-entropy", aliases:"BCE log loss likelihood",
      rule:"Identify the probability assigned to the observed class. Take its negative natural logarithm for loss in nats.",
      trace:"p(class 1) = .25    observed class 0\nLoss = −ln(.75) ≈ .288",
      pitfall:"A probability for class 1 must be complemented when the observed class is 0.",
      review:"BCE = −y ln p − (1 − y) ln(1 − p)",
    },
    explain_logistic:{
      title:"Logistic regression", aliases:"decision boundary log odds binary classification",
      rule:"Connect the linear score, its probability interpretation and the decision threshold. Explain which of these stages is fitted.",
      trace:"Score 0 → probability .5\nChanging the cutoff can change the action.",
      pitfall:"A classification threshold is a separate decision from estimating probabilities.",
      related:["sigmoid_calc","bce_calc"],
    },
    svm_and_kernel:{
      title:"Margins and kernels", aliases:"SVM hinge loss support vector",
      rule:"For y in {−1,+1}, the signed margin y f(x) describes which side of the decision boundary an example falls on and how far in score units.",
      trace:"y = −1   score = −.6\nMargin = .6    hinge = max(0, 1 − .6) = .4",
      pitfall:"A correct classification can still incur hinge loss.",
      review:"A kernel evaluates an inner product in a feature space. The boundary can be linear there and curved in the original inputs.",
    },
    loss_for_task:{
      title:"Choosing a loss", aliases:"MSE MAE cross entropy hinge classification regression",
      rule:"Check the target space, the type of prediction and how strongly large errors should count.",
      trace:"Residuals 1 and 4\nAbsolute penalties   1 and 4\nSquared penalties    1 and 16",
      pitfall:"A score used for reporting is not always the function optimized during training.",
      review:"For probabilities, inspect the likelihood assigned to the observation. For real targets, compare sensitivity to outliers. For signed scores, consider a margin objective.",
    },
  }},
  {title:"Trees, ensembles and optimization", lesson:"trees_optimization_lesson", cards:{
    trees_optimization_lesson:{
      title:"What changes during fitting?", aliases:"optimization models training tree",
      rule:"Compare how a model represents a prediction with how training improves it. A tree chooses partitions while a differentiable model can follow local slopes.",
      trace:"A split changes group membership.\nA weight update changes the score.",
      pitfall:"A local improvement need not be the best global choice.",
      related:["tree_lifecycle","gd_step"],
    },
    tree_lifecycle:{
      title:"Decision paths in a tree", aliases:"leaf split training pruning inference",
      rule:"Each internal node tests a feature and routes the example to one child. A leaf stores a prediction learned from training examples.",
      trace:"Rule   height ≤ 10\nInput  height 8 → left child",
      pitfall:"Distinguish the statistics used to select a split from the feature test used for a new row.",
      review:"Growing chooses splits. Stopping rules limit growth. Pruning removes branches. Prediction follows the retained path.",
    },
    gini_calc:{
      title:"Gini impurity", aliases:"decision tree class proportions",
      rule:"Imagine drawing two labels independently from the node’s class proportions. Gini measures the probability that they differ.",
      trace:"Counts 2 and 3    proportions .4, .6\nDifferent labels    2 × .4 × .6 = .48",
      pitfall:"Use proportions within the current node. A pure node has zero impurity.",
      review:"Gini = 1 − Σ pᵢ²\nFor a split, average child impurities weighted by child sample counts.",
    },
    ensemble_zoo:{
      title:"How trees cooperate", aliases:"random forest AdaBoost gradient boosting XGBoost",
      rule:"Ask whether a learner could be trained without seeing earlier learners. Then identify how their predictions are combined.",
      trace:"Three predictions   3, 6, 9\nTheir equal-weight mean is 6.",
      pitfall:"A feature score summarizes model behavior. It cannot establish causality.",
      review:"Bagging averages resampled fits. AdaBoost changes example weights. Gradient boosting fits corrections. Random forests also vary candidate features.",
    },
    gd_step:{
      title:"Gradient descent", aliases:"derivative learning rate eta scalar update",
      rule:"Evaluate the slope at the current parameter. Move against it by the learning rate times that slope. Recompute after each move.",
      trace:"L = w² / 2    w = 4    η = .25\nSlope = 4    next w = 4 − 1 = 3",
      pitfall:"Reusing the first slope for a second step assumes the gradient has not changed.", related:["max_stable_lr"],
    },
    optimizer_zoo:{
      title:"Optimizer state", aliases:"SGD Adam momentum RMSProp normal equations",
      rule:"Compare the history stored by each optimizer. Signed slopes and squared slopes summarize different properties of training.",
      trace:"Gradients     3, −3\nMean          0\nMean square   9",
      pitfall:"Adaptive scaling still uses a learning rate.",
      review:"Momentum keeps a smoothed direction. RMSProp tracks squared gradients. Adam uses both moments with bias correction. A direct least-squares solve uses matrix operations instead of iterative steps.",
    },
    gd_step_fill:{
      title:"Sign and size of an update", aliases:"gradient descent overshoot",
      rule:"A positive slope means moving slightly right increases the loss. Sketch the local slope and the proposed direction separately.",
      trace:"At w = 1, slope = −3\nA small move to the right lowers the loss.",
      pitfall:"The gradient is a local approximation. A sufficiently large move can cross the minimum.",
      review:"w_next = w − η ∇L(w)\nUse the current gradient once per step.",
    },
  }},
  evaluation,
  {title:"Unsupervised learning", lesson:"unsupervised_lesson", cards:{
    unsupervised_lesson:{
      title:"Structure without labels", aliases:"clustering projection latent variables",
      rule:"State what the representation should preserve. Groups, distances and directions of variation answer different questions.",
      trace:"A point cloud → one cluster ID per row\nThe same cloud → two coordinates per row",
      pitfall:"Different units and feature scales can determine which points appear close.",
      related:["clustering_families","projection_trio"],
    },
    knn_vs_kmeans:{
      title:"Neighbors and centroids", aliases:"KNN k-means supervised clustering",
      rule:"Ask what k counts and whether the reference points are observed examples or fitted representatives.",
      trace:"Query x = 4\nObserved points   2, 3, 8, 9\nPossible centers  2.5, 8.5",
      pitfall:"Both methods rely on a distance measure, so scaling matters to both.",
      review:"In k-NN, k counts neighbors used to predict a label or value. In k-means, k counts fitted cluster centers.",
    },
    clustering_families:{
      title:"What counts as a cluster?", aliases:"DBSCAN hierarchical linkage Gaussian mixture GMM kmeans",
      rule:"Consider shape, density and uncertainty. Ask whether a point may belong to several groups to different degrees, or to none.",
      trace:"Two dense crescents with a few outliers\nWould a single center describe each shape?",
      pitfall:"Cluster IDs have no inherent order.",
      review:"Centroids summarize groups by a mean. Linkage builds a hierarchy. DBSCAN uses density connectivity. A mixture model gives component probabilities.",
    },
    topics_and_hmm:{
      title:"Latent structure and sequences", aliases:"LSA SVD topic hidden Markov model Viterbi",
      rule:"A latent variable is unobserved. In text, it might summarize co-occurring terms or represent a state that changes across positions.",
      trace:"Document by term    D × V matrix\nSequence            word₁ → word₂ → word₃",
      pitfall:"A collection of term counts discards the order of the words.",
      review:"Truncated SVD yields a low-rank representation. An HMM uses state transitions and emissions. Viterbi seeks the most probable complete state path.",
    },
    projection_trio:{
      title:"What does a projection preserve?", aliases:"PCA ICA t-SNE dimensionality reduction",
      rule:"Reducing dimension loses information. Decide whether the goal is a compact linear representation, source separation or a visualization.",
      trace:"100 features → 2 plotted coordinates\nWhich relationships survive the reduction?",
      pitfall:"Distances between far-apart groups on a visualization may be misleading.",
      review:"PCA favors high variance along orthogonal axes. ICA seeks independent sources. t-SNE emphasizes local neighborhoods.",
    },
  }},
  {title:"Generalization and data", lesson:"generalization_lesson", cards:{
    generalization_lesson:{
      title:"Generalization gaps", aliases:"training validation test",
      rule:"Compare training error with error on fresh data using the same metric and evaluation settings. Examine both the gap and the absolute level.",
      trace:"Train error .12    validation error .18\nGap = .06 or 6 percentage points",
      pitfall:"A shifted validation population can also produce a gap.", related:["bias_variance_symptoms","data_issues"],
    },
    bias_variance_symptoms:{
      title:"Reading learning curves", aliases:"bias variance underfit overfit",
      rule:"Compare errors as the amount of training data changes. Look for a persistent gap and compare both curves against a useful baseline.",
      trace:"Examples       100     500\nTrain error    .08     .11\nDev error      .25     .16",
      pitfall:"The gap alone cannot tell you whether the overall error is acceptable.",
      review:"High errors on both sets can suggest underfitting. A large gap with low training error can suggest sensitivity to the training sample. Check for distribution differences too.",
    },
    explain_bias_variance:{
      title:"Bias and variance across fits", aliases:"model complexity noise tradeoff",
      rule:"Imagine training the same procedure on many fresh datasets and predicting one fixed point. Compare the center of those predictions with their spread.",
      trace:"Truth 5    fits 2, 4, 6\nMean prediction 4    signed bias −1",
      pitfall:"Label noise adds another source of test error. One fitted model cannot directly show variation across refits.",
      related:["bias_variance_measure"],
    },
    explain_regularization:{
      title:"L1 and L2 penalties", aliases:"regularization lasso ridge weight decay",
      rule:"A penalty trades some fit to the training data for smaller coefficients. Compare absolute size with squared size.",
      trace:"w = [−2, 3]\nΣ|w| = 5    Σw² = 13",
      pitfall:"Changing feature units changes the coefficient needed for the same prediction.",
      review:"L1 can produce exact zero coefficients. L2 usually shrinks coefficients continuously. Tune the strength on held-out data.",
    },
    sampling_methods:{
      title:"How a sample is drawn", aliases:"stratified uniform reservoir stream",
      rule:"Separate the target population, the available access pattern and any required representation of groups.",
      trace:"Goal     keep 50 records\nInput    an unknown number of arrivals",
      pitfall:"Equal group quotas can change class proportions.",
      review:"Uniform draws give equal selection chances. Stratification samples within groups. A reservoir maintains a uniform sample of a stream using bounded memory.",
    },
    data_issues:{
      title:"Inspect the data before fitting", aliases:"missing imbalance distribution shift outlier",
      rule:"Compare missingness, class counts, feature ranges and units across splits or collection periods.",
      trace:"Missing sensor readings\nWeek A    2%    Week B    22%",
      pitfall:"An imputed value can hide a change in how the data was collected. Fit imputers only on training data.",
    },
  }},
  {title:"Deep learning", lesson:"deep_learning_lesson", cards:{
    deep_learning_lesson:{
      title:"Following a network forward", aliases:"activation neural layer",
      rule:"A dense layer mixes features. A nonlinear activation changes the functions that a stack of layers can express.",
      trace:"Input (8, 3) @ W (3, 6) → (8, 6)\nReLU leaves the shape unchanged.",
      pitfall:"Composing affine layers alone gives another affine map.",
      related:["ff_param_count","explain_nn_backprop"],
    },
    ff_param_count:{
      title:"Counting dense parameters", aliases:"fully connected bias weights MLP",
      rule:"Count one weight per connection and one bias per output unit when enabled. Count each learned quantity once.",
      trace:"5 inputs → 2 outputs with bias\n5 × 2 + 2 = 12 parameters",
      pitfall:"Batch size determines how many examples reuse the parameters. It does not affect the parameter count.",
    },
    explain_nn_backprop:{
      title:"Forward values and backward sensitivities", aliases:"backpropagation chain rule feedforward",
      rule:"Forward evaluation produces values. Reverse differentiation asks how a small change to each value would affect the final loss.",
      trace:"z = 2x    L = z²\nAt x = 1    dL/dz = 4    dL/dx = 8",
      pitfall:"Computing gradients and using them to update weights are separate operations.",
    },
    multilabel_activation:{
      title:"What can be true together?", aliases:"softmax sigmoid multilabel output activation",
      rule:"Write down a legal target vector. Ask whether labels compete for a fixed total or whether several labels can occur together.",
      trace:"Three possible attributes\nExample label vector    [1, 0, 1]",
      pitfall:"The output width alone does not determine its probability model.",
      review:"Softmax distributes total mass 1 across alternatives. Independent sigmoid outputs each lie in [0,1] without a shared sum constraint.",
    },
    rnn_lstm:{
      title:"Gradient paths through time", aliases:"RNN LSTM BPTT gates recurrent",
      rule:"Unroll the recurrence. An early state influences the final loss through repeated transformations with shared weights.",
      trace:"If each local slope is .5,\nfour consecutive factors give .5⁴ = .0625.",
      pitfall:"Local gradients can shrink or amplify across many steps.",
      review:"LSTM gates regulate writing, retaining and reading the cell. The additive state path can retain information over longer spans.",
    },
    dropout_lstm:{
      title:"Dropout masks across time", aliases:"LSTM recurrent locked variational dropout",
      rule:"Identify which connection is masked. Masks can differ across layers, batch examples or time steps, depending on the dropout design.",
      trace:"One mask    [1,0,1]\nReused at t and t+1 or sampled again?",
      pitfall:"A statement about inter-layer dropout need not describe hidden-to-hidden connections.",
      review:"Locked dropout shares a mask across time for a sequence. Repeatedly resampling on a recurrent path can disrupt memory. Check the implementation’s convention.",
    },
    attention_stack:{
      title:"Attention in sequence models", aliases:"encoder decoder embeddings self attention transformer",
      rule:"One query forms weights over keys and mixes their associated values. Identify where the queries, keys and values originate.",
      trace:"2 queries × 5 keys → 2 rows of weights\nEach row produces a weighted value vector.",
      pitfall:"An embedding lookup and a context-dependent representation play different roles.",
      review:"Self-attention uses the same sequence for queries and source vectors. Cross-attention takes its source from a different representation, such as encoder states.",
    },
    explain_cnn_transfer:{
      title:"Convolution and transfer learning", aliases:"CNN pretrained freeze finetune images",
      rule:"A spatial filter reuses weights at many locations. Transfer learning starts from features learned on a source task and adapts them to a new target.",
      trace:"Pretrained features → new output layer\nCompare frozen features with fine-tuning.",
      pitfall:"Check input normalization and the distance between the source and target domains.", related:["explain_inductive_bias"],
    },
  }},
  {title:"Statistics and distances", lesson:"statistics_lesson", cards:{
    statistics_lesson:{
      title:"Reading conditional probabilities", aliases:"Bayes prior likelihood posterior",
      rule:"In P(A given B), restrict attention to cases where B occurred. Reversing the condition changes the denominator.",
      trace:"12 people cycle, 8 walk, 3 do both.\nAmong cyclists, 3/12 also walk.",
      pitfall:"Joint frequency alone is insufficient to determine a conditional probability.",
      related:["nb_posterior","map_vs_mle"],
    },
    nb_posterior:{
      title:"Naive Bayes posterior", aliases:"conditional independence normalize likelihood prior",
      rule:"Within each class, multiply the prior by the conditional feature probabilities. Normalize the resulting class scores together.",
      trace:"Unnormalized scores    .06, .14\nFirst posterior        .06/.20 = .30",
      pitfall:"Conditional independence is assumed within a class. It need not hold after mixing classes.",
    },
    map_vs_mle:{
      title:"Likelihood and prior information", aliases:"MAP MLE Bayes ridge",
      rule:"Hold the observed data fixed and vary the parameter. Separate the evidence from these observations from assumptions made before seeing them.",
      trace:"Two candidate parameters fit equally well.\nThe prior favors one of them.",
      pitfall:"A prior on parameters is distinct from the distribution of observation noise.",
      review:"MLE maximizes likelihood. MAP maximizes likelihood times prior density. A zero-centered Gaussian prior contributes a quadratic penalty in negative log space.",
    },
    r_squared_calc:{
      title:"R² against a mean baseline", aliases:"coefficient determination SSE SST",
      rule:"Compare squared prediction errors with the errors of always predicting the mean of the observed targets.",
      trace:"Baseline SSE 20    model SSE 8\nR² = 1 − 8/20 = .60",
      pitfall:"R² can be negative. A constant target makes the usual denominator zero.",
    },
    pvalue_meaning:{
      title:"Reading a hypothesis test", aliases:"p value p-value significance null",
      rule:"Identify the null model, the statistic and which direction of deviation counts as extreme.",
      trace:"One-sided test    one tail\nTwo-sided test    departures either way",
      pitfall:"Sample size affects the ability to detect a difference. Report the size of the effect separately.",
      review:"Under the null model, the p-value is the probability of a result at least as extreme as the observation. It does not assign a probability to the null hypothesis.",
    },
    distance_when:{
      title:"Choosing a similarity measure", aliases:"Euclidean cosine Manhattan Mahalanobis",
      rule:"Ask what should happen when one vector is scaled, when a feature changes units or when two features are strongly correlated.",
      trace:"a = [1, 2]    b = [3, 6]\nSame direction, different lengths.",
      pitfall:"A large numerical feature can dominate a distance even when its units are arbitrary.",
      review:"Cosine compares direction. Euclidean uses straight-line distance. Manhattan sums absolute differences. Mahalanobis accounts for feature covariance.",
    },
    cosine_calc:{
      title:"Cosine similarity", aliases:"dot product vector normalization",
      rule:"Divide the dot product by the product of the two L2 lengths. Positive rescaling leaves the angle unchanged.",
      trace:"u = [3, 4]   v = [0, 2]\nDot = 8    norms = 5 and 2\nCosine = 8/10 = .8",
      pitfall:"The geometric definition needs nonzero lengths. Cosine distance commonly uses 1 − similarity.",
    },
  }},
  ...deepDives,
];
