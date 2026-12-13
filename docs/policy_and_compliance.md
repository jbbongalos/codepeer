# Policy and Privacy Notes

## Data and purpose

CodePeer is an educational peer-learning prototype. It processes account email/display name, self-reported programming assessments, peer-match requests/status, and security audit events to support account access and student-to-student matching. Current architecture stores data locally in SQLite; no cloud sync/Supabase service is implemented in the accepted ADR.

Use synthetic accounts for demonstrations. Do not collect real student records unless the instructor and institution authorize the collection, purpose, access, retention, notice, and security controls. The application currently has no user-facing privacy notice/consent workflow beyond the registration Terms checkbox; confirm that the project requirements and institutional policy are met before any real deployment.

## Data-protection control mapping (project-level, not legal advice)

This is a course-project mapping to the Data Privacy Act of 2012 (Republic Act No. 10173) and its Implementing Rules and Regulations. The law's general principles include transparency, legitimate purpose, and proportionality. This table identifies design gaps; it is not a legal compliance determination. See the [National Privacy Commission's Data Privacy Act text](https://privacy.gov.ph/DATA-PRIVACY-ACT/) and [IRR](https://privacy.gov.ph/implementing-rules-regulations-data-privacy-act-2012/).

| Principle | Project interpretation | Current evidence / gap |
|---|---|---|
| Transparency and specified purpose | Explain what data is collected, why, and applicable safeguards before processing | Educational purpose documented; reviewed in-app notice, controller identity, and retention period remain to be confirmed |
| Proportionality / minimization | Collect only data necessary for the declared educational purpose | Email/display name/scores/matches; confirm fields and retention with instructor |
| Confidentiality and integrity | Use reasonable organizational, physical, and technical safeguards appropriate to risk | RBAC, encrypted email/backups, bcrypt, HMAC audit; local device/key compromise remains residual |
| Data-subject participation | Provide an understandable path to review/correct/remove data | Current admin tools do not constitute a complete data-subject request workflow; confirm scope and add if required |
| Breach handling | Preserve facts, contain access, notify responsible institutional contact promptly | Prototype procedure below; institution's official procedure and timelines control |
| Retention and disposal | Delete or anonymize when no longer needed, including backups | No formal automated retention schedule evidenced; team/instructor must set one |

This is a classroom control mapping only. It does not certify legal compliance or replace review by the institution's privacy officer/instructor.

## Incident response for the prototype

1. Stop using the affected account/device and restrict access; do not delete evidence.
2. Preserve a copy of the database, key file, logs, and relevant timestamps in a restricted location; record who handled them.
3. Revoke sessions, disable affected accounts where feasible, rotate credentials/keys only after preserving a recoverable encrypted backup.
4. Notify the project lead and instructor/institutional privacy contact promptly. The institution's privacy officer/controller must assess whether formal notification is required. NPC guidance describes a 72-hour notification period for notifiable personal-data breaches; do not treat this prototype procedure as legal advice or make the notification decision yourself. See [NPC breach-reporting guidance](https://privacy.gov.ph/exercising-breach-reporting-procedures/).
5. Document affected data, access, containment, recovery, and corrective actions. Test restore from the preserved backup before resuming.

## Demo safeguards

- Use fictional demo users and non-personal test emails only.
- Do not place real passwords, keys, or unmasked account information in screenshots, reports, videos, Git, or shared drives.
- Keep `codepeer.db` and `codepeer.key` together in protected storage; backups should be encrypted and access-limited.
