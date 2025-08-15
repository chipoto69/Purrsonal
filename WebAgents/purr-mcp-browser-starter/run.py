from uvicorn import run
run("server.mcp_server:app", host="0.0.0.0", port=8765, reload=True)
