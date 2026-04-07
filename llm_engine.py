import os
import asyncio
from litellm import acompletion

MODEL_MAPPING = {
    "gemini-2.5-flash": "gemini/gemini-2.5-flash", 
    "llama-3.3-70b": "groq/llama-3.3-70b-versatile",
    "qwen-2.5-coder": "groq/llama-3.1-8b-instant" 
}

async def translate_code_block(block_data: dict, selected_model: str) -> dict:
    litellm_model = MODEL_MAPPING.get(selected_model, "gemini/gemini-2.5-flash")
    original_code = block_data.get("code", "")
    block_name = block_data.get("name", "unknown_block")
    
    system_prompt = (
        "You are an expert legacy code migration assistant. "
        "Translate the following Python 2 code into modern Python 3.10+. "
        "CRITICAL RULES: "
        "1. DO NOT change the function name, class name, or method signatures. "
        "2. DO NOT add any explanations, markdown code blocks (```python), or text outside the code. "
        "3. ONLY return the valid, executable Python 3 code."
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Here is the Python 2 code to translate:\n\n{original_code}"}
    ]
    
    try:
        response = await acompletion(
            model=litellm_model,
            messages=messages,
            temperature=0.1, 
            max_tokens=2000
        )
        
        translated_code = response.choices[0].message.content.strip()
        
        if translated_code.startswith("```python"):
            translated_code = translated_code[9:]
        if translated_code.endswith("```"):
            translated_code = translated_code[:-3]
            
        block_data["translated_code"] = translated_code.strip()
        block_data["status"] = "success"
        
    except Exception as e:
        block_data["translated_code"] = original_code
        block_data["status"] = f"failed: {str(e)}"
        
    return block_data

async def process_all_blocks(blocks: list, router) -> list:
    tasks = []
    for block in blocks:
        chosen_model, state, strategy = router.select_model(block)
        block["assigned_model"] = chosen_model
        block["rl_state"] = state
        tasks.append(translate_code_block(block, chosen_model))
        
    completed_blocks = await asyncio.gather(*tasks)
    return completed_blocks

async def translate_entire_file(source_code: str, selected_model: str) -> str:
    litellm_model = MODEL_MAPPING.get(selected_model, "gemini/gemini-2.5-flash")
    
    system_prompt = (
        "You are an expert legacy code migration assistant. "
        "Translate this entire Python 2 file into modern Python 3.10+. "
        "CRITICAL RULES: "
        "1. DO NOT add any explanations, markdown code blocks (```python), or text outside the code. "
        "2. ONLY return the valid, executable Python 3 code."
    )
    
    try:
        response = await acompletion(
            model=litellm_model, 
            messages=[
                {"role": "system", "content": system_prompt}, 
                {"role": "user", "content": source_code}
            ], 
            temperature=0.1,
            max_tokens=4000 
        )
        
        translated_code = response.choices[0].message.content.strip()
        
        if translated_code.startswith("```python"):
            translated_code = translated_code[9:]
        if translated_code.endswith("```"):
            translated_code = translated_code[:-3]
            
        return translated_code.strip()
        
    except Exception as e:
        return f"# API ERROR with {selected_model}: {str(e)}\n\n" + source_code