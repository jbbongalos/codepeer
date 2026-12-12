"""Security package for the combined CCCS 106 + CS 319 (IAS) project.

Layout follows the combined guide Section 4:
- auth.py   hashing policy, login with lockout, session validation
- rbac.py   has_permission plus ownership/separation-of-duties helpers
- audit.py  audit log with HMAC chain (added in a later milestone)
- crypto.py field encryption (added in a later milestone)
"""
