from leads_database import setup_database, save_activity, show_businesses, update_businesses, searches_already_done, save_search
from datetime import date
import os
import requests
from dotenv import load_dotenv


load_dotenv()


terms = [
    "landscaping",
    "junk removal",
    "roofing",
    "plumbing",
    "electrician",
    "HVAC",
    "general contractor",
    "remodeling contractor",
    "handyman",
    "painting",
    "concrete contractor",
    "flooring contractor",
    "fence contractor",
    "tree service",
    "pressure washing",
    "window cleaning",
    "house cleaning",
    "carpet cleaning",
    "pool service",
    "garage door repair",
    "pest control",
    "locksmith",
    "gutter cleaning",
    "drywall contractor",
    "tile contractor",
    "cabinet maker",
    "countertop contractor",
    "epoxy flooring",
    "excavating contractor",
    "demolition contractor",
    "asphalt contractor",
    "masonry contractor",
    "septic service",
    "water damage restoration",
    "mold remediation",
    "chimney sweep",
    "insulation contractor",
    "glass repair",
    "commercial cleaning",
    "janitorial service",
    "welding",
    "metal fabricator",
    "dumpster rental",
    "auto detailing",
    "mobile mechanic",
    "towing service"
]
cities = ["Modesto, CA", "Turlock, CA", "Manteca, CA", "Stockton, CA", "Tracy, CA", "Sacramento, CA", "Ceres, CA", "Riverbank, CA", "Oakdale, CA", "Escalon, CA", "Ripon, CA", "Salida, CA", "Livermore, CA", "Pleasanton, CA", "Dublin, CA", "San Jose, CA", "Walnut Creek, CA", "Fremont, CA", "Concord, CA", "San Fransisco, CA"] 


YELP_API_KEY = os.getenv("YELP_API_KEY")

def fetch_yelp_businesses(term, city, limit=20, offset=0):
    url = "https://api.yelp.com/v3/businesses/search"

    headers = {
        "Authorization": f"Bearer {YELP_API_KEY}"
    }

    params = {
        "term": term,
        "location": city,
        "limit": limit,
        "offset": offset
    }

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()

    data = response.json()

    businesses = []

    for item in data.get("businesses", []):
        business = {
            "yelp_id": item.get("id"),
            "name": item.get("name"),
            "phone": item.get("display_phone"),
            "yelp_url": item.get("url"),
            "website": None,
            "email": None,
            "category": term,
            "city": city,
            "rating": item.get("rating"),
            "is_closed":item.get("is_closed", False)
        }

        businesses.append(business)

    return businesses


def run_auto_search():
    #searching by city and term instead of input
    for city in cities:
        for term in terms:
            run_search(term, city)


def run_search(term, city):
    total_added = 0
    total_found = 0

    # Yelp can return up to 240 total for one search.
    for offset in range(0, 240, 50):
        limit = min(50, 240 - offset)
        businesses = fetch_yelp_businesses(term, city, limit=limit, offset=offset)

        if not businesses:
            break

        total_found += len(businesses)

        for business in businesses:
            added = save_activity(business, term, city)
            total_added += added

        if len(businesses) < 50:
            break

    print("Search complete.")
    print(f"Category: {term}")
    print(f"City: {city}")
    print(f"Found: {total_found}")
    print(f"New businesses added: {total_added}")


def days_ago(created_at):
    if not created_at:
        return "Found recently"
    
    created = date.fromisoformat(created_at)
    today = date.today()

    days = (today - created).days

    if days == 0:
        return "Found today"
    elif days == 1:
        return "Found yesterday"
    elif days < 7:
        return f"Found {days} days ago"
    elif days < 14:
        return "Found 1 week ago"
    else:
        return f"Found {days // 7} weeks ago"


def run_scraper():
    setup_database()

    for category in terms:
        for city in cities:
            if searches_already_done(category, city):
                print(f"Category: {category} | City: {city}")
            else:
                run_search(category, city)
                save_search(category, city)


if __name__ == "__main__":
    run_scraper()