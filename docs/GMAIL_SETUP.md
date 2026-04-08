# Connecting Gmail

Follow these steps once to allow the app to send emails from your Gmail account.

## Step 1 — Create a Google Cloud project
1. Go to https://console.cloud.google.com
2. Click the project dropdown at the top → **New Project**
3. Name it **Placement2Invoice** → click **Create**

## Step 2 — Enable the Gmail API
1. In your new project, go to **APIs & Services → Library**
2. Search for **"Gmail API"** and click it
3. Click **Enable**

## Step 3 — Configure OAuth consent screen
1. Go to **APIs & Services → OAuth consent screen**
2. Choose **External** → click **Create**
3. Fill in:
   - **App name:** Placement2Invoice
   - **User support email:** your Gmail address
   - **Developer contact email:** your Gmail address
4. Click **Save and Continue**
5. On the Scopes screen, click **Add or remove scopes**
6. Search for and add:
   - `https://www.googleapis.com/auth/gmail.compose`
   - `https://www.googleapis.com/auth/gmail.send`
7. Click **Save and Continue**
8. On Test Users, click **Add Users** and add your Gmail address
9. Click **Save and Continue** → **Back to Dashboard**

## Step 4 — Create credentials
1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → OAuth client ID**
3. Application type: **Web application**
4. Name: Placement2Invoice
5. Under **Authorized redirect URIs**, click **Add URI** and enter:
   `http://localhost:8000/gmail/callback`
6. Click **Create**
7. Click **Download JSON** on the confirmation dialog
8. Save the downloaded file as:
   `backend/storage/tokens/gmail_client_secret.json`

## Step 5 — Connect in the app
1. Start the app (run `start.bat`)
2. Open http://localhost:5173/settings
3. Click **Connect** next to Gmail
4. Sign in with your Google account and click **Allow**
5. You'll be redirected back — Settings will show your Gmail address

Done. The app can now create and send invoice emails from your Gmail account.

## Note on "unverified app" warning
Because this is a personal app in Testing mode, Google may show an "unverified app" warning.
Click **Advanced → Go to Placement2Invoice (unsafe)** to proceed. This is normal for internal tools.
