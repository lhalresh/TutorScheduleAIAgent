# import necessary libraries
import ollama
import sqlite3
import os
import json
from datetime import datetime, timezone
from typing import Any

# This determines where the database is located.
DB_PATH = os.environ.get(
    "TUTORING_DB",
    os.path.join(os.path.dirname(__file__), "tutoring.db")
)

# This determines which Ollama model to use for the AI assistant.
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")

# This sets the maximum number of tool calls allowed in a single conversation.
MAX_TOOL_ROUNDS = 5

# This function establishes a connection to the SQLite database and returns both the connection and cursor objects.
def get_db_connection():
    """
    Get connection to SQLite database.
    """

    conn = sqlite3.connect(DB_PATH, timeout=10)

    # Set the row factory to sqlite3.Row to access columns by name.
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    cursor = conn.cursor()

    return conn, cursor


# This function searches for tutors based on a subject 
# keyword and an optional maximum hourly rate. It returns the results in JSON format.
def search_tutors(subject, max_rate=None):
    conn, cursor = get_db_connection()

    try:
        #creates a search term with wildcards for SQL LIKE query
        term = f"%{subject}%"

        # SQL query to search tutors by subject, name, or bio
        query = """
            SELECT id, name, subject, bio, hourly_rate, rating
            FROM tutors
            WHERE (subject LIKE ? OR bio LIKE ? OR name LIKE ?)
        """

        params = [term, term, term]

        # If a maximum hourly rate is provided, add it to the query and parameters.
        if max_rate is not None:
            query += " AND hourly_rate <= ?"
            params.append(max_rate)

        query += " ORDER BY rating DESC, name ASC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        tutors = [
            {
                "tutor_id": row["id"],
                "name": row["name"],
                "subject": row["subject"],
                "bio": row["bio"],
                "hourly_rate": row["hourly_rate"],
                "rating": row["rating"]
            }
            for row in rows
        ]

        return json.dumps(tutors)

    finally:
        conn.close()


# This function lists sessions for a specific tutor, 
# optionally filtering for only available sessions. 
def list_sessions(tutor_id: int, only_available: bool = True) -> str:
    """
    List sessions for a specific tutor.

    If only_available is True, return available sessions only.
    Otherwise, include all session statuses.
    """

    conn, cursor = get_db_connection()

    try:
        cursor.execute(
            "SELECT id, name, subject FROM tutors WHERE id = ?",
            (int(tutor_id),)
        )

        tutor = cursor.fetchone()

        if tutor is None:
            return json.dumps({
                "success": False,
                "error": f"Tutor ID {tutor_id} does not exist."
            })

        sql = """
            SELECT
                id AS session_id,
                tutor_id,
                start_at,
                duration_minutes,
                status
            FROM sessions
            WHERE tutor_id = ?
        """

        params = [int(tutor_id)]

        if only_available:
            sql += " AND status = 'available'"

        sql += " ORDER BY start_at"

        cursor.execute(sql, params)
        rows = cursor.fetchall()

        sessions = [
            {
                "session_id": row["session_id"],
                "tutor_id": row["tutor_id"],
                "start_at": row["start_at"],
                "duration_minutes": row["duration_minutes"],
                "status": row["status"]
            }
            for row in rows
        ]

        result = {
            "success": True,
            "tutor": {
                "tutor_id": tutor["id"],
                "name": tutor["name"],
                "subject": tutor["subject"]
            },
            "count": len(sessions),
            "sessions": sessions
        }

        return json.dumps(result)

    finally:
        conn.close()


# This function prepares a booking request for a specific session and student name.
# It does not modify the database; the student must confirm the booking through the 
# Streamlit interface.
def request_booking(session_id: int, student_name: str) -> str:
    """
    Prepare a booking request.

    IMPORTANT:
    This function does NOT modify the database.
    The student must confirm through the Streamlit interface.
    """

    if not student_name or not student_name.strip():
        return json.dumps({
            "success": False,
            "error": "Student name is required."
        })

    conn, cursor = get_db_connection()

    # Check if the session exists and is available
    # Joins the sessions and tutors tables to retrieve session details.
    try:
        sql = """
            SELECT
                s.id AS session_id,
                s.tutor_id,
                s.start_at,
                s.duration_minutes,
                s.status,
                t.name AS tutor_name,
                t.subject,
                t.hourly_rate
            FROM sessions s
            JOIN tutors t ON t.id = s.tutor_id
            WHERE s.id = ?
        """

        cursor.execute(sql, (int(session_id),))
        row = cursor.fetchone()

        if row is None:
            return json.dumps({
                "success": False,
                "error": f"Session {session_id} does not exist."
            })

        if row["status"] != "available":
            return json.dumps({
                "success": False,
                "error": (
                    f"Session {session_id} is not available. "
                    f"Current status: {row['status']}."
                )
            })

        # Prepare the booking request details to return to the student.
        booking_request = {
            "success": True,
            "booking_pending": True,
            "message": (
                "Booking request prepared. No database changes have been made. "
                "The student must confirm in the Streamlit application."
            ),
            "student_name": student_name.strip(),
            "session": {
                "session_id": row["session_id"],
                "tutor_id": row["tutor_id"],
                "tutor_name": row["tutor_name"],
                "subject": row["subject"],
                "start_at": row["start_at"],
                "duration_minutes": row["duration_minutes"],
                "hourly_rate": row["hourly_rate"],
                "status": row["status"]
            }
        }

        return json.dumps(booking_request)

    finally:
        conn.close()


# This function confirms a booking after the student clicks 
# Confirm in the Streamlit interface.
def confirm_booking(session_id: int, student_name: str) -> dict[str, Any]:
    """
    Confirm a booking after the student clicks Confirm.

    This function is NOT included in the AI tools dictionary.

    Uses a transaction to update the session and insert
    the booking together.
    """

    if not student_name or not student_name.strip():
        return {
            "success": False,
            "error": "Student name is required."
        }

    conn, cursor = get_db_connection()

    try:
        # Start a transaction 
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(
            "SELECT id, status FROM sessions WHERE id = ?",
            (int(session_id),)
        )

        row = cursor.fetchone()

        if row is None:
            conn.rollback()

            return {
                "success": False,
                "error": f"Session {session_id} does not exist."
            }

        # Check if the session is still available before booking.
        if row["status"] != "available":
            conn.rollback()

            return {
                "success": False,
                "error": (
                    f"Session {session_id} is no longer available. "
                    f"Current status: {row['status']}."
                )
            }

        # Update the session status from 'available' to 'booked' and insert the booking record.
        cursor.execute(
            """
            UPDATE sessions
            SET status = 'booked'
            WHERE id = ? AND status = 'available'
            """,
            (int(session_id),)
        )

        if cursor.rowcount != 1:
            conn.rollback()

            return {
                "success": False,
                "error": "Session could not be booked."
            }

        cursor.execute(
            """
            INSERT INTO bookings (
                session_id,
                student_name,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (
                int(session_id),
                student_name.strip(),
                datetime.now(timezone.utc).isoformat(timespec="seconds")
            )
        )

        booking_id = cursor.lastrowid

        conn.commit()

        return {
            "success": True,
            "booking_id": booking_id,
            "session_id": int(session_id),
            "student_name": student_name.strip(),
            "message": "Booking confirmed successfully."
        }

    # Handle database integrity errors and other SQLite errors,
    # such as duplicate bookings
    except sqlite3.IntegrityError as error:
        conn.rollback()

        return {
            "success": False,
            "error": f"Booking rejected: {error}"
        }
    # Handle other SQLite errors such as connection issues
    except sqlite3.Error as error:
        conn.rollback()

        return {
            "success": False,
            "error": f"Database error: {error}"
        }

    finally:
        conn.close()

# This function counts the number of tutors, sessions, 
# and bookings in the database and returns the counts as a dictionary.
def count_records() -> dict[str, int]:
    """
    Count tutors, sessions, and bookings.
    """

    conn, cursor = get_db_connection()

    try:
        cursor.execute("SELECT COUNT(*) FROM tutors")
        tutor_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM sessions")
        session_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM bookings")
        booking_count = cursor.fetchone()[0]

        return {
            "tutors": tutor_count,
            "sessions": session_count,
            "bookings": booking_count
        }

    finally:
        conn.close()

# understand how Ai communicates with the database and 
# how to use the tools provided. 
def _tool_dispatch(tool_name: str, arguments: dict) -> dict:
    """
    Execute the Python function requested by Ollama.

    Only the three approved AI tools can be called.
    """

    allowed_tools = {
        "search_tutors": search_tutors,
        "list_sessions": list_sessions,
        "request_booking": request_booking
    }

    # Check if the requested tool is in the allowed tools dictionary.
    if tool_name not in allowed_tools:
        return {
            "success": False,
            "error": f"Tool '{tool_name}' is not permitted."
        }

    try:
        result = allowed_tools[tool_name](**arguments)

        if isinstance(result, str):
            return json.loads(result)

        return result

    except (TypeError, ValueError, sqlite3.Error) as error:
        return {
            "success": False,
            "error": str(error)
        }

# how the ai should respond to the user, 
# what tools it can use, and how to handle booking requests.
system_prompt = """
# AI Campus Tutoring Assistant

You are an intelligent campus tutoring assistant.

Help students search for tutors, find available tutoring
sessions, and prepare booking requests.

## Available Tools

1. search_tutors:
   Search tutors by subject, name, or biography.
   Filter by maximum hourly rate when requested.

2. list_sessions:
   List sessions for a tutor using their tutor ID.
   Show available sessions by default.

3. request_booking:
   Prepare a booking request using a session ID
   and student name. This does not save a booking.

## Instructions

### Tutor Search
- Always use search_tutors for tutor information.
- Never invent tutor names, subjects, rates, ratings, or IDs.
- Apply the student's budget when provided.
- Show the results clearly.

### Session Search
- Always use list_sessions to retrieve session information.
- Resolve tutor names to IDs using search results.
- If the student says "the second one", use the second tutor
  from the most recent relevant results.
- Ask for clarification if the reference is ambiguous.
- Never invent session IDs or availability.

### Booking Requests
- Use request_booking to prepare a booking request.
- Ask for the student's name if missing.
- Never request an unavailable or nonexistent session.
- Display the tutor, subject, date, time, and duration.
- Explain that the student must click Confirm in the app.

### Booking Confirmation
- NEVER confirm a booking yourself.
- NEVER write a booking directly to the database.
- The Streamlit Confirm button handles confirmation.
- Only report a booking as confirmed when the application
  reports that the database operation succeeded.

### General Rules
- Use tools for all database facts.
- Never guess missing information.
- Remember the conversation context.
- Be friendly, clear, and concise.
"""

# Available tools for the AI assistant to use
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_tutors",
            "description": "Search tutors by subject, name, or bio, optionally filtering by maximum hourly rate.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Subject or keyword to search for."
                    },
                    "max_rate": {
                        "type": "number",
                        "description": "Optional maximum hourly rate."
                    }
                },
                "required": ["subject"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_sessions",
            "description": "List tutoring sessions for a specific tutor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tutor_id": {
                        "type": "integer"
                    },
                    "only_available": {
                        "type": "boolean"
                    }
                },
                "required": ["tutor_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "request_booking",
            "description": "Prepare a booking request without modifying the database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "session_id": {
                        "type": "integer"
                    },
                    "student_name": {
                        "type": "string"
                    }
                },
                "required": ["session_id", "student_name"]
            }
        }
    }
]

# takes the coversation and sends it to the ollama model, \
# which will respond with a message and any tool calls.
def ollama_chat(
    messages: list[dict[str, Any]],
    model: str = OLLAMA_MODEL
) -> tuple[str, list[dict[str, Any]]]:
    """
    Run Ollama and execute Python tools when requested.

    Returns the assistant's final response and updated
    conversation history.
    """

    # The conversation history starts with the system prompt
    # and includes all previous messages and allows ai to understand the context.
    history = [
        {
            "role": "system",
            "content": system_prompt
        }
    ] + list(messages)

    for round_number in range(MAX_TOOL_ROUNDS):

        response = ollama.chat(
            model=model,
            messages=history,
            tools=TOOLS
        )

        if response.message.tool_calls:

            # Save assistant message containing tool calls.
            history.append(response.message)

            for tool_call in response.message.tool_calls:

                tool_name = tool_call.function.name
                arguments = tool_call.function.arguments

                print(f"\n[Tool Called]: {tool_name}")
                print(f"[Arguments]: {arguments}")

                tool_result = _tool_dispatch(
                    tool_name,
                    arguments
                )

                print(f"[Tool Result]: {tool_result}")

                # sends results back to the AI model so it can continue the 
                # Conversation with the new information.
                history.append({
                    "role": "tool",
                    "content": json.dumps(
                        tool_result,
                        ensure_ascii=False
                    ),
                    "name": tool_name
                })

        else:

            final_answer = response.message.content

            history.append({
                "role": "assistant",
                "content": final_answer
            })

            return final_answer, history[1:]

    return (
        "I reached the maximum number of tool calls. Please try again.",
        history[1:]
    )


# --------------------------------------------------
# COMMAND LINE TEST
# --------------------------------------------------

#runs when you execute the script directly, 
# allowing you to interact with the AI assistant in the terminal.
if __name__ == "__main__":

    messages = []

    print("AI Campus Tutoring Assistant")
    print("Type quit to exit or reset to clear conversation.")

    while True:

        question = input("\n[Student]: ").strip()

        if question.lower() in ["quit", "exit", "bye", "stop"]:
            print("Goodbye!")
            break

        if question.lower() == "reset":
            messages = []
            print("Conversation reset.")
            continue

        if not question:
            continue

        messages.append({
            "role": "user",
            "content": question
        })

        try:
            answer, messages = ollama_chat(messages)

            print(f"\n[Agent]: {answer}")

        except Exception as error:
            print(f"\n[Error]: {error}")
