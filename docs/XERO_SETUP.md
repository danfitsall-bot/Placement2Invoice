# Connecting Xero

Follow these steps once to connect your Xero account.

## Step 1 — Create a Xero account
Go to https://www.xero.com and sign up. A free trial is fine for testing.

## Step 2 — Create a Xero App
1. Go to https://developer.xero.com and sign in with your Xero credentials
2. Click **"New App"**
3. Fill in:
   - **App name:** Placement2Invoice
   - **Integration type:** Web app
   - **Company/App URL:** `http://localhost:8000`
   - **OAuth 2.0 redirect URI:** `http://localhost:8000/xero/callback`
4. Click **Create App**
5. Copy the **Client ID**
6. Click **Generate a secret** and copy the **Client Secret**

## Step 3 — Add credentials to .env
Open `backend/.env` and fill in:
```
XERO_CLIENT_ID=your_client_id_here
XERO_CLIENT_SECRET=your_client_secret_here
```

## Step 4 — Connect in the app
1. Start the app (run `start.bat`)
2. Open http://localhost:5173/settings
3. Click **Connect** next to Xero
4. Log in to Xero and click **Allow access**
5. You'll be redirected back — Settings will show **"Xero Connected"**

That's it. Invoices will now automatically appear in Xero under **Accounts → Sales → Invoices**.
