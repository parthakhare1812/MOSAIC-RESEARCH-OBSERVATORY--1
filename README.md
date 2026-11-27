# MOSAIC — Local Clinical Trial Intelligence

### An AI-powered research intelligence platform for clinical trial evidence analysis, publication reconciliation, and research-integrity monitoring.

<p align="center">

  **Connecting clinical trial records with scientific evidence.**

  <br/>

  A local-first, multi-agent research intelligence system built around evidence verification, human oversight, historical reassessment, and transparent investigation workflows.

</p>

---

## Overview

**MOSAIC (Local Clinical Trial Intelligence)** is an AI-powered research intelligence platform designed to connect clinical trial registry records with scientific publications, investigate potential research-integrity signals, and support evidence-based research analysis.

Clinical trial registries and scientific publications often contain different pieces of information about the same research. Examining these records independently can make it difficult to understand their relationships, identify potential gaps, or follow changes over time.

MOSAIC addresses this challenge by integrating data from:

- **ClinicalTrials.gov** — Clinical trial registrations and registry information.
- **PubMed** — Scientific publications and biomedical literature.

The platform combines multi-agent analysis, evidence verification, publication reconciliation, human-in-the-loop review, historical reassessment, and audit logging into one integrated research workflow.

Its objective is to help researchers investigate potential signals systematically while preserving evidence provenance and human oversight.

> **Core philosophy: A signal is not a conclusion. Evidence must be examined, verified, and reviewed before interpretations are made.**

---

## Project Objectives

- Connect registered clinical trials with relevant scientific publications.
- Identify potential research-integrity signals across different dimensions.
- Verify findings against external evidence sources.
- Distinguish confirmed publication relationships from potential matches.
- Preserve human review decisions and investigation history.
- Reassess findings when new evidence becomes available.
- Maintain transparent and auditable investigation workflows.
- Provide a centralized interface for exploring research intelligence.

---

## System Architecture

MOSAIC follows a modular architecture that separates data ingestion, investigation, agent-based analysis, evidence verification, memory, persistence, and user interaction.

```text
                  EXTERNAL DATA SOURCES
                ┌────────────────────────┐
                │                        │
                │   ClinicalTrials.gov   │
                │        PubMed          │
                │                        │
                └───────────┬────────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │   DATA INGESTION    │
                 │                     │
                 │ Trial Records       │
                 │ Publication Records │
                 │ Provenance Tracking │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ INVESTIGATION LAYER │
                 │                     │
                 │ Investigation      │
                 │ Orchestration      │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │   SIX AI AGENTS     │
                 │                     │
                 │ Broken Promises     │
                 │ Missing Results     │
                 │ Track Record        │
                 │ Pattern Finder      │
                 │ Side Effect Checker │
                 │ Timeline Analyst    │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ EVIDENCE SERVICES   │
                 │                     │
                 │ Verification        │
                 │ Publication Matching│
                 │ Reconciliation      │
                 │ Confidence Scoring  │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ HUMAN REVIEW        │
                 │                     │
                 │ Review Decisions    │
                 │ Evidence Requests   │
                 │ Historical Review   │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ MEMORY & AUDIT      │
                 │                     │
                 │ Episodic Memory     │
                 │ Procedural Memory   │
                 │ Semantic Memory     │
                 │ Audit Logs          │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ MOSAIC RESEARCH     │
                 │ OBSERVATORY         │
                 │                     │
                 │ Investigations      │
                 │ Research Signals    │
                 │ Peer Review         │
                 │ Evidence Records    │
                 │ Research Memory     │
                 │ System Diagnostics  │
                 └─────────────────────┘
```

---

## Six Specialized AI Agents

MOSAIC incorporates six specialized agents, each focusing on a different dimension of research-integrity analysis.

| Agent | Responsibility |
|---|---|
| Broken Promises | Examines potential discrepancies between trial commitments and reported outcomes. |
| Missing Results | Investigates potential gaps between completed trials and available publication evidence. |
| Track Record | Examines historical research and investigator-related patterns. |
| Pattern Finder | Identifies potentially relevant patterns across research records. |
| Side Effect Checker | Examines adverse-event reporting signals. |
| Timeline Analyst | Analyzes important events and changes across trial timelines. |

The agents contribute specialized analytical perspectives to the broader investigation workflow.

Their outputs are treated as research signals requiring evidence examination rather than definitive conclusions.

---

## Core Features

### 1. Clinical Research Data Ingestion

MOSAIC integrates two important biomedical research information sources:

- ClinicalTrials.gov
- PubMed

The ingestion layer collects relevant trial and publication metadata and maintains structured records for subsequent analysis.

### 2. Evidence Verification

Evidence verification helps examine whether an identified signal is supported by current source information.

Capabilities include:

- Fresh registry lookups.
- PubMed literature searches.
- Evidence provenance tracking.
- Verification status management.
- Supporting evidence examination.

### 3. Publication Matching and Reconciliation

A trial and its associated publication are not always connected through an obvious identifier.

MOSAIC includes a publication reconciliation workflow designed to examine relationships between trials and scientific publications.

It distinguishes between:

- Direct identifier-based matches.
- Potential publication candidates.
- Unconfirmed relationships.

Potential matches are not automatically treated as confirmed publications.

### 4. Human-in-the-Loop Review

MOSAIC incorporates human oversight into the investigation lifecycle.

Researchers can:

- Review generated findings.
- Record review decisions.
- Add explanatory notes.
- Request additional evidence.
- Revisit findings after reassessment.

Review history is preserved to maintain transparency and accountability.

### 5. Historical Reassessment

Research evidence can change over time.

MOSAIC supports reassessment workflows that preserve previous finding states and record how findings evolve as additional evidence becomes available.

This helps maintain historical context instead of silently replacing earlier investigation results.

### 6. Three-Layer Memory Architecture

MOSAIC incorporates three memory concepts:

| Memory Layer | Purpose |
|---|---|
| Episodic Memory | Preserves investigation events and experiences. |
| Procedural Memory | Preserves review decisions and investigation-related knowledge. |
| Semantic Memory | Provides a foundation for structured knowledge. |

These layers contribute to maintaining context across investigation and review workflows.

### 7. Audit Logging and Reporting

Transparency is a central design principle.

MOSAIC maintains records of important investigation activities, review decisions, and reassessment events.

The reporting functionality provides structured summaries of investigations and their findings.

---

## MOSAIC Research Observatory

The **MOSAIC Research Observatory** is the dedicated frontend of the platform.

It provides a centralized workspace for exploring research investigations, evidence, signals, review decisions, and system information.

### Main Interface Sections

| Section | Description |
|---|---|
| Overview | Central investigation dashboard and research activity summary. |
| Expeditions | Explore and manage research investigations. |
| Signal Atlas | Examine identified research-integrity signals. |
| Peer Review Desk | Review findings and record human decisions. |
| Field Records | Explore supporting evidence and research records. |
| Research Memory | Examine stored investigation context. |
| Infrastructure | Inspect API, database, and system diagnostics. |

### Frontend Technology

- React
- TypeScript
- Vite
- Recharts
- Lucide React

The interface communicates with the backend through REST APIs.

---

## Technology Stack

### Frontend

- React
- TypeScript
- Vite
- Recharts
- Lucide React

### Backend

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Typer
- Uvicorn

### Database

- PostgreSQL 18
- pgvector

### AI and Orchestration

- LangGraph
- Multi-agent architecture
- Evidence verification workflows
- Publication reconciliation
- Three-layer memory architecture

### Data Sources

- ClinicalTrials.gov
- PubMed

### Development and Testing

- Git
- GitHub
- Pytest
- npm
- PowerShell

---

## Installation and Local Setup

MOSAIC is designed to run locally.

### Prerequisites

Install the following:

- Python 3.12
- Node.js and npm
- PostgreSQL 18
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/parthakhare1812/MOSAIC-RESEARCH-OBSERVATORY--1.git

cd MOSAIC-RESEARCH-OBSERVATORY--1
```

### 2. Set Up the Python Environment

**Windows PowerShell:**

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install Backend Dependencies

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

If your project uses a separate API requirements file, install it according to the project's dependency configuration.

### 4. Configure Environment Variables

Create a local `.env` file using the project's environment configuration.

Configure the required database connection and application settings.

Never commit `.env` files, database credentials, or other secrets to GitHub.

### 5. Configure PostgreSQL

Create a PostgreSQL database and configure the application connection using your local environment settings.

Ensure the required database extensions and schema are available before starting the application.

### 6. Start the Backend

From the project root:

```powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Backend API:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Start the Frontend

Open another terminal:

```powershell
cd frontend

npm install

npm run dev
```

Open the Research Observatory:

```text
http://127.0.0.1:5173
```

### 8. Build the Frontend

To generate a production frontend build:

```powershell
npm run build
```

The generated production files are placed in:

```text
frontend/dist/
```

---

## API Overview

The FastAPI backend exposes REST endpoints for investigation, evidence, reviews, reporting, memory, and system diagnostics.

| Endpoint | Purpose |
|---|---|
| `GET /health` | API health status. |
| `GET /ready` | Application readiness. |
| `GET /database/status` | Database connectivity and diagnostics. |
| `POST /investigations` | Create an investigation. |
| `GET /investigations` | Retrieve investigations. |
| `GET /investigations/{id}` | Retrieve investigation details. |
| `GET /investigations/{id}/findings` | Retrieve investigation findings. |
| `GET /findings` | Retrieve research findings. |
| `GET /findings/{id}` | Retrieve finding details. |
| `GET /findings/{id}/evidence` | Retrieve supporting evidence. |
| `POST /findings/{id}/review` | Submit a human review decision. |
| `GET /findings/{id}/reviews` | Retrieve review history. |
| `POST /investigations/{id}/verify` | Verify investigation evidence. |
| `POST /investigations/{id}/reconcile` | Reconcile trial-publication relationships. |
| `POST /investigations/{id}/reassess` | Reassess existing findings. |
| `GET /investigations/{id}/report` | Generate an investigation report. |
| `GET /memory` | Retrieve memory information. |
| `GET /audit-logs` | Retrieve audit records. |
| `GET /reference-data/counts` | Retrieve reference-data counts. |

For request parameters and response schemas, use the interactive API documentation at `/docs`.

---

## Design Principles

MOSAIC follows several important principles:

**Evidence Before Conclusions**

Research signals must be supported by relevant evidence and verification.

**Human Oversight**

Automated analysis supports researchers; it does not replace expert judgment.

**Transparent Matching**

Confirmed publication relationships must be distinguished from potential candidates.

**Historical Preservation**

Previous review decisions and finding states should remain traceable.

**Auditability**

Important investigation activities should be recorded for accountability.

**Local-First Development**

The platform is designed to operate within a local development environment.

---

## Current Development Status

The project has progressed through backend development, database integration, investigation workflows, evidence verification, publication reconciliation, human review, and frontend integration.

Current implemented components include:

- FastAPI backend and REST API endpoints.
- PostgreSQL persistence.
- ClinicalTrials.gov and PubMed ingestion.
- Six specialized agent modules.
- Evidence verification and reconciliation services.
- Human review and historical reassessment workflows.
- Three-layer memory architecture.
- Audit logging and investigation reporting.
- React-based MOSAIC Research Observatory.

The frontend has successfully passed TypeScript compilation and its Vite production build.

The platform continues to undergo integration and functional verification.

---

## Important Research Disclaimer

MOSAIC is an exploratory research intelligence platform.

It is designed to identify, organize, and examine potential research-integrity signals using available records and supporting evidence.

It does **not** independently establish research misconduct, prove intent, or replace institutional investigation, scientific expertise, or formal review processes.

Data availability, publication matching, and evidence completeness can affect analytical results.

All findings should be interpreted in context and reviewed by qualified humans.

---

## Inspiration and Acknowledgement

The initial idea for exploring this problem space was inspired by the website of **Krish Nik**.

I acknowledge this inspiration with appreciation. MOSAIC represents my own development effort in translating that initial inspiration into a broader research intelligence platform through architectural design, implementation, experimentation, and continuous refinement.

---

## Project Vision

The long-term vision of MOSAIC is to create a more connected, transparent, and evidence-oriented approach to exploring clinical research records.

By combining multi-agent analysis, source verification, publication reconciliation, historical memory, and human oversight, MOSAIC aims to make complex research relationships easier to investigate and understand.

**Because trustworthy research intelligence should be built on evidence, not assumptions.**

---

## Author

**Partha Khare**

Computer Science and Engineering  
VIT Bhopal University

GitHub: [@parthakhare1812](https://github.com/parthakhare1812)

Project Repository: [MOSAIC — Research Observatory](https://github.com/parthakhare1812/MOSAIC-RESEARCH-OBSERVATORY--1)

---

## Keywords

Artificial Intelligence · AI Agents · Clinical Trial Intelligence · Research Integrity · Clinical Research · Evidence Verification · Publication Matching · Human-in-the-Loop AI · LangGraph · FastAPI · React · TypeScript · PostgreSQL · Research Analytics
