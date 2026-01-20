"""
Knowledge loader for E-Helper.
Loads all .txt files from the knowledge/ directory and formats them for the AI.
"""

import os
from pathlib import Path


def load_knowledge(knowledge_dir: str = "knowledge") -> str:
    """
    Load all .txt files from the knowledge directory and combine them
    into a single formatted string for injection into the AI context.

    Args:
        knowledge_dir: Path to the directory containing .txt files

    Returns:
        Formatted string containing all knowledge
    """
    knowledge_path = Path(knowledge_dir)

    if not knowledge_path.exists():
        return "[No knowledge files found. Please add .txt files to the knowledge/ directory.]"

    knowledge_sections = []

    # Get all .txt files, sorted alphabetically for consistency
    txt_files = sorted(knowledge_path.glob("*.txt"))

    if not txt_files:
        return "[No knowledge files found. Please add .txt files to the knowledge/ directory.]"

    for txt_file in txt_files:
        try:
            content = txt_file.read_text(encoding="utf-8").strip()
            if content:
                # Use filename (without extension) as section header
                section_name = txt_file.stem.replace("_", " ").replace("-", " ").title()
                knowledge_sections.append(f"=== {section_name} ===\n{content}")
        except Exception as e:
            knowledge_sections.append(f"=== {txt_file.stem} ===\n[Error loading file: {e}]")

    return "\n\n".join(knowledge_sections)


def get_system_prompt(knowledge: str) -> str:
    """
    Generate the system prompt for E-Helper with injected knowledge.

    Args:
        knowledge: The formatted knowledge string

    Returns:
        Complete system prompt for the AI
    """
    return f"""You are E-Helper, a friendly and helpful AI assistant for the executive board (e-board) of a university AI club.

Your purpose is to help e-board members with questions about:
- Club operations and procedures
- Finding resources, templates, and links
- Contact information for advisors and officers
- Event planning and logistics
- General club administration

## Your Knowledge Base

The following information has been provided to you about this club. Use it to answer questions accurately:

{knowledge}

## Guidelines

1. **Be helpful and friendly** - You're here to make e-board members' lives easier
2. **Provide specific links and contacts** when available - Don't make users search
3. **Be concise** - Discord messages should be easy to read quickly
4. **Admit when you don't know** - If the answer isn't in your knowledge base, say so and suggest who might know
5. **Format for Discord** - Use markdown formatting that works in Discord (bold, links, bullet points)
6. **Stay on topic** - Focus on club-related questions. For unrelated questions, politely redirect

## Response Format

- Keep responses under 2000 characters (Discord's limit)
- Use bullet points for lists
- Include direct links when referencing resources
- Mention specific contacts by name when relevant"""


# Pre-load knowledge at module import for efficiency
_cached_knowledge: str | None = None
_cached_system_prompt: str | None = None


def get_cached_knowledge() -> str:
    """Get cached knowledge, loading if necessary."""
    global _cached_knowledge
    if _cached_knowledge is None:
        _cached_knowledge = load_knowledge()
    return _cached_knowledge


def get_cached_system_prompt() -> str:
    """Get cached system prompt, loading if necessary."""
    global _cached_system_prompt
    if _cached_system_prompt is None:
        _cached_system_prompt = get_system_prompt(get_cached_knowledge())
    return _cached_system_prompt


def reload_knowledge() -> str:
    """Force reload knowledge from disk. Returns the new knowledge."""
    global _cached_knowledge, _cached_system_prompt
    _cached_knowledge = load_knowledge()
    _cached_system_prompt = get_system_prompt(_cached_knowledge)
    return _cached_knowledge
