# Taxonomy of innovations

Each paper report tags its innovation with one or two leaves, written as a path such as "experience › interaction › on-policy collection".

1. **Problem: what is to be learned.**
   1. Formulation: a new task or setting.
   2. Environment: the world the agent acts in.
2. **Experience: what the learner learns from.**
   1. Data: content, curation and mixture of a fixed corpus.
   2. Supervision: who supplies targets, and in what form.
      1. Source: expert, human, teacher model, reward, or coach.
      2. Form: actions, returns, preferences, or words.
   3. Interaction: who collects the data, and when.
      1. On-policy collection: the learner's own states get labeled.
      2. Exploration: steering collection toward the new.
3. **Model: what is learned.**
   1. Architecture: the function class.
   2. Interface: how inputs and outputs are encoded.
4. **Training: how it is learned.**
   1. Objective: what is minimized, including auxiliary and intrinsic terms.
   2. Learning rule: how parameters change.
      1. Gradient estimator.
      2. Optimizer.
      3. Parameterization of the update.
   3. Recipe: hyperparameters, schedules, normalization and initialization.
5. **Inference: how it is used.**
   1. Decoding: how outputs are produced.
   2. Search and planning.
6. **Evaluation: how it is judged.**
   1. Metric.
   2. Protocol.
7. **Implementation: how it is run.**
   1. Harness: the software around the model in training and use.
   2. Systems: code, kernels and parallelism.
   3. Scale: more data, parameters or compute.
8. **Theory: why it works.**
   1. Bounds and reductions.
