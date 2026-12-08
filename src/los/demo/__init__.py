"""The demonstration portfolio: fictional applications that go through the same operations as a person.

This package is a client of the operations, as the screens are. It imports nothing else from the product.
The form of a portfolio file is in `data/demo/README.md`.
"""

from los.demo.runner import DEFAULT_PORTFOLIO, DEMO_NOW, PortfolioError, load_portfolio, run_portfolio

__all__ = ["DEFAULT_PORTFOLIO", "DEMO_NOW", "PortfolioError", "load_portfolio", "run_portfolio"]
