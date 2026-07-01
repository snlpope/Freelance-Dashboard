import sqlite3
from datetime import datetime

DB_NAME = "tracker.db"


def connect():
    return sqlite3.connect(DB_NAME)


def setup_database():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            window_title TEXT NOT NULL,
            project TEXT,
            category TEXT NOT NULL,
            seconds INTEGER NOT NULL,
            saved_date TEXT 
        )
    """)

    conn.commit()
    conn.close()


def save_activity(window_title, project, category, seconds, saved_date):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO activity_logs (window_title, project, category, seconds, saved_date)
        VALUES (?, ?, ?, ?, ?)
    """, (
        window_title, project, category, seconds, saved_date
    ))

    conn.commit()
    conn.close()


def get_summary():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT category, SUM(seconds)
        FROM activity_logs
        GROUP BY category
    """)

    results = cursor.fetchall()
    conn.close()

    return dict(results)


def get_project_summary(start_date=None, end_date=None):
    conn = connect()
    cursor = conn.cursor()

    if start_date and end_date:
        cursor.execute("""
            SELECT 
                project,
                category,
                SUM(seconds)
            FROM activity_logs
            WHERE project IS NOT NULL AND project != ''
            AND saved_date BETWEEN ? AND ?
            GROUP BY project, category
            ORDER BY SUM(seconds) DESC     
        """, (start_date, end_date))
    else:
        cursor.execute("""
            SELECT 
                project,
                category,
                SUM(seconds)
            FROM activity_logs
            WHERE project IS NOT NULL AND project != ''
            GROUP BY project, category
            ORDER BY SUM(seconds) DESC     
        """)
        
    results = cursor.fetchall()
    conn.close()

    return results


def get_others_summary(start_date=None, end_date=None):
    conn = connect()
    cursor = conn.cursor()

    if start_date and end_date:
        cursor.execute("""
            SELECT 
                window_title,
                category,
                SUM(seconds)
            FROM activity_logs
            WHERE (project IS NULL OR project == '')
            AND saved_date BETWEEN ? AND ?
            GROUP BY window_title, category
            ORDER BY SUM(seconds) DESC
        """, (start_date, end_date))
    else:
        cursor.execute("""
            SELECT 
                window_title,
                category,
                SUM(seconds)
            FROM activity_logs
            WHERE (project IS NULL OR project == '')
            GROUP BY window_title, category
            ORDER BY SUM(seconds) DESC
        """)

    results = cursor.fetchall()
    conn.close()

    return results


def get_dashboard_summary():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT SUM(seconds)
        FROM activity_logs
        GROUP BY projects        
    """)

    


    results = cursor.fetchall()
    conn.close()

    return results


def get_unknown_activity(start_date, end_date):
    conn = connect()
    cursor = conn.cursor()

    if start_date and end_date:
        cursor.execute("""
            SELECT window_title, SUM(seconds) 
            FROM activity_logs
            WHERE category='unknown' 
            AND window_title IS NOT ''
            AND saved_date BETWEEN ? AND ?
            GROUP BY window_title
            ORDER BY window_title
        """, (start_date, end_date))
    else: 
        cursor.execute("""
            SELECT window_title, SUM(seconds) 
            FROM activity_logs
            WHERE category='unknown' 
            AND window_title IS NOT ''
            GROUP BY window_title
            ORDER BY window_title
        """)

    results = cursor.fetchall()
    conn.close()

    return results


def save_unknown_activity(category, project, window_title):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE activity_logs
        SET 
            category=?,
            project=?
        WHERE window_title=?
    """, (category, project, window_title))

    conn.commit()
    conn.close()



#Used to delete random projects or future items in DB
def update_weird_project():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM activity_logs
        WHERE window_title = '';
    """)
    

    conn.commit()
    conn.close()