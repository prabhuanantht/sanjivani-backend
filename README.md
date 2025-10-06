# Sanjivani Backend

## Overview
This is the backend of the Sanjivani project, developed for SIH 2025 Problem Statement 25108: "Development of AI-powered FRA Atlas and WebGIS-based Decision Support System (DSS) for Integrated Monitoring of Forest Rights Act (FRA) Implementation."

The backend is built using FastAPI and Python, providing RESTful APIs for authentication, data digitization, asset mapping, GIS integration, and the Decision Support System.

## Features
- User authentication (JWT, Google OAuth)
- FRA data digitization and management
- AI/ML-powered asset mapping endpoints
- WebGIS data APIs
- DSS for scheme recommendations
- Integration with Supabase and other services

## Project Status
This backend is a work in progress. Features are being added and improved. Some endpoints may be incomplete or under development.

## Getting Started
1. Create a virtual environment and activate it:
   ```sh
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```sh
   pip install -r requirements.txt
   ```
3. Set up your `.env` file with required keys (see `app/core/config.py` for details)
4. Run the server:
   ```sh
   uvicorn app.main:app --reload
   ```

## Folder Structure
- `app/` – Main FastAPI app and modules
- `app/api/` – API routers and endpoints
- `app/models/` – Pydantic models and schemas
- `app/core/` – Core settings and config

## Tech Stack
- FastAPI
- Python 3.11+
- Pydantic & pydantic-settings
- Supabase
- AI/ML libraries (for asset mapping)

## Team
This project is developed by the Sanjivani team for SIH 2025. (Add team details here)

## Why This Project?
See [SIH 2025 Problem Statement](#sih-2025-problem-statement) below for full context.

## SIH 2025 Problem Statement
25108: Development of AI-powered FRA Atlas and WebGIS-based Decision Support System (DSS) for Integrated Monitoring of Forest Rights Act (FRA) Implementation. (States: Madhya Pradesh, Tripura, Odisha, Telangana)

### Problem Background
The Forest Rights Act (FRA), 2006 recognizes the rights of forest-dwelling communities over land and forest resources. However, significant challenges persist:
- Legacy records are scattered, non-digitized, and hard to verify
- No centralized, real-time visual repository (FRA Atlas)
- Lack of integration with satellite-based asset mapping
- No DSS for layering Central Sector Schemes (CSS) benefits for FRA patta holders

### Project Objectives
- Digitize and standardize legacy data
- Create an FRA Atlas using AI and satellite data
- Integrate a WebGIS portal
- Use AI/ML for asset mapping
- Build a DSS for scheme recommendations

### Target Users
- Ministry of Tribal Affairs
- District/State Welfare Departments
- Forest and Revenue Departments
- NGOs working with tribal communities

### Contact & Resources
- Email: fra-tribal@gov.in
- Phone: +011-23340513/23340473
- [FRA Guidelines](https://tribal.nic.in/FRA.aspx)

## License
This project is under active development and not yet released under a specific license.