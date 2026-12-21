export const evaluation = {title:"Measuring a classifier", lesson:"evaluation_lesson", cards:{
    matrix:{
      title:"Read a confusion matrix", aliases:"actual predicted label classification TP FP TN FN",
      rule:"Find the actual and predicted axes first. Positive or negative describes the prediction. True or false says whether it was correct.",
      trace:"               Predicted\n              +          −\nActual +     12 TP      3 FN\nActual −      4 FP     21 TN",
      pitfall:"The positive row here has 15 actual positives. The positive column has 16 predicted positives. Some tables swap the axes.",
    },
    rates:{
      title:"Sensitivity and specificity", aliases:"true positive negative rate TPR TNR FPR",
      rule:"Condition on the actual class. Sensitivity measures the share of positives caught. Specificity measures the share of negatives correctly rejected.",
      trace:"TP 12   FN 3   FP 4   TN 21\nSensitivity  TP / (TP + FN) = 12/15\nSpecificity  TN / (TN + FP) = 21/25\nFalse alarm rate = 1 − specificity",
      pitfall:"If a class is absent, its rate has a zero denominator. Check the convention for that case.",
    },
    scores:{
      title:"Precision, recall and F1", aliases:"accuracy harmonic mean false positives negatives classification metrics",
      rule:"Precision starts with predicted positives. Recall starts with actual positives. F1 combines the two through their harmonic mean.",
      trace:"TP 12   FN 3   FP 4   TN 21\nPrecision  TP / (TP + FP) = 12/16\nRecall     TP / (TP + FN) = 12/15\nF1         2TP / (2TP + FP + FN) = 24/31\nAccuracy   (TP + TN) / total = 33/40",
      pitfall:"F1 ignores true negatives. Keep full precision until the final rounding step.",
    },
    counts:{
      title:"Class balance", aliases:"imbalance rare class prevalence proportion",
      rule:"Compare counts within each class as well as across the dataset. Prevalence is the fraction of examples that are actually positive.",
      trace:"Batch         50 examples\nPositives      5\nNegatives     45\nPrevalence     5 / 50 = 10%",
      pitfall:"A single percentage can conceal which group contributed most errors. Name its denominator.",
    },
    threshold:{
      title:"Scores and thresholds", aliases:"ranking cutoffs probability classifier",
      rule:"A model can produce a score for each item. A threshold converts scores to decisions. Keep the scores and the decisions separate.",
      trace:"Score        .90   .65   .30\nCutoff .70    +     −     −\nCutoff .50    +     +     −",
      pitfall:"A threshold only makes sense once you know which direction means more positive and how ties are handled.",
    },
    roc:{
      title:"ROC, AUC and averaging", aliases:"multiclass macro micro F1 curve ranking",
      rule:"ROC plots true positive rate against false positive rate as the cutoff changes. AUC measures how often a positive ranks above a negative, with half credit for ties.",
      trace:"Positive scores   .8, .4\nNegative scores   .6, .2\nWinning pairs     3 of 4 → AUC .75",
      pitfall:"Macro averaging gives each class equal weight. Micro averaging pools the counts before computing the metric.",
    },
    splits:{
      title:"What is being estimated?", aliases:"dataset split model selection evaluation",
      rule:"Model parameters are learned from data. Hyperparameters control choices such as depth. A performance estimate summarizes results on a specified population.",
      trace:"Parameter        fitted coefficient\nHyperparameter   regularization strength\nMetric           mean absolute error",
      pitfall:"Record which examples influenced each decision. Repeated measurements from the same person may be related.",
    },
    folds:{
      title:"Cross-validation", aliases:"kfold k fold validation train split test set holdout",
      rule:"Rotate the validation portion within development data. Compare settings using held-out fold scores. Reserve a separate test set for the final estimate.",
      trace:"Fold       A       B       C\nRun 1     check   train   train\nRun 2     train   check   train\nRun 3     train   train   check",
      pitfall:"Fit preprocessing on each training portion. Fitting it once on all rows lets validation information leak in.",
    },
  }};
