from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from main import get_summary_data, time_format, get_date_range
from datetime import date, timedelta

import database

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
def dashboard(request: Request, range: str ="all"):
    start_date, end_date = get_date_range(range)
    data = get_summary_data(start_date, end_date)

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "data": data,
            "time_format": time_format,
            "request": request, 
            "total_time": time_format(data["total_seconds"]),
            "project_time": time_format(data["project_seconds"]),
            "other_time": time_format(data["other_seconds"]),
            "projects": data["projects"],
            "others": data["projects"],
            "selected_range": range,
            "project_percentage": data["project_percentage"],
            "unproductive_percentage": data["unproductive_percentage"],
            "idle_percentage": data["idle_percentage"],
            "unknown_percentage": data["unknown_percentage"]
        }
    )