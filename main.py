
from openai import OpenAI
import os
import tools
import json
from dotenv import load_dotenv
def llm_call(user_query):
    print("(Agent thinking...)")
    messages = [
        {"role": "system", "content":tools.SYSTEM_PROMPT},
        {"role": "user", "content":user_query}
    ]
    while True:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            tools= tools.to_openai_tools(),
            tool_choice="auto",
            messages=messages
        )
        res = response.choices[0].message
        messages.append(res)
        if res.tool_calls:
            for tool_call in res.tool_calls:
                func_name = tool_call.function.name
                response = tools.call_tool(func_name, json.loads(tool_call.function.arguments or "{}"))
                messages.append({"role":"tool","content":response,"name":func_name, "tool_call_id":tool_call.id})
        else:
            return res.content

load_dotenv()
apiKey = os.getenv("OPENAI_API_KEY")
if apiKey == None:
    print("No api key found")
else:
    try:
        client = OpenAI(api_key=apiKey)
    except:
        print("Wrong api key")

    print("AGENT: Hi Im Pradyumna's agent, ask me any question I will answer on behalf of him!")
    while True:            
        user_query = input("YOU: ")
        if user_query.lower() not in ("q","quit","/q"):
            res = llm_call(user_query)
            print("Agent: ",res)
        else:
            break

    print("See you soon!")


