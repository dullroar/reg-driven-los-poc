"""The services: each one is a user action that joins several process modules.

The screens and the acceptance tests call services. They never call the fact store or the engines directly.
Each service takes `rt` and `by=` (the acting user ID) and ends with `run_rules` when it changed facts.
"""
