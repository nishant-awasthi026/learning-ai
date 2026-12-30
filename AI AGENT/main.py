import os
import json
import operator
from dotenv import load_dotenv
from groq import Groq
from tavily import TavilyClient
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END

#uv add groq python-dotenv tavily-python langgraph

load_dotenv()

TAVILY_KEY = os.getenv("TAVILY_API")
GROQ_CHABHI = os.getenv("GROQ_API_KEY")

TAVILY = TavilyClient(api_key=TAVILY_KEY)
GROQ = Groq(api_key=GROQ_CHABHI)

# -> create function/tools
# -> list tools in dict {name : function}
# -> create tools rules {type,name,description,params}
# -> tools=tool & tool_choice=auto {in chat.completions.create}
# -> create state, nodes, edges
# -> compile graph & use in run_agent(question)

def webSearch(query:str,**extra)->dict:   #extra -> ignores inputs invented by llm
    response = TAVILY.search(
        query=query,
        max_results=4,
        search_depth="basic"
    )
    return response
#response["results"] is a list
#each result has title,url,content access by response["results"][0]["title"],...


toolList:dict={
    "webSearch" : webSearch
}

tool:list=[
    {
        "type":"function",
        "function":{
            "name":"webSearch",
            "description":"Search the web for current information",
            "parameters":{
                "type":"object",
                "properties":{
                    "query":{
                        "type":"string",
                        "description":"A specific and concise web search query."
                    }
                },
                "required":["query"]
            }
        }
    }
]

SYSTEM_PROMPT = """
You are a research assistant.

Rules:

1. Use webSearch for current or changing information.
2. You may use tools multiple times.
3. When you have enough information, answer the user.
4. Include useful source URLs from web search results.
"""

#state
class AgentState(TypedDict):
    mssg : Annotated[list,operator.add]

#langGraph implementation

#node 1 -> ask llm
def Agent(state:AgentState):
    print("AI Agent Executing...")

    response = GROQ.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role":"system","content":SYSTEM_PROMPT}] + state["mssg"],
        tools=tool,
        tool_choice="auto"
    )
    reply = response.choices[0].message

    #groq object -> dict
    message = {"role":"assistant","content":reply.content or ""}
    if reply.tool_calls:
        message["tool_calls"] = [call.model_dump() for call in reply.tool_calls]

    return {"mssg":[message]}

#node 2 -> run tools
def ToolNode(state:AgentState):
    print("Tool Executing...")

    results = []
    for call in state["mssg"][-1]["tool_calls"]:
        try:
            function = toolList[call["function"]["name"]]     #name -> function
            args = json.loads(call["function"]["arguments"])  #text -> dict
            print("Searching:",args)
            content = json.dumps(function(**args))            #dict -> text
        except Exception as error:                            #tell llm, don't crash
            content = f"Tool error: {type(error).__name__}: {error}"
            print(content)

        results.append({
            "role":"tool",
            "tool_call_id":call["id"],
            "content":content
        })

    return {"mssg":results}

#decision -> tools or end
def shouldContinue(state:AgentState):
    if state["mssg"][-1].get("tool_calls"):
        return "tools"
    return END

#graph
builder = StateGraph(AgentState)

#nodes
builder.add_node("agent",Agent)
builder.add_node("tools",ToolNode)

#edges
builder.add_edge(START,"agent")
builder.add_conditional_edges("agent",shouldContinue,["tools",END])
builder.add_edge("tools","agent")

graph = builder.compile()

#use this function in other files
def run_agent(question:str)->str:
    result = graph.invoke(
        {"mssg":[{"role":"user","content":question}]},
        config={"recursion_limit":15}
    )
    return result["mssg"][-1]["content"]

#temp demo
if __name__ == "__main__":
    question = input("Question: ")
    print(run_agent(question))