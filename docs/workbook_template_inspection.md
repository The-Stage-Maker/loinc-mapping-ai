# Workbook package inspection — Phase 4A

December5,2026. Compatibility experiment only, not a human-approved submission DRAFT.

Original template hash: `7e13ef990d6dd821dd657625d20fd2f6e43ce76a16dd935f6eadfcf894a63d98`.

The original [openpyxl load/save failure evidence](workbook_template_inspection.json) is unchanged. The new [package-preserving probe evidence](ooxml_compatibility_assessment.json) is separate. The failure of openpyxl saving and the success of ZIP-entry preservation are different experiments; neither is native Excel validation.

## Relationship discovery and package eligibility

The probe resolves `_rels/.rels` → workbook → workbook relationship ID → the unique visible sheet named Submission, then confirms the worksheet content type and actual header locations through openpyxl read-back. For this specific package the result is `xl/worksheets/sheet2.xml`. The algorithm does not assume that filename, sheetId or namespace prefix. Synthetic tests rename the worksheet part, relationship ID, sheetId and prefixes while preserving OPC validity.

Actual source package has20 entries and three visible worksheets. It contains two printer-settings binaries, two comment parts and two VML drawings; both original printer relationship references remain intact. No macro, external relationship/link, digital signature or encrypted entry was observed in the admitted package. Inventory was validated, not inferred from the XLSX extension.

The bounded experiment rejects duplicate/case-ambiguous ZIP names, unsafe paths, symlinks, encrypted flags, unsupported compression, absent/dangling/external relationships, digital-signature/macro/complex package indicators, unsupported namespaces/layout/protection, changed source hash, DTD/entities, invalid XML and out-of-grid coordinates. Bounds:256 parts,8MiB per part,32MiB total uncompressed/package bytes,100,000 XML nodes per part, bounded depth. Relationships may use valid OPC root-relative or relative internal paths, resolved and checked against the package inventory. No ZIP extraction or external entity resolution occurs. This is a narrow pinned-template experiment, not a general-purpose untrusted-workbook upload parser or complete OPC/schema validator.

## Exact experimental writes

Allowlist derived from verified row1 headers: F2 Local Test Name, J2 Test Description, K2 Local Units Of Measure, N2 Answers. One base probe inserted:

| Cell | Exact synthetic logical value |
| --- | --- |
| F2 | `Synthetic compatibility probe — NOT a submission` |
| J2 | Two leading spaces, `Synthetic α & <β>`, newline, `Literal text`, two trailing spaces |
| K2 | `=SYNTHETIC()` (intentional literal formula-injection test, not clinical units) |
| N2 | `Synthetic literal _x0041_ and _x005F_` |

These are string-safety fixtures, not a legitimate assay/readiness demonstration. No approval, identity, LOINC code or clinical fact was inferred. The source has no row2 cells. A new row2 with these four ordered inline-string cells was inserted and the dimension minimally expanded from A1:AB1 to A1:AB2. New absent cells use the existing default style0; no header style was guessed/copied. Tests separately verify existing blank styled cells and row attributes are preserved. Overwriting existing text, formulas or unsupported cell structures is rejected.

## Exact preservation evidence

Only `xl/worksheets/sheet2.xml` changes. All19 non-target entries have identical uncompressed bytes/SHA-256, with no added or removed entries. This includes all original relationship files, both printer binaries, both comment/VML pairs, shared strings, styles, theme, workbook/named-range definitions, other worksheets and document properties. The complete per-entry before/after hashes are in the new JSON report. No exact binary identity of the ZIP container/compressed streams is claimed.

Target XML is patched at parser-derived byte spans only: one dimension attribute value and one row insertion in the actual probe. No whole-worksheet serialization or unrestricted replacement is used. Original declarations, namespaces, compatibility metadata, print references and unrelated content remain byte-identical outside permitted spans. Independent checks restore the authorized cells/dimension for structural comparison and mask only those spans for a byte-level comparison. Adversarial tests detect unrelated namespace declarations, comments, dimension expansion, injected formula nodes or non-target-part changes. Synthetic ignorable namespace/extension payload, processing instruction and comment content survive unchanged. Unsupported extension warnings fail closed.

## Literal text and read-back

All added cells use inlineStr/is/t, `xml:space="preserve"`, XML-safe escaping and no formula elements. Leading =,+,-,@, tabs and spaces remain literal strings. Unicode, multiline and XML-sensitive text retain their logical value. Carriage returns and original OOXML escape-like underscore patterns use explicit ST_Xstring encoding; escaped underscore-plus-token sequences are decoded atomically rather than recursively/with overlapping replacements. Unsupported controls/noncharacters/surrogates and excessive UTF-16 or encoded lengths are rejected, never silently truncated.

The official-template experiment generated/reopened13 successful disposable packages: the four-cell base case plus12 literal cases. Seven invalid-value cases safely rejected. The source hash was unchanged and the disposable file was deleted. ZIP CRC and XML well-formedness checks pass. Independent openpyxl3.1.5 read-back preserves sheet names/order, named ranges, existing cell values/types/styles/comments and flags; candidate bytes are never saved by openpyxl.

**Reader limitation:** openpyxl3.1.5 returns encoded ST_Xstring tokens unchanged for inline cells. Therefore ordinary strings match directly, while escape-like inputs are checked against both the explicitly expected raw encoding and an independent logical decode. The raw and logical values are separately reported. This is not a claim that openpyxl independently implements the escape-decoding policy or that Excel displayed those values correctly.

No suitable native validator was found in checked `/Applications`, user Applications or PATH locations for Microsoft Excel, LibreOffice/soffice or ssconvert; Numbers was also absent in those checked app directories. No app was launched, software installed or external service used. Native Excel rendering, repair dialogs, comment display and print layout remain **NOT VERIFIED**. Formal ISO/ECMA schema validation was not performed.

**Gate: PARTIAL overall; PASS for measured programmatic preservation and logical-string checks.** No important source part was lost by this method in the measured scope. Suitability is limited to a pinned template and a small set of blank-cell writes, with owner review required before Phase4B. No final generator, readiness integration, provenance exporter or download UI was implemented.
