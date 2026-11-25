-- Actual SQLite schema inspected after the Phase 1A official-file build.
-- Documentation snapshot, not a migration/replay script.
-- PRAGMA user_version = 1
-- FTS5-managed shadow tables: loinc_fts_config, loinc_fts_data, loinc_fts_docsize, loinc_fts_idx

CREATE TABLE import_metadata (key TEXT PRIMARY KEY NOT NULL,
    value TEXT NOT NULL);

CREATE TABLE "loinc" ("LOINC_NUM" TEXT NOT NULL,
    "COMPONENT" TEXT NOT NULL,
    "PROPERTY" TEXT NOT NULL,
    "TIME_ASPCT" TEXT NOT NULL,
    "SYSTEM" TEXT NOT NULL,
    "SCALE_TYP" TEXT NOT NULL,
    "METHOD_TYP" TEXT NOT NULL,
    "CLASS" TEXT NOT NULL,
    "VersionLastChanged" TEXT NOT NULL,
    "CHNG_TYPE" TEXT NOT NULL,
    "DefinitionDescription" TEXT NOT NULL,
    "STATUS" TEXT NOT NULL,
    "CONSUMER_NAME" TEXT NOT NULL,
    "CLASSTYPE" TEXT NOT NULL,
    "FORMULA" TEXT NOT NULL,
    "EXMPL_ANSWERS" TEXT NOT NULL,
    "SURVEY_QUEST_TEXT" TEXT NOT NULL,
    "SURVEY_QUEST_SRC" TEXT NOT NULL,
    "UNITSREQUIRED" TEXT NOT NULL,
    "RELATEDNAMES2" TEXT NOT NULL,
    "SHORTNAME" TEXT NOT NULL,
    "ORDER_OBS" TEXT NOT NULL,
    "HL7_FIELD_SUBFIELD_ID" TEXT NOT NULL,
    "EXTERNAL_COPYRIGHT_NOTICE" TEXT NOT NULL,
    "EXAMPLE_UNITS" TEXT NOT NULL,
    "LONG_COMMON_NAME" TEXT NOT NULL,
    "EXAMPLE_UCUM_UNITS" TEXT NOT NULL,
    "STATUS_REASON" TEXT NOT NULL,
    "STATUS_TEXT" TEXT NOT NULL,
    "CHANGE_REASON_PUBLIC" TEXT NOT NULL,
    "COMMON_TEST_RANK" TEXT NOT NULL,
    "COMMON_ORDER_RANK" TEXT NOT NULL,
    "HL7_ATTACHMENT_STRUCTURE" TEXT NOT NULL,
    "EXTERNAL_COPYRIGHT_LINK" TEXT NOT NULL,
    "PanelType" TEXT NOT NULL,
    "AskAtOrderEntry" TEXT NOT NULL,
    "AssociatedObservations" TEXT NOT NULL,
    "VersionFirstReleased" TEXT NOT NULL,
    "ValidHL7AttachmentRequest" TEXT NOT NULL,
    "DisplayName" TEXT NOT NULL,
    PRIMARY KEY ("LOINC_NUM"));

CREATE VIRTUAL TABLE loinc_fts USING fts5("COMPONENT",
    "LONG_COMMON_NAME",
    "DisplayName",
    "SHORTNAME",
    "RELATEDNAMES2",
    content=loinc,
    content_rowid=rowid);

CREATE TABLE "mapto" ("LOINC" TEXT NOT NULL,
    "MAP_TO" TEXT NOT NULL,
    "COMMENT" TEXT NOT NULL,
    PRIMARY KEY ("LOINC",
    "MAP_TO"),
    FOREIGN KEY ("LOINC") REFERENCES loinc("LOINC_NUM"),
    FOREIGN KEY ("MAP_TO") REFERENCES loinc("LOINC_NUM"));

CREATE TABLE "source_organization" ("ID" TEXT NOT NULL,
    "COPYRIGHT_ID" TEXT NOT NULL,
    "NAME" TEXT NOT NULL,
    "COPYRIGHT" TEXT NOT NULL,
    "TERMS_OF_USE" TEXT NOT NULL,
    "URL" TEXT NOT NULL,
    PRIMARY KEY ("ID"));

CREATE INDEX idx_loinc_axes ON loinc("COMPONENT","PROPERTY","TIME_ASPCT","SYSTEM","SCALE_TYP","METHOD_TYP");

CREATE INDEX idx_loinc_class ON loinc("CLASS");

CREATE INDEX idx_loinc_classtype ON loinc("CLASSTYPE");

CREATE INDEX idx_loinc_component ON loinc("COMPONENT");

CREATE INDEX idx_loinc_order_obs ON loinc("ORDER_OBS");

CREATE INDEX idx_loinc_status ON loinc("STATUS");

CREATE INDEX idx_mapto_target ON mapto("MAP_TO");

CREATE INDEX idx_source_copyright ON source_organization("COPYRIGHT_ID");
