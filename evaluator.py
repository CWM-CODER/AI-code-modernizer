import os
import py_compile
import traceback

def calculate_reward(test_summary: dict) -> float:
    """
    Converts test passes/fails into a mathematical reward for the RL Agent.
    """
    # Check if there was a system error and no tests ran
    if "error" in test_summary and test_summary.get("total", 0) == 0:
        return 0.0  # Neutral reward if tests couldn't run

    passed = test_summary.get("passed", 0)
    failed = test_summary.get("failed", 0)
    total = passed + failed

    if total == 0:
        return 0.0  # No tests ran

    # Calculate pass percentage (0.0 to 1.0)
    pass_rate = passed / total
    
    # Scale it to a reward between -10 and +10
    # 100% pass = +10 reward. 0% pass = -10 penalty. 50% pass = 0 (Neutral).
    reward = (pass_rate * 20.0) - 10.0
    
    return round(reward, 2)

def evaluate_and_update(router, blocks: list, test_dir: str = "tests"):
    """
    The Master Evaluator: Bypasses Pytest completely to avoid Windows subprocess timeouts.
    Directly checks if the translated files have valid, untruncated Python 3 syntax,
    and distributes the reward back to the specific models that worked on this file.
    """
    test_summary = {"passed": 0, "failed": 0, "total": 0}
    detailed_failures = []
    
    # 1. Find the actual translated Python file in the directory
    # We ignore files starting with 'test_' because those are the dummy test files
    target_files = []
    for root, _, files in os.walk(test_dir):
        for file in files:
            if file.endswith(".py") and not file.startswith("test_"):
                target_files.append(os.path.join(root, file))
                
    if not target_files:
        test_summary["error"] = "No translated files found to evaluate."
        return test_summary, 0.0, detailed_failures

    # 2. Check each file for fatal syntax errors (Truncation)
    for target_file in target_files:
        test_summary["total"] += 1
        filename = os.path.basename(target_file)
        
        try:
            # Attempt to compile the file. This takes 0.01 seconds.
            # If the LLM truncated the file, this will instantly throw a SyntaxError.
            py_compile.compile(target_file, doraise=True)
            
            # If it compiles without crashing, the code is complete!
            test_summary["passed"] += 1
            
        except py_compile.PyCompileError as e:
            test_summary["failed"] += 1
            
            # Extract the exact syntax error line for the UI
            error_str = str(e).strip()
            detailed_failures.append({
                "file": filename,
                "test_name": "Syntax & Truncation Check",
                "line": "EOF (End of File)" if "unexpected EOF" in error_str else "Syntax Error",
                "error_msg": "Model hit output token limit and truncated the file, OR hallucinated bad syntax.",
                "details": error_str
            })
        except Exception as e:
            test_summary["failed"] += 1
            detailed_failures.append({
                "file": filename,
                "test_name": "Compilation Check",
                "line": "Unknown",
                "error_msg": "System Error during compilation.",
                "details": str(e)
            })
            
    # 3. Calculate the global reward for this specific file's surgery
    reward = calculate_reward(test_summary)
    
    # 4. Distribute the reward! (The Credit Assignment)
    for block in blocks:
        # Only reward blocks that actually went through the router
        if "rl_state" in block and "assigned_model" in block:
            state = block["rl_state"]
            model = block["assigned_model"]
            
            # Update the Q-Table Brain (handles both naming conventions)
            if hasattr(router, 'update_q_value'):
                router.update_q_value(state, model, reward)
            elif hasattr(router, 'update_q_table'):
                router.update_q_table(state, model, reward)
            
    return test_summary, reward, detailed_failures