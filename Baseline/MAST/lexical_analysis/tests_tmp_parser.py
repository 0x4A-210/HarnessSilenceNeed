import re

def parse_tests_from_file(filepath: str):
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    
    # Split by separator
    test_snippets = content.split("\n----------------------------------------\n")
    
    test_corpus = []
    for snippet in test_snippets:
        snippet = snippet.strip()
        if not snippet:
            continue
            
        # Extract method name
        method_match = re.search(r'void\s+(\w+)\s*\(', snippet)
        method_name = method_match.group(1) if method_match else "unknown_method"
        
        # Extract @DisplayName
        display_match = re.search(r'@DisplayName\("([^"]+)"\)', snippet)
        if display_match:
            snippet = f"{display_match.group(1)} {snippet}"
        
        test_corpus.append({
            "test_name": f"{method_name}",  # ⚠️ No class info!
            "content": snippet
        })
    
    return test_corpus

# Usage
test_corpus = parse_tests_from_file("../tests_tmp.txt")
print(test_corpus[1])
