"""
Week 6 Lab — AI Agent Understanding Notes

1. What happens when response.stop_reason == "tool_use"?
When the model decides it needs outside information or needs to take an action,
it stops with "tool_use". The program then reads which tool Claude wants to call,
runs that tool in Python, and sends the result back to Claude.

2. What is tool_use_id and why does it matter?
tool_use_id is the unique ID for a specific tool call. It matters because the
tool result must be connected back to the exact tool request that Claude made.
Without this ID, Claude would not know which result belongs to which tool call.

3. Why are tool results added as a "user" role message?
Tool results are sent back as a user-role message because they become new
context for the model. Claude then reads the tool result and continues reasoning
from that new information.

4. What would happen without the max_iterations safeguard?
Without max_iterations, the agent could get stuck in an infinite loop repeatedly
calling tools and never returning a final answer. The safeguard stops the loop
after a reasonable number of steps.
"""

import json
import os
from typing import Any

import requests
from anthropic import Anthropic


API_URL = os.getenv("API_URL", "http://localhost:8000")
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


tools = [
    {
        "name": "get_books",
        "description": (
            "Get all books in the user's book collection. "
            "Use this when the user asks what books they have, what they are currently reading, "
            "what books are read, or what books are in the want-to-read list. "
            "Optionally filter by status: reading, read, or want_to_read."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "description": "Optional book status filter. Use one of: reading, read, want_to_read.",
                    "enum": ["reading", "read", "want_to_read"],
                }
            },
            "required": [],
        },
    },
    {
        "name": "get_book_by_id",
        "description": (
            "Get one specific book by its numeric ID. "
            "Use this when the user refers to a known book ID and needs the book details."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "book_id": {
                    "type": "integer",
                    "description": "The numeric ID of the book.",
                }
            },
            "required": ["book_id"],
        },
    },
    {
        "name": "add_book",
        "description": (
            "Add a new book to the user's book collection. "
            "Use this when the user asks to add a book, save a book, or put a book into a reading list. "
            "If the user says want-to-read, use status want_to_read."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The book title.",
                },
                "author": {
                    "type": "string",
                    "description": "The book author.",
                },
                "status": {
                    "type": "string",
                    "description": "The reading status. Use one of: reading, read, want_to_read.",
                    "enum": ["reading", "read", "want_to_read"],
                },
                "rating": {
                    "type": "integer",
                    "description": "Optional rating from 1 to 5.",
                },
            },
            "required": ["title", "author", "status"],
        },
    },
    {
        "name": "update_book_status",
        "description": (
            "Update an existing book's status and optionally its rating. "
            "Use this when the user says they started a book, finished a book, marked a book as read, "
            "or wants to rate a book. If the user gives only a title, call get_books first to find the book ID."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "book_id": {
                    "type": "integer",
                    "description": "The numeric ID of the book to update.",
                },
                "status": {
                    "type": "string",
                    "description": "The new reading status. Use one of: reading, read, want_to_read.",
                    "enum": ["reading", "read", "want_to_read"],
                },
                "rating": {
                    "type": "integer",
                    "description": "Optional rating from 1 to 5.",
                },
            },
            "required": ["book_id", "status"],
        },
    },
    {
        "name": "delete_book",
        "description": (
            "Delete a book from the user's collection. "
            "Use this only when the user clearly asks to remove or delete a book. "
            "If the user describes the book indirectly, call get_books first to identify the correct book ID."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "book_id": {
                    "type": "integer",
                    "description": "The numeric ID of the book to delete.",
                }
            },
            "required": ["book_id"],
        },
    },
]


def get_books_fn(status: str | None = None) -> Any:
    url = f"{API_URL}/books"
    if status:
        url += f"?status={status}"

    response = requests.get(url)
    response.raise_for_status()
    return response.json()


def get_book_by_id_fn(book_id: int) -> Any:
    response = requests.get(f"{API_URL}/books/{book_id}")
    response.raise_for_status()
    return response.json()


def add_book_fn(
    title: str,
    author: str,
    status: str,
    rating: int | None = None,
) -> Any:
    payload = {
        "title": title,
        "author": author,
        "status": status,
    }

    if rating is not None:
        payload["rating"] = rating

    response = requests.post(f"{API_URL}/books", json=payload)
    response.raise_for_status()
    return response.json()


def update_book_status_fn(
    book_id: int,
    status: str,
    rating: int | None = None,
) -> Any:
    payload = {
        "status": status,
    }

    if rating is not None:
        payload["rating"] = rating

    response = requests.patch(f"{API_URL}/books/{book_id}", json=payload)

    if response.status_code == 405:
        response = requests.put(f"{API_URL}/books/{book_id}", json=payload)

    response.raise_for_status()
    return response.json()


def delete_book_fn(book_id: int) -> Any:
    response = requests.delete(f"{API_URL}/books/{book_id}")
    response.raise_for_status()
    return {
        "deleted": True,
        "book_id": book_id,
    }


tool_functions = {
    "get_books": get_books_fn,
    "get_book_by_id": get_book_by_id_fn,
    "add_book": add_book_fn,
    "update_book_status": update_book_status_fn,
    "delete_book": delete_book_fn,
}


def run_agent(user_message: str) -> dict[str, Any]:
    agent_steps = []

    messages = [
        {
            "role": "user",
            "content": user_message,
        }
    ]

    system_prompt = """
You are a book collection management agent.

Use tools whenever the user asks about existing books, wants to add a book,
wants to update a book status, wants to rate a book, or wants to delete a book.

Important rules:
- Do not invent book IDs.
- If the user gives a title but not an ID, call get_books first to find the correct book.
- For want-to-read, use status "want_to_read".
- For currently reading, use status "reading".
- For finished books, use status "read".
- If a request requires multiple actions, call multiple tools in the correct order.
- After tool calls finish, summarize clearly what happened.
"""

    max_iterations = 6

    for _ in range(max_iterations):
        response = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=1000,
    system=system_prompt,
    messages=messages,
    tools=tools,
)

        assistant_content = response.content

        messages.append(
            {
                "role": "assistant",
                "content": assistant_content,
            }
        )

        if response.stop_reason != "tool_use":
            final_text = ""

            for block in assistant_content:
                if block.type == "text":
                    final_text += block.text

            return {
                "response": final_text,
                "agent_steps": agent_steps,
            }

        tool_result_blocks = []

        for block in assistant_content:
            if block.type == "tool_use":
                tool_name = block.name
                tool_input = block.input

                if tool_name not in tool_functions:
                    result = {
                        "error": f"Unknown tool: {tool_name}"
                    }
                else:
                    try:
                        result = tool_functions[tool_name](**tool_input)
                    except Exception as error:
                        result = {
                            "error": str(error)
                        }

                agent_steps.append(
                    {
                        "tool": tool_name,
                        "input": tool_input,
                        "result": result,
                    }
                )

                tool_result_blocks.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    }
                )

        messages.append(
            {
                "role": "user",
                "content": tool_result_blocks,
            }
        )

    return {
        "response": "The agent stopped because it reached the maximum number of tool-use iterations.",
        "agent_steps": agent_steps,
    }