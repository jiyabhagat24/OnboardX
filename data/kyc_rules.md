# OnboardX KYC Policy (demo knowledge base)

This is a simplified, fictional KYC policy written for a college mini project. It is loosely modelled on common Indian KYC practice (PAN, address proof, PEP and sanctions screening) but is NOT legal or regulatory advice.

## KYC-001 Minimum age
Severity: hard
Every individual applicant must be at least 18 years old on the date of application. Applications from minors must be rejected automatically.

## KYC-002 Identity document validity
Severity: soft
The primary identity proof (passport, voter ID, driving licence or Aadhaar) must not be expired on the date of application. An expired identity document requires a fresh copy and manual review.

## KYC-003 Name consistency across documents
Severity: soft
The applicant name must match across all submitted documents. Minor spelling variations are acceptable, but a name similarity below 85 percent must be flagged for manual review.

## KYC-004 PAN format
Severity: soft
The Permanent Account Number must be ten characters: five letters, four digits and one letter. An invalid PAN format must be flagged for manual review.

## KYC-005 Address proof recency
Severity: soft
The address proof (utility bill, bank statement or rent agreement) must be dated within the last 90 days. Older address proof requires manual review.

## KYC-006 Sanctions screening
Severity: hard
Applicants whose name matches an entry on the sanctions watchlist must be rejected immediately and reported to the compliance officer.

## KYC-007 Politically exposed persons
Severity: soft
Politically exposed persons (PEPs) and their close associates require enhanced due diligence. Every PEP application must be escalated to a human reviewer and cannot be auto approved.

## KYC-008 High risk jurisdictions
Severity: soft
Applicants who are nationals or residents of a high risk jurisdiction require enhanced due diligence and cannot be auto approved.

## KYC-009 Business applicants
Severity: soft
Business applicants must provide a certificate of incorporation, GST registration and identity proof of every director. Missing business documents must be requested before the application continues.

## KYC-010 Expected transaction volume
Severity: soft
Individual applicants expecting monthly transaction volume above 10,00,000 INR need a source of funds declaration and manual review.

## KYC-011 Required documents for individuals
Severity: soft
Individual applicants must submit identity proof, address proof, a recent photograph and a PAN card. Applications with missing documents stay pending until the documents arrive.
