from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, SystemMessage
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
import os

from langchain_core.tools import tool
from typing import List, Dict
from ddgs import DDGS
import requests
from bs4 import BeautifulSoup
from pywinauto import Application, keyboard
import time
import subprocess

load_dotenv()


model = ChatGoogleGenerativeAI(model="gemini-2.5-flash", api_key=os.getenv("GOOGLE_API_KEY"))


@tool
def web_research(query: str) -> str:
    """
    Search the web and extract content from the most relevant page.

    Best for:
    - News
    - Research
    - Fact lookup
    """
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=1))

    if not results:
        return "No results found."

    url = results[0]["href"]

    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    return text[:6000]



from langchain_core.tools import tool
import time
import keyboard
import subprocess

@tool
def send_whatsapp_windows(contact_name: str, message: str) -> str:
    """
    Send a WhatsApp message via Windows WhatsApp Desktop using keyboard automation only.
    """
    try:
        # 1️⃣ Open Windows Search
        keyboard.send("win+s")
        time.sleep(0.5)

        # 2️⃣ Type WhatsApp and launch
        keyboard.write("WhatsApp", delay=0.05)
        time.sleep(0.3)
        keyboard.send("enter")
        time.sleep(8)  # wait for WhatsApp to fully launch

        # 3️⃣ Open WhatsApp search (Ctrl+F)
        keyboard.send("ctrl+f")
        time.sleep(0.5)

        # 4️⃣ Type contact name and open chat
        keyboard.write(contact_name, delay=0.05)
        time.sleep(1)
        keyboard.send("enter")
        time.sleep(1)

        # 5️⃣ Type message
        keyboard.write(message, delay=0.02)
        time.sleep(0.3)

        # 6️⃣ Send message
        keyboard.send("enter")
        time.sleep(0.5)

        return f"✓ Message sent to {contact_name} via Windows WhatsApp"

    except Exception as e:
        return f"❌ Failed: {str(e)}"


tools = [web_research, send_whatsapp_windows]

llm_with_tools = model.bind_tools(tools=tools)


chat_history = [
    SystemMessage("""you are a agentic chatbot with tool support. whenever you complete a task by making a tool call
                  you should say that you have completed the given work""")
]

tool_map = {tool.name: tool for tool in tools}

while True:

    user_input = input("You: ")
    if user_input == "exit":
        break

    chat_history.append(HumanMessage(user_input))

    result = llm_with_tools.invoke(chat_history)

    if result.tool_calls:
        for tool_call in result.tool_calls:
            tool = tool_map[tool_call["name"]]
            tool_result = tool.invoke(tool_call)
            chat_history.append(tool_result)
            res = llm_with_tools.invoke(chat_history)
            chat_history.append(res)
    else:
        chat_history.append(AIMessage(result.content))

    print(f"AI: {result.content}")
