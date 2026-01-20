"""
OpenAI integration for E-Helper using Chat Completions API.
Includes in-memory conversation persistence per channel.
"""

import os
import asyncio
from functools import partial
from collections import defaultdict
from datetime import datetime, timedelta
from openai import OpenAI

from .knowledge import get_cached_system_prompt


# Initialize OpenAI client
client: OpenAI | None = None

# In-memory conversation storage: {channel_id: [(role, content, timestamp), ...]}
# Stores last N messages per channel
conversations: dict[str, list[tuple[str, str, datetime]]] = defaultdict(list)

# Configuration
MAX_HISTORY_PER_CHANNEL = 10  # Keep last 10 messages per channel
HISTORY_EXPIRY_MINUTES = 30   # Forget messages older than 30 min


def get_client() -> OpenAI:
    """Get or create the OpenAI client."""
    global client
    if client is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
        client = OpenAI(api_key=api_key)
    return client


def get_model() -> str:
    """Get the configured OpenAI model."""
    return os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


def get_conversation_history(channel_id: str) -> list[dict]:
    """
    Get conversation history for a channel, filtering out expired messages.
    Returns messages in OpenAI format.
    """
    now = datetime.now()
    expiry_threshold = now - timedelta(minutes=HISTORY_EXPIRY_MINUTES)

    # Filter out expired messages
    valid_messages = [
        (role, content, ts)
        for role, content, ts in conversations[channel_id]
        if ts > expiry_threshold
    ]

    # Update storage with only valid messages
    conversations[channel_id] = valid_messages

    # Convert to OpenAI format
    return [{"role": role, "content": content} for role, content, _ in valid_messages]


def add_to_history(channel_id: str, role: str, content: str):
    """Add a message to conversation history."""
    conversations[channel_id].append((role, content, datetime.now()))

    # Trim to max size
    if len(conversations[channel_id]) > MAX_HISTORY_PER_CHANNEL:
        conversations[channel_id] = conversations[channel_id][-MAX_HISTORY_PER_CHANNEL:]


def clear_history(channel_id: str):
    """Clear conversation history for a channel."""
    conversations[channel_id] = []


def _sync_ask(question: str, channel_id: str) -> str:
    """Synchronous OpenAI call (runs in thread pool)."""
    openai_client = get_client()
    system_prompt = get_cached_system_prompt()
    model = get_model()

    print(f"[E-Helper] Channel: {channel_id}")
    print(f"[E-Helper] Calling OpenAI model: {model}")
    print(f"[E-Helper] Question: {question[:100]}...")

    # Build messages with history
    messages = [{"role": "system", "content": system_prompt}]

    # Add conversation history
    history = get_conversation_history(channel_id)
    if history:
        print(f"[E-Helper] Including {len(history)} messages from history")
        messages.extend(history)

    # Add current question
    messages.append({"role": "user", "content": question})

    response = openai_client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=1500,
        temperature=0.7,
    )

    answer = response.choices[0].message.content
    print(f"[E-Helper] Got response ({len(answer)} chars)")

    # Store this exchange in history
    add_to_history(channel_id, "user", question)
    add_to_history(channel_id, "assistant", answer)

    return answer


async def ask_ehelper(question: str, channel_id: str = "default") -> str:
    """
    Ask E-Helper a question and get a response.

    Args:
        question: The user's question
        channel_id: Discord channel ID for conversation persistence

    Returns:
        The AI's response
    """
    try:
        # Run synchronous OpenAI call in thread pool to not block event loop
        loop = asyncio.get_event_loop()
        answer = await loop.run_in_executor(
            None,
            partial(_sync_ask, question, channel_id)
        )

        # Ensure response fits Discord's limit (2000 chars)
        if len(answer) > 1900:
            answer = answer[:1900] + "\n\n*[Response truncated due to length]*"

        return answer

    except Exception as e:
        error_msg = str(e)
        print(f"[E-Helper] ERROR: {error_msg}")

        # Handle common errors gracefully
        if "api_key" in error_msg.lower() or "authentication" in error_msg.lower():
            return "I'm having trouble connecting to my AI service. Please contact an admin to check the API configuration."

        if "rate_limit" in error_msg.lower():
            return "I'm a bit overwhelmed right now. Please try again in a moment!"

        if "model" in error_msg.lower():
            return f"Configuration error: The AI model may not be available. Please contact an admin."

        # Return the actual error for debugging
        return f"Sorry, I encountered an error: {error_msg[:200]}"


def get_resources_summary() -> str:
    """
    Get a quick summary of available resources from the knowledge base.
    This is a simpler operation that doesn't need AI.
    """
    from .knowledge import get_cached_knowledge

    knowledge = get_cached_knowledge()

    # Check if resources section exists
    if "resources" in knowledge.lower():
        # Let the AI summarize it
        return None  # Signal to use AI

    return "No resources section found in the knowledge base. Please add a resources.txt file."


def get_contacts_summary() -> str:
    """
    Get a quick summary of contacts from the knowledge base.
    """
    from .knowledge import get_cached_knowledge

    knowledge = get_cached_knowledge()

    if "contacts" in knowledge.lower():
        return None  # Signal to use AI

    return "No contacts section found in the knowledge base. Please add a contacts.txt file."
