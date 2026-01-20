#!/usr/bin/env python3
"""
Register Discord slash commands for E-Helper.

Run this script ONCE after setting up your Discord application
to register the slash commands with Discord.

Usage:
    python register_commands.py

Make sure your .env file is set up with:
    - DISCORD_APPLICATION_ID
    - DISCORD_BOT_TOKEN
"""

import os
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DISCORD_APPLICATION_ID = os.environ.get("DISCORD_APPLICATION_ID")
DISCORD_BOT_TOKEN = os.environ.get("DISCORD_BOT_TOKEN")

if not DISCORD_APPLICATION_ID or not DISCORD_BOT_TOKEN:
    print("Error: Missing DISCORD_APPLICATION_ID or DISCORD_BOT_TOKEN")
    print("Make sure your .env file is set up correctly.")
    exit(1)

# Discord API endpoint for global commands
URL = f"https://discord.com/api/v10/applications/{DISCORD_APPLICATION_ID}/commands"

# Define the slash commands
COMMANDS = [
    {
        "name": "ask",
        "description": "Ask E-Helper a question about e-board operations",
        "type": 1,  # CHAT_INPUT
        "options": [
            {
                "name": "question",
                "description": "Your question for E-Helper",
                "type": 3,  # STRING
                "required": True,
            }
        ],
    },
    {
        "name": "resources",
        "description": "List available resources, links, and templates",
        "type": 1,
    },
    {
        "name": "contacts",
        "description": "Show key contacts for the e-board",
        "type": 1,
    },
    {
        "name": "reload",
        "description": "Reload the knowledge base (admin)",
        "type": 1,
    },
    {
        "name": "clear",
        "description": "Clear conversation history for this channel",
        "type": 1,
    },
]


def register_commands():
    """Register all slash commands with Discord."""
    headers = {"Authorization": f"Bot {DISCORD_BOT_TOKEN}", "Content-Type": "application/json"}

    print(f"Registering {len(COMMANDS)} commands...")

    # Use bulk overwrite to register all commands at once
    response = httpx.put(URL, headers=headers, json=COMMANDS)

    if response.status_code == 200:
        print("Commands registered successfully!")
        print("\nRegistered commands:")
        for cmd in response.json():
            print(f"  /{cmd['name']} - {cmd['description']}")
    else:
        print(f"Error registering commands: {response.status_code}")
        print(response.text)
        exit(1)


def list_commands():
    """List currently registered commands."""
    headers = {"Authorization": f"Bot {DISCORD_BOT_TOKEN}"}

    response = httpx.get(URL, headers=headers)

    if response.status_code == 200:
        commands = response.json()
        if commands:
            print("Currently registered commands:")
            for cmd in commands:
                print(f"  /{cmd['name']} - {cmd['description']}")
        else:
            print("No commands registered yet.")
    else:
        print(f"Error listing commands: {response.status_code}")
        print(response.text)


def delete_all_commands():
    """Delete all registered commands (useful for cleanup)."""
    headers = {"Authorization": f"Bot {DISCORD_BOT_TOKEN}"}

    # Overwrite with empty list
    response = httpx.put(URL, headers=headers, json=[])

    if response.status_code == 200:
        print("All commands deleted.")
    else:
        print(f"Error deleting commands: {response.status_code}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == "list":
            list_commands()
        elif sys.argv[1] == "delete":
            delete_all_commands()
        else:
            print("Usage: python register_commands.py [list|delete]")
    else:
        register_commands()
