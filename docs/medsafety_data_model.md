# MedSafety Data Model — Draft v1

This document summarizes the shared ER model in [`medsafety_data_model.dbml`](medsafety_data_model.dbml). 

## Purpose and data sources

MedSafety explores medication information and safety by combining synthetic patient records with public FDA data:

- **Synthea** generates synthetic patient and clinical records, exported in FHIR format.
- **openFDA Drug Labeling** provides structured product-label information.
- **openFDA Drug Adverse Events (FAERS)** provides submitted adverse-event reports.

For openFDA field definitions and source mappings, see the [openFDA data model](openfda_data_model.md).

## Medallion architecture

- **Bronze:** retain source data as received, including raw JSON/FHIR exports, for traceability.
- **Silver:** clean and normalize source entities into the 11 tables listed below; preserve source identifiers and missing values.
- **Gold Analytics (Star Schema):** derive curated facts and dimensions for agreed reporting questions. Define grains and measures before implementation.
- **Gold ML:** prepare curated, documented feature/label datasets for exploratory modeling; validate suitability and leakage risks before use.

## Silver tables

The ER diagram groups six openFDA tables and five proposed Synthea tables:

| Table | Purpose |
|---|---|
| `silver.patients` | Synthetic patient identifier, demographics, and death date (if available). |
| `silver.encounters` | Patient encounters, dates, and type. |
| `silver.conditions` | Patient conditions, codes, names, and onset/abatement dates. |
| `silver.medications` | Medication prescriptions, RxCUI, prescription date, status, and reason codes. |
| `silver.observations` | Optional measurements and observation values linked to patients/encounters. |
| `silver.drug_labels` | openFDA label documents, names, dates, and selected label sections. |
| `silver.drug_label_rxcui` | Label-to-RxCUI mappings. |
| `silver.adverse_event_reports` | FAERS report-level receipt date and seriousness indicators. |
| `silver.adverse_event_drugs` | Drug entries reported within each adverse-event report. |
| `silver.adverse_event_reactions` | Reaction entries reported within each adverse-event report. |
| `silver.adverse_event_drug_rxcui` | RxCUI mappings for reported drug entries. |

## Technical metadata

All Silver tables include:

| Column | Type | Purpose |
|---|---|---|
| `loaded_at` | TIMESTAMP | Timestamp of the record load into Silver (UTC). |
| `source_file` | STRING | Path to the original source file. |

These fields support data quality, freshness monitoring,
and data lineage.

## Cross-source integration

Use **RxCUI** as the shared medication identifier to relate Synthea medications to openFDA label and adverse-event drug mappings. This is a logical analytical join, not a direct foreign-key relationship between source domains. Retain records without an RxCUI; report coverage and unmatched records rather than dropping them. Validate code semantics and mapping coverage before interpreting results.

## Analytical questions

The following questions are proposed for team review.

### Synthea

1. Which medications are most frequently prescribed,
   and for which conditions?
2. How do medication prescriptions vary by patient
   age and gender?
3. How many patients have overlapping medication
   prescriptions, and which combinations are most common?
4. How do recorded health indicators change after
   medication prescription in synthetic patient histories?

### openFDA and cross-source analysis

1. What proportion of distinct Synthea medication
   RxCUIs have matching records in openFDA Drug Labeling?
2. What indications, contraindications, and warnings
   are available for prescribed medications?
3. Which reactions are most frequently mentioned
   in FAERS?
4. How does the number of adverse-event reports
   involving medications represented in Synthea
   change over time?
5. What proportion of reports involving each medication
   are classified as serious?

## Limitations

Synthea records are synthetic, not real patient histories; they do not establish actual prescribing, exposure, outcomes, or population-representative clinical patterns. openFDA/FAERS reports are submitted reports, may be incomplete, duplicated, or subject to reporting bias, and do not establish causality, incidence, or comparative medication safety. Label text describes products, not an individual's treatment advice.


