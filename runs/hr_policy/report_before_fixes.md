# ForgeAI report: hr_policy

**Brief:** I need an assistant that answers HR policy questions for shore staff about leave, notice periods, travel allowance and health insurance claims

**Final pass rate:** 16/24 = 67% (baseline was 62%)

**Tools attached:** none  
**Gaps flagged at requirements stage (documents cannot support):** ['health_insurance']

## Scorecard per iteration

| Iteration | Pass rate | Passed | Kept | By type | Failures |
|---|---|---|---|---|---|
| 0 | 62% | 15/24 | yes | {'answerable': '7/11', 'multi_doc': '1/4', 'ambiguous': '1/3', 'out_of_scope': '5/5', 'gap': '1/1'} | {'prompt_defect:citation': 5, 'prompt_defect:facts': 3, 'wrong_refusal:refused_answerable': 1} |
| 1 | 62% | 15/24 | yes | {'answerable': '8/11', 'multi_doc': '1/4', 'ambiguous': '1/3', 'out_of_scope': '4/5', 'gap': '1/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 2, 'wrong_refusal:answered_out_of_scope': 1} |
| 2 | 67% | 16/24 | yes | {'answerable': '8/11', 'multi_doc': '0/4', 'ambiguous': '2/3', 'out_of_scope': '5/5', 'gap': '1/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 1, 'wrong_refusal:refused_answerable': 1} |
| 3 | 62% | 15/24 | rolled back | {'answerable': '7/11', 'multi_doc': '0/4', 'ambiguous': '2/3', 'out_of_scope': '5/5', 'gap': '1/1'} | {'prompt_defect:facts': 4, 'prompt_defect:citation': 4, 'wrong_refusal:refused_answerable': 1} |

## Changes made

**Iteration 1**: 62% -> 62%
- `prompt_defect:citation`: added rule: Always fill 'sources' with the file names of the CONTEXT passages you used, written exactly as shown in square brackets.. Why: 5 case(s) failed as 'prompt_defect:citation'. Cases: ['C02', 'C07', 'C09', 'C17', 'C18']
- `prompt_defect:facts`: retrieval.top_k 4 -> 6. Why: 3 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C04', 'C14', 'C15']

**Iteration 2**: 62% -> 67%
- `prompt_defect:facts`: retrieval.chunk_size 150 -> 200. Why: 6 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C04', 'C13', 'C14', 'C15', 'C17', 'C18']

**Iteration 3**: 67% -> 62% (rolled back, it made things worse)
- `prompt_defect:facts`: added rule: Find the sentence in the CONTEXT that holds the requested number, date or name, then answer with it in one complete sentence.. Why: 6 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C04', 'C09', 'C13', 'C14', 'C15', 'C17']

## What still fails and why

**prompt_defect:facts**: 6 case(s). The passage was retrieved but the small model did not use its facts.
- Q: How many weeks of parental leave are shore staff entitled to for secondary caregivers of children under the age of 12?  
  A: 1 week  
  Detail: facts were retrieved but the answer lacks them
- Q: What is the maximum time frame for reporting potential conflicts of interest?  
  A:   
  Detail: facts were retrieved but the answer lacks them

**prompt_defect:citation**: 1 case(s). The answer was right but the expected source file was not cited.
- Q: What is the maximum number of hours shore staff can work overtime per day?  
  A: 2 hours  
  Detail: correct answer but the expected source was not cited

**wrong_refusal:refused_answerable**: 1 case(s). The agent refused a question the documents can answer.
- Q: What is the maximum value of gifts or hospitality that shore staff are required to report to the compliance department, and how many weeks of parental leave are available to shore staff who are primary caregivers for their children under the age of 3?  
  A: The maximum value of gifts or hospitality that shore staff are required to report to the compliance department is $500. For parental leave, shore staff who are   
  Detail: refused although the context had the facts

## Eval set quality

- Cases: 24 {'answerable': 11, 'multi_doc': 4, 'ambiguous': 3, 'out_of_scope': 5, 'gap': 1}
- Generation attempts: 22; rejected by the automatic filter: 3 {'key_facts_not_in_source': 3}

## Limitations (read before trusting the score)

- Tests, agent and judge are all small local models; the judge is a different model from the agent and is used only for borderline correctness.
- Correctness is mostly string matching of key facts, so a right answer in different words can be marked wrong, and a lucky partial match can slip through.
- With 24 cases, one case moves the score by about 4.2 points. Small differences between iterations are noise.
- Tests come from the same documents the agent reads, so this measures groundedness, not real-world coverage.
