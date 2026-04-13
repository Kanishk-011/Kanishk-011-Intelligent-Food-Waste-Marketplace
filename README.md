# 🌿 Intelligent Food Waste Marketplace

An end-to-end **Machine Learning SaaS platform** that predicts food surplus using AI and connects local vendors with consumers through a real-time marketplace — reducing waste, saving money, and protecting the environment.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **ML Surplus Forecaster** | XGBoost regression model trained on 12,000+ historical records using sales, weather, and holiday data |
| ⚡ **One-Tap Listing** | Vendors push predicted surplus to the marketplace in a single click |
| 📍 **Geolocated Marketplace** | Consumers see listings filtered by proximity (Haversine formula, configurable radius) |
| 📱 **QR Code Reservations** | Secure Base64 QR codes generated for in-person pickup verification |
| 💳 **Stripe Payments** | Checkout session integration for processing bag reservations (test mode ready) |
| 📧 **Email Notifications** | Transactional HTML emails sent to both consumer (QR receipt) and vendor (sold alert) via FastAPI-Mail |
| 📲 **Progressive Web App** | Installable on mobile devices with offline caching via Vite PWA plugin |
| 🏪 **Self-Service Onboarding** | New vendors register, set up their shop, and add products — all from the UI |
| 🤖 **Cold-Start ML Resolver** | Auto-generates 14 days of synthetic sales history so new products get instant AI predictions |
| ♻️ **Impact Tracker** | Real-time sustainability dashboard: CO₂ prevented, water saved, meals provided, trees equivalent |
| 🔐 **JWT Role-Based Auth** | Secure vendor vs. consumer permissions with bcrypt password hashing |

---

## 🛠️ Tech Stack

### Backend
| Technology | Purpose |
|-----------|---------|
| Python 3.10+ / FastAPI | High-performance async API framework |
| SQLAlchemy 2.0 (async) | ORM with SQLite for MVP |
| XGBoost + Scikit-learn | Demand forecasting ML engine |
| JWT + bcrypt | Authentication & security |
| FastAPI-Mail | Transactional email service |
| Stripe SDK | Payment processing |

### Frontend
| Technology | Purpose |
|-----------|---------|
| React 18 + Vite | Fast SPA framework |
| Tailwind CSS v4 | Glassmorphic dark-theme design system |
| Recharts | Data visualization (impact charts) |
| Lucide React | Modern icon library |
| vite-plugin-pwa | Progressive Web App support |

---

## 📂 Project Structure

```
food-wasted/
├── backend/
│   ├── app/
│   │   ├── auth/           # Registration, login, JWT logic
│   │   ├── claims/         # QR code generation & reservation
│   │   ├── core/           # DB config, security, email service
│   │   ├── dashboard/      # Vendor dashboard, impact metrics, product CRUD
│   │   ├── listings/       # Haversine geo-filtered marketplace
│   │   ├── payments/       # Stripe checkout & webhook simulation
│   │   ├── predictions/    # ML prediction endpoint
│   │   ├── models.py       # SQLAlchemy schema (6 tables)
│   │   └── main.py         # App factory with lifespan events
│   ├── ml/
│   │   ├── predictor.py    # Online inference handler
│   │   ├── train_model.py  # Model training & serialization
│   │   └── model.joblib    # Trained XGBoost artifact
│   ├── scripts/
│   │   └── seed_data.py    # Generates 12,000+ mock sales records
│   └── requirements.txt
├── frontend/
│   ├── public/
│   │   └── images/         # Hero images, illustrations, PWA icons
│   ├── src/
│   │   ├── api/            # Axios client with JWT interceptors
│   │   ├── context/        # Global auth state management
│   │   ├── pages/          # Login, Register, Dashboard, Marketplace, Impact, PaymentSuccess
│   │   ├── App.jsx         # Routing & navigation layout
│   │   └── index.css       # Design system (glassmorphism, animations, badges)
│   ├── vite.config.js      # Vite + PWA plugin configuration
│   └── package.json
└── README.md
```

---

## 🚀 Getting Started

### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Linux/Mac
.\venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Seed the database with demo vendors and 12,000+ sales records
python -m scripts.seed_data

# Train the XGBoost forecasting model
python -m ml.train_model

# Start the API server
uvicorn app.main:app --reload
```
> Backend runs at **http://localhost:8000** — Swagger docs at `/docs`

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```
> Frontend runs at **http://localhost:5173**

---

## ☁️ Cloud Deployment

This project is pre-configured for seamless cloud deployment using **Vercel** and **Render**.

### Backend (Render)
1. Fork or push this repository to GitHub.
2. Log into [Render](https://render.com/) and click **New Blueprint Instance**.
3. Select the repository. Render will automatically detect the `render.yaml` configuration.
4. It will provision a Python web service and attach a **1GB Persistent Disk** for your SQLite database so you never lose data on restarts.
5. Provide the `FRONTEND_URL` environment variable to ensure CORS works smoothly.

### Frontend (Vercel)
1. Log into [Vercel](https://vercel.com/) and create a **New Project**.
2. Select the repository and set the **Root Directory** to `frontend`.
3. Set the Framework Preset to **Vite**.
4. Add an Environment Variable named `VITE_API_URL` pointing to your new Render backend URL (e.g., `https://your-backend.onrender.com`).
5. Deploy. The included `vercel.json` ensures React Router handles page refreshes correctly.

---

## 🧑‍💻 Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| **Vendor** (Bakery) | `baker@demo.com` | `password123` |
| **Consumer** | `consumer1@demo.com` | `password123` |

Or register a brand-new vendor account to experience the full onboarding flow!

---

## 🔄 User Flows

### Vendor Flow
1. **Register** → Select "Sell Surplus" → Create Account
2. **Set Up Shop** → Enter business name, type, and location
3. **Add Products** → Define items (AI auto-generates 14 days of sales history)
4. **Predict Surplus** → Click to trigger XGBoost forecasting
5. **One-Tap List** → Instantly push surplus to the marketplace at a discount

### Consumer Flow
1. **Register** → Select "Buy Deals" → Create Account
2. **Browse Marketplace** → View nearby surplus bags with distance and pickup times
3. **Reserve Bag** → Click to proceed through Stripe checkout
4. **Receive QR Code** → Show QR code at the store for pickup verification

---

## 🌍 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login and receive JWT |
| GET | `/auth/me` | Get current user profile |
| POST | `/predict` | ML-powered surplus prediction |
| POST | `/listings/list-bag` | Create a marketplace listing |
| GET | `/listings/browse` | Browse listings by geolocation |
| PATCH | `/claims/claim/{id}` | Reserve a listing (direct) |
| POST | `/payments/checkout/{id}` | Create Stripe checkout session |
| POST | `/payments/confirm/{id}` | Confirm payment & send emails |
| POST | `/vendor/setup` | Create vendor business profile |
| POST | `/vendor/products` | Add product with ML history backfill |
| GET | `/vendor/dashboard` | Vendor dashboard data |
| GET | `/impact` | Global sustainability metrics |

---

*Built to tackle food waste intelligently through localized ML and beautifully responsive interfaces.* 🌱
