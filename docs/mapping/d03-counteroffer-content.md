# D03 combined notice content

For one scoped counteroffer decision, the review projection now carries the
written-notice flag, action-statement presence, creditor and agency name/address
presence, ECOA notice presence, and the fact that stated reasons were included.
It first requires the existing combined-notice check to prove each required
recipient's written send on the exact decision. It then checks the message
content hash, the exact rendered text, the printed ECOA notice, nonempty
creditor and agency fields, and the message's ranked reasons against the
single unchanged recorded decision-reason fact. Each field's opaque receipt
binds the selected sent messages and the reason fact. A missing, ambiguous,
changed or mismatched message or reason withholds these content fields. The
operation does not expose the reason text or the notice body to the reviewer.

The source [12 CFR 1002.9(a)(2) and (b)](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/)
separates the notice contents and the specificity of reasons. The fact that
reason labels were printed does not establish their legal specificity. In the
synthetic example the stated label is “Repayment capacity”; `specific_reasons`
remains unknown. The content fields say an item is present, not that a reviewer
has checked the correctness of the agency, suitability of the stated reason,
receipt, or all legal scope and timing conditions. Application-completion date
and the corresponding notice clock remain held.

`scripts/verify_rdd_d03.py` replays the actual local missing, open, explicitly
declined and accepted counteroffers. With the explicit synthetic March mode,
the declined variant reaches native `ECOA-NOTICE-CONTENT: satisfied`; native
`ECOA-REASONS-SPECIFIC` and `ECOA-NOTICE-TIMING` stay `unable_to_determine`.
Accepted and open counteroffers retain their separate native action and timing
semantics. The common notice is a written send, not proof of delivery or an
inference from the template name. This bounded evidence does not resolve D03
for other borrowers, earlier decisions, changed reason histories or missing
messages.
