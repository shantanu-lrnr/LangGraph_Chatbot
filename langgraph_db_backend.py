from langgraph.graph import StateGraph,START,END
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage,BaseMessage
from typing import TypedDict,Annotated
from langchain_openai import ChatOpenAI
# from langchain_perplexity import ChatPerplexity
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from dotenv import load_dotenv
import sqlite3

load_dotenv()

llm = ChatOpenAI()

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    title: str  # new field


def chat_node(state:ChatState):

    # take user query fom state
    messages = state["messages"]

    # send to llm
    response = llm.invoke(messages)

    # resonse store in state
    return {"messages":[response]}

conn = sqlite3.connect(database="chatbot.db",check_same_thread=False)

# checkpointer
checkpointer = SqliteSaver(conn= conn)

graph = StateGraph(ChatState)

# add nodes
graph.add_node("chat_node",chat_node)

# add edges
graph.add_edge(START,"chat_node")
graph.add_edge("chat_node",END)

# chatbot = (
#     StateGraph(ChatState)
#     .add_node("chat_node",chat_node)
#     .add_edge(START,"chat_node")
#     .add_edge("chat_node",END)  
#     .compile(checkpointer=checkpointer)
# )

chatbot = graph.compile(checkpointer=checkpointer)\

def retrieve_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config['configurable']['thread_id'])
    return list(all_threads)

# for thread_id in retrieve_all_threads():
#     print("hi")
#     print(chatbot.get_state(config={"configurable":{"thread_id":thread_id}}))

print(chatbot.get_state(config={"configurable":{"thread_id":"9c9c687c-aeb6-4b07-83d9-06e2bda7fbdd"}}))