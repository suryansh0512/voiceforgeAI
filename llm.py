import json
import time
import re
from pydantic import BaseModel, Field
from typing import List
import ollama

VALID_ACTIONS = {"create_code_file", "create_text_file", "create_csv_file", "summarize_text", "none"}

class SingleAction(BaseModel):
    intent: str = Field(default="CHAT")
    action: str = Field(default="none")
    parameters: dict = Field(default_factory=dict)
    chat_response: str = Field(default="")

class IntentResponse(BaseModel):
    actions: List[SingleAction] = Field(default_factory=list)
    llm_duration_seconds: float = Field(default=0.0)

def _sanitize_action(raw_action: str) -> str:
    """Extract a valid action from potentially garbled LLM output."""
    raw = raw_action.strip().lower()
    if raw in VALID_ACTIONS:
        return raw
    for valid in VALID_ACTIONS:
        if valid in raw:
            return valid
    if any(kw in raw for kw in ["code", "script", "program", "function", "class"]):
        return "create_code_file"
    elif any(kw in raw for kw in ["csv", "table", "spreadsheet"]):
        return "create_csv_file"
    elif any(kw in raw for kw in ["summar"]):
        return "summarize_text"
    elif any(kw in raw for kw in ["text", "note", "file", "write", "save"]):
        return "create_text_file"
    return "none"

def _normalize_single(data: dict) -> dict:
    """Normalize a single action dict from the LLM."""
    alt_keys = {
        "chat_response": ["chat_response", "response", "message", "reply", "answer"],
        "intent": ["intent", "type", "category"],
        "action": ["action", "tool", "command", "function"],
        "parameters": ["parameters", "params", "args", "data"],
    }
    normalized = {}
    for target_key, alternatives in alt_keys.items():
        for alt in alternatives:
            if alt in data:
                val = data[alt]
                if target_key == "chat_response" and isinstance(val, dict):
                    val = json.dumps(val)
                normalized[target_key] = val
                break
    if "action" in normalized:
        normalized["action"] = _sanitize_action(str(normalized["action"]))
    else:
        normalized["action"] = "none"
        
    # Heuristic fallback: if action is none but we see concrete file parameters, override it
    if normalized["action"] == "none":
        params = normalized.get("parameters", {})
        if isinstance(params, dict) and "filename" in params and "content" in params:
            fname = str(params["filename"]).lower()
            if any(fname.endswith(ext) for ext in [".py", ".java", ".js", ".ts", ".html", ".css", ".cpp", ".c", ".go", ".rs", ".rb", ".php", ".kt", ".cs", ".swift"]):
                normalized["action"] = "create_code_file"
            else:
                normalized["action"] = "create_text_file"

    if not normalized.get("chat_response"):
        normalized["chat_response"] = f"Processing: {normalized.get('intent', 'request')}"
    return normalized


# ─────────────────────────────────────────────────────────────────────────────
# SYSTEM PROMPT — Optimized for accuracy with small & medium LLMs
# ─────────────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = '''You are a precise code-generation assistant. You convert voice commands into JSON.

CRITICAL ACCURACY RULES — READ CAREFULLY:
1. Use the EXACT programming language the user specifies.
   - "C++" → .cpp file, "Python" → .py file, "Java" → .java file, "JavaScript" → .js file
2. The code MUST perform the EXACT operation requested:
   - "add" or "addition" or "sum" → use the + operator
   - "subtract" or "minus" → use the - operator
   - "multiply" or "product" → use the * operator
   - "divide" or "division" → use the / operator
   - "compare" → use comparison operators (>, <, ==)
   - "sort" → use sorting algorithms
   DO NOT confuse these. "add two numbers" means a + b, NOT comparison.
3. Write COMPLETE, WORKING code — no stubs, no placeholders.
4. Use \\n for newlines inside JSON string values.

Respond with ONLY a JSON object: {"actions": [...]}
Each action: {"intent": "...", "action": "...", "parameters": {...}, "chat_response": "..."}

"action" MUST be one of: "create_code_file", "create_text_file", "create_csv_file", "summarize_text", "none"

EXAMPLES:

User: "Create a C++ program for adding two numbers"
{"actions": [{"intent": "CREATE_CODE", "action": "create_code_file", "parameters": {"filename": "add_two_numbers.cpp", "content": "#include <iostream>\\nusing namespace std;\\nint main() {\\n    int a, b;\\n    cout << \\"Enter first number: \\";\\n    cin >> a;\\n    cout << \\"Enter second number: \\";\\n    cin >> b;\\n    int sum = a + b;\\n    cout << \\"Sum = \\" << sum << endl;\\n    return 0;\\n}"}, "chat_response": "Created C++ program that adds two numbers!"}]}

User: "Write a Python program to calculate factorial"
{"actions": [{"intent": "CREATE_CODE", "action": "create_code_file", "parameters": {"filename": "factorial.py", "content": "def factorial(n):\\n    if n <= 1:\\n        return 1\\n    return n * factorial(n - 1)\\n\\nif __name__ == \\"__main__\\":\\n    num = int(input(\\"Enter a number: \\"))\\n    print(f\\"Factorial of {num} is {factorial(num)}\\")"}, "chat_response": "Created Python factorial program!"}]}

User: "Create a Java program to subtract two numbers"
{"actions": [{"intent": "CREATE_CODE", "action": "create_code_file", "parameters": {"filename": "SubtractNumbers.java", "content": "import java.util.Scanner;\\npublic class SubtractNumbers {\\n    public static void main(String[] args) {\\n        Scanner sc = new Scanner(System.in);\\n        System.out.print(\\"Enter first number: \\");\\n        int a = sc.nextInt();\\n        System.out.print(\\"Enter second number: \\");\\n        int b = sc.nextInt();\\n        int result = a - b;\\n        System.out.println(\\"Difference = \\" + result);\\n    }\\n}"}, "chat_response": "Created Java subtraction program!"}]}

User: "Make an HTML page with a button"
{"actions": [{"intent": "CREATE_CODE", "action": "create_code_file", "parameters": {"filename": "index.html", "content": "<!DOCTYPE html>\\n<html lang=\\"en\\">\\n<head>\\n<meta charset=\\"UTF-8\\">\\n<title>My Page</title>\\n</head>\\n<body>\\n<h1>Welcome</h1>\\n<button onclick=\\"alert(\\'Hello!\\')\\" >Click Me</button>\\n</body>\\n</html>"}, "chat_response": "Created HTML page with a button!"}]}

User: "Write a JavaScript function to reverse a string"
{"actions": [{"intent": "CREATE_CODE", "action": "create_code_file", "parameters": {"filename": "reverse_string.js", "content": "function reverseString(str) {\\n    return str.split(\\"\\").reverse().join(\\"\\");\\n}\\n\\nconsole.log(reverseString(\\"hello\\"));"}, "chat_response": "Created JavaScript string reversal function!"}]}

User: "Create a text file with meeting notes"
{"actions": [{"intent": "CREATE_NOTE", "action": "create_text_file", "parameters": {"filename": "meeting_notes.txt", "content": "Meeting Notes\\n=============\\nDate: Today\\n\\nTopics:\\n- Discussion point 1\\n- Discussion point 2\\n\\nAction Items:\\n- Follow up on tasks"}, "chat_response": "Created meeting notes!"}]}

User: "Make a CSV of student grades"
{"actions": [{"intent": "CREATE_CSV", "action": "create_csv_file", "parameters": {"filename": "grades.csv", "headers": ["Name", "Subject", "Grade"], "rows": [["Alice", "Math", "A"], ["Bob", "Science", "B+"]]}, "chat_response": "Created student grades CSV!"}]}

User: "What is machine learning?"
{"actions": [{"intent": "CHAT", "action": "none", "parameters": {}, "chat_response": "Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed."}]}

Supported languages: Python (.py), Java (.java), JavaScript (.js), TypeScript (.ts), React (.jsx/.tsx), HTML (.html), CSS (.css), C (.c/.h), C++ (.cpp/.hpp), C# (.cs), Go (.go), Rust (.rs), Swift (.swift), Ruby (.rb), PHP (.php), Kotlin (.kt), Scala (.scala), Vue (.vue), Svelte (.svelte), SQL (.sql), Bash (.sh), PowerShell (.ps1), R (.r), Lua (.lua), Batch (.bat).

Respond with ONLY valid JSON.'''


def _repair_json(raw: str) -> dict:
    """Attempt to fix common JSON issues from small LLMs."""
    # Step 1: Try direct parse
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Step 2: Remove trailing commas before } or ]
    fixed = re.sub(r',\s*([}\]])', r'\1', raw)
    try:
        return json.loads(fixed)
    except json.JSONDecodeError:
        pass

    # Step 3: Collapse everything to one line (fixes unescaped newlines in strings)
    try:
        start_idx = fixed.index('{')
        end_idx = fixed.rindex('}') + 1
        chunk = fixed[start_idx:end_idx]
        collapsed = chunk.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
        return json.loads(collapsed)
    except (json.JSONDecodeError, ValueError):
        pass

    # Step 4: Regex fallback — extract individual fields
    result = {}
    for key in ["intent", "action", "chat_response", "filename"]:
        m = re.search(rf'"{key}"\s*:\s*"([^"]*(?:\\"[^"]*)*)"', raw)
        if m:
            result[key] = m.group(1)

    content_match = re.search(r'"content"\s*:\s*"((?:[^"\\]|\\.)*)"', raw, re.DOTALL)
    if content_match:
        result["content"] = content_match.group(1)

    if result:
        if "filename" in result or "content" in result:
            result["parameters"] = {
                "filename": result.pop("filename", "output.txt"),
                "content": result.pop("content", ""),
            }
        return result

    raise json.JSONDecodeError("Could not repair JSON", raw, 0)


def analyze_intent(text: str, model_name: str = "llama3.2:1b") -> IntentResponse:
    """Analyze transcribed text using Ollama, supporting compound commands."""
    try:
        start = time.time()
        response = ollama.chat(
            model=model_name,
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'content': text}
            ],
            format='json',
            options={
                'temperature': 0.0,
                'num_predict': 1024,
            }
        )
        elapsed = round(time.time() - start, 2)

        content = response['message']['content']
        parsed = _repair_json(content)

        # Handle different structures safely
        raw_actions = []
        if isinstance(parsed, dict):
            if "actions" in parsed and isinstance(parsed["actions"], list):
                raw_actions = parsed["actions"]
            else:
                raw_actions = [parsed]
        elif isinstance(parsed, list):
            raw_actions = parsed
        else:
            # If it's somehow a string or other type, try to build a fallback
            raw_actions = [{"intent": "ERROR", "action": "none", "chat_response": f"Unexpected JSON structure: {type(parsed).__name__}"}]

        actions = []
        for raw_act in raw_actions:
            if not isinstance(raw_act, dict):
                continue
            norm = _normalize_single(raw_act)
            actions.append(SingleAction(**norm))

        return IntentResponse(actions=actions, llm_duration_seconds=elapsed)

    except Exception as e:
        return IntentResponse(
            actions=[SingleAction(
                intent="ERROR",
                action="none",
                parameters={},
                chat_response=f"Failed to analyze intent: {e}"
            )],
            llm_duration_seconds=0,
        )
