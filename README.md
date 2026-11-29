# ForgeAI: The Agent That Builds Agents

ForgeAI takes a one-paragraph brief and a folder of documents, then builds a working
document-grounded chat agent on its own. It writes the requirements, checks that the
documents can support them, generates the agent definition, creates a test set from the
documents, judges the agent, fixes the failures it finds, and writes an honest report.
Everything runs locally with Ollama (qwen2.5:3b builds and runs agents, llama3.2:3b judges).

Author: Priyanka G

## Pipeline

| Stage | File | What it does |
|---|---|---|
| 1. Intake | intake.py | Reads the brief and documents, asks at most 5 questions (limit enforced in code), writes requirements.json |
| 2. Groundability guard | groundability.py | Checks each requested topic against document chunks using keyword coverage (no LLM opinion). Topics the documents cannot support are listed as known_gaps and added to the refuse list |
| 3. Agent generator | generator.py | Writes agent_def.yaml: system prompt, rules, retrieval settings, tools, output contract. The model proposes tools with a reason, then code verifies there is evidence in the brief or documents |
| 4. Eval generator | evalgen.py | Generates 20+ cases from the documents (answerable, multi-document, ambiguous, out-of-scope, gap). Any case whose key facts are not found in the source text is rejected and counted |
| 5. Judge | judge.py | Rule checks first (key-fact matching, refusal, grounding, citation). A different model (llama3.2) is used only for borderline correctness, one answer at a time |
| 6. Critic-optimizer | critic.py | Classifies each failure by rule, applies one targeted fix, re-runs, and rolls back if the score gets worse. Maximum 3 iterations. Every change is logged |
| 7. Report | report.py | Writes the scorecard per iteration, the changes, what still fails and why |
| 8. Runner | runner.py | Generic chat runner that loads any agent_def.yaml |

Failure categories: retrieval_miss, prompt_defect, hallucination, wrong_refusal.
Prompts used by the factory are in the prompts/ folder. Prompts used to synthesize the demo
documents are in prompts/synth_prompts.json, and the catalogue is made by regen_csv.py.

## Tool registry

csv_lookup, calculator, current_date, open_meteo_weather (tools/ folder). The factory attaches
only tools the brief needs. The HR run attached none, and the ship run attached only csv_lookup.

## How to run

    pip install requests pypdf rank_bm25 pyyaml
    ollama pull qwen2.5:3b
    ollama pull llama3.2:3b
    python forge.py --brief "your brief" --docs your_folder --run runs/your_name --auto
    python runner.py runs/your_name/agent_def.yaml

Leave out --auto to get the interactive intake questions.

## Demo runs (all artifacts are committed in runs/)

Each run folder contains requirements.json, agent_def_v1.yaml, agent_def.yaml (final),
eval_set.json, eval_gen_stats.json, results_iter*.json, iteration_log.json, scorecard.json
and report.md.

| Run | Documents | Tools | Gap flagged | Baseline | Final |
|---|---|---|---|---|---|
| runs/hr_policy | 3 HR text documents | none | health insurance claims | 39% | 65% |
| runs/ship_spares | spares CSV + 2 supplier documents | csv_lookup | customs duty | 36% | 68% |
| runs/unseen_test | 3 IT security text documents | none | none (all topics covered) | 52% | 78% |

HR was re-run after the bug fixes. The earlier HR run (62% to 67%) is kept in
runs/hr_policy/report_before_fixes.md.

The documents are synthetic (generated with the committed prompts). The third run is a brief
the factory had not seen during development, used to check that the pipeline works unattended.

## Bugs found by testing my own factory

The first ship run scored 23% to 50%. Looking at the failures showed that several were
bugs in the factory itself, not only weak model answers. The old report is kept in
runs/ship_spares/report_before_fixes.md.

- Blank answers: the agent kept calling the CSV tool and never wrote a final answer. Fixed in
  runner.py (the last step forbids tools, and there is one forced retry). The judge now reports
  empty answers as their own failure type.
- Ambiguous test questions: the two suppliers have different minimum order values, so some
  questions had two correct answers. The generator prompts now require naming the company.
- Out-of-scope questions arrived as dictionaries. Fixed in evalgen.py.
- Groundability guard: it first missed a missing topic (health insurance) because one shared
  word was enough to count as support. It now scores each chunk separately and needs most
  keywords in one chunk. It also ignores action words (compare, explain) and uses a few
  synonyms (cost and price).

## What still fails (honest limitations)

- Multi-document questions are the weakest area: 0 of 4 in the final HR run, 0 of 3 in the
  final ship run, 1 of 4 in the unseen run. Keyword search plus a 3B model does not combine
  two documents reliably.
- The agent and the judge are small 3B models on a CPU. In most failures the right text was
  retrieved and the model still answered badly.
- Correctness is mostly string matching of key facts, so a correct answer in different words
  can be marked wrong, and a partial match can slip through.
- With about 22 to 24 cases, one case is about 4 points. Small score changes between
  iterations are noise. Several iterations were rolled back because they made things worse.
- Test questions are generated from the same documents the agent reads, so the score
  measures groundedness, not real-world coverage.
- If the model's out-of-scope questions are all filtered out, the generator falls back to
  4 fixed neutral questions (for example, the capital of France).
- The tool check is keyword based. One ship test asked to calculate a total cost, but no
  calculator was attached because the brief never mentioned calculating.
- One ship test question still does not name a supplier, so it remains ambiguous.
- Not done: the stretch goals (prompt tournament, budget enforcement, human checkpoint,
  baseline comparison, regression mode, web UI and hosting).
- The judge checks the refused flag, not the answer text. In a manual test the agent wrote
  "Paris" to a general-knowledge question while setting refused to true. The runner now
  replaces the answer with a standard refusal whenever refused is true. The committed runs
  were made before this fix, so their scores do not reflect it.
- The third (unseen) brief and its documents were written by me after development. It shows
  that the pipeline runs unattended on a new topic, not that it works on every brief.

## Video

See demo_video_link.md.
https://drive.google.com/file/d/1y-VsHYRpwEQOrcnCu0pIfNSFrKe6UVD3/view?usp=sharing
