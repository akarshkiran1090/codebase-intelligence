from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from ollama import chat
from fastapi.middleware.cors import CORSMiddleware



import zipfile
import tempfile
import os
import ast

class QuestionRequest(BaseModel):
    question: str
    

class ExplainRequest(BaseModel):
    analysis: dict

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

latest_analysis = {}
chat_history = []

def ask_llm(question, analysis):

    prompt = f"""
    You are a senior software engineer performing a repository review.

    Repository Analysis:
    {analysis}

    Question:
    {question}

    Instructions:
    - Use actual source code if available.
    - Explain implementation details.
    - Mention relevant functions and files.
    - Be concise but technical.
    """
    print("ASKING OLLAMA...")
    print(question)

    response = chat(
        model="qwen3",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    print("FULL RESPONSE:")
    print(response)

    print("MESSAGE:")
    print(response["message"])

    print("CONTENT:")
    print(repr(response["message"]["content"]))

    return response["message"]["content"]

@app.post("/ask")
async def ask_repo(req: QuestionRequest):

    global chat_history

    messages = [
        {
            "role": "system",
            "content": f"""
            Repository Analysis:
            {latest_analysis}

            Rules:
            - Use source code as the primary source of truth.
            - Mention exact files and functions when possible.
            - Do not guess.
            - If information is unavailable, say so.
            """
        }
    ]

    messages.extend(chat_history)

    messages.append(
        {
            "role": "user",
            "content": req.question
        }
    )

    response = chat(
        model="qwen3",
        messages=messages
    )

    answer = response["message"]["content"]

    chat_history.append(
        {
            "role": "user",
            "content": req.question
        }
    )

    chat_history.append(
        {
            "role": "assistant",
            "content": answer
        }
    )

    return {
        "answer": answer
    }


@app.post("/review")
async def review_repo():

    answer = ask_llm(
        """
        Review this repository.

        Rules:
        - Quote exact functions and files.
        - Do not speculate.
        - If a bug is not visible in the code, say "Not enough evidence".
        - Reference implementation details from source code.
        - Give code-level improvements.
        """,
        latest_analysis
    )

    return {
        "review": answer
    }



@app.post("/generate-readme")
async def generate_readme():

    readme_context = {
        "project_types": latest_analysis.get("project_types"),
        "entry_points": latest_analysis.get("entry_points"),
        "functions": latest_analysis.get("functions"),
        "external_libraries": latest_analysis.get("external_libraries"),
        "file_paths": latest_analysis.get("file_paths")
    }
    
   
    print("LATEST ANALYSIS:")
    print(latest_analysis)

    print("README CONTEXT:")
    print(readme_context)
    answer = ask_llm(
        """
        Generate a README.md ONLY from the repository information provided.

        Rules:
        - Do NOT invent technologies.
        - Do NOT invent frameworks.
        - Do NOT invent files.
        - Do NOT invent dependencies.
        - Use only the repository analysis.
        - If information is missing, write "Not specified".

        Include:

        1. Project Overview
        2. Features
        3. Dependencies
        4. Project Structure
        5. Entry Point
        6. Functions
        7. Future Improvements
        """,
        readme_context
    )
    
    return {
        "readme": answer
    }

@app.post("/architecture")
async def architecture():

    answer = ask_llm(
        """
        Explain the architecture of this repository.

        Include:

        1. Project purpose
        2. Entry points
        3. File relationships
        4. Internal dependencies
        5. Function flow
        6. External libraries
        7. Execution flow

        Use exact files and functions.
        Do not speculate.
        """,
        latest_analysis
    )

    return {
        "architecture": answer
    }

@app.post("/explain")
async def explain_repo(req: ExplainRequest):

    analysis = req.analysis

    libraries = analysis.get("external_libraries", [])
    functions = analysis.get("functions", {})
    entry_points = analysis.get("entry_points", [])

    total_functions = sum(
        len(funcs)
        for funcs in functions.values()
    )

    explanation = (
        f"This is a Python project. "
        f"The entry point is {', '.join(entry_points)}. "
        f"It uses {', '.join(libraries)}. "
        f"The project contains {total_functions} functions."
    )

    return {
        "explanation": explanation
    }


@app.get("/")
def root():
    return {"message": "Codebase Intelligence API"}


@app.post("/upload")
async def upload_repo(file: UploadFile = File(...)):

    temp_dir = tempfile.mkdtemp()

    zip_path = os.path.join(temp_dir, file.filename)

    with open(zip_path, "wb") as f:
        content = await file.read()
        f.write(content)

    extract_path = os.path.join(temp_dir, "repo")

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(extract_path)

    total_files = 0
    languages = {}
    project_types = set()
    all_file_paths = []
    python_files = []

    for root, dirs, files in os.walk(extract_path):

        dirs[:] = [
            d for d in dirs
            if d not in {
                "venv",
                ".venv",
                "__pycache__",
                ".git",
                "node_modules",
                "__MACOSX"
            }
        ]

        for file_name in files:

            if file_name.startswith("._"):
                continue

            total_files += 1

            relative_path = os.path.relpath(
                os.path.join(root, file_name),
                extract_path
            )

            all_file_paths.append(relative_path)

            if file_name == "package.json":
                project_types.add("Node.js")

            if file_name == "requirements.txt":
                project_types.add("Python")

            if file_name == "pyproject.toml":
                project_types.add("Python")

            if file_name == "setup.py":
                project_types.add("Python")

            if file_name == "tsconfig.json":
                project_types.add("TypeScript")

            if file_name == "next.config.js":
                project_types.add("Next.js")

            if file_name == "vite.config.ts":
                project_types.add("Vite")

            ext = os.path.splitext(file_name)[1]

            if ext == ".py":
                python_files.append(
                    os.path.join(root, file_name)
                )

            if ext not in languages:
                languages[ext] = 0

            languages[ext] += 1

    imports_map = {}
    internal_dependencies = {}
    functions_map = {}
    function_calls = {}
    classes_map = {}
    external_libraries = set()
    source_code = {}

    for py_file in python_files:

        current_file = os.path.basename(py_file)

        with open(py_file, "r", encoding="utf-8") as f:
            code = f.read()
        
        source_code[current_file] = code

        tree = ast.parse(code)

        functions = []
        classes = []

        internal_dependencies[current_file] = set()

        for node in ast.walk(tree):

            if isinstance(node, ast.FunctionDef):

                functions.append(node.name)

                function_calls[node.name] = []

                for child in ast.walk(node):

                    if isinstance(child, ast.Call):

                        if isinstance(child.func, ast.Name):

                            function_calls[node.name].append(
                                child.func.id
                            )

            if isinstance(node, ast.ClassDef):
                classes.append(node.name)
    

        functions_map[current_file] = functions
        classes_map[current_file] = classes

        imports = []

        for line in code.splitlines():

            if line.startswith("import "):
                imports.append(line)

                module_name = line.split()[1]

                external_libraries.add(module_name)

            if line.startswith("from "):

                imports.append(line)

                parts = line.split()

                if len(parts) < 2:
                    continue

                module_name = parts[1]
                
                external_libraries.add(module_name)

                possible_file = module_name + ".py"

                for other_file in python_files:

                    if os.path.basename(other_file) == possible_file:
                        internal_dependencies[current_file].add(
                            possible_file
                        )

        imports_map[current_file] = imports

    if ".py" in languages:
        project_types.add("Python")

    if ".js" in languages:
        project_types.add("JavaScript")

    if ".ts" in languages or ".tsx" in languages:
        project_types.add("TypeScript")

    for file_name in internal_dependencies:
        internal_dependencies[file_name] = list(
            internal_dependencies[file_name]
        )
    
    for deps in internal_dependencies.values():

        for dep in deps:

            module_name = dep.replace(".py", "")

            if module_name in external_libraries:
                external_libraries.remove(module_name)



    entry_points = []

    for file_name, deps in internal_dependencies.items():

        if len(deps) > 0:
            entry_points.append(file_name)

    summary = {
        "project_type": list(project_types),
        "entry_points": entry_points,
        "python_file_count": len(python_files),
        "function_count": sum(
            len(funcs)
            for funcs in functions_map.values()
        )
    }

    explanation = (
        f"This is a {', '.join(project_types)} project. "
        f"Entry point: {', '.join(entry_points)}. "
        f"It contains {len(python_files)} Python files and "
        f"{summary['function_count']} functions."
    )
    
    report = f"""
    Repository Report

    Project Type:
    {", ".join(project_types)}

    Entry Point:
    {", ".join(entry_points)}

    External Libraries:
    {", ".join(external_libraries)}

    Functions:
    """

    for file_name, funcs in functions_map.items():
        report += f"\n{file_name}: {', '.join(funcs)}"
        
    result = {
        "status": "success",
        "filename": file.filename,
        "files_found": total_files,
        "languages": languages,
        "project_types": list(project_types),
        "file_paths": all_file_paths,
        "python_files": python_files,
        "imports": imports_map,
        "internal_dependencies": internal_dependencies,
        "entry_points": entry_points,
        "functions": functions_map,
        "summary": summary,
        "function_calls": function_calls,
        "explanation": explanation,
        "classes": classes_map,
        "external_libraries": list(external_libraries),
        "report": report,
        "source_code": source_code,
    }

    global latest_analysis
    latest_analysis = result
    chat_history.clear()

    return result