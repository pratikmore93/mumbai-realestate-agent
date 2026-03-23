from google import genai
from config import GEMINI_API_KEY
import json, time

client = genai.Client(api_key=GEMINI_API_KEY)

MODELS = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash",
]

OFFICE = "One International Center, Prabhadevi, Mumbai"
BUDGET_MIN = 35000
BUDGET_MAX = 55000
PRIORITIES = ["Low commute time", "Safe neighbourhood", "Good schools nearby", "Metro connectivity"]

AREAS_TO_CHECK = [
    "Worli",
    "Prabhadevi",
    "Dadar West",
    "Mahim",
    "Lower Parel",
    "Bandra West",
    "Parel",
    "Sewri",
    "Matunga",
    "Chembur"
]

def call_gemini(prompt):
    for model in MODELS:
        for attempt in range(3):
            try:
                print(f"    trying {model}...")
                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                err = str(e)
                if "503" in err or "UNAVAILABLE" in err:
                    wait = (attempt + 1) * 15
                    print(f"    server busy, waiting {wait}s...")
                    time.sleep(wait)
                elif "429" in err or "QUOTA" in err.upper():
                    print(f"    quota hit, trying next model...")
                    break
                elif "404" in err or "NOT_FOUND" in err:
                    print(f"    model not available, trying next...")
                    break
                else:
                    print(f"    error: {err[:120]}")
                    break
    raise Exception("All models exhausted. Try again in 30 minutes.")

def analyse_area_for_rent(area):
    prompt = f"""
You are a Mumbai rental housing expert helping a professional find a home.

PERSON PROFILE:
- Office: {OFFICE}
- Monthly rent budget: Rs {BUDGET_MIN} to Rs {BUDGET_MAX}
- Top priorities: {', '.join(PRIORITIES)}
- Family: Married with a 1 year old child

AREA TO ANALYSE: {area}, Mumbai

Please provide a detailed rental analysis for this area with:

1. commute_to_office:
   - estimated travel time by road in minutes
   - estimated travel time by metro/train in minutes
   - best transport mode recommendation
   - traffic situation morning peak hours

2. rent_estimates:
   - avg_1bhk_rent in rupees per month
   - avg_2bhk_rent in rupees per month
   - fits_budget: true or false based on Rs {BUDGET_MIN}-{BUDGET_MAX} budget

3. neighbourhood_safety:
   - safety_score out of 10
   - overall vibe (family friendly, young professionals, mixed etc)
   - crime concern level: low medium or high

4. schools_nearby:
   - list top 3 schools within 2km with name and board type
   - school_score out of 10

5. metro_connectivity:
   - nearest metro station name
   - distance from area in km
   - metro lines available
   - metro_score out of 10

6. lifestyle:
   - hospitals nearby
   - markets and grocery access
   - parks and recreation
   - restaurants and cafes vibe

7. overall_rent_score: score out of 10 for this area for this person
8. pros: list of top 3 advantages
9. cons: list of top 3 disadvantages
10. recommendation: HIGHLY RECOMMENDED or RECOMMENDED or AVERAGE or NOT RECOMMENDED
11. one_line_verdict: one sentence summary for this person

Return as JSON only. No markdown. No backticks. No extra text.
"""
    text = call_gemini(prompt)
    text = text.replace("```json","").replace("```","").strip()
    try:
        return json.loads(text)
    except:
        return {"area": area, "raw": text}

def generate_final_report(all_results):
    print("\n  Generating final rental recommendation report...")
    prompt = f"""
You are a Mumbai rental expert. A professional with a young family needs to rent a home.

THEIR SITUATION:
- Office: {OFFICE}
- Budget: Rs {BUDGET_MIN} to Rs {BUDGET_MAX} per month
- Needs: Low commute, safe neighbourhood, good schools, metro access
- Family: Married with 1 year old child

AREA ANALYSIS DATA:
{json.dumps(all_results, indent=2)}

Write a clear, practical rental guide report with these sections:

## EXECUTIVE SUMMARY
2-3 lines on best overall recommendation for this person.

## TOP 3 AREAS TO RENT (RANKED)
For each: why it suits this person, commute time, rent range, best streets/societies to look in.

## AREAS TO AVOID AND WHY
Which areas from the list to skip for this person with clear reasons.

## COMMUTE COMPARISON TABLE
Simple text table: Area | Travel Time | Mode | Monthly Rent

## SCHOOL ZONE GUIDE
Which areas have the best schools for a toddler growing up.

## METRO CONNECTIVITY GUIDE
Which areas give best metro access to Prabhadevi office.

## SWEET SPOT RECOMMENDATION
The single best area balancing commute + budget + safety + schools.
Name specific societies or streets to search on NoBroker and Housing.com.

## ACTION PLAN
Step by step what this person should do this weekend to find a flat.

Write in simple clear English. Be specific to Mumbai. Be honest about trade-offs.
"""
    return call_gemini(prompt)

if __name__ == "__main__":
    print("\n" + "="*60)
    print(" MUMBAI RENTAL FINDER - Personalised for Prabhadevi Office")
    print("="*60)
    print(f" Budget: Rs {BUDGET_MIN} - Rs {BUDGET_MAX}/month")
    print(f" Office: {OFFICE}")
    print(f" Checking {len(AREAS_TO_CHECK)} areas near your office\n")

    all_results = {}
    total = len(AREAS_TO_CHECK)

    for i, area in enumerate(AREAS_TO_CHECK, 1):
        print(f"  [{i}/{total}] Analysing {area}...")
        try:
            all_results[area] = analyse_area_for_rent(area)
            score = all_results[area].get("overall_rent_score", "?")
            verdict = all_results[area].get("recommendation", "")
            print(f"  done: {area} | Score: {score}/10 | {verdict}")
        except Exception as e:
            print(f"  failed: {area} - {e}")
            all_results[area] = {"error": str(e)}
        if i < total:
            print(f"  waiting 8s before next area...\n")
            time.sleep(8)

    with open("area_analysis.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print("\n  Raw analysis saved to area_analysis.json")

    report = generate_final_report(all_results)

    with open("mumbai_rental_report.md", "w") as f:
        f.write("# Mumbai Rental Report - Personalised for Prabhadevi Office\n\n")
        f.write(f"Office: {OFFICE}\n")
        f.write(f"Budget: Rs {BUDGET_MIN} - Rs {BUDGET_MAX}/month\n\n")
        f.write(report)

    print("  Full report saved to mumbai_rental_report.md")
    print("\n" + "="*60)
    print(report)
    print("="*60)
    print("\n  View full report anytime: cat mumbai_rental_report.md")
