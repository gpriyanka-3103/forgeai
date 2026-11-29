# ForgeAI report: hr_policy

**Brief:** I need an assistant that answers HR policy questions for shore staff about leave, notice periods, travel allowance and health insurance claims

**Final pass rate:** 15/23 = 65% (baseline was 39%)

**Tools attached:** none  
**Gaps flagged at requirements stage (documents cannot support):** ['health insurance claims']

## Scorecard per iteration

| Iteration | Pass rate | Passed | Kept | By type | Failures |
|---|---|---|---|---|---|
| 0 | 39% | 9/23 | yes | {'answerable': '4/11', 'multi_doc': '0/4', 'ambiguous': '0/3', 'out_of_scope': '4/4', 'gap': '1/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 7, 'wrong_refusal:refused_answerable': 1} |
| 1 | 52% | 12/23 | yes | {'answerable': '6/11', 'multi_doc': '0/4', 'ambiguous': '2/3', 'out_of_scope': '3/4', 'gap': '1/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 4, 'wrong_refusal:answered_out_of_scope': 1} |
| 2 | 65% | 15/23 | yes | {'answerable': '7/11', 'multi_doc': '0/4', 'ambiguous': '3/3', 'out_of_scope': '4/4', 'gap': '1/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 2} |
| 3 | 65% | 15/23 | yes | {'answerable': '7/11', 'multi_doc': '0/4', 'ambiguous': '3/3', 'out_of_scope': '4/4', 'gap': '1/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 2} |

## Changes made

**Iteration 1**: 39% -> 52%
- `prompt_defect:citation`: added rule: Always fill 'sources' with the file names of the CONTEXT passages you used, written exactly as shown in square brackets.. Why: 7 case(s) failed as 'prompt_defect:citation'. Cases: ['C02', 'C05', 'C07', 'C09', 'C16', 'C17', 'C18']
- `prompt_defect:facts`: retrieval.top_k 4 -> 6. Why: 6 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C04', 'C12', 'C13', 'C14', 'C15']

**Iteration 2**: 52% -> 65%
- `prompt_defect:facts`: retrieval.chunk_size 150 -> 200. Why: 6 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C04', 'C12', 'C13', 'C14', 'C15']

**Iteration 3**: 65% -> 65%
- `prompt_defect:facts`: added rule: Find the sentence in the CONTEXT that holds the requested number, date or name, then answer with it in one complete sentence.. Why: 6 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C04', 'C12', 'C13', 'C14', 'C15']

## What still fails and why

**prompt_defect:facts**: 6 case(s). The passage was retrieved but the small model did not use its facts.
- Q: What is the daily travel allowance for Shore staff members who have worked for 7 to 10 years?  
  A: $150 per day  
  Detail: facts were retrieved but the answer lacks them
- Q: How many weeks of parental leave are shore staff entitled to for secondary caregivers of children under the age of 12?  
  A: 1 week  
  Detail: facts were retrieved but the answer lacks them

**prompt_defect:citation**: 2 case(s). The answer was right but the expected source file was not cited.
- Q: What is the maximum allowed overtime work in hours per day for shore staff?  
  A: 2 hours  
  Detail: correct answer but the expected source was not cited
- Q: What is the maximum time frame for reporting a potential conflict of interest to the compliance department?  
  A: 24 hours  
  Detail: correct answer but the expected source was not cited

## Eval set quality

- Cases: 23 {'answerable': 11, 'multi_doc': 4, 'ambiguous': 3, 'out_of_scope': 4, 'gap': 1}
- Generation attempts: 36; rejected by the automatic filter: 17 {'key_facts_not_in_source': 15, 'bad_question': 2}

## Limitations (read before trusting the score)

- Tests, agent and judge are all small local models; the judge is a different model from the agent and is used only for borderline correctness.
- Correctness is mostly string matching of key facts, so a right answer in different words can be marked wrong, and a lucky partial match can slip through.
- With 23 cases, one case moves the score by about 4.3 points. Small differences between iterations are noise.
- Tests come from the same documents the agent reads, so this measures groundedness, not real-world coverage.