import os
import json
import requests
from dotenv import load_dotenv
from requests_oauthlib import OAuth1

# Load environment variables from .env file
load_dotenv()

# --- API Credentials ---
# LinkedIn
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN")
LINKEDIN_AUTHOR_ID = os.getenv("LINKEDIN_AUTHOR_ID")

# X (Twitter)
X_API_KEY = os.getenv("X_API_KEY")
X_API_SECRET = os.getenv("X_API_SECRET")
X_ACCESS_TOKEN = os.getenv("X_ACCESS_TOKEN")
X_ACCESS_TOKEN_SECRET = os.getenv("X_ACCESS_TOKEN_SECRET")

# --- Configuration ---
POSTS_FILE = "social_media_posts.json"


def is_valid_url(url: str) -> bool:
    """Checks if the given string is a well-formed URL."""
    return isinstance(url, str) and (url.startswith("http://") or url.startswith("https://"))


def upload_linkedin_image(image_url: str) -> str | None:
    """
    Uploads an image to LinkedIn.

    This involves a two-step process:
    1. Register the upload to get an asset URN and a dedicated upload URL.
    2. Upload the image bytes to the provided URL.

    Returns the LinkedIn asset URN on success, otherwise None.
    """
    if not is_valid_url(image_url):
        print(f"    - Error: Invalid image URL: '{image_url[:70]}...'. Skipping image upload.")
        return None

    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    
    register_upload_url = "https://api.linkedin.com/v2/assets?action=registerUpload"
    register_payload = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": f"urn:li:person:{LINKEDIN_AUTHOR_ID}",
            "serviceRelationships": [{
                "relationshipType": "OWNER",
                "identifier": "urn:li:userGeneratedContent"
            }]
        }
    }

    try:
        # Step 1: Register the upload
        response = requests.post(register_upload_url, headers=headers, json=register_payload)
        response.raise_for_status()
        upload_data = response.json()
        
        asset_urn = upload_data["value"]["asset"]
        upload_url = upload_data["value"]["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
        
        # Step 2: Upload the image
        image_response = requests.get(image_url, stream=True)
        image_response.raise_for_status()
        
        upload_headers = {"Content-Type": "application/octet-stream"}
        upload_response = requests.put(upload_url, headers=upload_headers, data=image_response.content)
        upload_response.raise_for_status()
        
        print("    - Info: Image successfully uploaded to LinkedIn.")
        return asset_urn

    except requests.exceptions.RequestException as e:
        print(f"    - Error: Failed to upload image to LinkedIn. Details: {e}")
        return None


def post_to_linkedin(post_data: dict):
    """Constructs and sends a post to the LinkedIn API."""
    print("Attempting to post to LinkedIn...")
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_AUTHOR_ID:
        print("    - Warning: LinkedIn credentials not found. Skipping post.")
        return

    author_urn = f"urn:li:person:{LINKEDIN_AUTHOR_ID}"
    post_url = "https://api.linkedin.com/v2/ugcPosts"
    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    image_urn = upload_linkedin_image(post_data.get("image_reference")) if post_data.get("image_reference") else None

    full_text = (
        f"{post_data['hook_line']}\n\n"
        f"{post_data['summary']}\n\n"
        f"{post_data['hashtags']}\n\n"
        f"{post_data['call_to_action']}"
    )

    payload = {
        "author": author_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": full_text},
                "shareMediaCategory": "IMAGE" if image_urn else "NONE",
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }

    if image_urn:
        payload["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [{
            "status": "READY",
            "media": image_urn
        }]

    try:
        response = requests.post(post_url, headers=headers, json=payload)
        response.raise_for_status()
        print("    - Success: Successfully created LinkedIn post.")
    except requests.exceptions.HTTPError as e:
        print(f"    - Error: Failed to create LinkedIn post. Status: {e.response.status_code}")
        print(f"    - API Response: {e.response.text}")


def post_to_x(post_data: dict):
    """Constructs and sends a tweet to the X v2 API."""
    print("Attempting to post to X...")
    if not all([X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET]):
        print("    - Warning: X credentials not found. Skipping post.")
        return

    auth = OAuth1(X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET)
    
    full_text = (
        f"{post_data['hook_line']}\n\n"
        f"{post_data['summary']}\n\n"
        f"{post_data['hashtags']}\n\n"
        f"{post_data['call_to_action']}"
    )

    payload = {"text": full_text}
    post_url = "https://api.twitter.com/2/tweets"
    
    try:
        response = requests.post(post_url, auth=auth, json=payload)
        response.raise_for_status()
        print("    - Success: Successfully sent tweet.")
    except requests.exceptions.HTTPError as e:
        print(f"    - Error: Failed to send tweet. Status: {e.response.status_code}")
        print(f"    - API Response: {e.response.text}")


def main():
    """
    Loads post data from the JSON file and triggers the posting functions
    for each configured social media platform.
    """
    try:
        with open(POSTS_FILE, "r", encoding="utf-8") as f:
            all_posts = json.load(f)
    except FileNotFoundError:
        print(f"Error: The source file '{POSTS_FILE}' was not found. "
              "Ensure 'generate_captions.py' has been run first.")
        return
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from '{POSTS_FILE}'.")
        return

    if not all_posts:
        print("Info: No posts found in the source file. Nothing to share.")
        return

    # This script posts the first entry as a demonstration.
    post_to_share = all_posts[0]
    
    print(f"--- Initializing Auto-Poster for: '{post_to_share['hook_line']}' ---")
    post_to_linkedin(post_to_share)
    post_to_x(post_to_share)
    print("--- Auto-Posting sequence finished. ---")


if __name__ == "__main__":
    main()