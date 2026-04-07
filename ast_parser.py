import os
import ast
from radon.complexity import cc_visit

def get_python_files(directory: str) -> list:
    """Recursively finds all .py files in the cloned repository."""
    py_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                py_files.append(os.path.join(root, file))
    return py_files

def tag_traits(source_code: str) -> dict:
    """
    Looks for specific keywords to 'tag' the function for the RL Router.
    This is how the router knows to send SQL to GPT-4o, for example.
    """
    code_lower = source_code.lower()
    return {
        "has_sql": any(kw in code_lower for kw in ['select ', 'insert ', 'update ', 'delete ', 'sqlalchemy', 'sqlite3']),
        "has_regex": 're.' in code_lower or 'import re' in code_lower,
        "is_short": len(source_code.splitlines()) < 20
    }

def extract_functions_and_complexity(file_path):
    # --- UPDATED: Forgiving File Reader ---
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
    except UnicodeDecodeError:
        with open(file_path, 'r', encoding='latin-1') as f:
            source = f.read()
    # --------------------------------------
    
    # ... rest of your function stays the same (tree = ast.parse(source), etc.) ...
    # 1. Calculate Complexity using Radon
    # Radon assigns a letter grade (A=Low, B=Low/Med, C=Med, D=High, E/F=Extreme)
    try:
        complexities = cc_visit(source)
        complexity_map = {block.name: block.letter for block in complexities}
    except SyntaxError:
        # If Python 2 syntax breaks the parser, we default to "C" (Medium) to be safe
        complexity_map = {}

    # 2. Extract specific parts of the code
    extracted_blocks = []
    
    try:
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                # Extract the exact string of code for this specific function/class
                node_code = ast.get_source_segment(source, node)
                if not node_code:
                    continue
                
                # Get the complexity grade (Default to 'B' if not found)
                grade = complexity_map.get(node.name, 'B')
                
                # Tag it for the router
                traits = tag_traits(node_code)
                
                extracted_blocks.append({
                    "name": node.name,
                    "type": "class" if isinstance(node, ast.ClassDef) else "function",
                    "code": node_code,
                    "complexity_grade": grade,
                    "traits": traits,
                    "file_path": file_path
                })
                
    except SyntaxError:
        # FALLBACK: If standard AST totally fails on heavy Python 2 syntax,
        # we treat the whole file as one giant block and tag it "Extreme" complexity.
        extracted_blocks.append({
            "name": "Full_File_Fallback",
            "type": "file",
            "code": source,
            "complexity_grade": "F", 
            "traits": tag_traits(source),
            "file_path": file_path
        })

    return extracted_blocks