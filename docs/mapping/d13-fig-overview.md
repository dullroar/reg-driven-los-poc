# D13 FIG overview selection

Annual draft generation selects `hmda.fig.overview_by_reporting_year` from the
matched LOS release on January 1 of the reporting year. It supports only
`hmda-fig-overview-2026` and `hmda-fig-overview-2027`, with their respective
captured-guide metadata and source-index SHA-256 values. The released local
FIG layout and conditions must also match the sealed baseline. A missing,
changed, or unbound setting, source index, or layout holds output as
`source_unavailable`; unsupported adjacent years remain `unsupported_year`.
Standalone parsing of a local guide remains separate from runtime reporting.

The index identifies captured HTML, but the original HTML bytes are not in
the installed payload. This check binds the source metadata and local layout;
it does not establish complete code-list or content parity with that HTML.
It does not establish reporter eligibility, exemption, submission or regulator
acceptance. `hmda.fig.maximum_denial_reasons` is admitted only to Compliance,
not the LOS projection, and is not bound by this reader.
