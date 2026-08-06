from fastapi import FastAPI, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from main import get_summary_data, time_format, get_date_range, save_unknown, get_project_names, get_review_queue, main, run_tracker
from datetime import date, timedelta
from leads_database import show_businesses, update_businesses_status, get_business_count, get_dashboard_stats, get_business_count
from lead_finder import days_ago, run_scraper
from threading import Thread
import threading 
import math

import database

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

tracker_thread = None
tracker_running = False
stop_event = threading.Event()


@app.get("/")
def dashboard(request: Request, range: str ="today"):
    start_date, end_date = get_date_range(range)
    data = get_summary_data(start_date, end_date)
    project_names = get_project_names()
    review_queue = get_review_queue(start_date, end_date)
    stats = get_dashboard_stats()

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "stats": stats,
            "data": data,
            "time_format": time_format,
            "request": request, 
            "tracker_running": tracker_running,
            "total_time": time_format(data["total_seconds"]),
            "project_time": time_format(data["project_seconds"]),
            "other_time": time_format(data["other_seconds"]),
            "projects": data["projects"],
            "others": data["others"],
            "selected_range": range,
            "project_percentage": data["project_percentage"],
            "unproductive_percentage": data["unproductive_percentage"],
            "idle_percentage": data["idle_percentage"],
            "unknown_percentage": data["unknown_percentage"],
            "project_names": project_names,
            "review_queue": review_queue
        }
    )


@app.post("/save-review")
def save_review(window_title: str = Form(...), keyword: str = Form(...), category: str = Form(...), project: str = Form(...)):
    save_unknown(category, window_title, keyword, project)
    return RedirectResponse("/", status_code=303)


@app.post("/update-review")
def update_review(
    window_title: str = Form(...),
    keyword: str = Form(...),
    category: str = Form(...),
    project: str = Form(...)
):
    save_unknown(category, window_title, keyword, project)
    return RedirectResponse("/", status_code=303)


@app.post("/tracker/start")
def start_tracker():
    global tracker_thread, tracker_running

    if tracker_thread is None or not tracker_thread.is_alive():
        stop_event.clear()

        tracker_thread = threading.Thread(
            target=run_tracker,
            args=(stop_event,),
            daemon=True
        )

        tracker_thread.start()
        tracker_running = True

        print("Tracker started:", tracker_thread.is_alive())
    else:
        print("Tracker already running")

    return RedirectResponse("/", status_code=303)


@app.post("/tracker/pause")
def pause_tracker():
    global tracker_running

    stop_event.set()
    tracker_running = False

    return RedirectResponse("/", status_code=303)






#LEADS APP -----------------------------------------------------------------
templates.env.filters["days_ago"] = days_ago

@app.get("/leads")
def leads_page(request: Request, status: str = "all", page: int = 1, search: str = ""):
    start_date, end_date = get_date_range("today")
    per_page = 10
    total_count = get_business_count(status, search)
    total_pages = math.ceil(total_count / per_page)

    page = max(1, min(page, total_pages or 1))
    offset = (page-1) * per_page

    total_count = get_business_count("all", search)
    not_done_count = get_business_count("not_done", search)
    emailed_count = get_business_count("emailed", search)
    no_good_count = get_business_count("no_good", search)

    start_business = offset + 1
    end_business = min(offset + per_page, total_count)

    stats = get_dashboard_stats()
    data = get_summary_data(start_date, end_date)

    businesses = show_businesses(status, search, per_page, offset)

    return templates.TemplateResponse(
        "leads.html",
        {
         "request": request, 
         "businesses": businesses,
         "current_status": status,
         "page": page,
         "search": search,
         "total_pages": total_pages,
         "start_business": start_business,
         "end_business": end_business,

         "total_count": total_count,
         "not_done_count": not_done_count,
         "emailed_count": emailed_count,
         "no_good_count": no_good_count,
         "stats": stats,
         "tracker_running": tracker_running,
         "total_time": time_format(data["total_seconds"])
        }
    )


@app.post("/leads/{business_id}/status")
def change_status(business_id: int, status: str = Form(...)):
    update_businesses_status(business_id, status)
    return RedirectResponse(url="/leads", status_code=303)


@app.post("/run-scraper")
def run_scraper_route():
    Thread(target=run_scraper, daemon=True).start()

    return RedirectResponse("/leads", status_code=303)