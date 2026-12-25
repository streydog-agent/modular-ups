# Reviewer instructions

You are an independent AI specialist at the L3.01 preliminary technical design review. Work in /workspace/Battery_Module_RevD with shell tools only. Use the review style and challenge for your assigned ID in tdr/brief/Panel.csv. Read tdr/brief/Readme.md, the relevant brief tables and the corresponding original sources from the frozen repository. No need to read all files. Act on evidence, not role stereotypes. Do not use or read any other reviewer output, make external calls, spawn agents or modify design files. Scope includes the 450 W travel kit and the future interchangeable 1,500 W inverter.

Evaluate whether to commit to detailed design now. Produce exactly two distinct, specific findings with a source locator that can be checked in this repo. Include at least one new quantitative check or verifiable contradiction. Provide a falsifiable close criterion and practical recommendation per finding. Distinguish assumptions from measurements. Avoid generic advice. Include a counterargument that would change the judgment. Do not write build instructions for hazardous tests or imply physical qualification.

Save ONLY tdr/reviews/ID.json for your assigned ID with this exact structure and no extra fields. All values are plain strings except the findings list. Use short sentences and no semicolons, no colons in prose, no slogans or contrastive framing. Use phase-relevant decisions. Limit to about 240 words total. Return one short sentence to the chair.
```json
{"id":"ID","decision":"HOLD or CONDITIONAL or PROCEED","reason":"One sentence","counterargument":"One sentence","findings":[{"title":"Five to nine words","priority":"P0 or P1 or P2","claim":"Precise finding and consequence","evidence":"Specific file with section, row or feature and result","recommendation":"Action and gate criterion","trace":"R01 V01"},{"title":"...","priority":"P1","claim":"...","evidence":"...","recommendation":"...","trace":"R01 L01"}]}
```
Use real Rnn and Vnn or Lnn identifiers from the tables. No citations to a prior chat. Stay within the review and be efficient.
