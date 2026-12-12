"""Verify MVVM layering: Views -> ViewModels -> Services -> Repositories -> DB.

Checks that:
- Views do not import data.repository (direct SQL/data access for any
  operation). Views may open a connection (data.db) and call the service
  gate, which is the single place that decides access (guide 5.1).
- ViewModels do not import flet
- Services do not import views

This check is BLOCKING (exit 1 on violations) per the combined guide
Section 5.1: every protected operation must go through the service gate.
Known debt: some ViewModels still read via the repository for display
data (user/skill lists); protected writes go through services.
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

# Views must not touch the repository directly; services are the gate.
for root, dirs, files in os.walk("src/views"):
    for f in files:
        if f.endswith(".py"):
            check_file(
                os.path.join(root, f),
                ["data.repository", "src.data.repository"],
            )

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
    print("Layer violations found:")
    for v in VIOLATIONS:
        print(f"  - {v}")
    print("\nRecommendation: Refactor views to use ViewModels/services instead of direct data access.")
    sys.exit(1)  # Blocking per guide Section 5.1
else:
    print("All layer checks passed. No violations found.")
    sys.exit(0)