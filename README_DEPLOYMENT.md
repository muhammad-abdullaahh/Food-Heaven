# FoodHeaven — Deployment & Architecture Guide

FoodHeaven has been decoupled into a modern, cloud-native serverless architecture designed for 100% free hosting on **Vercel** and **Supabase**:

- **Database**: Supabase PostgreSQL
- **Backend API**: Python Serverless WSGI on Vercel
- **Frontend**: Responsive Single-Page Application on Vercel (Tailwind CSS, FontAwesome)

---

## 1. Database Setup (Supabase)

1. Log into your [Supabase Dashboard](https://supabase.com).
2. Create a new project (e.g. `foodheaven-db`).
3. Open the **SQL Editor** tab from the left sidebar.
4. Copy and execute the contents of [`database/supabase_schema.sql`](file:///C:/Users/abdul/Desktop/Food-Heaven/database/supabase_schema.sql).
5. Copy and execute the contents of [`database/seed_data.sql`](file:///C:/Users/abdul/Desktop/Food-Heaven/database/seed_data.sql) to seed 24 artisan menu items.
6. Copy your project connection string from **Project Settings > Database > Connection String (URI)**:
   ```text
   postgresql://postgres.[project-ref]:[YOUR-PASSWORD]@aws-0-[region].pooler.supabase.com:6543/postgres
   ```
   > **Note on Special Characters**: If your database password contains characters like `@`, URL-encode them (e.g. replace `@` with `%40`).

---

## 2. Backend Deployment (Vercel)

1. Open [Vercel Dashboard](https://vercel.com/dashboard) and click **Add New > Project**.
2. Select your `Food-Heaven` repository.
3. Configure the Project Settings:
   - **Framework Preset**: `Other`
   - **Root Directory**: `backend` *(Click Edit and choose `backend`)*
4. Expand **Environment Variables** and add:
   - `DATABASE_URL`: Your Supabase connection string from Step 1.
   - `FOODHEAVEN_ADMIN_USERNAME`: `admin` (or your chosen username)
   - `FOODHEAVEN_ADMIN_PASSWORD`: `AdminPass123!` (or your chosen password)
   - `FOODHEAVEN_ADMIN_EMAIL`: `admin@foodheaven.com`
   - `FRONTEND_URL`: `*` (or your frontend Vercel domain)
5. Click **Deploy**.
6. Copy the assigned backend domain (e.g. `https://foodheaven-backend.vercel.app`).
   - Test it by visiting: `https://foodheaven-backend.vercel.app/api/health`

---

## 3. Frontend Deployment (Vercel)

1. In [`frontend/config.js`](file:///C:/Users/abdul/Desktop/Food-Heaven/frontend/config.js), update the `PRODUCTION_API_URL` constant with your deployed backend URL:
   ```javascript
   const PRODUCTION_API_URL = "https://foodheaven-backend.vercel.app";
   ```
2. Commit and push the updated `frontend/config.js`.
3. In [Vercel Dashboard](https://vercel.com/dashboard), click **Add New > Project**.
4. Select the `Food-Heaven` repository again.
5. Configure the Project Settings:
   - **Framework Preset**: `Other`
   - **Root Directory**: `frontend` *(Click Edit and choose `frontend`)*
   - **Build Command**: Leave empty
   - **Output Directory**: Leave empty
6. Click **Deploy**.

---

## 4. Default Admin & User Access

- **Admin Portal**: `/admin/dashboard.html`
- **Default Username**: `admin`
- **Default Password**: `AdminPass123!`
- **Promo Coupon**: Use promo code `SAVE10` at checkout for 10% off.

---

## 5. Local Docker Full-Stack Development

To run the complete stack locally using Docker:

```powershell
docker compose up --build
```

- **Frontend**: `http://localhost:3000`
- **Backend API**: `http://localhost:8081`
- **Health Check**: `http://localhost:8081/api/health`
