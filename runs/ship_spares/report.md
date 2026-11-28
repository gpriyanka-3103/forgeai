# ForgeAI report: ship_spares

**Brief:** I need an assistant that helps the procurement team find ship spare parts, compare supplier terms, and explain customs duty on imports

**Final pass rate:** 15/22 = 68% (baseline was 36%)

**Tools attached:** ['csv_lookup']  
**Gaps flagged at requirements stage (documents cannot support):** ['customs duty']

## Scorecard per iteration

| Iteration | Pass rate | Passed | Kept | By type | Failures |
|---|---|---|---|---|---|
| 0 | 36% | 8/22 | yes | {'answerable': '2/12', 'multi_doc': '0/3', 'ambiguous': '1/2', 'out_of_scope': '4/4', 'gap': '1/1'} | {'prompt_defect:citation': 9, 'prompt_defect:facts': 5} |
| 1 | 68% | 15/22 | yes | {'answerable': '8/12', 'multi_doc': '0/3', 'ambiguous': '2/2', 'out_of_scope': '4/4', 'gap': '1/1'} | {'prompt_defect:citation': 3, 'prompt_defect:facts': 4} |
| 2 | 55% | 12/22 | rolled back | {'answerable': '6/12', 'multi_doc': '0/3', 'ambiguous': '2/2', 'out_of_scope': '3/4', 'gap': '1/1'} | {'prompt_defect:facts': 7, 'prompt_defect:citation': 2, 'prompt_defect:empty_answer': 1} |
| 3 | 59% | 13/22 | rolled back | {'answerable': '6/12', 'multi_doc': '0/3', 'ambiguous': '2/2', 'out_of_scope': '4/4', 'gap': '1/1'} | {'prompt_defect:citation': 5, 'prompt_defect:facts': 4} |

## Changes made

**Iteration 1**: 36% -> 68%
- `prompt_defect:citation`: added rule: Always fill 'sources' with the file names of the CONTEXT passages you used, written exactly as shown in square brackets.. Why: 9 case(s) failed as 'prompt_defect:citation'. Cases: ['C01', 'C02', 'C04', 'C05', 'C06', 'C09', 'C11', 'C12', 'C16']
- `prompt_defect:facts`: retrieval.top_k 4 -> 6. Why: 5 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C08', 'C10', 'C13', 'C14', 'C15']

**Iteration 2**: 68% -> 55% (rolled back, it made things worse)
- `prompt_defect:facts`: retrieval.chunk_size 150 -> 200. Why: 4 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C10', 'C13', 'C14', 'C15']

**Iteration 3**: 68% -> 59% (rolled back, it made things worse)
- `prompt_defect:facts`: added rule: Find the sentence in the CONTEXT that holds the requested number, date or name, then answer with it in one complete sentence.. Why: 4 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C10', 'C13', 'C14', 'C15']

## What still fails and why

**prompt_defect:citation**: 3 case(s). The answer was right but the expected source file was not cited.
- Q: How many days does Supplier need to provide notice for termination under the agreement?  
  A: 30 days and 14 days  
  Detail: correct answer but the expected source was not cited
- Q: What is the percentage discount for parts sold outside the warranty period in the oceantech terms document?  
  A: 10%  
  Detail: correct answer but the expected source was not cited

**prompt_defect:facts**: 4 case(s). The passage was retrieved but the small model did not use its facts.
- Q: What is the minimum order value for the supplier?  
  A: The minimum order value for the supplier is $500.  
  Detail: facts were retrieved but the answer lacks them
- Q: Calculate the total cost for a customer to purchase the Vacuum breaker valve (SP-1007) and the Sealing ring (SP-1008) from OceanTech Supply, considering the unit prices and stock availability from the spares_catalogue.csv document.  
  A: 109.50  
  Detail: facts were retrieved but the answer lacks them

## Eval set quality

- Cases: 22 {'answerable': 12, 'multi_doc': 3, 'ambiguous': 2, 'out_of_scope': 4, 'gap': 1}
- Generation attempts: 28; rejected by the automatic filter: 10 {'key_facts_not_in_source': 9, 'bad_or_duplicate_rewrite': 1}

## Limitations (read before trusting the score)

- Tests, agent and judge are all small local models; the judge is a different model from the agent and is used only for borderline correctness.
- Correctness is mostly string matching of key facts, so a right answer in different words can be marked wrong, and a lucky partial match can slip through.
- With 22 cases, one case moves the score by about 4.5 points. Small differences between iterations are noise.
- Tests come from the same documents the agent reads, so this measures groundedness, not real-world coverage.