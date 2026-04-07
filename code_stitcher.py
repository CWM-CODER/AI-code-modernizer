import ast

class CodeSurgeon(ast.NodeTransformer):
    def __init__(self, translated_map: dict):
        self.translated_map = translated_map

    def _replace_node(self, node):
        """Helper to replace an old node with the new LLM-generated node."""
        if node.name in self.translated_map:
            new_code_str = self.translated_map[node.name]
            try:
                # Parse the LLM's string back into an AST node
                new_tree = ast.parse(new_code_str)
                # Extract the actual function/class node from the parsed tree
                new_node = new_tree.body[0] 
                
                # Copy the original line numbers so the tree remains valid
                new_node = ast.copy_location(new_node, node)
                return new_node
            except SyntaxError:
                # If the LLM hallucinated bad syntax, keep the old legacy node to prevent total failure
                return node 
        return node

    def visit_FunctionDef(self, node):
        return self._replace_node(node)

    def visit_AsyncFunctionDef(self, node):
        return self._replace_node(node)

    def visit_ClassDef(self, node):
        return self._replace_node(node)

def stitch_code(original_source: str, translated_blocks: list) -> str:
    """
    Takes the original file, swaps out the old functions for the new ones,
    and returns the fully modernized file as a string.
    """
    # 1. Check for the "Extreme Fallback" we built in the parser
    if len(translated_blocks) == 1 and translated_blocks[0].get("type") == "file":
        return translated_blocks[0].get("translated_code", original_source)

    # 2. Create a lookup dictionary of {function_name: new_code}
    translated_map = {}
    for block in translated_blocks:
        if block.get("status") == "success" and "translated_code" in block:
            translated_map[block["name"]] = block["translated_code"]

    try:
        # 3. Parse the original file into a tree
        original_tree = ast.parse(original_source)
        
        # 4. Perform the surgical replacement
        surgeon = CodeSurgeon(translated_map)
        modified_tree = surgeon.visit(original_tree)
        
        # Fix any missing line numbers after the surgery
        ast.fix_missing_locations(modified_tree)
        
        # 5. Convert the tree back into perfectly formatted Python code!
        # Note: ast.unparse requires Python 3.9+, which we have in our conda env!
        modernized_code = ast.unparse(modified_tree)
        
        return modernized_code
        
    except SyntaxError as e:
        # If the original file had such bad Python 2 syntax that ast.parse crashed,
        # return the original source as a safe fallback.
        return original_source