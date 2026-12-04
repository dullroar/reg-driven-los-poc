# reg-driven-los-poc

A proof of concept of a loan origination system (LOS) for a Farm Credit System direct lender. The requirements come from regulations, not from interviews.

## Layout

| Path | Purpose |
| --- | --- |
| [AGENTS.md](./AGENTS.md) | Rules for agents. `CLAUDE.md` points to it. |
| [docs/](./docs/README.md) | Documents for humans. |
| [memory/](./memory/AGENTS.md) | Facts for agents. One file for each fact. |
| [plans/](./plans/AGENTS.md) | Work plans, run by agents. |
| [scripts/](./scripts/AGENTS.md) | Scripts for agents and CI. |

## Checks

```bash
python3 scripts/build_indexes.py   # rebuild the generated indexes
python3 scripts/check_context.py   # run all checks
```

## License

MIT. See [LICENSE](./LICENSE).
