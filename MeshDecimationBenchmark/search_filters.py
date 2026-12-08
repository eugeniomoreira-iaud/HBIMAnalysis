try:
    with open('filters.txt', 'r', encoding='utf-16') as f:
        content = f.read()
except:
    with open('filters.txt', 'r', encoding='utf-16-le') as f:
        content = f.read()

for line in content.splitlines():
    if 'smooth' in line.lower():
        print(line)
