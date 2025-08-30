# Automated Social Media Content Engine

A fully automated pipeline that scrapes relevant news articles, generates engaging social media captions using AI, and posts them directly to **LinkedIn** and **X (formerly Twitter)**.

---

## How to Use

Follow these steps to set up and run the project on your computer.

---

### Prerequisites

1. **Python 3.8+**
   Download from the [official Python website](https://www.python.org/downloads/).

   > Be sure to check the box “Add Python to PATH” during installation.

2. **pip**
   Installed by default with Python. Verify by running:

   ```bash
   pip --version
   ```

---

### Step 1: Clone the Repository

1. Open your terminal or command prompt.
2. Run the following commands:

   ```bash
   git clone <your-repository-url>
   cd <repository-folder>
   ```

---

### Step 2: Create a Virtual Environment

1. Create a new virtual environment:

   ```bash
   python -m venv venv
   ```
2. Activate it:

   * On **Mac/Linux**:

     ```bash
     source venv/bin/activate
     ```
   * On **Windows**:

     ```bash
     venv\Scripts\activate
     ```

---

### Step 3: Install Dependencies

1. Install required packages:

   ```bash
   pip install -r requirements.txt
   ```

   > If `requirements.txt` is missing, generate it with:

   ```bash
   pip freeze > requirements.txt
   ```

---

### Step 4: Configure Environment Variables

1. In the project’s root folder, create a new file named `.env`.

2. Copy and paste the following template into the file:

   ```ini
   # Google Gemini API Key
   GEMINI_API_KEY="your_gemini_api_key_here"

   # LinkedIn API Credentials
   LINKEDIN_CLIENT_ID="your_linkedin_client_id"
   LINKEDIN_CLIENT_SECRET="your_linkedin_client_secret"
   LINKEDIN_ACCESS_TOKEN="your_linkedin_access_token"
   LINKEDIN_AUTHOR_ID="your_linkedin_author_id"

   # X (Twitter) API Credentials
   X_API_KEY="your_x_api_key"
   X_API_SECRET="your_x_api_secret"
   X_ACCESS_TOKEN="your_x_access_token"
   X_ACCESS_TOKEN_SECRET="your_x_access_token_secret"
   ```

3. Save the file.

---

### Step 5: Run the Workflow

Run the scripts in order:

1. **Scrape Articles**

   ```bash
   python scraper.py
   ```

   → Creates `data/articles.json`

2. **Generate Captions**

   ```bash
   python generate_captions.py
   ```

   → Creates `social_media_posts.json`

3. **Auto-Post Content**

   ```bash
   python autopost.py
   ```

   → Publishes posts to LinkedIn and X

---

### Step 6: LinkedIn API Setup (One-Time)

To get your **Client ID**, **Client Secret**, and **Author ID**:

1. Go to the [LinkedIn Developer Portal](https://www.linkedin.com/developers/).
2. Create a new app and add products:

   * *Share on LinkedIn*
   * *Sign In with LinkedIn (OpenID Connect)*
3. Copy your **Client ID** and **Client Secret** into `.env`.
4. Generate an access token using OAuth and add it as `LINKEDIN_ACCESS_TOKEN`.
5. Get your `Author ID` by calling:

   ```bash
   curl -X GET "https://api.linkedin.com/v2/userinfo" \
        -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
   ```

   Add the `sub` value as `LINKEDIN_AUTHOR_ID` in `.env`.

---

✅ That’s it! The pipeline will now:
**scrape → generate → publish** your social media posts automatically.
