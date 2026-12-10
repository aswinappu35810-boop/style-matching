# Style Match

Upload a photo of clothing you own and get matching outfits filtered by occasion, size and budget.

Django, Tailwind CSS, JavaScript, LangChain, Chroma and Gemini. Product data comes from
Shopify stores' public `/products.json` feeds.

## Pages

| URL | Page |
|---|---|
| `/` | Home: what the site does, trending products, how it works |
| `/signup/`, `/login/` | Accounts (email and password) |
| `/dashboard/` | Search and filter products, with links to search Amazon, Flipkart, Myntra, Ajio and Meesho |
| `/history/` | Saved searches (search again or delete) and photo matches |
| `/match/` | Upload a photo and get AI outfits |

Colors and animations live in `static/css/app.css` and `static/js/app.js`.

## Setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # then set SECRET_KEY and GEMINI_API_KEY
.\.venv\Scripts\python.exe manage.py migrate
```

## Load products

```powershell
.\.venv\Scripts\python.exe manage.py import_shopify www.bonkerscorner.com neemans.com --max 100
.\.venv\Scripts\python.exe manage.py import_shopify thebearhouse.com --gender men --max 100
.\.venv\Scripts\python.exe manage.py import_shopify www.libas.in --gender women --max 100
.\.venv\Scripts\python.exe manage.py build_index
```

Run `build_index --rebuild` after re-importing, so changed products are embedded again.

## Run

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000

## Test

```powershell
.\.venv\Scripts\python.exe manage.py test
```

## Before going public

- Get permission from each store whose products you show.
- Set `DEBUG=False`, serve static and media files properly, and compile Tailwind.
- Add rate limiting to the upload form and delete old uploads.
