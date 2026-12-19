import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

load_dotenv()

st.set_page_config(
    page_title="MeetingIQ",
    page_icon="🤝",
    layout="wide"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
HINDSIGHT_API_KEY = os.getenv("HINDSIGHT_API_KEY")
HINDSIGHT_BASE_URL = os.getenv(
    "HINDSIGHT_BASE_URL",
    "https://api.hindsight.ai"
)

BANK_ID = "meetingiq-clients"

@st.cache_resource
def get_groq():
    return Groq(api_key=GROQ_API_KEY)

@st.cache_resource
def get_hindsight():
    client = Hindsight(
        base_url=HINDSIGHT_BASE_URL,
        api_key=HINDSIGHT_API_KEY
    )
    try:
        client.create_bank(
            bank_id=BANK_ID,
            name="MeetingIQ Client Memory",
            mission="Remember client meetings, preferences, promises and pending tasks."
        )
    except Exception:
        # The bank may already exist.
        pass
    return client

st.title("🤝 MeetingIQ")
st.subheader("AI-Powered Client Meeting Preparation Agent")
st.write(
    "Remember conversations. Prepare smarter meetings. "
    "Never miss a promise."
)

if not GROQ_API_KEY or not HINDSIGHT_API_KEY:
    st.error("API keys are missing. Please check your .env file.")
    st.stop()

try:
    groq_client = get_groq()
    hindsight = get_hindsight()
    st.success("Groq AI and Hindsight memory services connected.")
except Exception as e:
    st.error(f"Connection error: {e}")
    st.stop()

tab1, tab2, tab3 = st.tabs([
    "📝 Save Meeting",
    "🧠 Meeting Memory",
    "📋 Prepare Meeting"
])

with tab1:
    st.header("Save a Client Meeting")

    with st.form("meeting_form"):
        client_name = st.text_input("Client Name")
        discussion = st.text_area("Meeting Discussion")
        promises = st.text_area("Promises Made")
        pending = st.text_area("Pending Tasks")

        submitted = st.form_submit_button("Save to Hindsight")

    if submitted:
        if client_name.strip() and discussion.strip():
            memory_content = f"""
Client: {client_name}
Discussion: {discussion}
Promises: {promises}
Pending tasks: {pending}
"""
            try:
                hindsight.retain(
                    bank_id=BANK_ID,
                    content=memory_content,
                    context=f"Client meeting with {client_name}"
                )
                st.success(
                    f"Meeting information saved to Hindsight for {client_name}!"
                )
            except Exception as e:
                st.error(f"Could not save memory: {e}")
        else:
            st.warning("Enter the client name and meeting discussion.")

with tab2:
    st.header("Recall Previous Meeting Memories")

    recall_client = st.text_input(
        "Enter client name",
        key="recall_client"
    )

    if st.button("Recall Client Memories"):
        if recall_client.strip():
            try:
                result = hindsight.recall(
                    bank_id=BANK_ID,
                    query=f"Previous meetings, preferences, promises and pending tasks for {recall_client}"
                )

                if result.results:
                    for memory in result.results:
                        st.write(memory.text)
                else:
                    st.info("No memories found for this client.")
            except Exception as e:
                st.error(f"Memory retrieval failed: {e}")
        else:
            st.warning("Enter a client name.")

with tab3:
    st.header("Prepare Your Next Client Meeting")

    prepare_client = st.text_input(
        "Client Name",
        key="prepare_client"
    )

    meeting_goal = st.text_area(
        "What is the purpose of your upcoming meeting?"
    )

    if st.button("Generate AI Meeting Brief"):
        if prepare_client.strip():
            try:
                with st.spinner("Recalling client memories..."):
                    recalled = hindsight.recall(
                        bank_id=BANK_ID,
                        query=f"All relevant discussions, commitments, preferences and unresolved tasks for {prepare_client}",
                    )

                memory_text = "\n".join(
                    item.text for item in recalled.results
                )

                with st.spinner("Preparing your meeting brief..."):
                    response = groq_client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are MeetingIQ, a professional "
                                    "client meeting preparation assistant. "
                                    "Use only the supplied memories. "
                                    "Do not invent facts or commitments. "
                                    "Clearly identify missing information."
                                )
                            },
                            {
                                "role": "user",
                                "content": f"""
Client: {prepare_client}

Meeting goal: {meeting_goal}

Previous Hindsight memories:
{memory_text if memory_text else "No previous memories found."}

Create a meeting brief with:
1. Client history summary
2. Previous promises
3. Pending tasks
4. Client preferences
5. Suggested questions
6. Recommended meeting agenda
7. Important follow-up actions
"""
                            }
                        ],
                        temperature=0.3
                    )

                st.success("Your meeting brief is ready!")
                st.markdown(response.choices[0].message.content)

                st.divider()
                st.subheader("Hindsight Memory Reflection")

                reflection = hindsight.reflect(
                    bank_id=BANK_ID,
                    query=f"What should the team know about {prepare_client} before the upcoming meeting? Include promises, preferences and unresolved tasks.",
                    context="Preparing for a client meeting"
                )

                st.write(reflection.text)

            except Exception as e:
                st.error(f"Meeting preparation failed: {e}")
        else:
            st.warning("Enter a client name.")

st.divider()
st.caption("MeetingIQ | Team Hexa Minds")