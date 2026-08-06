import time
import pygetwindow as gw
import win32api
import json
from datetime import datetime, date, timedelta
from database import setup_database, save_activity, get_summary, get_project_summary, get_others_summary, get_unknown_activity, save_unknown_activity, update_weird_project


with open("configs.json", "r") as file:
    config = json.load(file)

categories = config["categories"]



def main():
    setup_database()
    current_title = None
    current_category = None
    current_project = None
    block_seconds = 1

    try:
        while True:
            title = get_active_window()
            general_title, category = find_activity(title)
            
            if general_title != "idle":
                project = find_project(title)
            else:
                project = None
            
            if current_title == None:
                current_title = general_title
                current_category = category
                current_project = project  
            elif current_title == general_title and current_category == category and current_project == project:
                block_seconds += 1
            else:
                save_activity(current_title, current_project, current_category, block_seconds, date.today().isoformat())
                current_title = general_title
                current_category = category
                current_project = project
                block_seconds = 1

            print_current_status()
            time.sleep(1)

    except KeyboardInterrupt:
        if current_title is not None:
            save_activity(current_title, current_project, current_category, block_seconds, date.today().isoformat())

        final_summary()


def final_summary():
    choice = input("Choose a Summary: \n1. Today\n2. Yesterday\n3. This week\n4. This month\n5. All time\n")
    start_date = None
    end_date = None

    if choice == "1":
        start_date, end_date = get_date_range("today")
    elif choice == "2":
        start_date, end_date = get_date_range("yesterday")
    elif choice == "3":
        start_date, end_date = get_date_range("week")
    elif choice == "4":
        start_date, end_date =get_date_range("month")
    else:
        start_date, end_date = get_date_range("none")


    data = get_summary_data(start_date, end_date)
    projects = data["projects"]
    others = data["others"]
    project_seconds = data["project_seconds"]
    other_seconds = data["other_seconds"]
    total_seconds = data["total_seconds"]
    
    print(f"\nTotal Tracked Time: {time_format(total_seconds)}\nTotal Project Time: {time_format(project_seconds)} | Total Other Time: {time_format(other_seconds)}")
    print(f"{start_date} to {end_date} Final Block Summary: ") #Change start_date and end_date to today yesterday etc.
    print("Project Summary\n-------------------")
    for project in projects:
        print(f"{project["title"]} | {project["category"]} | {time_format(project["seconds"])} | {project["percent"]}%")

    print("\nOther Activity\n-------------------")
    for item in others:
        print(f"{item["title"]} | {item["category"]} | {time_format(item["seconds"])} | {item["percent"]}%")


def get_date_range(selected_range):
    today = date.today()

    if selected_range == "today":
        return today, today
    elif selected_range == "yesterday":
        yesterday = today-timedelta(days=1)
        return yesterday, yesterday
    elif selected_range == "week":
        return today-timedelta(days=7), today
    elif selected_range == "month":
        return today-timedelta(days=30), today
    else:
        return None, None


def get_summary_data(start_date = None, end_date = None):
    projects = get_project_summary(start_date, end_date)
    rows = get_others_summary(start_date, end_date)
    final_rows = group_others(rows)
    project_rows = []
    other_rows = []

    project_seconds = sum(seconds for title,category,seconds in projects)
    other_seconds = sum(seconds for title,category,seconds in final_rows)
    unproductive_seconds = 0
    unknown_seconds = 0
    idle_seconds = 0
    active_seconds = 0
    total_seconds = project_seconds + other_seconds
    
    for title, category, seconds in final_rows:
        if category == "unproductive":
            unproductive_seconds += seconds
        elif category == "idle":
            idle_seconds += seconds
        elif category == "unknown":
            unknown_seconds += seconds
        elif category == "productive":
            project_seconds += seconds

    active_seconds = total_seconds - idle_seconds

    if active_seconds > 0:
        project_percentage = round(project_seconds / active_seconds * 100, 1)
        unproductive_percentage = round(unproductive_seconds / active_seconds * 100, 1)
        idle_percentage = round(idle_seconds / total_seconds * 100, 1)
        unknown_percentage = round(unknown_seconds / total_seconds * 100, 1)
    else:
        project_percentage = 0
        unproductive_percentage = 0
        idle_percentage = 0
        unknown_percentage = 0


    #Adding percentages to projects and others
    for title, category, seconds in projects:
        if project_seconds > 0:
            percent = round(seconds/active_seconds*100, 1)
        else:
            percent = 0
        
        project_rows.append({
            "title": title,
            "category": category,
            "seconds": seconds,
            "percent": percent 
        })

    for title, category, seconds in final_rows:
        if active_seconds > 0:
            percent = round(seconds/active_seconds*100, 1)
        else:
            percent = 0
        
        other_rows.append({
            "title": title,
            "category": category,
            "seconds": seconds,
            "percent": percent 
        })


    return {
        "projects": project_rows,
        "others": other_rows,
        "project_seconds": project_seconds,
        "other_seconds": other_seconds,
        "total_seconds": total_seconds,
        "project_percentage": project_percentage,
        "unproductive_percentage": unproductive_percentage,
        "idle_percentage": idle_percentage,
        "unknown_percentage": unknown_percentage,
        "unknown_seconds": unknown_seconds,
        "unproductive_seconds": unproductive_seconds,
        "active_seconds": active_seconds,
        "idle_seconds": idle_seconds
    }


def find_activity(title):
    if user_is_idle():
        return "idle", "idle"
    
    for category in categories:
        for keyword in config["categories"][category]:
            if keyword.lower() in title.lower():
                return keyword, category
                
    return title, "unknown"


def user_is_idle():
    last_input = win32api.GetLastInputInfo()
    current_time = win32api.GetTickCount()

    current_time_32 = current_time & 0xFFFFFFFF
    idle_ms = (current_time_32 - last_input) & 0xFFFFFFFF
    idle_s = idle_ms / 1000

    return idle_s >= 180


def get_active_window():
    window = gw.getActiveWindow()

    if window is None or not window.title: 
        return "No Active Window"
    
    return window.title
    

def print_current_status():
    summary = get_summary()
    print(
        f"Productive: {summary.get('productive', 0)} | "
        f"Unproductive: {summary.get('unproductive', 0)} | "
        f"Unknown: {summary.get('unknown', 0)} | "
        f"Idle: {summary.get('idle', 0)}",
        end="\r"
    )


def time_format(seconds):
    minutes = (seconds%3600) // 60
    hours = seconds//3600

    if hours:
        return f"{hours}h {minutes}m"
    elif minutes:
        return f"{minutes}m"
    else:
        return f"{seconds}s"
    

def find_project(title):
    title = title.lower()

    for project_name, keywords in config["projects"].items():
        for keyword in keywords:
            if keyword.lower() in title:
                return project_name
            
    return None


def group_others(rows):
    final_rows = []
    others_time = 0

    for name, category, seconds in rows:
        if seconds < 60:
            others_time += seconds
        else: 
            final_rows.append((name, category, seconds))

    if others_time > 0:
        final_rows.append(("Others", "Mixed", others_time))

    return final_rows


def group_review_queue(rows):
    final_review_row = []
    for name, seconds in rows:
        if seconds < 60:
            pass
        else:
            final_review_row.append(name)

    return final_review_row


def get_review_queue(start_date, end_date):
    review_rows = get_unknown_activity(start_date, end_date)
    return group_review_queue(review_rows)


def get_project_names():
    project_names = ["None"] + list(config["projects"].keys())
    return project_names


def save_unknown(category, window_title, keyword, project=None):
    if project == "None":
        project = None

    save_unknown_activity(category, project, window_title)
    
    with open("configs.json", "r") as file:
        config = json.load(file)

    keyword = keyword.strip()

    if keyword:
        if keyword not in config["categories"][category]:
            config["categories"][category].append(keyword)

        if project:
            if keyword not in config["projects"][project]:
                config["projects"][project].append(keyword)

    with open("configs.json", "w") as file:
        json.dump(config, file, indent=4)


def run_tracker(stop_event):

    setup_database()
    current_title = None
    current_category = None
    current_project = None
    block_seconds = 1
    
    try:
        while not stop_event.is_set():
            title = get_active_window()
            general_title, category = find_activity(title)
      
            if general_title != "idle":
                project = find_project(title)
            else:
                project = None
            
            if current_title == None:
                current_title = general_title
                current_category = category
                current_project = project  
            elif current_title == general_title and current_category == category and current_project == project:
                block_seconds += 1
            else:
                save_activity(current_title, current_project, current_category, block_seconds, date.today().isoformat())
                current_title = general_title
                current_category = category
                current_project = project
                block_seconds = 1

            time.sleep(1)

    finally:
        if current_title is not None and block_seconds > 0:
            save_activity(current_title, current_project, current_category, block_seconds, date.today().isoformat())


if __name__ == "__main__":
    main()