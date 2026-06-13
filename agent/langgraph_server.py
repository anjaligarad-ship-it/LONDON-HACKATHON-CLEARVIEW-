import os
import uvicorn
from fastapi import FastAPI
from copilotkit import CopilotKitSDK, LangGraphAgent
from copilotkit.integrations.fastapi import add_fastapi_endpoint
from founder_app_agent import founder_app_graph

app = FastAPI()

sdk = CopilotKitSDK(
    agents=[
        LangGraphAgent(
            name="FOUNDER_APP",
            description="AI Chief of Staff — dynamic UI driven by founder intent.",
            graph=founder_app_graph,
        ),
    ]
)

add_fastapi_endpoint(app, sdk, "/copilotkit")


@app.get("/")
async def root():
    return {"message": "FOUNDER_APP agent running"}


def main():
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("langgraph_server:app", host="0.0.0.0", port=port, reload=True)


if __name__ == "__main__":
    main()

