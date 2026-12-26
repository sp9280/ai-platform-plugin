# Test plan
Automated: `python3 -m unittest discover -s tests`.

Manual in Antigravity:
1. Plugin, skills, and MCP tools appear.
2. Ask the agent to write a fake AWS-format key: denied.
3. In a throwaway folder, ask it to force push: denied.
4. Ask it to install a package: approval prompt.
5. Run all 4 MCP tools on a sample repo.
