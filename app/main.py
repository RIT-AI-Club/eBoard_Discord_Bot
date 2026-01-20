"""
E-Helper Discord Bot - FastAPI Application

This is the main entry point for the Discord bot. It handles:
1. Discord interaction verification (Ed25519 signatures)
2. Slash command routing
3. Deferred responses for longer operations
4. Per-channel conversation memory
"""

import os
import asyncio
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from discord_interactions import verify_key_decorator, InteractionType, InteractionResponseType

from .bot import ask_ehelper, clear_history
from .knowledge import reload_knowledge, get_cached_knowledge


# Discord configuration
DISCORD_PUBLIC_KEY = os.environ.get("DISCORD_PUBLIC_KEY", "")
DISCORD_BOT_TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup: Pre-load knowledge
    print("E-Helper starting up...")
    knowledge = get_cached_knowledge()
    print(f"Loaded knowledge base ({len(knowledge)} characters)")
    yield
    # Shutdown
    print("E-Helper shutting down...")


app = FastAPI(
    title="E-Helper",
    description="AI Discord Bot for University E-Board",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """Health check endpoint for Cloud Run."""
    return {"status": "healthy", "bot": "E-Helper"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


def verify_discord_request(request_body: bytes, signature: str, timestamp: str) -> bool:
    """Verify that the request came from Discord."""
    from discord_interactions import verify_key

    return verify_key(request_body, signature, timestamp, DISCORD_PUBLIC_KEY)


@app.post("/interactions")
async def interactions(request: Request):
    """
    Handle Discord interactions (slash commands).

    Discord sends all interactions to this endpoint. We need to:
    1. Verify the request signature
    2. Handle PING requests (for endpoint verification)
    3. Route slash commands to appropriate handlers
    """
    # Get the raw body for signature verification
    body = await request.body()

    # Get signature headers
    signature = request.headers.get("X-Signature-Ed25519", "")
    timestamp = request.headers.get("X-Signature-Timestamp", "")

    # Verify the request
    if not verify_discord_request(body, signature, timestamp):
        raise HTTPException(status_code=401, detail="Invalid request signature")

    # Parse the interaction
    import json

    data = json.loads(body)
    interaction_type = data.get("type")

    # Handle PING (Discord uses this to verify the endpoint)
    if interaction_type == InteractionType.PING:
        return JSONResponse({"type": InteractionResponseType.PONG})

    # Handle APPLICATION_COMMAND (slash commands)
    if interaction_type == InteractionType.APPLICATION_COMMAND:
        return await handle_slash_command(data)

    # Unknown interaction type
    return JSONResponse(
        {"type": InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE, "data": {"content": "Unknown interaction type"}},
        status_code=400,
    )


async def handle_slash_command(data: dict) -> JSONResponse:
    """Route slash commands to their handlers."""
    command_name = data.get("data", {}).get("name", "")
    interaction_token = data.get("token", "")
    application_id = data.get("application_id", "")

    # Get channel ID for conversation persistence
    channel_id = data.get("channel_id", "default")

    if command_name == "ask":
        # Get the question from options
        options = data.get("data", {}).get("options", [])
        question = next((opt["value"] for opt in options if opt["name"] == "question"), None)

        if not question:
            return JSONResponse(
                {
                    "type": InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE,
                    "data": {"content": "Please provide a question! Usage: `/ask question:Your question here`"},
                }
            )

        # Defer the response (tells Discord we're working on it)
        # This gives us up to 15 minutes to respond
        # We'll send the actual response via webhook
        asyncio.create_task(send_deferred_response(application_id, interaction_token, question, channel_id))

        return JSONResponse({"type": InteractionResponseType.DEFERRED_CHANNEL_MESSAGE_WITH_SOURCE})

    elif command_name == "resources":
        asyncio.create_task(
            send_deferred_response(
                application_id, interaction_token,
                "List all available resources, links, and templates for the e-board.",
                channel_id,
                show_question=False  # Don't show the internal prompt
            )
        )
        return JSONResponse({"type": InteractionResponseType.DEFERRED_CHANNEL_MESSAGE_WITH_SOURCE})

    elif command_name == "contacts":
        asyncio.create_task(
            send_deferred_response(
                application_id, interaction_token,
                "List all key contacts for the e-board with their roles and contact information.",
                channel_id,
                show_question=False  # Don't show the internal prompt
            )
        )
        return JSONResponse({"type": InteractionResponseType.DEFERRED_CHANNEL_MESSAGE_WITH_SOURCE})

    elif command_name == "reload":
        # Admin command to reload knowledge base
        reload_knowledge()
        return JSONResponse(
            {
                "type": InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE,
                "data": {"content": "Knowledge base reloaded successfully!"},
            }
        )

    elif command_name == "clear":
        # Clear conversation history for this channel
        clear_history(channel_id)
        return JSONResponse(
            {
                "type": InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE,
                "data": {"content": "Conversation history cleared for this channel!"},
            }
        )

    else:
        return JSONResponse(
            {
                "type": InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE,
                "data": {"content": f"Unknown command: {command_name}"},
            }
        )


async def send_deferred_response(application_id: str, interaction_token: str, question: str, channel_id: str, show_question: bool = True):
    """
    Send a deferred response via Discord's webhook.

    This is called after we defer the initial response, giving us time
    to process the question with OpenAI.
    """
    try:
        # Get the answer from E-Helper (with channel context for memory)
        answer = await ask_ehelper(question, channel_id)

        # Format response with question at top if requested
        if show_question:
            # Truncate question if too long
            display_question = question[:150] + "..." if len(question) > 150 else question
            formatted_response = f"**Q:** {display_question}\n\n{answer}"
        else:
            formatted_response = answer

        # Ensure total response fits Discord's limit
        if len(formatted_response) > 1950:
            formatted_response = formatted_response[:1950] + "\n\n*[Truncated]*"

        # Send the follow-up message via webhook
        webhook_url = f"https://discord.com/api/v10/webhooks/{application_id}/{interaction_token}"

        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json={"content": formatted_response})

            if response.status_code not in (200, 204):
                print(f"Failed to send deferred response: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"Error sending deferred response: {e}")

        # Try to send an error message
        try:
            webhook_url = f"https://discord.com/api/v10/webhooks/{application_id}/{interaction_token}"
            async with httpx.AsyncClient() as client:
                await client.post(
                    webhook_url, json={"content": "Sorry, I encountered an error. Please try again later."}
                )
        except Exception:
            pass


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
