import asyncio
import json
from scraper import run_all_scrapers
from google import genai
from config import GEMINI_API_KEY
import time

client = genai.Client(api_key=GEMINI_API_KEY)

MODELS = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash",
]

OFFICE = "One International Center, Prabhadevi, Mumbai"

def call_gemini(prompt):
    for model in MODELS:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model, contents=prompt
                )
                return response.text
            except Exception as e:
                err = str(e)
                if "503" in err or "UNAVAILABLE" in err:
                    wait = (attempt + 1) * 15
                    print(f"    busy, waiting {wait}s...")
                    time.sleep(wait)
                elif "429" in err or "QUOTA" in err.upper():
                    print(f"    quota hit, trying next model...")
                    break
                else:
                    print(f"    error: {err[:100]}")
                    break
    raise Exception("All models exhausted.")

def analyse_live_listings(area, live_data):
    nb_listings      = live_data.get("nobroker", {}).get("listings", [])
    housing_listings = live_data.get("housing", {}).get("listings", [])
    all_listings     = nb_listings + housing_listings

    if not all_listings:
        return {
            "area": area,
            "status": "no_listings_found",
            "recommendation": "Check manually on NoBroker"
        }

    prompt = f"""
You are a Mumbai rental expert helping a family find a home near Prabhadevi.

OFFICE: {OFFICE}
BUDGET: Rs 35000 to Rs 55000 per month
FAMILY: Married couple with 1 year old child
PRIORITIES: Short commute, safe area, good schools, metro access

AREA: {area}
LIVE LISTINGS FROM NOBROKER AND HOUSING.COM:
{json.dumps(all_listings, indent=2)}

Based on these REAL listings:
1. What is the actual price range available in budget?
2. Which specific listings look best for this family?
3. Commute time from {area} to Prabhadevi office
4. Safety and family friendliness of this area
5. Schools nearby for toddler
6. Overall score out of 10 for this family
7. Top 3 specific listings to visit this weekend with details
8. Any red flags in these listings to avoid

Be specific. Reference actual listing details from the data above.
Return as JSON only. No markdown. No backticks.
"""
    text = call_gemini(prompt)
    text = text.replace("```json","").replace("```","").strip()
    try:
        return json.loads(text)
    except:
        return {"area": area, "raw_analysis": text}

def generate_final_shortlist(all_analyses, live_data):
    prompt = f"""
You are a Mumbai rental expert. A family needs to rent near Prabhadevi.

OFFICE: {OFFICE}
BUDGET: Rs 35000 to Rs 55000 per month
FAMILY: Married with 1 year old child

LIVE LISTINGS AND ANALYSIS:
{json.dumps(all_analyses, indent=2)}

Create a FINAL SHORTLIST REPORT:

## TOP 5 FLATS TO VISIT THIS WEEKEND
For each flat: area, price, BHK, why it suits this family, link if available.

## BEST AREA OVERALL
Single best area with clear reasoning for this family.

## COMMUTE REALITY CHECK
Honest commute time from each area to One International Center Prabhadevi.

## NEGOTIATION TIPS
How to negotiate rent in current Mumbai market for these areas.

## RED FLAGS TO WATCH
What to check during flat visits for a family with a toddler.

## SEARCH LINKS
Direct NoBroker and Housing.com search URLs for top 3 areas.

Be very specific. Give real actionable advice.
"""
    return call_gemini(prompt)

async def main():
    print("\n" + "="*60)
    print("  MUMBAI RENTAL FINDER - PHASE 2 LIVE SEARCH")
    print("="*60)

    # Step 1: Scrape live listings
    print("\n  STEP 1: Scraping live listings...")
    live_data = await run_all_scrapers()

    total_found = sum(v["total_listings"] for v in live_data.values())
    print(f"\n  Total live listings found: {total_found}")

    # Step 2: AI analysis of real listings
    print("\n  STEP 2: AI analysing real listings...")
    all_analyses = {}

    for i, (area, data) in enumerate(live_data.items(), 1):
        print(f"\n  [{i}/{len(live_data)}] Analysing live listings for {area}...")
        all_analyses[area] = analyse_live_listings(area, data)
        score = all_analyses[area].get("overall_score", "?")
        print(f"  done: {area} | Score: {score}/10")
        time.sleep(8)

    with open("live_analysis.json", "w") as f:
        json.dump(all_analyses, f, indent=2)
    print("\n  Live analysis saved to live_analysis.json")

    # Step 3: Generate final shortlist
    print("\n  STEP 3: Generating your personal shortlist...")
    final_report = generate_final_shortlist(all_analyses, live_data)

    with open("final_shortlist.md", "w") as f:
        f.write("# Your Personal Mumbai Rental Shortlist\n\n")
        f.write(f"Office: {OFFICE}\n")
        f.write("Budget: Rs 35,000 - Rs 55,000/month\n\n")
        f.write(final_report)

    print("\n" + "="*60)
    print(final_report)
    print("="*60)
    print("\n  Files saved:")
    print("  live_listings.json  - all raw listings from NoBroker+Housing")
    print("  live_analysis.json  - AI analysis of real listings")
    print("  final_shortlist.md  - your personal rental shortlist")
    print("\n  Copy report to Windows Desktop:")
    print("  cp final_shortlist.md /mnt/c/Users/pratik_more/Desktop/")

if __name__ == "__main__":
    asyncio.run(main())
