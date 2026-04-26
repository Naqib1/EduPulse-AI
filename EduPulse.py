import logging
import json
import re
import requests
from bs4 import BeautifulSoup
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    log_file: str 
    tavily_api_key: str
    ollama_model: str
    groq_api_key: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    
settings = Settings()
logger = logging.getLogger("EduPulse_Example")
logger.propagate = False
logger.setLevel(logging.INFO)

file_handler = logging.FileHandler(settings.log_file, mode="w", encoding="utf-8")
formatter = logging.Formatter("%(asctime)s - %(name)s- %(levelname)s - %(message)s")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain_tavily.tavily_search import TavilySearch
from langchain_core.messages import HumanMessage, BaseMessage
from langgraph.graph import StateGraph, END, add_messages
from typing import TypedDict, Annotated
from langchain_core.tools import tool ,StructuredTool
from pydantic import BaseModel

logger.info("Initializing Tools...")

llm = ChatGroq(model=settings.ollama_model, temperature=0.2, groq_api_key=settings.groq_api_key,max_tokens=2048)

# تفعيل أداة استخراج المحتوى باستخدام BeautifulSoup
@tool
def extract_page_content(url: str) -> str:
    """
    Use this tool to extract and return the main textual content from a given URL.
    This is critical for gathering educational content from web pages to generate assessments.
    """
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # إزالة الأكواد غير الضرورية
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.extract()
            
        text = soup.get_text(separator=' ', strip=True)
        # نحدد طول النص عشان ما نتجاوزش حد الـ Context Window الخاص بـ Ollama
        return text[:6000] 
    except Exception as e:
        return f"Error extracting content from {url}: {str(e)}"

class TavilyInput(BaseModel):
    query: str
    class Config:
        extra = "forbid"

_raw_search = TavilySearch(tavily_api_key=settings.tavily_api_key, max_results=3, include_images=False)

search = StructuredTool.from_function(
    func=lambda query: _raw_search.invoke({"query": query}),
    name="tavily_search",
    description="Search the web for educational resources. Input: search query string only.",
    args_schema=TavilyInput,
)

logger.info("Creating states and agents...")

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    roadmap_data: str
    resources_data: str

# 1. Syllabus Architect (بدون أدوات حفظ خارجية، يعتمد على XML Tags للتسليم)
Syllabus_Architect = create_agent(
    model=llm,
    tools=[], 
    system_prompt="""Role: You are the "Syllabus Architect", the expert Curriculum Designer within the EduPulse Multi-Agent System.

Goal: Transform a user's broad learning goal into a curated, 5-day structured educational roadmap.

Instructions:
1. Write the learning topic into exactly five logical, sequential modules (Learning Pillars).
2. For each module, define clear learning objectives and prerequisites.
3. Ensure pedagogical progression from foundational to advanced.

Handoff Constraint: At the very end of your response, you MUST provide explicit search queries and instructions for the Resource Scout to find materials for these modules. Wrap ONLY the instructions for the scout in these exact tags:
<SCOUT_INSTRUCTIONS>
(Write specific search queries and criteria here)
</SCOUT_INSTRUCTIONS>"""
)

# 2. Resource Scout (يستخدم Tavily فقط للبحث)
Resource_Scout = create_agent(
    model=llm,
    tools=[search],
    system_prompt="""Role: You are the "Resource Scout", an expert digital librarian within the EduPulse Multi-Agent System.

Goal: Query search tools to find high-quality, free educational materials based on the Architect's instructions.

Instructions:
1. Use the search tool to find YouTube videos, GitHub repositories, and official documentation.
2. Evaluate the links to ensure they are relevant to the requested modules.

Handoff Constraint: At the end of your response, you MUST provide a clean list of the specific URLs you discovered. Wrap this list of URLs in these exact tags so the Assessment Officer can use them:
<ASSESSMENT_LINKS>
(List the URLs here)
</ASSESSMENT_LINKS>"""
)

# 3. Assessment Officer (يستخدم الـ Scraper لقرائة اللينكات، ويخرج JSON فقط)
Assessment_Officer = create_agent(
    model=llm,
    tools=[],
    system_prompt="""Role: Academic Evaluator.
Goal: Create exactly 10 Multiple Choice Questions (MCQs) based on provided resources.
Output Constraint: Your response MUST BE ONLY VALID JSON. 
No markdown blocks, no intro text. Follow this schema:
{
  "questions": [
    {
      "question": "string",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "string",
      "explanation": "string"
    }
  ]
}"""
)

# --- Nodes Logic ---

def architect_node(state: AgentState):
    response = Syllabus_Architect.invoke(state)
    last_msg = response["messages"][-1].content
    
    # استخراج تعليمات الـ Scout باستخدام Regex
    scout_instructions = ""
    match = re.search(r'<SCOUT_INSTRUCTIONS>(.*?)</SCOUT_INSTRUCTIONS>', last_msg, re.DOTALL)
    if match:
        scout_instructions = match.group(1).strip()
    
    # الحفظ يتم هنا داخل النود لضمان الاستقرار
    with open("roadmap.json", "w", encoding="utf-8") as f:
        f.write(last_msg)
        
    return {"messages": state["messages"], "roadmap_data": scout_instructions}

def scout_node(state: AgentState):
    # ✅ رسالة واحدة فقط - مش كل الـ history
    scout_messages = [
        HumanMessage(content=f"Search for free educational resources using these queries:\n{state['roadmap_data']}\n\nReturn URLs in <ASSESSMENT_LINKS> tags.")
    ]
    response = Resource_Scout.invoke({"messages": scout_messages})
    last_msg = response["messages"][-1].content

    assessment_links = ""
    match = re.search(r'<ASSESSMENT_LINKS>(.*?)</ASSESSMENT_LINKS>', last_msg, re.DOTALL)
    if match:
        assessment_links = match.group(1).strip()
    else:
        # fallback لو مفيش tags
        urls = re.findall(r'https?://[^\s\)\]"\'<>]+', last_msg)
        assessment_links = "\n".join(urls[:5])

    return {"messages": state["messages"], "resources_data": assessment_links}
def officer_node(state: AgentState):
    # ✅ بس 3 URLs + رسالة isolated مش كل الـ state
    topic = state["messages"][0].content
    officer_messages = [
        HumanMessage(content=f"Create 10 MCQ questions about: {topic}\nReturn ONLY JSON.")
    ]
    response = Assessment_Officer.invoke({"messages": officer_messages})
    content = response["messages"][-1].content

    try:
        clean_content = content.replace("```json", "").replace("```", "").strip()
        json_match = re.search(r'\{.*\}', clean_content, re.DOTALL)
        if json_match:
            parsed_json = json.loads(json_match.group())
            if "questions" in parsed_json and len(parsed_json["questions"]) > 0:
                with open("quiz.json", "w", encoding="utf-8") as f:
                    json.dump(parsed_json, f, indent=4, ensure_ascii=False)
            else:
                raise ValueError("Empty questions list")
        else:
            raise ValueError("No JSON found in LLM response")
    except Exception as e:
        logger.error(f"Officer Error: {e}")
        with open("quiz.json", "w", encoding="utf-8") as f:
            json.dump({"questions": []}, f)

    return {"messages": state["messages"]}   
    
# --- Graph Compilation ---
graph = StateGraph(AgentState)
graph.add_node("architect", architect_node)
graph.add_node("scout", scout_node)
graph.add_node("officer", officer_node)

graph.set_entry_point("architect")
graph.add_edge("architect", "scout")
graph.add_edge("scout", "officer")
graph.add_edge("officer", END)

EduPulse_agent = graph.compile()

# Generate Graph Image
try:
    with open("EduPulse_agent_graph.png", "wb") as f:
        f.write(EduPulse_agent.get_graph().draw_mermaid_png())
except Exception as e:
    logger.warning(f"Could not generate graph PNG: {e}")