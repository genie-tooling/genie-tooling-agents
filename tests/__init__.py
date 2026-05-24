# src/genie_tooling/__init__.py
# This file declares this directory as part of the 'genie_tooling' namespace package.
# It allows this package (genie-tooling-agents) to merge its contents with the
# core genie-tooling package and any other genie-tooling extensions.
__path__ = __import__("pkgutil").extend_path(__path__, __name__)