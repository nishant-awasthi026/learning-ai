import os
import json
import operator
import httpx
import xml.etree.ElementTree as ET
from dotenv import load_dotenv
from groq import Groq
from tavily import TavilyClient
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END

#uv add groq python-dotenv tavily-python langgraph tzdata httpx
#tzdata -> windows has no timezone data of its own, ZoneInfo needs it

load_dotenv()

TAVILY_KEY = os.getenv("TAVILY_API")
GROQ_CHABHI = os.getenv("GROQ_API_KEY")

TAVILY = TavilyClient(api_key=TAVILY_KEY)
GROQ = Groq(api_key=GROQ_CHABHI,max_retries=5)   #free limit is 8000 tokens/min -> wait & retry on 429

# -> create function/tools
# -> list tools in dict {name : function}
# -> create tools rules {type,name,description,params}
# -> tools=tool & tool_choice=auto {in chat.completions.create}
# -> create state, nodes, edges
# -> compile graph & use in run_agent(question)

def webSearch(query:str,recent:bool=False,**extra)->dict:   #extra -> ignores inputs invented by llm
    response = TAVILY.search(
        query=query,
        max_results=4,
        search_depth="basic",
        time_range="month" if recent else None   #recent -> only pages from last month
    )
    return response
#response["results"] is a list
#each result has title,url,content access by response["results"][0]["title"],...

def getTime(timezone:str="",**extra)->dict:   #no timezone -> this computer's local time
    now = datetime.now(ZoneInfo(timezone)) if timezone else datetime.now().astimezone()
    return {
        "timezone": timezone or "local time of user's computer",
        "date": now.strftime("%A, %d %B %Y"),
        "time": now.strftime("%I:%M:%S %p"),
        "utc_offset": now.strftime("%z")
    }


def fetch(url:str,params:dict)->httpx.Response:   #shared by all tools below
    response = httpx.get(
        url,
        params=params,
        headers={"User-Agent":"python-research-agent/1.0"},   #wikipedia & github need one
        timeout=20,
        follow_redirects=True
    )
    response.raise_for_status()   #error -> ToolNode tells llm
    return response

def arxivSearch(query:str,newestFirst:bool=False,**extra)->dict:
    for mark in '":()':               #these have a special meaning in arxiv search
        query = query.replace(mark," ")
    words = query.split()
    allWords = " AND ".join(f"all:{word}" for word in words)
    search = f'(ti:"{" ".join(words)}" OR ({allWords}))'   #exact title or all words anywhere
    if newestFirst:   #most relevant papers of last 90 days (sorting by date alone gives unrelated papers)
        today = datetime.now()
        search += f" AND submittedDate:[{today-timedelta(days=90):%Y%m%d}0000 TO {today:%Y%m%d}2359]"
    response = fetch("https://export.arxiv.org/api/query",{
        "search_query": search,
        "sortBy": "relevance",
        "max_results": 4
    })
    atom = "{http://www.w3.org/2005/Atom}"   #arxiv replies in xml, every tag has this prefix
    papers = []
    for entry in ET.fromstring(response.content).findall(atom+"entry"):
        papers.append({
            "title": " ".join(entry.findtext(atom+"title","").split()),
            "authors": [a.findtext(atom+"name") for a in entry.findall(atom+"author")][:3],
            "published": entry.findtext(atom+"published","")[:10],
            "summary": " ".join(entry.findtext(atom+"summary","").split())[:300],
            "url": entry.findtext(atom+"id")
        })
    return {"results":papers}

def wikipediaSearch(query:str,**extra)->dict:
    response = fetch("https://en.wikipedia.org/w/api.php",{
        "action":"query", "format":"json", "formatversion":2,
        "generator":"search", "gsrsearch":query, "gsrlimit":3,
        "prop":"extracts|info", "inprop":"url",
        "exintro":1, "explaintext":1, "exlimit":3   #only intro, plain text
    })
    pages = response.json().get("query",{}).get("pages",[])
    pages.sort(key=lambda page:page["index"])       #best match first
    return {"results":[{
        "title": page["title"],
        "summary": page.get("extract","")[:1000],
        "url": page["fullurl"]
    } for page in pages]}

def crossrefSearch(query:str,**extra)->dict:
    response = fetch("https://api.crossref.org/works",{
        "query.bibliographic":query,
        "rows":4,
        "select":"title,author,issued,container-title,DOI,is-referenced-by-count"
    })
    return {"results":[{
        "title": (work.get("title") or [""])[0],
        "authors": [f"{a.get('given','')} {a.get('family') or a.get('name','')}".strip() for a in work.get("author",[])][:3],
        "year": work.get("issued",{}).get("date-parts",[[None]])[0][0],
        "journal": (work.get("container-title") or [""])[0],
        "citations": work.get("is-referenced-by-count"),
        "url": "https://doi.org/"+work["DOI"]
    } for work in response.json()["message"]["items"]]}

def githubSearch(query:str,mostStars:bool=False,**extra)->dict:
    params = {"q":query,"per_page":4}
    if mostStars:
        params["sort"] = "stars"   #default is best match
    response = fetch("https://api.github.com/search/repositories",params)
    return {"results":[{
        "name": repo["full_name"],
        "description": (repo["description"] or "")[:300],
        "stars": repo["stargazers_count"],
        "language": repo["language"],
        "last_push": repo["pushed_at"][:10],
        "url": repo["html_url"]
    } for repo in response.json()["items"]]}

def worldBankData(country:str,indicator:str,**extra)->dict:
    response = fetch(f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}",{
        "format":"json",
        "mrnev":5   #5 most recent years that have a value
    })
    data = response.json()          #[info, rows], but only [message] if a code is wrong
    if len(data) < 2 or not data[1]:
        raise ValueError(f"No data for country '{country}' and indicator '{indicator}'. Check both codes.")
    return {
        "country": data[1][0]["country"]["value"],
        "indicator": data[1][0]["indicator"]["value"],
        "latest": {"year":data[1][0]["date"], "value":data[1][0]["value"]},   #rows come newest first
        "earlier_years": {row["date"]:row["value"] for row in data[1][1:]},
        "url": f"https://data.worldbank.org/indicator/{indicator}?locations={country}"
    }


toolList:dict={
    "webSearch" : webSearch,
    "getTime" : getTime,
    "arxivSearch" : arxivSearch,
    "wikipediaSearch" : wikipediaSearch,
    "crossrefSearch" : crossrefSearch,
    "githubSearch" : githubSearch,
    "worldBankData" : worldBankData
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
                        "description":"A specific and concise web search query. No year unless the user gave one."
                    },
                    "recent":{
                        "type":"boolean",
                        "description":"true for news or anything latest (searches the last month only)"
                    }
                },
                "required":["query"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"getTime",
            "description":"Get the exact current date and time from a live clock",
            "parameters":{
                "type":"object",
                "properties":{
                    "timezone":{
                        "type":"string",
                        "description":"IANA timezone of the place, e.g. Asia/Kolkata for Patna. Leave out if the user names no place."
                    }
                },
                "required":[]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"arxivSearch",
            "description":"Find research papers and their abstracts on arXiv (AI, computer science, physics, maths)",
            "parameters":{
                "type":"object",
                "properties":{
                    "query":{
                        "type":"string",
                        "description":"2 to 4 keywords, e.g. llm agent evaluation (every word must match), or an exact paper title"
                    },
                    "newestFirst":{
                        "type":"boolean",
                        "description":"true when the user wants the latest papers (searches the last 90 days)"
                    }
                },
                "required":["query"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"wikipediaSearch",
            "description":"Get background on a person, place, event or concept from Wikipedia. Not for news.",
            "parameters":{
                "type":"object",
                "properties":{
                    "query":{
                        "type":"string",
                        "description":"The topic name, e.g. Nalanda University"
                    }
                },
                "required":["query"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"crossrefSearch",
            "description":"Get citation details of a published paper: DOI, journal, year, citation count. All subjects. No abstracts. Results can be later reposts with the wrong year, so for AI, computer science, physics or maths papers confirm the year with arxivSearch.",
            "parameters":{
                "type":"object",
                "properties":{
                    "query":{
                        "type":"string",
                        "description":"Paper title, optionally with an author name"
                    }
                },
                "required":["query"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"githubSearch",
            "description":"Find GitHub repositories with stars, language and last push date",
            "parameters":{
                "type":"object",
                "properties":{
                    "query":{
                        "type":"string",
                        "description":"Short keywords, GitHub filters allowed, e.g. rag language:python"
                    },
                    "mostStars":{
                        "type":"boolean",
                        "description":"true when the user wants the top or most popular repositories"
                    }
                },
                "required":["query"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"worldBankData",
            "description":"Get yearly country statistics such as population, GDP or inflation from the World Bank",
            "parameters":{
                "type":"object",
                "properties":{
                    "country":{
                        "type":"string",
                        "description":"ISO country code, e.g. IN for India. One country per call."
                    },
                    "indicator":{
                        "type":"string",
                        "description":"World Bank code, e.g. SP.POP.TOTL population, NY.GDP.MKTP.CD GDP in US$, FP.CPI.TOTL.ZG inflation %"
                    }
                },
                "required":["country","indicator"]
            }
        }
    }
]

SYSTEM_PROMPT = """
You are a research assistant.

Rules:

1. Use webSearch for current or changing information.
2. You may use tools multiple times, but do not repeat a similar search once it has returned relevant results.
3. When you have enough information, answer the user.
4. Include useful source URLs from tool results.
5. Use getTime for the current time or date. Never use webSearch for it.
6. If sources disagree, say so. Do not merge them into one answer.
7. If a specific tool fits the question (papers, repositories, country statistics, background), use it before webSearch.
8. State only facts found in the tool results. Do not add features, numbers or claims they do not contain.
"""

FINAL_PROMPT = """
You are a research assistant. Answer the question using only the search results given.
Include source URLs. If sources disagree, say so. If something is missing, say so.
"""

MAX_TOOL_ROUNDS = 3   #after this llm must answer, stops endless searching

#state
class AgentState(TypedDict):
    mssg : Annotated[list,operator.add]

#langGraph implementation

#node 1 -> ask llm
def Agent(state:AgentState):
    print("AI Agent Executing...")

    today = f"\nToday's date: {datetime.now():%d %B %Y}"
    request = {
        "messages": [{"role":"system","content":SYSTEM_PROMPT+today}] + state["mssg"],
        "tools": tool,
        "tool_choice": "auto"
    }

    rounds = sum(1 for m in state["mssg"] if m.get("tool_calls"))
    if rounds >= MAX_TOOL_ROUNDS:   #last turn: plain text & no tools, so llm can only answer
        question = state["mssg"][0]["content"]
        found = "\n".join(m["content"] for m in state["mssg"] if m["role"] == "tool")
        request = {"messages": [
            {"role":"system","content":FINAL_PROMPT+today},
            {"role":"user","content":f"Question: {question}\n\nSearch results:\n{found}"}
        ]}

    response = GROQ.chat.completions.create(model="qwen/qwen3.8-27b",**request)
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
            print("Calling:",call["function"]["name"],args)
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