from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sys
from io import StringIO
import traceback
import re

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class CodeRequest(BaseModel):
    code: str

def execute_python_code(code: str) -> dict:
    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout = mystdout = StringIO()
    sys.stderr = mystderr = StringIO()
    try:
        exec(code)
        return {"success": True, "output": mystdout.getvalue()}
    except Exception:
        error_output = mystderr.getvalue() or traceback.format_exc()
        return {"success": False, "output": error_output}
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr

def extract_error_lines(traceback_str: str, code: str) -> list[int]:
    """Extract ONLY the main error line (not all 'line X' mentions)"""
    patterns = [
        r'File "<[^"]*>", line (\d+), in <module>',
        r'line (\d+), in <module>',
        r'line (\d+)\n',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, traceback_str)
        if match:
            line_num = int(match.group(1))
            code_lines = code.split('\n')
            if 1 <= line_num <= len(code_lines):
                return [line_num]
    
    line_matches = re.findall(r'line (\d+)', traceback_str)
    for line_num_str in line_matches:
        try:
            line_num = int(line_num_str)
            if 1 <= line_num <= len(code.split('\n')):
                return [line_num]
        except:
            pass
    
    return []

@app.post("/code-interpreter")
async def code_interpreter(request: CodeRequest):
    if not request.code.strip():
        raise HTTPException(400, "Code cannot be empty")
    
    result = execute_python_code(request.code)
    
    if result["success"]:
        return {"error": [], "result": result["output"].strip()}
    
    error_lines = extract_error_lines(result["output"], request.code)
    return {"error": error_lines, "result": result["output"]}

@app.get("/")
def root():
    return {"message": "Code Interpreter ready!"}
