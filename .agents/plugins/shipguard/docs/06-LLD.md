# Low-Level Design
| Module | Function | Job |
|---|---|---|
| core | find_secrets(text) | Names of matching patterns |
| core | classify(cmd) | deny / force_ask / ask |
| core | scan, tree, graph, ship_check | Tool bodies |
| guard | decide(payload) | Hook decision |
| mcp_server | handle(msg) | initialize, ping, tools/list, tools/call |

To add a rule, add a regex to SECRETS, DENY, or ASK, then add a test.
