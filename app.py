
import json
import streamlit as st

from tutoringAgent import (
    ollama_chat,
    confirm_booking,
    count_records,
    OLLAMA_MODEL
)

st.set_page_config(
    page_title="AI Campus Tutoring Assistant",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 AI Campus Tutoring Assistant")
st.caption(
    "Find tutors, explore appointment times, and request a session. "
    "Nothing is booked until you confirm."
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "ollama_history" not in st.session_state:
    st.session_state.ollama_history = []

if "pending" not in st.session_state:
    st.session_state.pending = None


# Sidebar
with st.sidebar:
    st.subheader("Assistant settings")

    model = st.text_input(
        "Ollama model",
        value=OLLAMA_MODEL
    )

    try:
        stats = count_records()
        st.metric("Tutors", stats["tutors"])
        st.metric("Sessions", stats["sessions"])
        st.metric("Bookings", stats["bookings"])

    except Exception as exc:
        st.error(f"Database unavailable: {exc}")

    if st.button("Reset conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.ollama_history = []
        st.session_state.pending = None
        st.rerun()


# Display conversation
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# Chat input
prompt = st.chat_input(
    "Ask about tutors, subjects, prices, or available sessions..."
)

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner("Checking the tutoring database..."):

            try:
                prior_length = len(st.session_state.ollama_history)

                new_history = (
                    st.session_state.ollama_history
                    + [{"role": "user", "content": prompt}]
                )

                answer, updated = ollama_chat(
                    new_history,
                    model=model.strip() or OLLAMA_MODEL
                )

                st.session_state.ollama_history = updated

                # Look for a valid booking request from the tool
                for item in reversed(updated[prior_length:]):

                    if (
                        item.get("role") == "tool"
                        and item.get("name") == "request_booking"
                    ):

                        tool_result = json.loads(
                            item.get("content", "{}")
                        )

                        # Only create pending state when all details
                        # are present and the request is valid.
                        
                        if (
                            tool_result.get("success")
                            and tool_result.get("booking_pending")
                            and tool_result.get("student_name")
                        ):
                            # Support both nested and flat session responses
                            session_data = tool_result.get("session", tool_result)

                            session_id = session_data.get(
                                "session_id",
                                session_data.get("id")
                            )

                            if session_id is not None:
                                st.session_state.pending = {
                                    "session": {
                                        "session_id": session_id,
                                        "tutor_name": session_data.get("tutor_name"),
                                        "subject": session_data.get("subject"),
                                        "start_at": session_data.get("start_at"),
                                        "duration_minutes": session_data.get("duration_minutes")
                                    },
                                    "student_name": tool_result["student_name"]
                                }

                        break

                st.markdown(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as exc:

                answer = (
                    "Sorry, I couldn't complete the request. "
                    f"Details: {exc}"
                )

                st.error(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })


# Pending booking section
pending = st.session_state.pending

if pending:

    st.divider()
    st.subheader("Appointment awaiting your decision")

    session = pending["session"]

    st.write(
        f"**{session['tutor_name']}** — {session['subject']}  \n"
        f"Session **#{session['session_id']}** · "
        f"{session['start_at']} · "
        f"{session['duration_minutes']} minutes  \n"
        f"Student: **{pending['student_name']}**"
    )

    st.warning(
        "This is only a request. The database has not been changed."
    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "Confirm booking",
            type="primary",
            use_container_width=True
        ):

            try:
                result = confirm_booking(
                    session["session_id"],
                    pending["student_name"]
                )

                if result.get("success"):

                    message = (
                        "Your booking is confirmed. "
                        f"Confirmation number: {result['booking_id']}."
                    )

                    st.success(message)

                else:

                    message = (
                        "Booking was not completed: "
                        + result.get("error", "Unknown error")
                    )

                    st.error(message)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": message
                })

            except Exception as exc:
                st.error(f"Booking error: {exc}")

            st.session_state.pending = None
            st.rerun()

    with col2:

        if st.button(
            "Cancel request",
            use_container_width=True
        ):

            st.session_state.pending = None

            st.session_state.messages.append({
                "role": "assistant",
                "content": "Your booking request was cancelled. No database changes were made."
            })

            st.rerun()


st.divider()

st.caption(
    "Safety note: Only the Confirm booking button can execute "
    "the database transaction."
)
