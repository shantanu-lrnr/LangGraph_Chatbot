import streamlit as st
from langgraph_db_backend import chatbot, retrieve_all_threads
from langchain_core.messages import HumanMessage
import uuid
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

# *************************************** utility functions *****************************************

def chat_name(thread_id):
    
    messages = st.session_state.get("message_history", [])    
    if not messages or len(messages) == 0:
        return "Your Conversation"
    prompt = PromptTemplate.from_template(
        "Based on this user query, come up with a short name up to 4 to 5 words for the chat.\n\nUser query: {query}"
    )
    chain = prompt | ChatOpenAI() | StrOutputParser()
    return chain.invoke({"query": messages[0]["content"]})

def generate_thread_id():
    return uuid.uuid4()

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state["thread_id"] = thread_id
    add_thread(thread_id)
    st.session_state["message_history"] = []

def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)

def load_conversation(thread_id):
    return chatbot.get_state(config={"configurable": {"thread_id": thread_id}}).values.get("messages")

# *************************************** Session Setup *****************************************

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()

add_thread(st.session_state["thread_id"])

# ******************************* Sidebar UI ***************************************

st.sidebar.title("LangGraph Chatbot")
st.sidebar.button("New Chat", on_click=reset_chat)
st.sidebar.header("My conversations")

for thread_id in st.session_state["chat_threads"][::-1]:
    # Get title directly from LangGraph state
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    title = state.values.get("title", "Your Conversation")
    if st.sidebar.button(title, key=str(thread_id)):
        messages = state.values.get("messages", [])
        st.session_state["thread_id"] = thread_id
        st.session_state["message_history"] = [
            {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
            for m in messages
        ]

# *************************************** Main UI *****************************************

# Display existing messages
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])

user_input = st.chat_input("Ask me anything...")
if user_input:
    # Add user message locally
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    CONFIG = {"configurable": {"thread_id": st.session_state["thread_id"]}}

    # If first user message, generate and store a title permanently
    current_state = chatbot.get_state(config=CONFIG)
    if not current_state.values.get("title"):
        generated_title = chat_name(st.session_state["thread_id"])
        chatbot.update_state(config=CONFIG,values={"title": generated_title})

    # Stream AI response
    with st.chat_message("assistant"):
        ai_message = st.write_stream(
            message_chunk.content
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                stream_mode="messages",
                config=CONFIG,
            )
        )
    st.session_state["message_history"].append({"role": "assistant", "content": ai_message})
