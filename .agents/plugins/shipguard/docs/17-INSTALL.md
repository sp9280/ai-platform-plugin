# Install
```bash
mkdir -p .agents/plugins
cp -r shipguard .agents/plugins/
python3 -m unittest discover -s .agents/plugins/shipguard/tests
agy plugin validate .agents/plugins/shipguard
```
The last line needs the `agy` CLI. Restart or reload Antigravity if the plugin does not appear. If MCP tools are missing, use an absolute script path in `mcp_config.json`.
