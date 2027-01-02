# Training tasks

Sixty small Rails exercises for post-training, written from public Rails docs.
None of them comes from the benchmark, and none is training data until
training is separately approved.

The 27B's main gap on the benchmark is fixes that pass the tests without using
the Rails API the task is about, which the benchmark scores at 0.1. These tasks
score the same way, so a working hand-rolled fix is worth less than the Rails
way.

## Areas

Five tasks in each of twelve areas, picked from the Rails guides as a whole
rather than from what the benchmark covers.

| Area | Tasks |
|---|---|
| Validations | `decimal-invoice-line`, `project-slug-uniqueness`, `reservation-dates`, `signup-email-format`, `terms-acceptance` |
| Attributes | `contact-email-normalization`, `legacy-email-alias`, `post-tags-json`, `ticket-priority-default`, `user-settings-store` |
| Enums | `account-two-states`, `payment-status-enum`, `shirt-size-codes`, `task-state-enum`, `ticket-urgency-order` |
| Nested forms and autosave | `order-billing-address`, `order-line-autosave`, `profile-update-only`, `route-nested-stops`, `survey-question-limit` |
| Associations | `article-tags-through`, `category-restrict-delete`, `latest-reply-has-one`, `post-comment-count`, `task-touches-project` |
| Record security and lifecycle | `invite-secure-token`, `password-reset-token`, `patient-encrypted-field`, `product-sku-readonly`, `user-secure-password` |
| Querying | `batched-export`, `book-list-preload`, `price-upsert`, `status-counts`, `unassigned-tickets` |
| Dates and times | `billing-next-month`, `elapsed-time-words`, `invoices-for-month`, `local-day-window`, `monday-week-range` |
| Active Job | `bulk-enqueue-emails`, `cleanup-job-discard`, `payment-job-give-up`, `report-job-queue`, `sync-job-retry` |
| Active Support helpers | `archivable-concern`, `exporter-columns-setting`, `invoice-customer-delegate`, `names-to-sentence`, `request-current-user` |
| Caching, instrumentation and errors | `checkout-instrumentation`, `price-widget-fallback`, `prices-fetch-multi`, `product-card-cache-key`, `rates-cache-fetch` |
| Transactions and bulk writes | `article-view-counter`, `contacts-insert-skip`, `doc-optimistic-lock`, `newsletter-create-or-find`, `wallet-transfer-transaction` |

## Splits

[`splits.json`](splits.json) fixes 40 training, 10 validation and 10 sealed
tasks, with at most one validation and one sealed task per area. Training uses
only the training tasks; validation is for choosing settings; sealed tasks are
scored only to check whether what the model learned carries over to tasks it
never saw. Never train or tune on them.

## Task format

Each folder in `tasks/` holds:

- `request.md`: what the user asks for. It never names the API to use.
- `starter.rb`: the broken code the model starts from.
- `reference.rb`: the Rails way. Full credit.
- `handrolled.rb`: works, but skips the intended API. Partial credit.
- `broken.rb`: a plausible fix that is wrong. No credit.
- `behaviour_test.rb`: does the code work?
- `api_check_test.rb`: did it use the intended Rails API? Where Rails can say
  what is declared (validators, enum types, association and nested-attribute
  options), the check asks Rails. Otherwise it records the methods the answer
  actually calls while the behaviour tests run
  ([`lib/answer_calls.rb`](lib/answer_calls.rb)), so calls in comments,
  strings or code that never runs don't count. Where Rails offers more than
  one right way, each is accepted.
- `setup.rb`: the in-memory schema and the answer under test, shared by both tests.
- `provenance.json`: area, sources, and which files may become training input,
  target or rejected answer.
- `attacks/` (some tasks): answers written by reviewers to get credit they
  shouldn't, each with its expected credit on the first line. They stay in
  the check so fixed holes stay fixed. They are never training data.

Credit is 0 if the behaviour tests fail, 0.1 if they pass but the API check
fails, and 1 otherwise. `local-day-window` has no single API to require, so it
has no API check and gives 1 for passing.

## Check the tasks

```sh
bash training/check-tasks.sh              # all tasks
bash training/check-tasks.sh reservation-dates
```

It runs in a pinned Ruby 3.4 / Rails 8.1.3 image and fails if any answer
scores differently from its role: reference 1, hand-rolled 0.1, starter and
broken 0, and each attack what its first line says.

An API check proves that the intended API ran, not that it did the work: an
answer that does the job by hand and also makes a pointless call to the right
method still gets full credit. Watch for that in sampled answers before
trusting the reward for reinforcement learning.

## Run the tasks as an agent

`bin/build-bench` turns the tasks into a lemans bench in `training/bench/`
(ignored by git), so a model works on them the way it works on the benchmark:
the same miniswen agent, model transport and limits (90 minutes, 400 steps,
300 s per command). The agent gets the request and a small project whose
`app.rb` holds the starter code. It never sees the tests or the API check:
lemans uploads them only to grade `app.rb`, with the same credit as above.

On the baseline VM, after `baseline/serve-qwen.sh`:

```sh
bash training/run-bench.sh proof                       # oracle 1.0 and no-op 0 on every task
QWEN=qwen3.5-27b bash training/run-bench.sh heldout    # validation + sealed, 3 attempts each
```

## App tasks

The tasks above are each one file. The benchmark's are changes to whole
Rails apps, so `app-tasks/` holds 67 harder ones, each a change to one of four
apps with their own test suites:

- [Toolshed](apps/toolshed), a makerspace's tool lending (members, tools,
  categories, loans, a mailer and a nightly job), 16 tasks.
- [Crumb](apps/crumb), a Paris bakery's orders: a JSON API for its mobile
  app, HTML admin pages, a mailer and an SMS job, 19 tasks.
- [Mender](apps/mender), a chain of physiotherapy clinics: bookings, clinical
  notes, invoices and insurance claims, with a patient-app API and staff
  pages, 16 tasks. About ten times the size of the first two.
- [Gazette](apps/gazette), a local newspaper: the website, the newsroom, a
  reader-app API, a wire import and a morning briefing, 16 tasks. About the
  size of Mender.

A fix usually touches several files: a migration, a model, a controller, a
view, a mailer, a job.

Each folder in `app-tasks/` holds:

- `request.md`: what the user asks for.
- `task.json`: which app it runs on, its area and a title.
- `reference/`, `handrolled/`, `broken/`: answers, as the files they add or
  change in the app. Scored 1, 0.1 and 0, like the one-file tasks; the
  untouched app scores 0.
- `tests/behaviour_test.rb`: hidden tests, run with `bin/rails test`.
- `tests/api_check_test.rb`: did the answer use the intended Rails API? It
  asks Rails where it can, and otherwise reads `AnswerCalls.names`, the
  methods the answer's changed files called while the hidden tests ran.

[`bin/grade-app`](bin/grade-app) grades an answer. The app's own suite must
still pass and the hidden tests must pass, or the credit is 0; the API check
then decides 1 or 0.1.

```sh
bash training/check-app-tasks.sh             # every answer scores as its role expects
bash training/check-app-tasks.sh --schema    # first regenerate db/schema.rb for answers that add migrations
```

[`app-splits.json`](app-splits.json) fixes 21 training, 7 validation and 7
sealed app tasks on Toolshed and Crumb, with at most one task per area in each
held-out set. The apps share one `Gemfile.lock`, so one image runs them all.

Its `test` split is every Mender and Gazette task. No other split uses those
apps, so they check whether training carries over to a larger codebase the
model has never seen, which validation (same apps as training) can't. Half
are "novel", about a Rails API no training material uses; the other half are
"transfer", asking again for an API a train task teaches
([`test-targets.json`](test-targets.json) says which). The rules for using
them, fixed before the first run, are in [`TEST-RULES.md`](TEST-RULES.md):
never train or tune on them, run them once before training and once for the
final model, and count a win only when the whole 95% range is above 0.

```sh
ruby training/bin/check-test-overlap    # groups match the data, no near-copied requests, test files unchanged
```

`bin/build-bench` adds them to the agentic bench, where the agent gets the
whole app in `/app`. Before grading, the harness puts back the app's own
tests (the `test/` folders the app has, and `test_helper.rb`), so an answer
can't pass by editing them.

```sh
QWEN=qwen3.5-27b bash training/run-bench.sh apps    # train, validation and sealed app tasks
QWEN=qwen3.5-27b bash training/run-bench.sh test    # the test split, 3 attempts each
```

Every stage also writes `health.txt` with
[`bin/attempt-health`](bin/attempt-health): for each model and app, the share
of attempts with a reply cut off at the output-token cap (usually a thinking
loop), that hit the step or time limit, or that changed nothing, plus median
steps and output tokens. Credit alone hid that RL round 3 had started looping.

When the base model has a run of the same stage, it also writes `compare.txt`
with [`bin/compare-runs`](bin/compare-runs): both models' scores on their
shared tasks and a 95% range for the difference, from a paired bootstrap over
tasks and attempts, split into novel and transfer on the test split. On
validation, RL round 3 beat the base model by +0.30 (+0.10 to +0.49) and still
gained nothing on the official benchmark, which is why validation doesn't get
the last word.

```sh
ruby training/bin/compare-runs runs/bench-qwen3.5-27b-test runs/bench-qwen3.5-27b-rl4-test
```

## SFT: train on the model's own successes

The first training stage is rejection sampling: the model attempts the train
tasks, the tests and the API check pick out its full-credit attempts, and a
LoRA learns from those transcripts. No other model writes the data, and no
benchmark prompt, grader, reference answer or run log goes near it.

1. **Collect.** `run-bench.sh train` runs every train task (one-file and app)
   6 times with sampling unseeded (`SAMPLING_SEED=none`), so the attempts differ.
2. **Build.** [`sft/build_dataset.py`](sft/build_dataset.py) keeps attempts
   with reward 1.0, at most 4 per task (the fewest steps), as chat transcripts.
   It refuses held-out tasks.
3. **Train.** [`sft/train.py`](sft/train.py) trains a rank-32 LoRA on every
   linear layer of the language model, loss on the assistant turns only
   (reasoning, text and bash calls). It fits a 32K-token transcript on one
   A100 80GB beside the bf16 weights by checkpointing layers, MLP chunks and
   loss chunks, and moving saved activations to CPU. It checkpoints every 2
   steps and resumes, for spot VMs.
4. **Merge.** [`sft/merge.py`](sft/merge.py) folds the adapter into full
   weights that vLLM serves like the base model.

On the GPU VM, [`sft/run.sh`](sft/run.sh) does steps 2 to 4 and is safe to
rerun after a preemption. Then serve and evaluate:

```sh
bash training/run-bench.sh train                        # step 1, with SAMPLING_SEED=none when serving
bash training/sft/run.sh                                # build, train, merge
QWEN=qwen3.5-27b-sft bash baseline/serve-qwen.sh
QWEN=qwen3.5-27b-sft bash training/run-bench.sh validation
```

First run (Qwen3.5-27B, 123 transcripts from 36 of 61 train tasks, 2 epochs,
30 steps on one spot A100): training loss fell from 0.13 to 0.09, but the
validation stage didn't move. Both models fully solved 23 of 51 attempts
(mean credit 0.494 each), on the same serving setup and seed. The model
already writes these transcripts, so there is little left to learn from
them. Most held-out misses score 0.1: the tests pass but the answer skips the
intended Rails API, and training only on successes never shows that contrast.

## DPO: prefer the full-credit attempt over the near miss

The second stage shows the model that contrast. For each train task where the
collected attempts include both a full-credit one and a miss, a pair puts
them side by side, and DPO raises the probability of the full-credit
transcript relative to the miss, measured against the untrained model so
nothing else drifts.

1. **Pairs.** [`dpo/build_pairs.py`](dpo/build_pairs.py) uses the same train
   collection as SFT: at most 6 pairs per task, misses at 0.1 first (the
   commonest held-out mistake), spread so one transcript doesn't fill every
   pair. Held-out tasks and unscored attempts are refused.
2. **Train.** [`dpo/train.py`](dpo/train.py) reuses the SFT LoRA and memory
   tricks. The reference model is the base with the LoRA off, scored once.
   Each pair's two transcripts are backpropagated one at a time, so a 30K-token
   pair fits on one A100.
3. **Merge** as for SFT.

```sh
bash training/dpo/run.sh                                # pairs, train, merge
QWEN=qwen3.5-27b-dpo bash baseline/serve-qwen.sh
QWEN=qwen3.5-27b-dpo bash training/run-bench.sh validation
```

First run (Qwen3.5-27B, 125 pairs from 24 train tasks, beta 0.1, 1 epoch, 32
steps of 4 pairs, about 2.3 hours on one spot A100): by the end the model
ranked the full-credit attempt above the miss in most pairs. On validation it
fully solved 27 of 51 attempts against 23 for the base model (mean credit
0.569 against 0.494, zero-credit attempts 4 against 6, pass@3 unchanged at
10/17), on the same serving setup and seed. The gain is concentrated in three
tasks that went from one full-credit attempt or none to two or three; one task
lost one. With 51 attempts that is a promising but not yet conclusive margin.

### Rounds: learn from the model's own current mistakes

Round 1 learned from the base model's attempts. Once trained, the model makes
different mistakes, so each later round collects fresh attempts from the
previous round's model on the train tasks (sampling unseeded, so the six
attempts differ), builds pairs from those, and trains starting from that model,
which is also the reference.

```sh
QWEN=qwen3.5-27b-dpo SAMPLING_SEED=none bash baseline/serve-qwen.sh
QWEN=qwen3.5-27b-dpo bash training/run-bench.sh train   # round 1 model's attempts
ROUND=2 bash training/dpo/run.sh                        # -> qwen3.5-27b-dpo2
```

On a spot VM, [`drive-spot.sh`](drive-spot.sh) runs each step from the laptop
and restarts it after preemptions: `MODE=collect V=dpo`, then
`MODE=train V=dpo2`, then `MODE=eval V=dpo2`.

Round 2 (139 pairs from 24 train tasks; the round-1 model fully solved 163 of
366 train attempts, 37 of 61 tasks at least once):

| Validation, 51 attempts | Base  | SFT   | DPO 1 | DPO 2 |
|-------------------------|-------|-------|-------|-------|
| Fully solved            | 23    | 23    | 27    | 29    |
| Mean credit             | 0.494 | 0.494 | 0.569 | 0.602 |
| Zero-credit attempts    | 6     | 6     | 4     | 5     |
| Tasks solved at least once (pass@3) | 10/17 | 9/17 | 10/17 | 13/17 |

The new part is breadth: three tasks no earlier model ever solved
(`borrow-rate-limit`, `category-delete-guard`, `order-status-enum`) now get
full credit at least once. Against that, `archivable-concern` fell from 3/3
under round 1 to 0/3, and `billing-next-month` from 2/3 to 1/3, so part of
round 1's gain did not carry over. Four tasks are still never solved. With 17
tasks and 3 attempts each, the trend is encouraging but the margin over round
1 is small.

Round 3 (115 pairs from 21 train tasks; the round-2 model fully solved 184 of
366 train attempts, 41 of 61 tasks at least once, against 163 and 37 for round
1):

| Validation, 51 attempts | Base  | DPO 1 | DPO 2 | DPO 3 |
|-------------------------|-------|-------|-------|-------|
| Fully solved            | 23    | 27    | 29    | 30    |
| Mean credit             | 0.494 | 0.569 | 0.602 | 0.624 |
| Zero-credit attempts    | 6     | 4     | 5     | 3     |
| Tasks solved at least once (pass@3) | 10/17 | 10/17 | 13/17 | 13/17 |

Each round still adds a little, but less each time: +4, +2, then +1 fully
solved. Which tasks get solved keeps shifting. Round 3 newly solves
`pickup-sms-retry` and `tool-search-like` once each and `order-status-enum`
every time, but loses the single wins round 2 had on `borrow-rate-limit` and
`category-delete-guard`. `terms-acceptance` has never been solved. By the end of
round 3's training the chosen-over-rejected margin was far larger than in
earlier rounds (+5 to +9 against about +2), a sign it is fitting its own
pairs closely rather than learning something broader. Another round of the
same recipe is unlikely to move the score much; the next gain probably needs
more or different train tasks rather than more rounds on the same 61.

Rounds 4 and 5 ran back to back with
[`rounds-spot.sh`](rounds-spot.sh) (`START=4 BEST=30`), which collects, trains
and evaluates each round on the spot VM and stops at the first round that does
not fully solve more validation attempts than the best before it. Round 4
learned from 144 pairs across 26 train tasks (the round-3 model fully solved
191 of 366 train attempts, 43 of 61 tasks at least once). Round 5 learned from
122 pairs across 22 tasks (the round-4 model: 207 of 366, still 43 of 61).

| Validation, 51 attempts | Base  | DPO 1 | DPO 2 | DPO 3 | DPO 4 | DPO 5 |
|-------------------------|-------|-------|-------|-------|-------|-------|
| Fully solved            | 23    | 27    | 29    | 30    | 34    | 33    |
| Mean credit             | 0.494 | 0.569 | 0.602 | 0.624 | 0.690 | 0.675 |
| Zero-credit attempts    | 6     | 4     | 5     | 3     | 5     | 4     |
| Tasks solved at least once (pass@3) | 10/17 | 10/17 | 13/17 | 13/17 | 14/17 | 14/17 |

Round 4 broke the shrinking-gains pattern above with +4, so the prediction
after round 3 was too early. Round 5 then dipped by one attempt, which stopped
the loop. Round 4 (`qwen3.5-27b-dpo4`) is the best model so far. The round-4
gain comes from tasks that were already partly solved now passing more often:
`archivable-concern` is back to 3/3, `stock-feed-upsert` reaches 3/3 for the
first time, and `borrow-rate-limit` goes to 2/3. One point is within the noise
of 17 tasks × 3 attempts, so round 5 is a plateau rather than a real decline.
On the train tasks the number of tasks solved at least once stayed at 43 of 61
from round 3 to round 5, while the number of attempts fully solved kept rising
(191, then 207). The model is getting more reliable on tasks it can already do,
not learning to do new ones. `terms-acceptance` is still never solved.
Further gains likely need more or harder train tasks, or a different training
signal, rather than more rounds of the same recipe.

## RL: push towards attempts that scored above their task's average

DPO only ever compares two attempts. The RL stage
([`rl/build_groups.py`](rl/build_groups.py), [`rl/train.py`](rl/train.py),
[`rl/run.sh`](rl/run.sh)) uses all six attempts the model made at each train
task. Each attempt gets a score for how much better it did than the
other attempts at the same task: its reward (1, 0.1 or 0) minus the task's
average reward. Training makes the attempts above the average more likely and
the ones below it less likely, in proportion to that score. This is the group
baseline from GRPO, without dividing by the spread. Dividing by the spread
would push as hard on a 0.1-versus-0 gap as on full credit versus a miss.
Each attempt's ratio is measured per token over the whole attempt, as in GSPO,
and an attempt stops pushing once the model has moved it 10% away from where
it started. Training takes one step per task, LR 1e-4 and one pass. Tasks
where every attempt got the same reward teach nothing and are skipped.

Round 1 started from DPO round 4 and reused its train attempts: 150 attempts
across 25 tasks, 134 after dropping those over 32,768 tokens. Round 2 learned
from round 1's own attempts: 126 attempts across 21 tasks, 118 kept. Both rounds ran
with `STAGE=rl FROM=dpo4 START=1 BEST=34 SKIP_COLLECT=1 bash
training/rounds-spot.sh`. Training took about 80 minutes for round 1 and 60
for round 2.

| Validation, 51 attempts | Base  | DPO 4 | DPO 5 | RL 1  | RL 2  | RL 3  |
|-------------------------|-------|-------|-------|-------|-------|-------|
| Fully solved            | 23    | 34    | 33    | 37    | 36    | 40    |
| Mean credit             | 0.494 | 0.690 | 0.675 | 0.743 | 0.722 | 0.790 |
| Zero-credit attempts    | 6     | 5     | 4     | 5     | 7     | 8     |
| Tasks solved at least once (pass@3) | 10/17 | 14/17 | 14/17 | 15/17 | 15/17 | 16/17 |

RL round 1 (`qwen3.5-27b-rl`) is the best model so far. Compared with DPO 4 it
gains on `order-status-enum` (3/3), `product-sku-readonly` (2/3) and
`tool-search-like` (2/3), and loses one on `stock-feed-upsert`. On the train
tasks it fully solved 232 of 366 attempts, up from DPO 4's 207. It also solved
46 of 61 tasks at least once, up from 43, the first rise in that number since
DPO round 3. Round 2 scored one attempt lower, which stopped the loop. As with
DPO round 5, one attempt is within the noise of 17 tasks × 3 attempts. Which
tasks it solves still shifts from round to round: round 2 reaches 3/3 on
`category-delete-guard` and `product-sku-readonly` but drops to 1/3 on
`archivable-concern`. `terms-acceptance` and `pickup-sms-retry` are not solved
by either RL round.

### Round 3: more attempts per task

Six attempts per task left most train tasks with nothing to learn from: when
all six score the same, the task is skipped. Round 3 went back to RL round 1
and had it make 16 attempts at every train task instead
(`STAGE=rl FROM=rl START=3 BEST=37 ATTEMPTS=16 bash training/rounds-spot.sh`;
the extra ten per task topped up round 1's existing six). With 16 attempts, 31
tasks had attempts that scored differently, up from 25, giving 496 attempts,
473 after dropping those over 32,768 tokens. That is four times round 2's data.
Training took about three and a half hours. The budget ran out at step 18 of 31;
the run stopped, and later resumed from the step-18 checkpoint with
`MODE=train V=rl3 bash training/drive-spot.sh`.

RL round 3 (`qwen3.5-27b-rl3`) is the new best model: 40 of 51 validation
attempts fully solved and 16 of 17 tasks solved at least once. Compared with RL
round 1 it reaches 3/3 on `borrow-rate-limit`, `category-delete-guard` and
`stock-feed-upsert`, and solves `terms-acceptance` (2/3) for the first time in
any round. It drops to 1/3 on `order-status-enum` and 2/3 on `post-tags-json`.
It also has more zero-credit attempts (8, up from 5), so its misses are more
often total misses. Some of its attempts run much longer: `pickup-sms-retry`,
still unsolved, and `product-sku-readonly` average over 130 steps and 5 million
tokens per attempt, against under 50 steps for round 1. Three train tasks
(`checkout-form-object`, `order-optimistic-lock`, `payment-job-give-up`) were
not solved in any of the 16 attempts, so RL cannot learn them; that needs new
tasks or hints.

### Changes since round 3

Rounds 1 to 3 left long attempts out of training, and RL round 3 then ran much
longer than the untrained model on the benchmark. From round 4 on:

- **Long attempts count as failures.** An attempt over 32,768 tokens that
  scored below its task's average is cut there and its last 8,192 tokens
  (`TAIL_TOKENS`) are made less likely
  ([`rl/window.py`](rl/window.py)). One that scored at or above it is still
  dropped.
- **Length costs reward.** Full credit loses up to 0.1 for taking more steps
  than the task's median full-credit attempt (`LENGTH_PENALTY`), and any other
  attempt that hit a limit or the output-token cap loses 0.1 (`LOOP_PENALTY`).
  Both also count on tasks where every attempt passed or every one failed.
- **Looping fails the round.** `rounds-spot.sh` stops when a model loops in 5
  points more of its validation attempts than the untrained model, or takes
  over 1.5 times its median steps (`bin/attempt-health --against`).
- **Evaluations use a fresh seed per request.** They sent seed 42 every time
  before, so repeat attempts were not independent. Rerun the untrained model
  before comparing; the scores on this page used the old setting. Move its
  `runs/bench-qwen3.5-27b-validation` on the VM aside first: a rerun resumes
  what's there and would keep the old attempts.
- **`FROM=base`** starts a round from the untrained model.

The sizes of these penalties and limits are first guesses, not tuned values.

Each training round's adapter is uploaded from the VM to a private Hugging
Face repo by [`push-adapter.sh`](push-adapter.sh), so the models survive the VM.
