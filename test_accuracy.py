"""Quick accuracy test for VoiceForge AI LLM pipeline."""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from llm import analyze_intent

# Single critical test - the one that was failing
prompt = "Create a C++ program for adding two numbers"
print(f"TEST: {prompt}")
print("Using model: llama3.2:1b")
print("-" * 50)

result = analyze_intent(prompt, model_name="llama3.2:1b")

for action in result.actions:
    fname = action.parameters.get("filename", "N/A")
    content = action.parameters.get("content", "")
    print(f"Intent:   {action.intent}")
    print(f"Action:   {action.action}")
    print(f"Filename: {fname}")
    print(f"Response: {action.chat_response}")
    print(f"Duration: {result.llm_duration_seconds}s")
    print(f"--- Generated Code ---")
    print(content.replace("\\n", "\n").replace("\\t", "\t"))
    
    is_cpp = fname.endswith(".cpp")
    has_add = "+" in content
    print(f"\nFile is .cpp: {is_cpp}")
    print(f"Code has + operator: {has_add}")
    if is_cpp and has_add:
        print("RESULT: PASS")
    else:
        print("RESULT: FAIL")
