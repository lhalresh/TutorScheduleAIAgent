AI Campus Tutoring Assistant Using Ollama

1. Project Description

    The AI Campus Tutoring Assistant is a Python-based application that helps students find tutors and available tutoring sessions using natural-language conversations.

    The system uses Ollama as its local large language model (LLM), SQLite to store tutor and appointment information, and Streamlit to provide an interactive chat interface.

    Students can:

        Search for tutors by subject.

        Filter tutors by hourly rate.

        View available tutoring sessions.

        Select a session through conversation.

        Request a booking.

        Confirm or cancel a pending booking.

    A booking is only saved after the student explicitly clicks the Confirm button.

2. Technologies Used

    Python: Application logic and database tools.

    Ollama: Runs the local language model.

    Qwen 2.5 7B: Language model used by the assistant.

    SQLite: Stores tutors, sessions, and bookings.

    Streamlit: Provides the chat interface.

3. System Architecture

    The application contains four main components:

        Streamlit Interface (app.py): Displays the chat conversation, search results, and booking confirmation buttons.

        AI Agent (tutoringAgent.py): Connects to Ollama, manages conversations, and executes Python tools.

        SQLite Database (tutoring.db): Stores tutor information, tutoring sessions, and confirmed bookings.

        Database Setup (setup_database.py): Creates the database tables and inserts sample data.

4. Database Structure

    The database contains three tables:

        Table                  Description

        Tutors                 Stores tutor names, subjects biographies,
                               hourly rates, and ratings.

        Sessions               Stores session dates, times, durations, 
                               tutor IDs, and availability status.

        bookings               Stores confirmed student bookings.


    The sample database contains six tutors and ten tutoring sessions.

    Session statuses include:

        available

        booked

        unavailable

5. Python Tools

    The AI agent can use three main tools:

        search_tutors(subject, max_rate): Searches for tutors based on subject and optional maximum hourly rate.

        list_sessions(tutor_id, only_available): Retrieves tutoring sessions for a selected tutor.

        request_booking(session_id, student_name): Checks a booking request and prepares it for confirmation without writing to the database.

    The confirm_booking(session_id, student_name) function is called by the Streamlit Confirm button. It saves the booking only after the student explicitly confirms.

6. Installation and Setup

    Requirements

        Python installed.

        Ollama installed.

        The Qwen 2.5 7B model downloaded.

    Installation Commands

        pip install -r requirements.txt        
        ollama pull qwen2.5:7b

    Create the database:

        python setup_db.py

    Start the application:

        streamlit run app.py

    Open the local Streamlit URL shown in the terminal.

        Important: Running setup_database.py again recreates the database and deletes existing bookings. Only run it when you intentionally want to reset the database.

7. How to Use the Application

    Start the Streamlit application.

    Ask the assistant to find tutors for a subject.

    Ask to see available sessions for a tutor.

    Select a session.

    Provide your name when requesting a booking.

    Review the pending booking details.

    Click Confirm to save the booking or Cancel to discard it.

8. Safety and Validation

    The system includes several safeguards:

    Checks whether a session exists.

    Rejects unavailable or already-booked sessions.

    Requires a student name.

    Does not save a booking before confirmation.

    Uses a database transaction when confirming a booking.

    Uses a unique constraint on the session ID to prevent duplicate bookings.

9. Testing

    The application was tested using the following scenarios:

    Search for Python tutors.

    Search for Python tutors under $30.

    Ask the AI to show available sessions.

    Ask for sessions for a selected tutor.

    Select an appointment using a follow-up reference such as "the second one."

    Attempt to book without providing a student name.

    Cancel a pending booking.

    Confirm a valid booking and verify the database.

    Attempt to book the same session twice.

    Attempt to book a nonexistent or unavailable session.

    All ten required test scenarios were verified successfully.

10. Project Files

    app.py

    tutoringAgent.py

    setup_db.py

    requirements.txt

    tutoring.db

    README.md
    
    report.pdf

11. Conclusion

    The AI Campus Tutoring Assistant demonstrates how a local LLM can work with Python tools and a SQLite database to provide an interactive tutoring service. It combines natural-language understanding with database validation and explicit booking confirmation to provide a reliable booking workflow.