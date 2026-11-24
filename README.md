# AI-Assisted LOINC Mapping System

Evidence-Grounded Candidate Discovery, Semantic Review,
and New-Term Request Preparation

## Status

Capstone project under active development.

Target submission date: December 18, 2026.

## Purpose

This project explores the use of generative AI and deterministic
terminology retrieval to assist with LOINC mapping for laboratory tests.

The system is designed to:

1. Interpret laboratory test information.
2. Extract the six major LOINC semantic dimensions.
3. Search official LOINC terminology data.
4. Compare and rank candidate LOINC codes.
5. Present findings for human review.
6. Prepare a draft new-LOINC request when no defensible match exists.

## Core Design Principle

Use code for retrieval.
Use generative AI for semantic interpretation and explanation.
Use humans for final approval.

## Privacy

The development repository uses public LOINC terminology and
synthetic laboratory examples only.

No patient information, PHI, proprietary laboratory mappings,
or internal organizational data are included.

## Disclaimer

This is an educational prototype and decision-support tool.
It does not provide autonomous or clinically approved LOINC mappings.
