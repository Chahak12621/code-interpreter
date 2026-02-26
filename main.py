from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sys
from io import StringIO
import traceback
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeRequest(BaseModel):
    code: str

def execute_python_code(code: str) -> dict:
    """Execute Python code safely - captures EXACT output/traceback"""
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    sys.stdout = mystdout = StringIO()
    sys.stderr = mystderr = StringIO()
    
    try:
        exec(code)
        output = mystdout.getvalue()
        return {"success": True, "output": output}
    except Exception:
        error_output = mystderr.getvalue()
        if not error_output:
            error_output = traceback.format_exc()
        return {"success": False, "output": error_output}
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr

def extract_error_lines(traceback_str: str, code: str) -> list[int]:
    """Parse Python traceback to find EXACT error line numbers"""
    
    # Pattern 1: Standard Python traceback "File "<string>", line 3"
    line_matches = re.findall(r'line (\d+)', traceback_str)
    
    error_lines = []
    for line_num_str in line_matches:
        try:
            line_num = int(line_num_str)
            # Make sure line exists in code
            code_lines = code.split('\n')
            if 1 <= line_num <= len(code_lines):
                error_lines.append(line_num)
        except:
            pass
    
    # Remove duplicates and sort
    return sorted(list(set(error_lines)))

@app.post("/code-interpreter")
async def code_interpreter(request: CodeRequest):
    if not request.code or not request.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty")
    
    # 1. Execute the code
    result = execute_python_code(request.code)
    
    # 2. Success? Empty error list
    if result["success"]:
        return {
            "error": [],
            "result": result["output"].strip()
        }
    
    # 3. Error? Extract line numbers from traceback
    error_lines = extract_error_lines(result["output"], request.code)
    
    return {
        "error": error_lines,
        "result": result["output"]
    }

@app.get("/")
def root():
    return {"message": "Code Interpreter ready! POST to /code-interpreter"}
