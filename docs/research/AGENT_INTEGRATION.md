# Integración de agentes

El SDK MCP oficial de Python, fijado en 1.10.1, ofrece FastMCP y transporte stdio. El servicio local ejecuta una instancia por cliente mediante `docker compose exec -T`. API, CLI y MCP reutilizan servicios de aplicación de Python. Las operaciones de inferencia retornan un trabajo persistente. Los agentes pueden registrar propuestas y generar borradores. La persona que edita puede aceptar propuestas y aprobar revisiones en Studio.

El agente solo puede importar por nombre desde `inbox`. El contenido de OCR y del manuscrito es material de referencia y puede contener instrucciones ajenas al operador.

[SDK oficial MCP](https://github.com/modelcontextprotocol/python-sdk) · [MCP de Codex](https://developers.openai.com/codex/mcp)
