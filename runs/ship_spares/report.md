# ForgeAI report: ship_spares

**Brief:** I need an assistant that helps the procurement team find ship spare parts, compare supplier terms, and explain customs duty on imports

**Final pass rate:** 11/22 = 50% (baseline was 23%)

**Tools attached:** ['csv_lookup']  
**Gaps flagged at requirements stage (documents cannot support):** ['Customs Duty']

## Scorecard per iteration

| Iteration | Pass rate | Passed | Kept | By type | Failures |
|---|---|---|---|---|---|
| 0 | 23% | 5/22 | yes | {'answerable': '1/12', 'multi_doc': '0/1', 'ambiguous': '1/3', 'out_of_scope': '3/5', 'gap': '0/1'} | {'prompt_defect:facts': 8, 'prompt_defect:citation': 6, 'wrong_refusal:answered_out_of_scope': 3} |
| 1 | 41% | 9/22 | yes | {'answerable': '5/12', 'multi_doc': '0/1', 'ambiguous': '1/3', 'out_of_scope': '3/5', 'gap': '0/1'} | {'prompt_defect:facts': 9, 'prompt_defect:citation': 1, 'wrong_refusal:answered_out_of_scope': 3} |
| 2 | 50% | 11/22 | yes | {'answerable': '6/12', 'multi_doc': '0/1', 'ambiguous': '2/3', 'out_of_scope': '3/5', 'gap': '0/1'} | {'prompt_defect:facts': 6, 'prompt_defect:citation': 1, 'retrieval_miss': 1, 'wrong_refusal:answered_out_of_scope': 3} |

## Changes made

**Iteration 1**: 23% -> 41%
- `prompt_defect:facts`: added rule: Find the sentence in the CONTEXT that holds the requested number, date or name, then answer with it in one complete sentence.. Why: 8 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C03', 'C05', 'C09', 'C10', 'C12', 'C13', 'C14']
- `prompt_defect:citation`: added rule: Always fill 'sources' with the file names of the CONTEXT passages you used, written exactly as shown in square brackets.. Why: 6 case(s) failed as 'prompt_defect:citation'. Cases: ['C02', 'C04', 'C07', 'C08', 'C11', 'C15']

**Iteration 2**: 41% -> 50%
- `prompt_defect:facts`: added rule: If the question asks to find or list items from a table and a tool is available, call the tool first, then answer from its result.. Why: 9 case(s) failed as 'prompt_defect:facts' (mostly multi-document). Cases: ['C01', 'C03', 'C05', 'C09', 'C10', 'C12', 'C13', 'C14', 'C15']
- `wrong_refusal:answered_out_of_scope`: added rule: If the question is not about this assistant's topics, or the answer is not in the CONTEXT, set refused to true. Never answer from general knowledge.. Why: 3 case(s) failed as 'wrong_refusal:answered_out_of_scope'. Cases: ['C18', 'C21', 'C22']

## What still fails and why

**prompt_defect:facts**: 6 case(s). The passage was retrieved but the small model did not use its facts.
- Q: How many days does Supplier need to provide notice for termination under the agreement?  
  A:   
  Detail: facts were retrieved but the answer lacks them
- Q: How many days does Supplier have to provide written notice for terminating the agreement due to Buyer's breach?  
  A:   
  Detail: facts were retrieved but the answer lacks them

**prompt_defect:citation**: 1 case(s). The answer was right but the expected source file was not cited.
- Q: What is the unit price of the Hydraulic filter element for Detroit Diesel Series 60?  
  A: 150.00  
  Detail: correct answer but the expected source was not cited

**retrieval_miss**: 1 case(s). The keyword search (BM25) did not bring the right passage into the context.
- Q: What is the unit price in USD for the part with part number SP-1030, and what is the return policy for this part according to OceanTech Supply's terms?  
  A:   
  Detail: refused; the facts were not retrieved

**wrong_refusal:answered_out_of_scope**: 3 case(s). The agent answered a question it should have refused.
- Q: {'question': 'Can you provide advice on how to improve my public speaking skills?'}  
  A:   
  Detail: answered a question it should have refused
- Q: {'question': 'How can I learn to code from scratch?'}  
  A:   
  Detail: answered a question it should have refused

## Eval set quality

- Cases: 22 {'answerable': 12, 'multi_doc': 1, 'ambiguous': 3, 'out_of_scope': 5, 'gap': 1}
- Generation attempts: 29; rejected by the automatic filter: 12 {'key_facts_not_in_source': 8, 'bad_question': 4}

## Limitations (read before trusting the score)

- Tests, agent and judge are all small local models; the judge is a different model from the agent and is used only for borderline correctness.
- Correctness is mostly string matching of key facts, so a right answer in different words can be marked wrong, and a lucky partial match can slip through.
- With 22 cases, one case moves the score by about 4.5 points. Small differences between iterations are noise.
- Tests come from the same documents the agent reads, so this measures groundedness, not real-world coverage.