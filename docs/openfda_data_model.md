# openFDA Data Model

Preliminary Silver-layer design based on API samples of 100 records from each source.

## 1. Data Sources

- [Drug Labeling](https://open.fda.gov/apis/drug/label/)
- [Drug Adverse Events (FAERS)](https://open.fda.gov/apis/drug/event/)
- [Synthea FHIR](https://github.com/synthetichealth/synthea) — integration source.

## 2. Analytical Requirements

1. Measure Synthea medication coverage in Drug Labeling.
2. Retrieve indications, contraindications and warnings.
3. Identify the most frequently reported reactions in FAERS.
4. Analyze adverse event report trends.
5. Calculate the proportion of serious reports by medication.

## 3. Proposed Silver Data Model

JSON paths are relative to an individual API record (`results[]`). All keys are candidates pending validation.

### Common technical metadata

The following fields are added to all six Silver tables during ingestion into Silver:

| Column | Type | Source |
|---|---|---|
| loaded_at | TIMESTAMP | Generated load timestamp (UTC) |
| source_file | STRING | Original source file path |

Both fields are non-nullable and support data quality,
freshness monitoring, and data lineage.

### drug_labels

Grain: one label document/version.

| Column | Type | Source |
|---|---|---|
| label_id (PK) | STRING | id |
| set_id | STRING | set_id |
| version | STRING | version |
| effective_date | DATE | effective_time |
| brand_name | ARRAY&lt;STRING&gt; | openfda.brand_name |
| generic_name | ARRAY&lt;STRING&gt; | openfda.generic_name |
| indications_and_usage | ARRAY&lt;STRING&gt; | indications_and_usage |
| contraindications | ARRAY&lt;STRING&gt; | contraindications |
| adverse_reactions | ARRAY&lt;STRING&gt; | adverse_reactions |
| warnings | ARRAY&lt;STRING&gt; | warnings, warnings_and_cautions |
| boxed_warning | ARRAY&lt;STRING&gt; | boxed_warning |

### drug_label_rxcui

Grain: one unique label–RxCUI pair.

| Column | Type | Source |
|---|---|---|
| label_id (PK, FK) | STRING | id |
| rxcui (PK) | STRING | openfda.rxcui[] |

FK: label_id → drug_labels.

### adverse_event_reports

Grain: one current report.

| Column | Type | Source |
|---|---|---|
| report_id (PK) | STRING | safetyreportid |
| report_version | STRING | safetyreportversion |
| fda_received_date | DATE | receivedate |
| receivedateformat | STRING | receivedateformat |
| serious | STRING | serious |
| seriousness_death | STRING | seriousnessdeath |
| seriousness_hospitalization | STRING | seriousnesshospitalization |
| seriousness_life_threatening | STRING | seriousnesslifethreatening |
| seriousness_disabling | STRING | seriousnessdisabling |
| seriousness_other | STRING | seriousnessother |
| seriousness_congenital_anomaly | STRING | seriousnesscongenitalanomali |

### adverse_event_drugs

Grain: one drug entry per report.

Source: `patient.drug[]`, except report identifiers.

| Column | Type | Source |
|---|---|---|
| report_id (PK, FK) | STRING | safetyreportid |
| report_version | STRING | safetyreportversion |
| drug_sequence (PK) | INT | Array position |
| drug_characterization | STRING | drugcharacterization |
| medicinal_product | STRING | medicinalproduct |
| active_substance | STRING | activesubstance.activesubstancename |
| brand_name | ARRAY&lt;STRING&gt; | openfda.brand_name |
| generic_name | ARRAY&lt;STRING&gt; | openfda.generic_name |

FK: report_id → adverse_event_reports.

### adverse_event_reactions

Grain: one reaction entry per report.

Source: `patient.reaction[]`, except report identifiers.

| Column | Type | Source |
|---|---|---|
| report_id (PK, FK) | STRING | safetyreportid |
| report_version | STRING | safetyreportversion |
| reaction_sequence (PK) | INT | Array position |
| reaction_term | STRING | reactionmeddrapt |
| meddra_version | STRING | reactionmeddraversionpt |
| reaction_outcome | STRING | reactionoutcome |

FK: report_id → adverse_event_reports.

### adverse_event_drug_rxcui

Grain: one unique drug entry–RxCUI combination.

| Column | Type | Source |
|---|---|---|
| report_id (PK, FK) | STRING | safetyreportid |
| drug_sequence (PK, FK) | INT | Drug array position |
| rxcui (PK) | STRING | patient.drug[].openfda.rxcui[] |

Composite FK: (report_id, drug_sequence) → adverse_event_drugs.

## 4. Transformation and Integration Rules

- Preserve raw JSON in Bronze.
- Normalize RxCUI arrays into unique mapping rows using STRING.
- Explode drug and reaction arrays separately, preserving their one-based positions.
- Preserve missing values. Missing RxCUI must not remove parent records.
- Parse dates using validated source formats. Received date represents first FDA receipt, not reaction onset.
- Maintain current report versions and update related child records consistently.
- Retain label sections and harmonized names as arrays.
- Join with Synthea using verified RxNorm codes. Measure coverage using distinct codes.
- Count distinct reports per medication to avoid double counting.
- Combine warnings and warnings_and_cautions into a
  single warnings array, removing duplicate entries
  and preserving missing values.

**Exploration findings:** RxCUI was available in 25/100 label records and 205/265 event-drug entries. One report had a missing version. Sample label and report IDs were unique.

**Limitations:** Samples are not representative of the full datasets. Actual Synthea coverage remains unverified. FAERS reports do not establish causality, adverse event incidence, or medication safety.