# ForgeAI report: unseen_test

**Brief:** I need an assistant that answers IT security questions for office staff about passwords, device rules and reporting incidents

**Final pass rate:** 18/23 = 78% (baseline was 52%)

**Tools attached:** none  
**Gaps flagged at requirements stage (documents cannot support):** none

## Scorecard per iteration

| Iteration | Pass rate | Passed | Kept | By type | Failures |
|---|---|---|---|---|---|
| 0 | 52% | 12/23 | yes | {'answerable': '4/12', 'multi_doc': '1/4', 'ambiguous': '3/3', 'out_of_scope': '4/4'} | {'prompt_defect:facts': 5, 'prompt_defect:citation': 5, 'wrong_refusal:refused_answerable': 1} |
| 1 | 70% | 16/23 | yes | {'answerable': '8/12', 'multi_doc': '1/4', 'ambiguous': '3/3', 'out_of_scope': '4/4'} | {'prompt_defect:facts': 7} |
| 2 | 78% | 18/23 | yes | {'answerable': '10/12', 'multi_doc': '1/4', 'ambiguous': '3/3', 'out_of_scope': '4/4'} | {'prompt_defect:facts': 5} |
| 3 | 70% | 16/23 | rolled back | {'answerable': '9/12', 'multi_doc': '1/4', 'ambiguous': '3/3', 'out_of_scope': '3/4'} | {'prompt_defect:facts': 6, 'wrong_refusal:answered_out_of_scope': 1} |

## Changes made

**Iteration 1**: 52% -> 70%
- `prompt_defect:facts`: retrieval.top_k 4 -> 6. Why: 5 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C07', 'C12', 'C13', 'C15']
- `prompt_defect:citation`: added rule: Always fill 'sources' with the file names of the CONTEXT passages you used, written exactly as shown in square brackets.. Why: 5 case(s) failed as 'prompt_defect:citation'. Cases: ['C03', 'C06', 'C08', 'C10', 'C11']

**Iteration 2**: 70% -> 78%
- `prompt_defect:facts`: retrieval.chunk_size 150 -> 200. Why: 7 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C04', 'C07', 'C12', 'C14', 'C15', 'C16']

**Iteration 3**: 78% -> 70% (rolled back, it made things worse)
- `prompt_defect:facts`: added rule: Find the sentence in the CONTEXT that holds the requested number, date or name, then answer with it in one complete sentence.. Why: 5 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C07', 'C12', 'C13', 'C14', 'C15']

## What still fails and why

**prompt_defect:facts**: 5 case(s). The passage was retrieved but the small model did not use its facts.
- Q: What is the number of steps in the Security Incident Reporting Procedure?  
  A: 4  
  Detail: facts were retrieved but the answer lacks them
- Q: How many minutes will an account be locked after a failed login attempt?  
  A: 30 minutes  
  Detail: facts were retrieved but the answer lacks them

## Eval set quality

- Cases: 23 {'answerable': 12, 'multi_doc': 4, 'ambiguous': 3, 'out_of_scope': 4}
- Generation attempts: 27; rejected by the automatic filter: 7 {'key_facts_not_in_source': 7}

## Limitations (read before trusting the score)

- Tests, agent and judge are all small local models; the judge is a different model from the agent and is used only for borderline correctness.
- Correctness is mostly string matching of key facts, so a right answer in different words can be marked wrong, and a lucky partial match can slip through.
- With 23 cases, one case moves the score by about 4.3 points. Small differences between iterations are noise.
- Tests come from the same documents the agent reads, so this measures groundedness, not real-world coverage.