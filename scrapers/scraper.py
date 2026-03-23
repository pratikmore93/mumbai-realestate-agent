import asyncio
import json
import time
from playwright.async_api import async_playwright
from config import NOBROKER_EMAIL, NOBROKER_PASS, HOUSING_EMAIL, HOUSING_PASS

AREAS = ["Dadar West", "Mahim", "Lower Parel", "Worli", "Parel"]
BUDGET_MAX = 40000
BUDGET_MIN = 35000

async def scrape_nobroker(playwright):
    print("\n  Launching NoBroker scraper...")
    browser = await playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    )
    page = await context.new_page()
    all_listings = {}

    try:
        print("  Logging into NoBroker...")
        await page.goto("https://www.nobroker.in/", timeout=30000)
        await asyncio.sleep(3)

        # Click login button
        try:
            await page.click("text=Login", timeout=5000)
            await asyncio.sleep(2)
        except:
            await page.goto("https://www.nobroker.in/login", timeout=30000)
            await asyncio.sleep(2)

        # Enter phone or email
        try:
            await page.fill('input[type="text"]', NOBROKER_EMAIL, timeout=5000)
            await asyncio.sleep(1)
            await page.keyboard.press("Enter")
            await asyncio.sleep(2)
        except Exception as e:
            print(f"  Login field error: {e}")

        # Enter password if shown
        try:
            await page.fill('input[type="password"]', NOBROKER_PASS, timeout=5000)
            await page.keyboard.press("Enter")
            await asyncio.sleep(3)
            print("  NoBroker login submitted")
        except:
            print("  Password field not found - may use OTP login")
            print("  Proceeding with public search instead...")

        # Search each area
        for area in AREAS:
            print(f"\n  Searching NoBroker: {area}...")
            area_slug = area.lower().replace(" ", "-")
            url = f"https://www.nobroker.in/property/rent/flat/mumbai/{area_slug}?budget={BUDGET_MIN},{BUDGET_MAX}"

            await page.goto(url, timeout=30000)
            await asyncio.sleep(4)

            # Scroll to load more listings
            for _ in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)

            # Extract listings
            listings = await page.evaluate("""() => {
                const results = [];
                const cards = document.querySelectorAll(
                    '.jsx-card, .property-card, [class*="card"], [class*="listing"]'
                );
                cards.forEach(card => {
                    const text = card.innerText || '';
                    if (text.includes('BHK') && (text.includes('₹') || text.includes('rent'))) {
                        const priceMatch = text.match(/₹[\d,]+/);
                        const bhkMatch = text.match(/\d\s*BHK/i);
                        const sqftMatch = text.match(/(\d+)\s*sq\.?ft/i);
                        const societyEl = card.querySelector('h2, h3, [class*="title"], [class*="name"]');
                        const localityEl = card.querySelector('[class*="locality"], [class*="area"]');
                        const linkEl = card.querySelector('a');

                        if (priceMatch && bhkMatch) {
                            results.push({
                                price: priceMatch[0],
                                bhk: bhkMatch[0],
                                sqft: sqftMatch ? sqftMatch[1] : null,
                                society: societyEl ? societyEl.innerText.trim().substring(0, 50) : null,
                                locality: localityEl ? localityEl.innerText.trim() : null,
                                link: linkEl ? linkEl.href : null
                            });
                        }
                    }
                });
                return results.slice(0, 20);
            }""")

            if listings:
                all_listings[area] = {"source": "nobroker", "count": len(listings), "listings": listings}
                print(f"  Found {len(listings)} listings in {area}")
            else:
                print(f"  No listings parsed for {area} - saving page source for debug")
                content = await page.content()
                with open(f"debug_{area.replace(' ','_')}.html", "w") as f:
                    f.write(content[:5000])
                all_listings[area] = {"source": "nobroker", "count": 0, "listings": [], "note": "check debug html"}

            await asyncio.sleep(5)

    except Exception as e:
        print(f"  NoBroker error: {e}")
    finally:
        await browser.close()

    return all_listings

async def scrape_housing(playwright):
    print("\n  Launching Housing.com scraper...")
    browser = await playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    )
    page = await context.new_page()
    all_listings = {}

    try:
        print("  Going to Housing.com...")
        await page.goto("https://housing.com/", timeout=30000)
        await asyncio.sleep(3)

        for area in AREAS:
            print(f"\n  Searching Housing.com: {area}...")
            area_slug = area.lower().replace(" ", "-")
            url = f"https://housing.com/rent/flats-in-{area_slug}-mumbai"

            await page.goto(url, timeout=30000)
            await asyncio.sleep(4)

            for _ in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)

            listings = await page.evaluate("""() => {
                const results = [];
                const cards = document.querySelectorAll(
                    '[data-testid*="card"], [class*="card"], [class*="listing"], [class*="property"]'
                );
                cards.forEach(card => {
                    const text = card.innerText || '';
                    if (text.includes('BHK') && text.includes('₹')) {
                        const priceMatch = text.match(/₹[\d,.]+\s*(\/mo|per month|L|Cr)?/i);
                        const bhkMatch  = text.match(/\d\s*BHK/i);
                        const sqftMatch = text.match(/(\d+)\s*sq\.?ft/i);
                        const titleEl   = card.querySelector('h2, h3, [class*="title"]');
                        const linkEl    = card.querySelector('a');
                        if (priceMatch && bhkMatch) {
                            results.push({
                                price: priceMatch[0],
                                bhk: bhkMatch[0],
                                sqft: sqftMatch ? sqftMatch[1] : null,
                                title: titleEl ? titleEl.innerText.trim().substring(0, 60) : null,
                                link: linkEl ? linkEl.href : null
                            });
                        }
                    }
                });
                return results.slice(0, 20);
            }""")

            if listings:
                all_listings[area] = {"source": "housing", "count": len(listings), "listings": listings}
                print(f"  Found {len(listings)} listings in {area}")
            else:
                all_listings[area] = {"source": "housing", "count": 0, "listings": []}
                print(f"  No listings found in {area}")

            await asyncio.sleep(5)

    except Exception as e:
        print(f"  Housing.com error: {e}")
    finally:
        await browser.close()

    return all_listings

async def run_all_scrapers():
    async with async_playwright() as playwright:
        print("="*60)
        print("  PHASE 2: Live Scraping NoBroker + Housing.com")
        print("="*60)

        # Run both scrapers
        nb_data      = await scrape_nobroker(playwright)
        housing_data = await scrape_housing(playwright)

        # Merge results
        merged = {}
        for area in AREAS:
            merged[area] = {
                "nobroker":  nb_data.get(area, {"listings": []}),
                "housing":   housing_data.get(area, {"listings": []}),
                "total_listings": (
                    nb_data.get(area, {}).get("count", 0) +
                    housing_data.get(area, {}).get("count", 0)
                )
            }

        with open("live_listings.json", "w") as f:
            json.dump(merged, f, indent=2)

        print("\n  Live listings saved to live_listings.json")
        return merged

if __name__ == "__main__":
    results = asyncio.run(run_all_scrapers())
    print("\n  Summary:")
    for area, data in results.items():
        print(f"  {area}: {data['total_listings']} total listings found")
