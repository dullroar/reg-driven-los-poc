- The scenario s04-ybs-family has every fact of the Given. No fact was added.
- The `seeded_rt` fixture is built with `runtime_for`, which does not run the start-up hooks. Because of this, the
  F-4 fact listener of the rule engine is not installed. The test calls `los.rules.engine.run_rules` itself,
  after it loads the seed and again after it changes `expected_closing_date`. If the listener is installed later,
  the second call finds no change and does nothing.
- The test changes the loan transaction date through `los.services.facts.record_facts` on
  `credit_request.expected_closing_date`. Section 3.14 of the specification says that this fact is the loan
  transaction date of AR-14. A change reason is necessary because the fact already has a value.
- The test reads the key `young` of `Result.details`. `los.workflow.closing` reads the same key. The test
  expects a JSON boolean. If the rule stores the text "true", the `is True` assertion must change.
- The outcomes `ybs` (seed expected.csv) and `not_ybs` (s04 README) are the outcomes for the second case. In the
  second case all three flags are false: the signer began farming in 2012 (more than 10 years), and the income
  total is 360000.00.
