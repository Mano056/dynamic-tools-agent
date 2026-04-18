from groq import Groq
import importlib.util
from google.colab import userdata
import json
import os

base_path = "/content/drive/MyDrive/ai_agent"
MEMORY_FILE = f"{base_path}/memory.json"
API_KEY = userdata.get('API_KEY')
client = Groq(api_key=API_KEY)
Model = "llama-3.1-8b-instant"
messages = [
    {
        "role": "system",
        "content": """
        """
    }
]

def load_memory():
  if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r") as f:
      memory = json.load(f)
  else:
    memory = []
  return memory

def save_memory():
  with open(MEMORY_FILE, "w") as f:
    json.dump(memory, f)

def format_memory(memory):
  if not memory:
    return "No memory"
  formatted_memory = ""
  for item in memory:
    if isinstance(item, dict) and 'type' in item and 'value' in item:
      formatted_memory += f"- {item['type']}: {item['value']}
"
  return formatted_memory

def load_tool(path):
  spec = importlib.util.spec_from_file_location("module", path)
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module

def find_tools(path):
  tools = {}
  if not os.path.exists(path):
    print(f"Tools folder not found at {path}")
    return tools

  for folder in os.listdir(path):
    folder_path = os.path.join(path, folder)
    if not os.path.isdir(folder_path):
      continue

    config_path = os.path.join(folder_path, "config.json")
    module_path = os.path.join(folder_path, "run.py")

    if not os.path.exists(config_path) or not os.path.exists(module_path):
      continue

    with open(config_path, "r") as f:
      config = json.load(f)
    module = load_tool(module_path)
    tools[folder] = {"config": config, "module": module}
    print(f"Loaded tool: {folder}")

  return tools

def build_system_prompt(tools):
  base_prompt = """
  You are a helpful AI assistant with access to the following tools.
  ALWAYS respond in JSON format.
  NEVER respond with anything outside of JSON.

  Available tools:
  """
  for tool_name, tool_data in tools.items():
    config = tool_data["config"]
    base_prompt += f"""
    Tool: {config['name']}
    Description: {config['description']}
    When to use: {config['when_to_use']}
    Format: {{"action": "{config['name']}", "input": "your input here"}}
    {config.get('system_prompt', '')}
    """

  base_prompt += """
  When you have a final answer respond with:
  {"action": "final", "answer": "your final answer here"}
  """
  return base_prompt

def execute_tool(action, input_text, tools):
  if action not in tools:
    return f"Tool {action} not found"
  tool = tools[action]
  module = tool["module"]
  try:
    result = module.run(input_text)
    return str(result)
  except Exception as e:
    return f"Tool error: {str(e)}"

tools = find_tools(f"{base_path}/tools")
messages[0]["content"] = build_system_prompt(tools)

memory = load_memory()
memory_text = format_memory(memory)
messages.insert(0, {
    "role": "system",
    "content": f"User memory:
{memory_text}"
})

while True:
  user_input = input("You: ")
  if user_input.lower() == "exit":
    break
  messages.append({"role": "user", "content": user_input})

  while True:
    completion = client.chat.completions.create(model=Model, messages=messages)
    response = completion.choices[0].message.content

    try:
      data = json.loads(response)
    except json.decoder.JSONDecodeError:
      print("AI: ", response)
      continue

    action = data.get("action")

    if action in tools:
      input_text = data.get("input")
      result = execute_tool(action, input_text, tools)
      print(f"Using tool: {action}")
      messages.append({"role": "user", "content": f"Tool result: {result}"})
      continue
    elif action == "final":
      answer = data.get("answer")
      print("AI: ", answer)
      # Fix: ensure content is always a string
      messages.append({"role": "assistant", "content": str(answer)})
      break
    else:
      message = data.get("message") or data.get("answer") or response
      print("AI: ", message)
      break
      