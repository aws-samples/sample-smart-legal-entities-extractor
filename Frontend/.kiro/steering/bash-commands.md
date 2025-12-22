---
inclusion: always
---

# Bash Command Best Practices

When executing complex or long bash commands, follow these guidelines:

## Never Run Large Commands Directly

**DO NOT** run large, complex, or multi-line commands directly in the terminal.

**ALWAYS** follow this pattern:
1. Create a temporary shell script (e.g., `temp_script.sh`)
2. Write the command(s) to the script
3. Make it executable (`chmod +x temp_script.sh`)
4. Run the script (`./temp_script.sh`)
5. Clean up the script after execution

## Example

Bad:
```bash
find . -name "*.py" -exec sed -i '' 's/old/new/g' {} \;
```

Good:
```bash
# Create script
cat > temp_script.sh << 'EOF'
#!/bin/bash
find . -name "*.py" -exec sed -i '' 's/old/new/g' {} \;
EOF

# Make executable and run
chmod +x temp_script.sh
./temp_script.sh

# Clean up
rm temp_script.sh
```

## Benefits

- Easier to debug and modify
- Better error handling
- Can be reviewed before execution
- Avoids shell escaping issues
- Can be reused if needed
