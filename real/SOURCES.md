# Real test documents

The ingestion test runs against tender attachments published on Contracts
Finder (notices published from 1 July 2026). They are third-party documents and
are not redistributed in this repository. To reproduce the test, download each
one in a browser and save it into `real/docs/` under the name in the first
column.

Contracts Finder serves these files to browsers and returns 403 to scripted
requests, so there is no download script here.

| Save as | Downloads as | Link |
|---|---|---|
| `lincs_journey.pdf` | `Complete_with_Docusign_ViaLCC-G-Cloud-14-Ca.pdf` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/c047f4d2-3518-4741-9b3b-df6c0fbcae5f |
| `creative_a.pdf` | `Appendix 1 Invitation to Tender ITT CUTIA 2026.pdf` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/7fa9a57c-d5ea-4616-84c3-4fbe565b88bb |
| `creative_b.pdf` | `Appendix 3 Take it away process flows for subsidised and unsubsidised products.pdf` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/3199009e-318d-45a3-8490-e61ddae419ef |
| `creative_c.pdf` | `Appendix 4 Take it away Terms and Conditions of Membership June 2026.pdf` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/aa1805b1-acda-4500-9467-fdee52b6f000 |
| `bsbc_eval.docx` | `Evaluation 2025-29 Specification.docx` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/9e2a60b8-e2b3-4072-a7e6-c330e96e9abd |
| `mod_supply.pdf` | `CYP-TEN04 Expression of Interest Form WC1802680 & WC1582259.pdf` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/7582a26e-0b63-4c3d-9554-a312cc86b1ca |
| `chemonics.docx` | `Annex 1.docx` | https://www.contractsfinder.service.gov.uk/Notice/Attachment/06d56bd7-4c01-46e9-ab59-6a94100d3086 |
| `leicester_response_form.docx` | `Document 2 TS Call for Partners - Response Form v1 - 2026.27.docx` | one of the two Leicester College links below |
| `leicester_specification.docx` | `Document 1 TS Call for Partners - Specification v1 - 2026.27.docx` | the other |

Leicester College links (match them by the filename each one downloads as):

- https://www.contractsfinder.service.gov.uk/Notice/Attachment/87fe2cbd-8b6b-46c8-bae6-783bc208a977
- https://www.contractsfinder.service.gov.uk/Notice/Attachment/db51bfba-70a1-454d-ad0d-eceb9fce8143

`ground_truth.json` holds the verdict for each document and, for the question
sets, the reference of every question a bidder must answer.

## Not in the current test

The October 2026 test also used a Creative United response template
(https://www.contractsfinder.service.gov.uk/Notice/Attachment/64ac3be8-f5ec-45cf-98f8-dcc8bb088b07).
It was not available when the documents were downloaded again in December and
has no entry in the ground truth, so no figure in this repository depends on it.
