## Setting Up Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)

2. Create a new project or select existing one

3. Enable Gmail API:
   - Go to "APIs & Services" → "Library"
   - Search for "Gmail API" and enable it

4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth client ID"
   - Application type: "Desktop app"
   - Download the JSON file and save as `credentials.json`

5. First run will open browser for authentication
   - This creates `token.json` for future use