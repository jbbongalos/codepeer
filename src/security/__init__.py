"""Security package for CodePeer.

- auth.py    password policy, login with lockout, session validation
- rbac.py    has_permission plus ownership/separation-of-duties helpers
- audit.py   audit log with HMAC chain
- crypto.py  field encryption and key loading
"""
