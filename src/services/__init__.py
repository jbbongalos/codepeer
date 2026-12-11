"""Service layer for CodePeer: business rules and authorization checks.

Views and ViewModels must not call repositories directly; they go through
these services so that rules (such as separation of duties) are enforced
in one place.
"""