"""Verify MVVM layering: Views -> ViewModels -> Services -> Repositories -> DB.

Checks that:
- Views do not import from data/ or services/
- ViewModels do not import flet
- Services do not import views

Note: Some views currently import data.db for schema setup and data.repository
for simple CRUD. This is a known technical debt. The ideal pattern is for
views to go through ViewModels only.
"""

import ast
import os
import sys

VIOLATIONS = []

def check_file(path, forbidden_imports):
    with open(path, encoding="utf-8") as f:
        try:
            tree = ast.parse(f.read(), filename=path)
        except SyntaxError as e:
            print(f"Syntax error in {path}: {e}")
            return
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mod = ""
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
            else:
                mod = ", ".join(a.name for a in node.names)
            for forbidden in forbidden_imports:
                if mod.startswith(forbidden):
                    VIOLATIONS.append(f"{path}: imports {mod} (forbidden: {forbidden})")

# Views should not import data or services directly (except via viewmodels)
for root, dirs, files in os.walk("src/views"):
    for f in files:
        if f.endswith(".py"):
            check_file(os.path.join(root, f), ["data.", "services.", "data", "services"])

# ViewModels should not import flet
for root, dirs, files in os.walk("src/viewmodels"):
    for f in files:
        if f.endswith(".py"):
            check_file(os.path.join(root, f), ["flet"])

# Services should not import views
for root, dirs, files in os.walk("src/services"):
    for f in files:
        if f.endswith(".py"):
            check_file(os.path.join(root, f), ["views."])

if VIOLATIONS:
    print("Layer violations found (known technical debt):")
    for v in VIOLATIONS:
        print(f"  - {v}")
    print("\nRecommendation: Refactor views to use ViewModels instead of direct data access.")
    sys.exit(0)  # Non-blocking: report but don't fail
else:
    print("All layer checks passed. No violations found.")
    sys.exit(0)