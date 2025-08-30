import os
import json
import time
import re
from dotenv import load_dotenv
import google.generativeai as genai

# --- Configuration ---
ARTICLES_FILE = "data/articles.json"
OUTPUT_FILE = "social_media_posts.json"

# --- API Initialization ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file.")
genai.configure(api_key=GEMINI_API_KEY)


def generate_caption_with_gemini(article: dict) -> dict | None:
    """
    Generates a structured social media caption for a given article using the Gemini API.

    Args:
        article: A dictionary containing article details (title, summary, link, hashtags, image).

    Returns:
        A dictionary containing the generated caption data, or None if an error occurs.
    """
    title = article.get("title", "No Title")
    summary = article.get("summary", "")
    link = article.get("link", "")
    hashtags = ", ".join(article.get("hashtags", []))
    image = article.get("image", "No image reference")

    prompt = f"""
    You are a social media manager for a tech and defense news outlet.
    Generate a JSON object for a social media post based on the following article data.

    **Article Data:**
    - Title: "{title}"
    - Summary: {summary}
    - Provided Hashtags: {hashtags}
    - Link: {link}
    - Image Suggestion: {image}

    **Task:**
    Create a JSON object with these exact keys:
    - "hook_line": A catchy 1-2 sentence hook.
    - "summary": A concise 1-2 line summary of the key takeaway.
    - "hashtags": An array of strings, including the provided hashtags and 2-3 new relevant ones.
    - "call_to_action": A string encouraging users to read more, including the full article link.
    - "image_reference": A brief string describing the suggested image.

    The output must be a raw JSON object only.
    Example:
    {{
      "hook_line": "New technology set to revolutionize the industry!",
      "summary": "A major breakthrough promises to change the future of tech.",
      "hashtags": ["#Tech", "#Innovation", "#Future"],
      "call_to_action": "Read the full story here: {link}",
      "image_reference": "A photo of the new drone in flight."
    }}
    """

    try:
        model = genai.GenerativeModel("gemini-1.5-flash-latest")
        response = model.generate_content(prompt)
        
        # Extract the JSON object from the response text
        json_text = response.text.strip()
        match = re.search(r'\{{.*\}}', json_text, re.DOTALL)
        if not match:
            raise ValueError("No valid JSON object found in the API response.")
        
        json_text = match.group(0)
        return json.loads(json_text)

    except (json.JSONDecodeError, ValueError) as e:
        print(f"Error processing Gemini response for '{title}': {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred with the Gemini API for '{title}': {e}")
        return None

def main():
    """
    Reads articles, generates captions, and saves them to a JSON file.
    """
    if not os.path.exists(ARTICLES_FILE):
        print(f"Error: The file '{ARTICLES_FILE}' was not found.")
        print("Please run scraper.py first to generate the articles.")
        return

    try:
        with open(ARTICLES_FILE, "r", encoding="utf-8") as f:
            articles = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"Error reading '{ARTICLES_FILE}': {e}")
        return

    if not articles:
        print("No articles found in the file. Nothing to generate.")
        return

    print(f"Found {len(articles)} articles. Generating social media captions...")

    all_captions = []
    for i, article in enumerate(articles, 1):
        print(f"  ({i}/{len(articles)}) Generating caption for: '{article.get('title', 'No Title')}'")
        caption_data = generate_caption_with_gemini(article)
        if caption_data:
            caption_data['original_title'] = article.get('title')
            all_captions.append(caption_data)
        time.sleep(1)  # Avoid rate limiting

    if not all_captions:
        print("\nNo captions were generated. Exiting.")
        return

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_captions, f, indent=2, ensure_ascii=False)
    
    print(f"\nSuccess! {len(all_captions)} captions saved to '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    main()