# Design byte provenance
The original scientific specification was frozen before the new outcomes in commit 4c92ab1036c89f465c2d5666ef0544461222157b.
Its exact repository file is 8485 UTF-8 bytes, SHA256 5ca36c17f39f107e26cb32d0ca9aba57c906c3fd995642c33fca73f4c88a1f00.

The local patch writer appended one additional terminal newline when installing that same text. The exact executed local DESIGN.md is 8486 bytes, SHA256 0de361eb21bdcf29260a98ec8b38abd02e2883488c62e12179a88cea7a135e36, which is the hash checked by the executed scorer and recorded in its QA.

A byte comparison confirmed that the entire difference is this single additional final newline. No wording, analysis rule, source, threshold or hypothesis differs. The executed scorer and all scientific outputs are unchanged.

The repository's current DESIGN.md is aligned to the executed local bytes so that the scorer's existing exact-hash guard works directly. DESIGN_REPOSITORY_FROZEN.md preserves the original pre-outcome repository bytes. This normalization is recorded after execution, not misrepresented as a second pre-outcome freeze.
