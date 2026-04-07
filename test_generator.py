from litellm import completion

def generate_test_cases(modernized_code: str, original_filename: str) -> str:
    """
    Uses an LLM to auto-generate a pytest suite for the modernized code.
    """
    # Remove the .py extension to write the import statement correctly
    module_name = original_filename.replace('.py', '')
    
    prompt = (
        f"You are an expert Python QA Engineer. Write a complete `pytest` suite for the following Python 3 code. "
        f"Assume the code is saved in a file named '{original_filename}'. "
        f"CRITICAL RULES: "
        f"1. ONLY output valid, executable Python code. "
        f"2. DO NOT include markdown formatting like ```python. "
        f"3. DO NOT include explanations. "
        f"4. Start the file by importing pytest and the functions from the module (e.g., `from {module_name} import *`)."
    )
    
    try:
        # FIX: Updated to 'gemini-1.5-flash-latest' to resolve the 404 Not Found error
        response = completion(
            model="gemini/gemini-2.5-flash",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": modernized_code}
            ],
            temperature=0.1
        )
        
        test_code = response.choices[0].message.content.strip()
        
        # Clean up markdown if the LLM disobeys the prompt rules
        if test_code.startswith("```python"):
            test_code = test_code[9:]
        if test_code.endswith("```"):
            test_code = test_code[:-3]
            
        return test_code.strip()
        
    except Exception as e:
        return f"# Error generating tests: {str(e)}"