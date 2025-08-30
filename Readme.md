Automated Social Media Content Engine
This project is a fully automated content pipeline that scrapes relevant news articles, uses a generative AI to create engaging social media captions, and posts them directly to LinkedIn and X (formerly Twitter).

Features
Automated Scraping: Monitors RSS feeds for articles based on specific keywords.

Intelligent Content Generation: Utilizes the Google Gemini API to transform raw article text into structured, social media-ready posts.

Multi-Platform Auto-Posting: Publishes the generated content directly to LinkedIn and X via their respective APIs.

Environment-Based Configuration: Securely manages all API keys and credentials using a .env file.

Robust Image Handling: Intelligently finds the best possible thumbnail for each article, from the RSS feed to the source page itself.

Workflow Overview
The entire process is designed as a sequential pipeline, where the output of one script becomes the input for the next.

+-----------------+      +-------------------------+      +--------------------------+
|                 |      |                         |      |                          |
|  scraper.py     +------>  generate_captions.py   +------>  autopost.py              |
|                 |      |                         |      |                          |
+-------+---------+      +------------+------------+      +-------------+------------+
        |                             |                               |
        v                             v                               v
[ data/articles.json ]  [ social_media_posts.json ]        [ LinkedIn & X Posts ]
 (Raw Scraped Data)    (AI-Generated Captions)           (Live on Social Media)

Core Components
The project is composed of three main Python scripts that must be run in order.

1. scraper.py
This script is the starting point of the pipeline. It acts as a specialized news aggregator.

Functionality:

Fetches the latest entries from a predefined list of RSS feeds (e.g., Google News).

Filters these entries based on a list of KEYWORDS to find relevant articles.

For each relevant article, it follows the link to the source page.

It scrapes the full text content and intelligently searches for the best-quality thumbnail image.

Output:

Creates a file named data/articles.json containing a list of structured objects, each with the article's title, link, full text, and best-found image URL.

2. generate_captions.py
This script takes the raw data from the scraper and uses generative AI to create high-quality social media content.

Functionality:

Reads the data/articles.json file.

For each article, it sends the title and full text to the Google Gemini API.

It provides a specific JSON schema to the API, instructing it to return a structured response containing a hook line, a short summary, hashtags, a call-to-action, and the image reference.

Output:

Creates a file named social_media_posts.json. This file contains the final, ready-to-publish content for each article in a clean, structured format.

3. autopost.py
This is the final script in the pipeline, responsible for publishing the content.

Functionality:

Reads the social_media_posts.json file.

Connects to the LinkedIn and X APIs using the credentials stored in the .env file.

For each post, it constructs the API request, including uploading the image (for LinkedIn) and formatting the text.

It sends the request to publish the post.

Output:

Logs the success or failure of each API call to the console.

Creates new posts on your configured LinkedIn and X accounts.

Setup and Installation
Prerequisites
Python 3.8+

pip for package installation

1. Clone the Repository
Clone this project to your local machine.

git clone <your-repository-url>
cd <repository-folder>

2. Create a Virtual Environment
It is highly recommended to use a virtual environment.

python -m venv venv
source venv/bin/activate  # On Windows, use `venv\Scripts\activate`

3. Install Dependencies
Install all the required Python packages.

pip install -r requirements.txt

(Note: You may need to create a requirements.txt file by running pip freeze > requirements.txt)

4. Configure Environment Variables
This is the most critical setup step. All API keys and secrets are managed via a .env file for security.

Create a new file named .env in the root directory of the project.

Copy and paste the following template into the file and fill in your credentials.

# Google Gemini API Key
GEMINI_API_KEY="your_gemini_api_key_here"

# -- LinkedIn API Credentials --
# Your app's Client ID
LINKEDIN_CLIENT_ID="your_linkedin_client_id"
# Your app's Client Secret
LINKEDIN_CLIENT_SECRET="your_linkedin_client_secret"
# The long-lived token you generated
LINKEDIN_ACCESS_TOKEN="your_linkedin_access_token"
# Your personal profile ID (the 'sub' value)
LINKEDIN_AUTHOR_ID="your_linkedin_author_id"

# -- X (Twitter) API Credentials --
X_API_KEY="your_x_api_key"
X_API_SECRET="your_x_api_secret"
X_ACCESS_TOKEN="your_x_access_token"
X_ACCESS_TOKEN_SECRET="your_x_access_token_secret"

How to Run the Workflow
Run the scripts from your terminal in the following order:

Step 1: Scrape the Articles

python scraper.py

This will create data/articles.json.

Step 2: Generate Social Media Content

python generate_captions.py

This will read data/articles.json and create social_media_posts.json.

Step 3: Post to Social Media

python autopost.py

This will read social_media_posts.json and publish the content.

Appendix: LinkedIn API Configuration Guide
Obtaining the correct LinkedIn credentials involves a multi-step OAuth 2.0 process.

1. Create a LinkedIn Developer App
Go to the LinkedIn Developer Portal and click "Create app".

Fill in your app details.

2. Add Required Products
In your app's dashboard, navigate to the Products tab.

Add the following two products. Access is typically granted instantly.

Share on LinkedIn

Sign In with LinkedIn using OpenID Connect

3. Get Your Client ID and Secret
Navigate to the Auth tab in your app's dashboard.

Your Client ID and Client Secret will be listed here. Add them to your .env file.

4. Generate a Long-Lived Access Token (Three-Legged OAuth)
This process authorizes your app to act on your behalf.

Part A: Get an Authorization Code

Construct the following URL in a text editor, replacing YOUR_CLIENT_ID with your app's Client ID. This URL requests the necessary permissions to read your profile (openid profile) and post content (w_member_social).

[https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=YOUR_CLIENT_ID&redirect_uri=https://www.google.com&scope=openid%20profile%20w_member_social](https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=YOUR_CLIENT_ID&redirect_uri=https://www.google.com&scope=openid%20profile%20w_member_social)

Paste the complete URL into your browser (preferably in an Incognito window to avoid extension conflicts).

Authorize the app. You will be redirected to google.com.

Copy the code value from the URL in your browser's address bar. It's a very long string. This code is only valid for a few minutes.

Part B: Exchange the Code for an Access Token

Use the provided get_token.py helper script or a curl command to send a POST request to LinkedIn. You must provide your Client ID, Client Secret, and the new Authorization Code.

The successful response will contain your access_token. This is the token you need for API requests.

Part C: Get Your Author ID

With your new access token, make a GET request to the /v2/userinfo endpoint.

curl -X GET '[https://api.linkedin.com/v2/userinfo](https://api.linkedin.com/v2/userinfo)' -H 'Authorization: Bearer YOUR_ACCESS_TOKEN'

The response will contain your profile information. Your Author ID is the value of the sub field.

Add the access_token and the sub value (as LINKEDIN_AUTHOR_ID) to your .env file.