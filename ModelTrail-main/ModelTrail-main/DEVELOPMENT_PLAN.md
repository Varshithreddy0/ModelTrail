# ModelTrail: Machine Learning Experimentation & MLOps Platform

## Architecture & Master Development Plan

---

## A. Project Overview

**ModelTrail** is a production-oriented web platform designed to help Machine Learning engineers and Data Scientists manage a practical tabular machine learning workflow from dataset management and analysis to model experimentation, evaluation, and experiment tracking.

The platform provides a unified web interface for working with datasets, running machine learning experiments, reviewing evaluation metrics, and monitoring experiment performance through a centralized dashboard.

ModelTrail is designed as a serious engineering and portfolio project demonstrating practical skills in:

- Machine Learning
- Data Processing
- Backend Engineering
- REST API Development
- Database Design
- Modern Web Development
- Experiment Tracking
- MLOps principles
- Software Testing

The project follows a **real-functionality-first** approach. Features presented in the application are backed by actual backend processing, database persistence, API endpoints, frontend components, and automated tests.

---

## B. Problem Statement

Machine learning development is often fragmented across notebooks, scripts, datasets, experiment logs, and separate visualization tools.

This makes it difficult to:

- Organize datasets
- Analyze data quality
- Run repeatable experiments
- Track model evaluation metrics
- Compare experiment results
- Review previous experiments
- Monitor overall experimentation activity

ModelTrail addresses this problem by providing a unified platform for managing datasets and machine learning experiments through a web-based interface.

The system is designed primarily for tabular machine learning workflows and local CPU-based development environments.

---

## C. Target Users

### 1. Machine Learning Engineers & Data Scientists

Users who need a structured environment for:

- Uploading datasets
- Reviewing dataset information
- Performing dataset analysis
- Running classification and regression experiments
- Evaluating model performance
- Reviewing experiment history

### 2. AI & Software Engineers

Users who want:

- Structured REST APIs
- Persistent experiment records
- Modular backend services
- Database-backed application architecture
- A modern frontend dashboard
- Automated API and backend testing

### 3. Students & ML Learners

ModelTrail can also serve as a practical learning environment for understanding:

- Machine learning workflows
- Model evaluation
- Dataset analysis
- REST API development
- PostgreSQL integration
- Next.js frontend development
- MLOps concepts

---

## D. Real-World Use Cases

### 1. Tabular Machine Learning Experimentation

A user can upload a tabular dataset and create a machine learning experiment for a regression or classification task.

The system processes the dataset, trains the selected model, evaluates the results, and stores the experiment information.

### 2. Dataset Analysis

Users can upload CSV or supported tabular datasets and inspect:

- Dataset dimensions
- Column information
- Missing values
- Data quality characteristics
- Target-related analysis

### 3. Model Performance Tracking

Completed experiments are stored and displayed through the ModelTrail dashboard.

Users can review:

- R²
- RMSE
- MAE
- Accuracy
- Experiment status
- Experiment history

### 4. Experiment History

Users can access previous experiments and inspect their individual results rather than relying on temporary notebook output.

---

# E. Current V1 Implementation

The current version focuses on the core machine learning experimentation workflow.

## Implemented Features

### 1. Dataset Management

- Dataset upload
- Dataset persistence
- Dataset metadata storage
- Dataset listing
- Dataset detail pages
- Dataset status tracking

### 2. Dataset Analysis

The platform provides dataset analysis functionality including:

- Dataset dimensions
- Row and column information
- Missing-value analysis
- Data quality information
- Basic target-related analysis
- Dataset profiling functionality

### 3. Machine Learning Experiments

ModelTrail currently supports machine learning experimentation for:

- Regression
- Classification

Experiments contain information such as:

- Experiment name
- Target column
- Task type
- Experiment status
- Evaluation metrics
- Creation timestamp

### 4. Regression Evaluation

Regression experiments can provide metrics including:

- R²
- RMSE
- MAE
- MSE

### 5. Classification Evaluation

Classification experiments can provide metrics including:

- Accuracy

Additional classification metrics can be introduced in future versions where required.

### 6. Experiment Persistence

Experiment information is stored in PostgreSQL, allowing users to access experiment results after the training operation has completed.

### 7. Dashboard

The ModelTrail dashboard provides:

- Total dataset count
- Total experiment count
- Experiment success rate
- Average regression performance
- Average RMSE
- Average MAE
- Average classification accuracy
- Regression/classification breakdown
- Recent experiments
- Recent datasets
- Model performance timeline

### 8. Performance Timeline

The dashboard provides a timeline of completed experiments.

Regression experiments use:

**R²**

as their primary displayed metric.

Classification experiments use:

**Accuracy**

as their primary displayed metric.

### 9. REST API

The backend exposes REST API endpoints through FastAPI.

The frontend communicates with the backend through HTTP requests.

### 10. Automated Testing

The backend includes automated tests using pytest.

The current verified backend test suite contains:

- Dashboard tests
- Dataset tests
- Experiment tests
- Main application/health tests

Current verified result:

**25 tests passed**

---

# F. Technology Stack

## Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

## Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- Recharts
- Lucide React

## Data Processing & Machine Learning

- Pandas
- NumPy
- Scikit-learn

## Database

- PostgreSQL
- psycopg

## Testing

- pytest
- HTTP client testing
- FastAPI TestClient

## Development Tools

- Git
- GitHub
- Visual Studio Code / Antigravity
- PowerShell
- Uvicorn

---

# G. System Architecture

ModelTrail follows a **Modular Monolith** architecture for the current version.

The architecture intentionally avoids unnecessary microservices and distributed infrastructure during the initial development stages.

```text
+-------------------------------------------------------------+
|                         Browser                             |
|                                                             |
|              Next.js / React Frontend                       |
|                                                             |
|  Dashboard | Datasets | Experiments | Predictions           |
+-----------------------------+-------------------------------+
                              |
                              | HTTP / REST
                              |
+-----------------------------+-------------------------------+
|                     FastAPI Backend                         |
|                                                             |
|  API Routes | Validation | Application Logic               |
+-----------------------------+-------------------------------+
                              |
              +---------------+---------------+
              |                               |
              v                               v
+-----------------------------+   +---------------------------+
|      ML / Data Services     |   |     Database Layer        |
|                             |   |                           |
| Pandas                      |   | SQLAlchemy                |
| NumPy                       |   | PostgreSQL                |
| Scikit-learn                |   |                           |
+-----------------------------+   +---------------------------+
