import re

for filename in ['config_tool.py', 'login.py']:
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace .config( with .configure(
    new_content = re.sub(r'\.config\(', '.configure(', content)
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print(f"Fixed {filename}")
