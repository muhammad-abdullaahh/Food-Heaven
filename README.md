# FoodHeaven 🍽️

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Visit%20App-0070F3?style=for-the-badge&logo=vercel&logoColor=white)](https://food-heaven-frontend.vercel.app/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-Frontend-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)

A modern, full-stack restaurant ordering and table reservation platform powered by a **Python WSGI REST API**, **Supabase PostgreSQL**, **Docker**, and a decoupled responsive frontend deployed on **Vercel**.

---

<p align="center">
  <img src="assets/banner.png" alt="FoodHeaven Banner" width="100%">
</p>

---

## 🌐 Live Links

- **Live Web App:** [https://food-heaven-frontend.vercel.app/](https://food-heaven-frontend.vercel.app/)
- **Backend API Health Check:** [https://food-heaven-virid.vercel.app/api/health](https://food-heaven-virid.vercel.app/api/health)

---

## 🗺️ Navigation Index

1. [📖 Overview](#-overview)
2. [✨ Key Features](#-key-features)
3. [🏗️ Architecture & Tech Stack](#️-architecture--tech-stack)
4. [📂 Project Structure](#-project-structure)
5. [🛠️ Getting Started](#️-getting-started)
6. [🧪 Testing](#-testing)
7. [🚀 Cloud Deployment](#-cloud-deployment)
8. [📦 Legacy Reference](#-legacy-reference)

---

## 📖 Overview

**FoodHeaven** bridges customer engagement and restaurant operations with a clean, decoupled 3-tier architecture. Diners can browse dynamic menus, place online orders, and reserve tables in real time, while restaurant staff manage orders, reservations, menu items, and users from a role-protected admin dashboard.

---

## ✨ Key Features

### 🌍 Customer Interface
- **Modern Responsive UI:** Dark-mode-first aesthetic built with Tailwind CSS and custom styling across mobile, tablet, and desktop.
- **Dynamic Menu:** Browse dishes by category with real-time search, filtering, and availability status.
- **Online Ordering & Cart:** Persistent shopping cart, promo code support, checkout flow, and order tracking.
- **Table Reservations:** Real-time booking system with party size, date/time selection, and special requests.
- **Live Business Status:** Dynamic footer "Working Hours" status indicator (Open/Closed).

### 🛡️ Admin Dashboard
- **Role-Protected Staff Access:** Stateless token authentication and role-based access control for administrators.
- **Menu Management:** Create, edit, price, and toggle availability of dishes in real time.
- **Order Command Center:** Track incoming orders and update order statuses (`Pending` → `Preparing` → `Completed`).
- **Reservation Book & User Management:** Manage upcoming bookings, customer inquiries, and staff accounts (`POST /api/admin/users`).

---

## 🏗️ Architecture & Tech Stack

FoodHeaven runs on a decoupled **3-tier serverless architecture**:

- **Backend API:** Python 3.12 WSGI REST API (`backend/server.py`, `backend/api/`, `backend/core/`) deployed as Vercel Serverless Functions
- **Database:** PostgreSQL hosted on Supabase (`psycopg` driver, schema & seed SQL in `database/`)
- **Frontend:** Responsive HTML5, Tailwind CSS, and modular Vanilla JavaScript (`frontend/`)
- **Containerization:** Docker & Docker Compose (`backend/Dockerfile`, `docker-compose.yml` with Nginx for frontend)

---

## 📂 Project Structure

```text
Food-Heaven/
├── backend/                 # Python 3.12 WSGI API, core modules, tests & Vercel config
│   ├── api/                 # Serverless entrypoints for Vercel
│   ├── core/                # HTTP app, routing, database & auth logic
│   ├── tests/               # Automated system tests (test_system.py)
│   ├── Dockerfile           # Python 3.12-slim container image
│   ├── requirements.txt     # psycopg[binary]
│   ├── server.py            # Threaded local WSGI server
│   └── vercel.json          # Serverless route rewrites
├── frontend/                # Decoupled web client & admin dashboard
│   ├── admin/               # Admin dashboard views
│   ├── css/                 # Stylesheets
│   ├── js/                  # API client & UI logic
│   ├── config.js            # Environment-aware API base URL config
│   └── *.html               # Customer pages (index, menu, cart, reservation, etc.)
├── database/                # PostgreSQL schema and seed scripts
├── docker-compose.yml       # Local multi-container setup (backend + nginx frontend)
└── README_DEPLOYMENT.md     # Step-by-step Supabase & Vercel deployment guide
```

---

## 🛠️ Getting Started

### Option 1: Docker Full-Stack (Recommended)

Run both the Python backend and Nginx frontend locally with one command:

```bash
git clone https://github.com/muhammad-abdullaahh/Food-Heaven.git
cd Food-Heaven
docker compose up --build
```

- **Frontend:** `http://localhost:3000`
- **Backend API:** `http://localhost:8081`
- **Health Check:** `http://localhost:8081/api/health`

*(Configure `DATABASE_URL`, `FOODHEAVEN_ADMIN_USERNAME`, `FOODHEAVEN_ADMIN_PASSWORD`, and `FOODHEAVEN_ADMIN_EMAIL` via environment variables or a `.env` file as needed.)*

### Option 2: Local Python Setup

1. **Install dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```
2. **Start the backend server:**
   ```bash
   python backend/server.py
   ```
   The API will listen on `http://localhost:8081`.
3. **Serve `frontend/`** using any local static server (e.g. `python -m http.server 3000 --directory frontend`).

---

## 🧪 Testing

Run the backend automated test suite:

```bash
python -m unittest discover -s backend/tests
```

---

## 🚀 Cloud Deployment

For full instructions on setting up **Supabase PostgreSQL** and deploying both `backend/` and `frontend/` to **Vercel**, see [`README_DEPLOYMENT.md`](README_DEPLOYMENT.md).

---

## 📦 Legacy Reference

Earlier academic versions of this project built with **ASP.NET Core MVC (C#)** and **SQL Server** remain in the repository root for historical reference. All active development and live deployments use the decoupled **Python + PostgreSQL** architecture in `backend/`, `frontend/`, and `database/`.
