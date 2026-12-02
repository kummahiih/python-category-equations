"""Run all package doctests and the public README examples."""
import doctest
import importlib
import pkgutil
from pathlib import Path
import category_equations


def main():
    # Keep the interactive documentation namespace available to all modules.
    globs = {name: getattr(category_equations, name)
             for name in category_equations.__all__}
    modules = [category_equations]
    modules.extend(importlib.import_module(info.name)
                   for info in pkgutil.walk_packages(
                       category_equations.__path__, category_equations.__name__ + "."))
    failures = attempted = 0
    for module in modules:
        result = doctest.testmod(module, extraglobs=globs)
        print("{}: {} examples, {} failures".format(
            module.__name__, result.attempted, result.failed))
        failures += result.failed
        attempted += result.attempted

    readme = Path(__file__).with_name("README.md")
    result = doctest.testfile(str(readme), module_relative=False, globs=globs)
    print("README.md: {} examples, {} failures".format(result.attempted, result.failed))
    failures += result.failed
    attempted += result.attempted
    print("Total: {} examples, {} failures".format(attempted, failures))
    return int(bool(failures or not attempted))


if __name__ == "__main__":
    raise SystemExit(main())
